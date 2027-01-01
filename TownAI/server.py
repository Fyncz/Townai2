#!/usr/bin/env python3
"""TownAI server — serves the website and runs real generations.

Static site (site/) + tiny job API that calls each version's real engine
adapter (gen/vN_gen.py). Original project files are never modified; adapters
only import them. Renders are queued one at a time.

  python3 server.py            # listens on 0.0.0.0:8791 (env PORT overrides)
"""
import hashlib
import hmac
import json
import mimetypes
import os
import random
import re
import secrets
import string
import subprocess
import sys
import threading
import time
import traceback
import uuid
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, quote, unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "site")
GEN = os.path.join(HERE, "gen")
JOBS = os.path.join(HERE, "jobs")
os.makedirs(JOBS, exist_ok=True)
VERSIONS = {"v1", "v2", "v3", "v4", "v5", "v6", "v7", "v8"}
FREE_VERSIONS = {"v1", "v2", "v3"}
PREMIUM_VERSIONS = {"v4", "v5", "v6", "v7", "v8"}
LOCK = threading.Lock()
PORT = int(os.environ.get("PORT", "8791"))

# ---- password gate (strong password, generated once if not set) ----------
PASSWORD_FILE = os.path.join(HERE, ".townai_password")


def _load_password():
    pw = (os.environ.get("TOWNAI_PASSWORD") or "").strip()
    if pw.lower() == "off":
        print("[auth] password gate DISABLED (TOWNAI_PASSWORD=off)", flush=True)
        return None
    if pw:
        return pw
    try:
        with open(PASSWORD_FILE) as f:
            pw = f.read().strip()
        if pw:
            return pw
    except Exception:
        pass
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*"
    pw = "".join(secrets.choice(alphabet) for _ in range(24))
    with open(PASSWORD_FILE, "w") as f:
        f.write(pw + "\n")
    try:
        os.chmod(PASSWORD_FILE, 0o600)
    except Exception:
        pass
    print("[auth] no TOWNAI_PASSWORD set — generated a strong password in .townai_password", flush=True)
    return pw


PASSWORD = _load_password()
SESSIONS = set()
SESSION_LOCK = threading.Lock()

# ---- one-time access codes (redeem once -> permanent browser access) ----
def _norm_code(c):
    return "".join(ch for ch in str(c).upper() if ch.isalnum())

def _code_hash(c):
    return hashlib.sha256(_norm_code(c).encode()).hexdigest()

ACCESS_CODE_HASHES = {
    "fa76ddfd047bf987f0f99e6a75e6f70ca3f0c5c8e1911a753301939d30a0668d",
    "95f8b6300cb9e3d5cb0de4ab3c0672d1b604ecebec6551847e7945e0a9bd5927",
    "158a1692a168955d3e59e9c5aed96c3f2db5e25a9a1ddd387648861779047b7e",
    "e9aeb1d21427d39cab5e3ed51e0b0d0ae9db1b2ba1a0460cd7ec7a4bfaadfab2",
    "8200410c0daad7bbcb81759cca07a80fb9b30574d09652d900cc3f89b0ef70e4",
    "27d50d21a9c7b67256f0410cc2fefd90fccb79f74da28c7bc0d583c11edd493c",
    "4b62718b7db512b8686ef5983fa5fde9f40e2f22d91ef0a64ef1247b7aae4305",
    "e88396b18ccc348468c20290992b8de91167b69251e9dd3de11ab34cf26a5b79",
    "9e9b469d2a22a4db00cfc514f90fabe24fb2e191b64c54692646dd41aea1df6b",
    "7fa28c4c86a80f100598a608b6b3d513fa560ad6194eb6bc068b23e032393d40",
    "23ce2094514c66182af8d6f5ec39b5d37656fb5a06bf94acca1fc2114253a4e5",
    "89d8876313cff24ed3398a3c7bd1279129cb2813311711d5f9ad87b2b461ca74",
    "6af97fa7bee4c3738abea4e9071d8a3dc9b472c7207b99656f380e2be6969d23",
    "1acd4955240a64f7d483a0dcda1bd009dc427fb7600afbd610efc6e02abd4aef",
    "5a3088e170ce6338a9499b518c4c7623abea380de2836944d51372462cf1eac2",
}
for _extra_code in (os.environ.get("TOWNAI_ACCESS_CODES") or "").split(","):
    if _norm_code(_extra_code):
        ACCESS_CODE_HASHES.add(_code_hash(_extra_code))

REDEEMED_FILE = os.path.join(HERE, ".townai_redeemed.txt")
SECRET_FILE = os.path.join(HERE, ".townai_secret")
CODE_LOCK = threading.Lock()
PERMANENT_MAX_AGE = 315360000  # 10 years

def _load_consumed():
    try:
        with open(REDEEMED_FILE) as f:
            return set(f.read().split())
    except Exception:
        return set()

def _save_consumed(consumed):
    with open(REDEEMED_FILE, "w") as f:
        f.write("\n".join(sorted(consumed)) + ("\n" if consumed else ""))

def _access_secret():
    env = (os.environ.get("TOWNAI_ACCESS_SECRET") or "").strip()
    if env:
        return hashlib.sha256(env.encode()).digest()
    try:
        with open(SECRET_FILE) as f:
            return bytes.fromhex(f.read().strip())
    except Exception:
        raw = secrets.token_bytes(32)
        try:
            with open(SECRET_FILE, "w") as f:
                f.write(raw.hex() + "\n")
            os.chmod(SECRET_FILE, 0o600)
        except Exception:
            pass
        return raw

_ACCESS_SECRET = _access_secret()

def _permanent_token():
    # unique nonce per issuance: two people redeeming codes in the same
    # second must still get different accounts/tokens
    exp = int(time.time()) + PERMANENT_MAX_AGE
    nonce = secrets.token_hex(8)
    sig = hmac.new(_ACCESS_SECRET, f"townai-permanent:{exp}:{nonce}".encode(), hashlib.sha256).hexdigest()
    return f"{exp}.{nonce}.{sig}"

def _valid_permanent(tok):
    try:
        parts = (tok or "").split(".")
        if len(parts) == 3:
            exp_s, nonce, sig = parts
            expect = hmac.new(_ACCESS_SECRET, f"townai-permanent:{exp_s}:{nonce}".encode(), hashlib.sha256).hexdigest()
        elif len(parts) == 2:  # legacy tokens issued before nonces existed
            exp_s, sig = parts
            expect = hmac.new(_ACCESS_SECRET, f"townai-permanent:{exp_s}".encode(), hashlib.sha256).hexdigest()
        else:
            return False
        exp = int(exp_s)
    except Exception:
        return False
    if exp < int(time.time()):
        return False
    return hmac.compare_digest(sig, expect)



# ---- one account per person/device -------------------------------------
# A signed "device" cookie is issued at code redemption and stored
# server-side linked to that one account. Redeeming another code from the
# same browser/device (even after logout) is refused - code not consumed.
DEVICES_FILE = os.path.join(HERE, ".townai_devices.json")
DEVICE_LOCK = threading.Lock()

def _device_token():
    exp = int(time.time()) + PERMANENT_MAX_AGE
    nonce = secrets.token_hex(8)
    sig = hmac.new(_ACCESS_SECRET, f"townai-device:{exp}:{nonce}".encode(), hashlib.sha256).hexdigest()
    return f"{exp}.{nonce}.{sig}"

def _valid_device(tok):
    try:
        parts = (tok or "").split(".")
        if len(parts) != 3:
            return False
        exp_s, nonce, sig = parts
        if int(exp_s) < int(time.time()):
            return False
        expect = hmac.new(_ACCESS_SECRET, f"townai-device:{exp_s}:{nonce}".encode(), hashlib.sha256).hexdigest()
        return hmac.compare_digest(sig, expect)
    except Exception:
        return False

def _device_id(tok):
    return hashlib.sha256((tok or "").encode()).hexdigest()[:32]

def _load_devices():
    try:
        with open(DEVICES_FILE) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}

def _save_devices(data):
    tmp = DEVICES_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, DEVICES_FILE)

def _device_cookie_value(tok):
    return f"townai_device={tok}; Path=/; HttpOnly; SameSite=Lax; Max-Age={PERMANENT_MAX_AGE}"

def _link_device(device_tok, identity, username=None, ip_hash="", ua=""):
    did = _device_id(device_tok)
    with DEVICE_LOCK:
        data = _load_devices()
        e = data.get(did)
        if isinstance(e, dict) and e.get("identity") and e["identity"] != identity:
            return False  # this device already belongs to another account
        if not isinstance(e, dict):
            e = {}
        e.update({"identity": identity, "username": username or e.get("username"),
                  "created": e.get("created", time.time()),
                  "ip_hash": ip_hash or e.get("ip_hash", ""), "ua": ua or e.get("ua", "")})
        data[did] = e
        _save_devices(data)
        return True

def _device_record(tok):
    if not tok or not _valid_device(tok):
        return None
    e = _load_devices().get(_device_id(tok))
    return e if isinstance(e, dict) else None

def _unlink_device_for_identity(identity):
    with DEVICE_LOCK:
        data = _load_devices()
        hits = [k for k, v in data.items() if isinstance(v, dict) and v.get("identity") == identity]
        for k in hits:
            del data[k]
        if hits:
            _save_devices(data)
        return len(hits)

def _request_fingerprint(handler):
    xff = (handler.headers.get("X-Forwarded-For", "") or "").split(",")[0].strip()
    ip = xff or (handler.client_address[0] if getattr(handler, "client_address", None) else "")
    ua = (handler.headers.get("User-Agent", "") or "")[:120]
    return hashlib.sha256(ip.encode()).hexdigest()[:8], ua

# ---- usernames + bans (asked for when a one-time code is redeemed) ----
USERS_FILE = os.path.join(HERE, ".townai_users.json")
USERS_LOCK = threading.Lock()
_USERNAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_]{2,19}$")
_LEET = str.maketrans({"0": "o", "1": "i", "3": "e", "4": "a", "5": "s", "7": "t", "8": "b", "$": "s", "@": "a"})
_RESERVED_EXACT = {"admin", "administrator", "owner", "staff", "support", "official", "townai", "fizzy",
                   "moderator", "mod", "root", "system", "bot", "null", "undefined", "anonymous", "test", "helpdesk"}
_RESERVED_SUB = ("townai", "fizzy", "official", "moderator", "administrator", "supportteam")
_BAD_SUBSTR = ("fuck", "motherfucker", "bullshit", "shit", "bitch", "bastard", "asshole", "whore", "slut",
               "nigger", "nigga", "faggot", "retard", "cunt", "dick", "cock", "pussy", "porn", "porno",
               "puta", "tangina", "gago", "bobo", "tanga", "ulol", "kantot", "bayot", "iyot")
_BAD_EXACT = {"ass", "sex", "sexy", "cum", "tit", "tits", "boob", "boobs", "xxx", "fag"}

def _load_users():
    try:
        with open(USERS_FILE) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}

def _save_users(data):
    tmp = USERS_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, USERS_FILE)

def _username_of(identity):
    if not identity:
        return None
    e = _load_users().get(identity)
    return e.get("username") if isinstance(e, dict) else None

def _is_banned(identity):
    if not identity:
        return False
    e = _load_users().get(identity)
    return bool(e.get("banned")) if isinstance(e, dict) else False

def _name_key(name):
    s = (name or "").lower().translate(_LEET)
    s = re.sub(r"[^a-z0-9]", "", s)
    collapsed = re.sub(r"(.)\1+", r"\1", s)
    return s, collapsed

def _bad_username(name):
    raw = (name or "").lower().translate(_LEET)
    tokens = [t for t in re.split(r"[^a-z0-9]+", raw) if t]
    key, collapsed = _name_key(name)
    if key in _RESERVED_EXACT or collapsed in _RESERVED_EXACT:
        return True
    if any(t in _RESERVED_EXACT or t in _BAD_EXACT for t in tokens):
        return True
    if any(w in key or w in collapsed for w in _RESERVED_SUB):
        return True
    if any(w in key or w in collapsed for w in _BAD_SUBSTR):
        return True
    return False

def _validate_username(name, identity=None):
    name = (name or "").strip()
    if not name:
        return "missing"
    if not _USERNAME_RE.match(name):
        return "bad"
    if _bad_username(name):
        return "bad"
    norm = name.lower()
    with USERS_LOCK:
        for ident, e in _load_users().items():
            if ident == identity or not isinstance(e, dict):
                continue
            if str(e.get("norm") or (e.get("username") or "").lower()) == norm:
                return "banned" if e.get("banned") else "taken"
    return None

def _register_username(identity, username):
    username = (username or "").strip()
    norm = username.lower()
    with USERS_LOCK:
        users = _load_users()
        e = users.get(identity)
        if isinstance(e, dict) and e.get("username"):
            return False
        for ident, other in users.items():
            if ident != identity and isinstance(other, dict) and \
                    str(other.get("norm") or (other.get("username") or "").lower()) == norm:
                return False
        if not isinstance(e, dict):
            e = {}
        e.update({"username": username, "norm": norm, "created": time.time(), "banned": False})
        users[identity] = e
        _save_users(users)
        return True

def _set_banned(identity, banned):
    with USERS_LOCK:
        users = _load_users()
        e = users.get(identity)
        if not isinstance(e, dict):
            e = {"username": None, "norm": None, "created": time.time()}
        e["banned"] = bool(banned)
        users[identity] = e
        _save_users(users)
        return e

def _all_users_for_admin():
    users = _load_users()
    credits = _load_credits()
    dev_by_ident = {}
    for _d in _load_devices().values():
        if isinstance(_d, dict) and _d.get("identity"):
            dev_by_ident[_d["identity"]] = _d
    out = []
    for ident in set(users) | set(credits):
        ue = users.get(ident) if isinstance(users.get(ident), dict) else {}
        ce = credits.get(ident) if isinstance(credits.get(ident), dict) else {}
        try:
            daily = int(ce.get("balance", _daily_for(ce)) or 0) if ce.get("date") == _today_str() else _daily_for(ce)
        except Exception:
            daily = DAILY_CREDITS
        try:
            promo = int(ce.get("promo", 0) or 0)
        except Exception:
            promo = 0
        _dev = dev_by_ident.get(ident) or {}
        out.append({"identity": ident, "username": ue.get("username"), "created": ue.get("created"),
                    "banned": bool(ue.get("banned", False)), "premium": bool(ce.get("premium", False)) or float(ce.get("premium_until", 0) or 0) > time.time(),
                    "balance": daily + promo, "device_linked": bool(_dev),
                    "ip_hash": _dev.get("ip_hash", ""), "same_network_as": None})
    out.sort(key=lambda r: (r["banned"], -(r["created"] or 0), (r["username"] or "~").lower()))
    _by_ip = {}
    for r in sorted(out, key=lambda r: (0 if r.get("username") else 1, r["created"] or 0)):
        _ip = r.get("ip_hash")
        if _ip:
            if _ip in _by_ip and _by_ip[_ip]["identity"] != r["identity"]:
                r["same_network_as"] = _by_ip[_ip].get("username") or _by_ip[_ip]["identity"][:8]
            else:
                _by_ip.setdefault(_ip, r)
    return out

# ---- daily credits + promo codes --------------------------------------
DAILY_CREDITS = 100
PLAN_DAILY_CREDITS = {"silver": 200, "gold": 400, "diamond": 600}
BRONZE_DAILY_CREDITS = 150
BRONZE_COST = 200
BRONZE_DAYS = 30
CREDIT_COSTS = {"v1": 10, "v2": 10, "v3": 5, "v4": 12, "v5": 20, "v6": 15, "v7": 15, "v8": 20}
CREDITS_FILE = os.path.join(HERE, ".townai_credits.json")
CREDIT_LOCK = threading.Lock()
OWNER_TOKENS = set()

def _today_str():
    try:
        from zoneinfo import ZoneInfo
        return datetime.now(ZoneInfo("Asia/Manila")).date().isoformat()
    except Exception:
        return datetime.now(timezone.utc).date().isoformat()

def _promo_hash(c):
    return hashlib.sha256(_norm_code(c).encode()).hexdigest()

PROMO_CODE_AMOUNTS = {
    "ad5cb06b656ee27f84a6b4d7e61c222ef0d7b44f9a7421f637930bded2e1b717": 50,
    "b805ea7ca9c75e0726fc8f0af9e0f99c27eb04c78dc3676a20e8895c22185bff": 100,
    "66489877e1c22dce2bf2795c8f17efdbd9774396fb25abb195575f364bee33df": 200,
    "2c485e093bb91c748f3ce2ab1e990c7d3c94e73bff77f1758d82e0d76b95bb2a": 100,
    "c53eb2f602f1bfe42118df6e78a01745d1724d80ce1b52c2935dab49c477d202": 500,
    "2cdad3db036e2a2d691b51564f85fc0469433fd1b034f8776e665db06b3cd826": 500,
    "2f2d87e9e58a6048c8a73324194618e838188abc756a6cacd02fd27797c036ab": 500,
    "f4386be202271ec413a76e2997a23e2854e03d2e4a5cdb5c468d0df1e1f396fa": 2000,
    "72d58fb4ca3923725cba9424822e225d7fa3b9bb1a9482d8167cb50b62a63a6f": 2000,
}
for _pair in (os.environ.get("TOWNAI_PROMO_CODES") or "").split(","):
    _pair = _pair.strip()
    if ":" in _pair:
        _code, _amt = _pair.split(":", 1)
        try:
            PROMO_CODE_AMOUNTS[_promo_hash(_code)] = int(_amt)
        except Exception:
            pass


# ---- premium codes: redeem -> permanent Premium (videos up to 2.5 min) ----
PREMIUM_CODE_AMOUNTS = {
    "204ce5fe1ffd0785db37006f36316b8ccd29d3688b5c2012c5841e4cb287688e": 250,
    "23f95ee70f4b51f6136a320bed5b601f689870e42293b4d316bf427ed4727501": 250,
    "56044c59bd5a4909337aab4ca332eb12a29c42ee260f8383c782e0dd24aa2ad0": 250,
    "4b670c04a3bf21b5025ce3ba6863eef0c1672345f173588ea2d559135b09d9c2": 250,
    "69ef34625da7a4af706be66d5dddaaf1afccfc7c1b14f6dbe15030c4a0f37eeb": 250,
    "0581de533fb4573b9afaee9c49773b9bb08dd36ed508a818b69707913f714497": 250,
    "5a3088e170ce6338a9499b518c4c7623abea380de2836944d51372462cf1eac2": 1500,
}
for _pair in (os.environ.get("TOWNAI_PREMIUM_CODES") or "").split(","):
    _pair = _pair.strip()
    if ":" in _pair:
        _code, _amt = _pair.rsplit(":", 1)
        try:
            PREMIUM_CODE_AMOUNTS[_promo_hash(_code)] = int(_amt)
        except Exception:
            pass


# ---- shop passes: day/week premium passes (+credits); owner hands out codes ----
PASS_CODE_AMOUNTS = {
    "b073a3781f1c9453d2aa9969cf3ed1b4c4a521441d7780f7b31b63f7e7c8c42d": (500, 1),
    "27e98453053eb6f58172e87ab335f8b9f6f9b57622ef39d59cf2fb48905eb145": (500, 1),
    "f39f8bd9149f55020e72b0478c2ed4cb87eb4e0585160345f483bce63512c314": (500, 1),
    "f23919d6939fded1d0e7c9e1ad50205173f3bb1e0b44404a1ebf5d4b39c0d33e": (500, 1),
    "9691496bda84e203d44950d914a329f066df3809ca2d06f110904e07f3bdd585": (1000, 7),
    "68a456c67dcbb10894b8102453cc66de2fec61e2834b0765aacb7fd6ef3b0d04": (1000, 7),
    "a57cb2a744bb2687e5124aac101db7b904bc4fc4dc29e1a1943a5b3c9085630b": (1000, 7),
}
for _pair in (os.environ.get("TOWNAI_PASS_CODES") or "").split(","):
    _pair = _pair.strip()
    _pp = _pair.rsplit(":", 2)
    if len(_pp) == 3:
        try:
            PASS_CODE_AMOUNTS[_promo_hash(_pp[0])] = (int(_pp[1]), int(_pp[2]))
        except Exception:
            pass


# ---- feature pass: pick ONE feature, free forever (no Premium needed for it) ----
FEATURE_OPTIONS = [("v4", "Version 4"), ("v5", "Version 5"), ("v6", "Version 6"), ("v7", "Version 7"), ("v8", "Version 8"), ("long", "Long videos (up to 2.5 min)")]
FEATURE_LABELS = dict(FEATURE_OPTIONS)
FEATURE_PASS_CODE_AMOUNTS = {
    "aded5fca8949e09a13ce9d1ad2809bd08cb88081046db1a59e689ae07bfcea66": 100,
    "b584c086c8c4c17086e763d037730a9c64f656f372ca734c393cf04c1c79022c": 100,
    "3ad0dbcf0d144a9753171eafa11630e52eba8450985acd0cbe246a9579468fd3": 100,
    "b87b43422ac933c7645de4a914cc4c127dbbfebf227c441902719bbeef64f867": 100,
}
for _pair in (os.environ.get("TOWNAI_FEATURE_CODES") or "").split(","):
    _pair = _pair.strip()
    if ":" in _pair:
        _code, _amt = _pair.rsplit(":", 1)
        try:
            FEATURE_PASS_CODE_AMOUNTS[_promo_hash(_code)] = int(_amt)
        except Exception:
            pass


# ---- monthly plans: silver / gold / diamond (30 days premium + credits + feature picks) ----
# hash -> (credits, days, feature_slots, plan_name)
PLAN_CODE_AMOUNTS = {
    "6c211e1b40856630c26989448cd5fa3b25686f1b6d67e6b62b950a5347d85008": (500, 30, 0, "silver"),
    "0a41ddd4febe4d84b44092af24b625815c5cdcb1e82316e5fa745596503298aa": (500, 30, 0, "silver"),
    "8b937b887addb3632c2b8a914773f801b7a86852640898d25a793e62e2b18435": (500, 30, 0, "silver"),
    "8538b8f922d7726f50759b975628b18ee43056a7e43b393cfe9e421c2650c59d": (1000, 30, 1, "gold"),
    "56586b1de2909d8b6db73243f60c125960ac63b2ce693f5cb52ee7ee190aab14": (1000, 30, 1, "gold"),
    "5990669dc2e5d17c8acbac9c88eedae6760c1d1a24a3c4d1730013b226a337eb": (1000, 30, 1, "gold"),
    "afa48979bff7869b3d616f392747d9bdafab1693c018145becca72611095e106": (2000, 30, 2, "diamond"),
    "3cca54354f27c8d1f9e89acf4d5ad43f7ccfc7d858ef3caa78aeae75a27f3c40": (2000, 30, 2, "diamond"),
    "04e63c32c9e7135b893219f6a4d2d10201ef1de19ec47c3d101d48e4a3d3fbf6": (2000, 30, 2, "diamond"),
}
for _pair in (os.environ.get("TOWNAI_PLAN_CODES") or "").split(","):
    _pair = _pair.strip()
    _pp = _pair.split(":")
    if len(_pp) == 5:
        try:
            PLAN_CODE_AMOUNTS[_promo_hash(_pp[0])] = (int(_pp[1]), int(_pp[2]), int(_pp[3]), _pp[4])
        except Exception:
            pass

def _load_credits():
    try:
        with open(CREDITS_FILE) as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}

def _save_credits(data):
    tmp = CREDITS_FILE + ".tmp"
    with open(tmp, "w") as f:
        json.dump(data, f)
    os.replace(tmp, CREDITS_FILE)

def _identity_for_token(tok):
    return hashlib.sha256((tok or "anonymous").encode()).hexdigest()[:32]

def _daily_for(e):
    try:
        if float((e or {}).get("plan_until", 0) or 0) > time.time() and (e or {}).get("plan") in PLAN_DAILY_CREDITS:
            return PLAN_DAILY_CREDITS[e["plan"]]
    except Exception:
        pass
    if (e or {}).get("premium"):
        return PLAN_DAILY_CREDITS["diamond"]
    if (e or {}).get("bronze"):
        _bu = (e or {}).get("bronze_until", 0) or 0
        try:
            if not _bu or float(_bu) > time.time():
                return BRONZE_DAILY_CREDITS
        except Exception:
            return BRONZE_DAILY_CREDITS
    return DAILY_CREDITS


# ---- Fizzy's Shop: 5 daily quests -> Fizzy Points -> FUN cosmetics + Bronze plan (never credits/premium) ----
FIZZY_QUEST_POOL = [
    ("create_video", "🎬 Create a video in any version", 1, 10),
    ("marathon", "🏃 Create 2 videos today", 2, 20),
    ("long_video", "🎞️ Create a video of 20 seconds or longer", 1, 15),
    ("big_prompt", "✍️ Create a video with a long prompt (80+ characters)", 1, 15),
    ("version_tour", "🌍 Try a different video version than your last one", 1, 15),
    ("chat_fizzy", "💬 Chat with Fizzy 3 times", 3, 10),
    ("wordy_friend", "🦜 Send Fizzy a message of 10+ words", 1, 10),
    ("fix_video", "🛠️ Ask Fizzy to fix a video once", 1, 15),
    ("spender", "💸 Spend Fizzy Points on something fun in Fizzy's Shop", 1, 10),
    ("visit_shop", "🛍️ Open Fizzy's Shop", 1, 5),
    ("visit_settings", "⚙️ Open Settings", 1, 5),
    ("visit_home", "🏠 Visit the home page", 1, 5),
]
FIZZY_ITEMS = {
    "champion": {"name": "Quest Champion Title", "cost": 40, "icon": "🏆", "slot": "title", "desc": "Show off a 🏆 Quest Champion flair next to your username in Settings."},
    "sparkle": {"name": "Sparkle Fizzy", "cost": 60, "icon": "✨", "slot": "sparkle", "desc": "The Fizzy button twinkles with sparkles. Pure fizz, zero power."},
    "rainbow": {"name": "Rainbow Fizzy", "cost": 80, "icon": "🌈", "slot": "theme", "desc": "Fizzy's chat bubbles turn rainbow. Taste the rain(bow)."},
    "crown": {"name": "Fizzy Crown", "cost": 120, "icon": "👑", "slot": "hat", "desc": "A golden 👑 crown on the Fizzy button, plus a crown by your name in Settings."},
    "party": {"name": "Party Fizzy", "cost": 150, "icon": "🎈", "slot": "theme", "desc": "Party-pink Fizzy bubbles + confetti when you open Fizzy's Shop."},
}

def _today_quests():
    _seed = int(hashlib.md5(_today_str().encode()).hexdigest()[:8], 16)
    _pool = list(FIZZY_QUEST_POOL)
    random.Random(_seed).shuffle(_pool)
    return _pool[:5]

def _credit_state(identity):
    data = _load_credits()
    today = _today_str()
    e = data.get(identity)
    if not isinstance(e, dict):
        e = {"date": today, "balance": DAILY_CREDITS, "promo": 0, "promos_used": [], "premium": False}
        data[identity] = e
    if e.get("date") != today:
        e["date"] = today
        e["balance"] = _daily_for(e)
    if not isinstance(e.get("promos_used"), list):
        e["promos_used"] = []
    try:
        e["balance"] = int(e.get("balance", DAILY_CREDITS))
    except Exception:
        e["balance"] = DAILY_CREDITS
    try:
        e["promo"] = int(e.get("promo", 0))
    except Exception:
        e["promo"] = 0
    e["premium"] = bool(e.get("premium", False))
    _raw_feats = e.get("features")
    e["features"] = []
    if isinstance(_raw_feats, list):
        for _f in _raw_feats:
            if isinstance(_f, str) and _f in FEATURE_LABELS and _f not in e["features"]:
                e["features"].append(_f)
    try:
        e["feature_slots"] = max(0, int(e.get("feature_slots", 0) or 0))
    except Exception:
        e["feature_slots"] = 0
    try:
        e["fizzy_points"] = max(0, int(e.get("fizzy_points", 0) or 0))
    except Exception:
        e["fizzy_points"] = 0
    e["bronze"] = bool(e.get("bronze", False))
    try:
        e["bronze_until"] = float(e.get("bronze_until", 0) or 0)
    except Exception:
        e["bronze_until"] = 0
    if e["bronze"] and not e["bronze_until"]:
        e["bronze_until"] = time.time() + BRONZE_DAYS * 86400
    _raw_owned = e.get("fizzy_owned")
    e["fizzy_owned"] = []
    if isinstance(_raw_owned, list):
        for _oi in _raw_owned:
            if isinstance(_oi, str) and _oi in FIZZY_ITEMS and _oi not in e["fizzy_owned"]:
                e["fizzy_owned"].append(_oi)
    _cos_raw = e.get("fizzy_cosmetics") if isinstance(e.get("fizzy_cosmetics"), dict) else {}
    e["fizzy_cosmetics"] = {
        "theme": _cos_raw.get("theme") if _cos_raw.get("theme") in ("rainbow", "party") else None,
        "hat": _cos_raw.get("hat") if _cos_raw.get("hat") == "crown" else None,
        "title": _cos_raw.get("title") if _cos_raw.get("title") == "champion" else None,
        "sparkle": bool(_cos_raw.get("sparkle")),
    }
    if not isinstance(e.get("quest_progress"), dict):
        e["quest_progress"] = {}
    if not isinstance(e.get("quest_claimed"), list):
        e["quest_claimed"] = []
    if not isinstance(e.get("quests_date"), str):
        e["quests_date"] = ""
    _plan = e.get("plan")
    e["plan"] = _plan if _plan in ("silver", "gold", "diamond") else ""
    try:
        e["plan_until"] = float(e.get("plan_until", 0) or 0)
    except Exception:
        e["plan_until"] = 0
    try:
        e["premium_until"] = float(e.get("premium_until", 0) or 0)
    except Exception:
        e["premium_until"] = 0
    return data, e

def _get_balance(identity):
    with CREDIT_LOCK:
        data, e = _credit_state(identity)
        _save_credits(data)
        return e["balance"] + e.get("promo", 0)

def _balance_parts(identity):
    with CREDIT_LOCK:
        data, e = _credit_state(identity)
        _save_credits(data)
        return e["balance"] + e.get("promo", 0), e["balance"], e.get("promo", 0)

def _premium_info(identity):
    if not identity:
        return False, False, 0.0
    with CREDIT_LOCK:
        _data, e = _credit_state(identity)
        perm = bool(e.get("premium", False))
        try:
            until = float(e.get("premium_until", 0) or 0)
        except Exception:
            until = 0.0
        return (perm or until > time.time()), perm, until

def _is_premium(identity):
    return _premium_info(identity)[0]

def _quest_rollover(e):
    _today = _today_str()
    if e.get("quests_date") != _today:
        e["quests_date"] = _today
        e["quest_progress"] = {}
        e["quest_claimed"] = []

def _quest_progress(identity, qid, n=1):
    if not identity:
        return
    with CREDIT_LOCK:
        data, e = _credit_state(identity)
        _quest_rollover(e)
        for (_qid, _title, _target, _reward) in _today_quests():
            if _qid == qid and qid not in e["quest_claimed"]:
                try:
                    _cur = int(e["quest_progress"].get(qid, 0) or 0)
                except Exception:
                    _cur = 0
                _cur = min(_target, _cur + int(n or 0))
                e["quest_progress"][qid] = _cur
                if _cur >= _target:
                    e["quest_claimed"].append(qid)
                    e["fizzy_points"] = int(e.get("fizzy_points", 0) or 0) + _reward
        _save_credits(data)

def _quest_version_tour(identity, version):
    if not identity:
        return
    with CREDIT_LOCK:
        data, e = _credit_state(identity)
        _quest_rollover(e)
        _prev = e.get("last_gen_version")
        e["last_gen_version"] = version
        if _prev and _prev != version and "version_tour" not in e["quest_claimed"]:
            for (_qid, _title, _target, _reward) in _today_quests():
                if _qid == "version_tour":
                    e["quest_progress"]["version_tour"] = _target
                    e["quest_claimed"].append("version_tour")
                    e["fizzy_points"] = int(e.get("fizzy_points", 0) or 0) + _reward
        _save_credits(data)

def _fizzy_payload(identity):
    with CREDIT_LOCK:
        data, e = _credit_state(identity)
        _quest_rollover(e)
        _save_credits(data)
        _quests = []
        for (_qid, _title, _target, _reward) in _today_quests():
            try:
                _prog = int(e["quest_progress"].get(_qid, 0) or 0)
            except Exception:
                _prog = 0
            _quests.append({"id": _qid, "title": _title, "target": _target, "reward": _reward,
                            "progress": _prog, "claimed": _qid in e["quest_claimed"]})
        _items = []
        for _iid, _it in FIZZY_ITEMS.items():
            _items.append({"id": _iid, "name": _it["name"], "cost": _it["cost"], "icon": _it["icon"],
                           "desc": _it["desc"], "owned": _iid in e["fizzy_owned"]})
        return {"points": int(e["fizzy_points"]), "quests": _quests, "items": _items,
                "owned": list(e["fizzy_owned"]), "cosmetics": dict(e["fizzy_cosmetics"]),
                "bronze": bool(e.get("bronze", False)) and float(e.get("bronze_until", 0) or 0) > time.time(), "bronze_cost": BRONZE_COST, "bronze_daily": BRONZE_DAILY_CREDITS, "bronze_days": BRONZE_DAYS, "bronze_until": float(e.get("bronze_until", 0) or 0)}

def _fizzy_equip(e, item):
    _slot = FIZZY_ITEMS[item]["slot"]
    _cos = e["fizzy_cosmetics"]
    if _slot == "theme":
        _cos["theme"] = item
    elif _slot == "hat":
        _cos["hat"] = item
    elif _slot == "title":
        _cos["title"] = item
    elif _slot == "sparkle":
        _cos["sparkle"] = True

def _fizzy_buy(identity, item, free=False):
    item = str(item or "").strip()
    with CREDIT_LOCK:
        data, e = _credit_state(identity)
        _quest_rollover(e)
        if item == "bronze_plan":
            if not free and int(e["fizzy_points"]) < BRONZE_COST:
                _save_credits(data)
                return False, "not_enough", int(e["fizzy_points"])
            _old_daily = _daily_for(e)
            if not free:
                e["fizzy_points"] = int(e["fizzy_points"]) - BRONZE_COST
            _base = max(time.time(), float(e.get("bronze_until", 0) or 0))
            e["bronze"] = True
            e["bronze_until"] = _base + BRONZE_DAYS * 86400
            _new_daily = _daily_for(e)
            if _new_daily > _old_daily:
                e["balance"] = int(e["balance"]) + (_new_daily - _old_daily)
            _save_credits(data)
            return True, "bought", int(e["fizzy_points"])
        if item not in FIZZY_ITEMS:
            _save_credits(data)
            return False, "invalid", int(e["fizzy_points"])
        if item in e["fizzy_owned"]:
            _fizzy_equip(e, item)
            _save_credits(data)
            return True, "equipped", int(e["fizzy_points"])
        if not free:
            if int(e["fizzy_points"]) < FIZZY_ITEMS[item]["cost"]:
                _save_credits(data)
                return False, "not_enough", int(e["fizzy_points"])
            e["fizzy_points"] = int(e["fizzy_points"]) - FIZZY_ITEMS[item]["cost"]
        e["fizzy_owned"].append(item)
        _fizzy_equip(e, item)
        _save_credits(data)
        return True, "bought", int(e["fizzy_points"])

def _feature_info(identity):
    if not identity:
        return [], 0
    with CREDIT_LOCK:
        _data, e = _credit_state(identity)
        return list(e.get("features", [])), int(e.get("feature_slots", 0) or 0)

def _has_feature(identity, feature):
    return feature in _feature_info(identity)[0]

def _unlock_feature(identity, feature):
    feature = str(feature or "").strip().lower()
    with CREDIT_LOCK:
        data, e = _credit_state(identity)
        total = e["balance"] + e.get("promo", 0)
        if feature not in FEATURE_LABELS:
            _save_credits(data)
            return False, total, "invalid_feature", list(e["features"]), int(e["feature_slots"])
        if feature in e["features"]:
            _save_credits(data)
            return False, total, "already", list(e["features"]), int(e["feature_slots"])
        if int(e["feature_slots"]) <= 0:
            _save_credits(data)
            return False, total, "no_slot", list(e["features"]), int(e["feature_slots"])
        e["feature_slots"] -= 1
        e["features"].append(feature)
        _save_credits(data)
        return True, total, "ok", list(e["features"]), int(e["feature_slots"])

def _charge(identity, amount):
    with CREDIT_LOCK:
        data, e = _credit_state(identity)
        total = e["balance"] + e.get("promo", 0)
        if total < amount:
            _save_credits(data)
            return False, total, 0, 0
        from_daily = min(e["balance"], amount)
        from_promo = amount - from_daily
        e["balance"] -= from_daily
        e["promo"] = e.get("promo", 0) - from_promo
        _save_credits(data)
        return True, e["balance"] + e["promo"], from_daily, from_promo

def _refund(identity, daily_amount=0, promo_amount=0):
    with CREDIT_LOCK:
        data, e = _credit_state(identity)
        e["balance"] += int(daily_amount or 0)
        e["promo"] = e.get("promo", 0) + int(promo_amount or 0)
        _save_credits(data)
        return e["balance"] + e["promo"]

def _redeem_promo(identity, code):
    h = _promo_hash(code)
    amt = PROMO_CODE_AMOUNTS.get(h)
    is_premium_code = amt is None and h in PREMIUM_CODE_AMOUNTS
    if is_premium_code:
        amt = PREMIUM_CODE_AMOUNTS[h]
    pass_info = None
    if amt is None:
        pass_info = PASS_CODE_AMOUNTS.get(h)
        if pass_info:
            amt = pass_info[0]
    is_feature_code = amt is None and h in FEATURE_PASS_CODE_AMOUNTS
    if is_feature_code:
        amt = FEATURE_PASS_CODE_AMOUNTS[h]
    plan_info = None
    if amt is None:
        plan_info = PLAN_CODE_AMOUNTS.get(h)
        if plan_info:
            amt = plan_info[0]
    with CREDIT_LOCK:
        data, e = _credit_state(identity)
        total = e["balance"] + e.get("promo", 0)
        if amt is None:
            _save_credits(data)
            return False, 0, total, "invalid", (bool(e.get("premium", False)) or float(e.get("premium_until", 0) or 0) > time.time())
        if h in e["promos_used"]:
            _save_credits(data)
            return False, 0, total, "used", (bool(e.get("premium", False)) or float(e.get("premium_until", 0) or 0) > time.time())
        _old_daily = _daily_for(e)
        e["promos_used"].append(h)
        e["promo"] = e.get("promo", 0) + amt
        if is_premium_code:
            e["premium"] = True
        if pass_info:
            _base = max(time.time(), float(e.get("premium_until", 0) or 0))
            e["premium_until"] = _base + pass_info[1] * 86400
        if is_feature_code:
            e["feature_slots"] = int(e.get("feature_slots", 0) or 0) + 1
        if plan_info:
            _base = max(time.time(), float(e.get("premium_until", 0) or 0))
            e["premium_until"] = _base + plan_info[1] * 86400
            e["plan"] = plan_info[3]
            e["plan_until"] = e["premium_until"]
            if plan_info[2]:
                e["feature_slots"] = int(e.get("feature_slots", 0) or 0) + plan_info[2]
        _new_daily = _daily_for(e)
        if _new_daily > _old_daily:
            e["balance"] = int(e["balance"]) + (_new_daily - _old_daily)
        _save_credits(data)
        return True, amt, e["balance"] + e["promo"], ("premium" if (is_premium_code or pass_info) else ("feature" if is_feature_code else ("plan" if plan_info else "ok"))), (bool(e.get("premium", False)) or float(e.get("premium_until", 0) or 0) > time.time())


# ---- Fizzy, the video-fixer chatbot (memory + context aware) ----
FIZZY_STATE = {}
FIZZY_LOCK = threading.Lock()

def _fizzy_state(key):
    with FIZZY_LOCK:
        return FIZZY_STATE.setdefault(key or "anon", {
            "turns": 0, "history": [], "original": "", "last_revised": "",
            "pending_options": [], "last_pick": {}})

def _fizzy_pick(state, pool_key, pool):
    if not pool:
        return ""
    start = int(state.get("turns", 0)) % len(pool)
    idx = start
    if state.get("last_pick", {}).get(pool_key) == idx and len(pool) > 1:
        idx = (idx + 1) % len(pool)
    state.setdefault("last_pick", {})[pool_key] = idx
    return pool[idx]

def _revise_prompt(prompt, message, base_override=None):
    orig = str(base_override if base_override is not None else prompt).strip()
    msg = (message or "").lower()
    rev = orig
    intents = []

    def has(*words):
        return any(re.search(r"\b" + re.escape(w), msg) for w in words)

    def remove_phrase(phrase):
        nonlocal rev
        rev = re.sub(re.escape(phrase), "", rev, flags=re.I).strip()

    def remove_word(w):
        nonlocal rev
        rev = re.sub(r"\b" + re.escape(w) + r"\b", "", rev, flags=re.I).strip()

    neg_night = bool(re.search(r"(no|not|don't|dont|never|stop)\b[^.]{0,24}\b(night|dark|midnight)\b", msg))
    neg_dance = bool(re.search(r"(no|not|don't|dont|never|stop)\b[^.]{0,24}\bdanc", msg))
    m = re.search(r"remove (?:the )?([a-z]+)", msg)
    if m:
        w = m.group(1)
        remove_word(w)
        intents.append("removed '" + w + "'")
    if neg_night:
        remove_phrase("at night")
        remove_word("night")
        remove_word("midnight")
        intents.append("back to daytime")
    if neg_dance:
        remove_phrase("dancing")
        remove_word("dance")
        intents.append("no dancing")
    wants_night = (not neg_night) and has("night", "dark", "evening", "midnight")
    wants_day = neg_night or has("day", "sunny", "morning", "bright", "daylight")
    if wants_night:
        if "night" not in rev.lower():
            rev = (rev + " at night").strip()
        intents.append("night-time mood")
    elif wants_day:
        remove_phrase("at night")
        remove_word("night")
        remove_word("midnight")
        if "daylight" not in rev.lower():
            rev = (rev + " in bright daylight").strip()
        intents.append("bright daylight")
    for keys, phrase in [(("danc",), "dancing"), (("wav",), "waving hello"),
                         (("point",), "pointing"), (("sleep", "nap"), "falling asleep"),
                         (("run", "chase"), "running"), (("walk",), "walking")]:
        if has(*keys):
            if neg_dance and phrase == "dancing":
                continue
            if phrase.split()[0] not in rev.lower():
                rev = (rev + " " + phrase).strip()
            intents.append(phrase)
            break
    for keys, mood in [(("happy", "joy", "smile"), "happy"), (("sad", "cry"), "sad"),
                       (("scar", "afraid"), "scared"), (("angry", "mad"), "determined"),
                       (("sleepy", "tired"), "sleepy")]:
        if has(*keys):
            if mood not in rev.lower():
                rev = (rev + ", looking " + mood).strip()
            intents.append("a " + mood + " mood")
            break
    if has("fast", "quicker", "faster") and "moving quickly" not in rev.lower():
        rev = (rev + " moving quickly").strip()
        intents.append("faster motion")
    if has("slow", "slower", "gentle") and "slowly" not in rev.lower():
        rev = (rev + " moving slowly and gently").strip()
        intents.append("slower, gentler motion")
    if has("closer", "close up", "zoom", "bigger") and "close up" not in rev.lower():
        rev = (rev + " close up").strip()
        intents.append("closer camera")
    if has("far", "wide", "further") and "wide shot" not in rev.lower():
        rev = (rev + " wide shot").strip()
        intents.append("wider shot")
    rev = re.sub(r"\s+", " ", rev).strip(" .")
    if rev:
        rev = rev[0].upper() + rev[1:]
    if not intents and orig:
        extra = (message or "").strip()
        if extra and extra.lower() not in orig.lower():
            rev = (orig + ". " + extra).strip()
            intents.append("your requested change")
    return rev, intents

def _fizzy_revise_for_fix(prompt, message, state_key="anon"):
    st = _fizzy_state(state_key)
    msg_l = (message or "").lower().strip()
    followup = bool(re.match(r"^(also|and|now|then|plus|too)\b", msg_l))
    if followup and st.get("last_revised"):
        base = st["last_revised"]
    else:
        base = prompt or st.get("last_revised") or ""
        if prompt:
            st["original"] = prompt
    revised, intents = _revise_prompt(base, message, base_override=base)
    if revised:
        st["last_revised"] = revised
    return revised, intents

def _fizzy_chat_reply(message, version, prompt, state_key="anon"):
    st = _fizzy_state(state_key)
    st["turns"] = int(st.get("turns", 0)) + 1
    msg = (message or "").lower().strip()
    options = []
    revised = ""
    intents = []
    reply = ""

    sel = None
    sm = re.search(r"\b(first|1st|second|2nd|third|3rd)\b", msg)
    if st.get("pending_options"):
        if sm:
            sel = {"first": 0, "1st": 0, "second": 1, "2nd": 1, "third": 2, "3rd": 2}[sm.group(1)]
        elif msg in ("a", "b", "c"):
            sel = {"a": 0, "b": 1, "c": 2}[msg]

    if sel is not None and sel < len(st.get("pending_options") or []):
        chosen = st["pending_options"][sel]
        revised = chosen["revised_prompt"]
        intents = [chosen["label"]]
        reply = _fizzy_pick(st, "option_chosen", [
            f"Great pick — {chosen['label']} it is! New version: '{revised}'. Tap Fix my video when you're ready.",
            f"Love that choice! Going with {chosen['label']}: '{revised}'. Want any tweaks, or shall we render it?",
        ])
    elif ("how are you" in msg or "how's it going" in msg or "hows it going" in msg):
        reply = _fizzy_pick(st, "howru", [
            "I'm bubbly and fully charged, thank you! ⚡ Ready to fix some videos — what should we change in yours?",
            "Cloud nine, as usual! ☁️ Tell me what you'd like different in your video and I'll work my magic.",
        ])
    elif ("who are you" in msg or "your name" in msg):
        reply = "I'm Fizzy — your video-fixing cloud! ☁️ I live inside TownAI: chat with me for free, and when you love my idea, tap Fix my video and I'll re-render it for you."
    elif "joke" in msg:
        reply = _fizzy_pick(st, "joke", [
            "Why did the cloud go to the movies? It heard the forecast was amazing! ☁️ ...I'll stick to fixing videos.",
            "What do clouds wear under their raincoats? Thunder-wear! ⚡ Okay, back to videos — what are we fixing?",
        ])
    elif any(w in msg for w in ("hi", "hello", "hey")) and len(msg) < 40:
        reply = _fizzy_pick(st, "hi", [
            "Hi! I'm Fizzy ⚡ Didn't like a video? Tell me what to change — 'make it night', 'slower', 'make them dance' — chatting is free, and tap Fix my video when you like my idea.",
            "Hellohello! ☁️ I'm Fizzy, your video fixer. Describe the change you want (night/day, dancing, slower, happier...) and I'll preview it right here.",
        ])
    elif "credit" in msg:
        reply = _fizzy_pick(st, "credits", [
            "You get 100 credits every day — they refill at midnight (Manila time), whatever is left is replaced. Promo credits you redeem never expire, and failed renders are refunded. Your balance is in Settings and at the top of the page.",
            "Credits refill to 100 daily at midnight Manila time. Promo bonus credits are yours forever once redeemed. You can always check your balance in Settings!",
        ])
    elif "promo" in msg:
        reply = _fizzy_pick(st, "promo", [
            "Open Settings (top of the page), paste your promo code in the Redeem box — the bonus credits never expire. Each code works once per person.",
            "Head to Settings → Redeem a promo code, pop it in, and the bonus lands in your balance for good. One redemption per code per person!",
        ])
    elif "thank" in msg:
        reply = _fizzy_pick(st, "thanks", [
            "Anytime! 🎬 That's what I'm here for — happy creating!",
            "You're welcome! ☁️ Whenever you're ready for the next tweak, I'm here.",
        ])
    elif "bye" in msg:
        reply = "Bye for now! Come back whenever you want a video fixed. ⚡"
    elif ("what can you do" in msg or "help" in msg or "options" in msg or "what do you do" in msg):
        reply = ("Lots! ☁️ I can preview changes to your video before you spend anything — "
                 "time of day ('night', 'sunny'), action ('dancing', 'waving', 'running'), "
                 "mood ('happier', 'scared'), speed ('slower', 'faster'), camera ('close up', 'wide'), "
                 "or remove something ('remove the hat'). Just describe it!")
    else:
        followup = bool(re.match(r"^(also|and|now|then|plus|too)\b", msg))
        if prompt and not followup and prompt != st.get("last_revised"):
            st["original"] = prompt
            base = prompt
        elif st.get("last_revised"):
            base = st["last_revised"]
        else:
            base = prompt or st.get("original") or ""
        if base:
            revised, intents = _revise_prompt(base, message, base_override=base)
            vague = any(w in msg for w in ("better", "nicer", "cooler", "more fun", "improve", "different", "awesome", "prettier", "fix it", "fix the video"))
            concrete = [i for i in intents if i != "your requested change"]
            if vague and not concrete:
                b0 = (st.get("original") or base).rstrip(" .")
                def _add(desc):
                    return (b0 + " " + desc).strip()
                options = [
                    {"label": "Night party", "revised_prompt": _add("at night dancing, looking happy")},
                    {"label": "Calm daylight", "revised_prompt": _add("in bright daylight, moving slowly and gently, looking happy")},
                    {"label": "Close-up wave", "revised_prompt": _add("close up, waving hello, looking happy")},
                ]
                st["pending_options"] = options
                revised = ""
                reply = ("I can take it a few ways — pick your favorite: 1) Night party, 2) Calm daylight, "
                         "3) Close-up wave. Tap an option below, or just type 'first', 'second' or 'third'!")
            elif intents:
                st["pending_options"] = []
                what = ", ".join(intents)
                reply = _fizzy_pick(st, "preview", [
                    f"I can re-render your video with {what}. It would become: '{revised}' — tap 'Fix my video' below and I'll rebuild it (that part uses credits).",
                    f"Got it! Adding {what} gives us: '{revised}'. Want more tweaks ('also slower')? Or tap Fix my video to render it.",
                    f"Here's my take: {what}. New version of your prompt: '{revised}'. Say the word — or tap Fix my video!",
                ])
            elif any(w in msg for w in ("yes", "do it", "go ahead", "perfect", "sounds good", "sure")) and st.get("last_revised"):
                revised = st["last_revised"]
                intents = ["your last requested change"]
                reply = _fizzy_pick(st, "affirm", [
                    f"Perfect — '{revised}' is ready to go. Tap Fix my video and I'll render it!",
                    f"You got it! Tap Fix my video to render: '{revised}'.",
                ])
            else:
                prev = f" Last idea: '{st['last_revised']}'." if st.get("last_revised") else ""
                reply = _fizzy_pick(st, "default", [
                    "Tell me what you'd like different — for example 'make it night and dancing' or 'slower and happier'. I'll preview the new prompt right here" + prev,
                    "Hmm, tell me a bit more — should it be night or day, faster or slower, dancing or waving? I'll turn it into a new prompt for you to approve" + prev,
                ])
                revised = st.get("last_revised") or revised
                if intents == ["your requested change"]:
                    intents = []
        else:
            reply = _fizzy_pick(st, "novideo", [
                "Generate a video first, then chat with me here and I'll help you fix it — night or day, dancing or waving, slower or faster, you name it!",
                "I can fix any video you make ☁️ Make one from any version, then tell me what to change and I'll preview the new prompt for free.",
            ])

    if revised:
        st["last_revised"] = revised
    hist = st.setdefault("history", [])
    hist.append(("user", message))
    hist.append(("fizzy", reply))
    del hist[:-20]
    return reply, revised, intents, options

LOGIN_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TownAI — Access Code Required</title>
<style>
*{box-sizing:border-box}html,body{margin:0;height:100%}
body{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,Arial,sans-serif;
 background:linear-gradient(160deg,#141824,#232a3d);color:#fff;display:flex;
 align-items:center;justify-content:center;padding:20px}
.card{background:#fff;color:#17181f;width:100%;max-width:380px;border-radius:20px;
 padding:30px 26px;box-shadow:0 20px 60px rgba(0,0,0,.45);text-align:center}
h1{margin:0 0 6px;font-size:26px} .sub{color:#6b7280;margin:0 0 18px;font-size:14px}
.err{background:#fdecec;color:#b91c1c;border-radius:10px;padding:10px;font-size:14px;margin:0 0 14px}
input{width:100%;padding:14px;font-size:17px;border:2px solid #d4d8e0;border-radius:12px;margin-bottom:12px}
input:focus{outline:none;border-color:#17181f}
button{width:100%;padding:14px;font-size:17px;font-weight:700;border:0;border-radius:12px;
 background:#17181f;color:#fff;cursor:pointer}
button:active{transform:scale(.99)} .hint{color:#9aa3b2;font-size:12px;margin-top:14px}
</style></head><body>
<form class="card" method="post" action="/login">
<h1>🎬 TownAI</h1>
<p class="sub">Enter your one-time access code and choose a username.<br>After redeeming, this browser stays signed in for good.<br>(Owner password: leave the username blank.)</p>
%%ERROR%%
<input type="text" name="username" placeholder="Choose a username (code users)" value="%%USERNAME%%" autocomplete="username" maxlength="20">
<input type="password" name="password" placeholder="Access code" autocomplete="off" required autofocus>
<button type="submit">Enter Website</button>
<p class="hint">Username: 3-20 letters, numbers or underscores - no bad words or fake staff names, abusive names get banned. One account per person/device - two accounts are not allowed. Codes work only once. No code? Ask the owner.</p>
</form></body></html>"""


def _status_path(jid):
    return os.path.join(JOBS, jid, "status.json")


def get_status(jid):
    try:
        with open(_status_path(jid)) as f:
            return json.load(f)
    except Exception:
        return None


def set_status(jid, **kw):
    cur = get_status(jid) or {}
    cur.update(kw)
    tmp = _status_path(jid) + ".tmp"
    with open(tmp, "w") as f:
        json.dump(cur, f)
    os.replace(tmp, _status_path(jid))
    return cur


def _job_progress(jid, st):
    """Live % from frames actually written (every engine writes frames/f_NNNNN.jpg|png)."""
    version = str(st.get("version") or "")
    try:
        seconds = int(st.get("seconds") or 6)
    except Exception:
        seconds = 6
    fps = 12 if version == "v5" else 24
    total = max(1, seconds * fps)
    frames_done = 0
    try:
        frames_dir = os.path.join(JOBS, jid, "frames")
        frames_done = sum(1 for f in os.listdir(frames_dir)
                          if f.startswith("f_") and f.lower().endswith((".jpg", ".jpeg", ".png")))
    except Exception:
        frames_done = 0
    state = st.get("state")
    if state == "done":
        return {"progress": 100, "frames_done": total, "frames_total": total, "stage": "done"}
    if state == "queued":
        return {"progress": 0, "frames_done": 0, "frames_total": total, "stage": "queued"}
    if frames_done >= total:
        pct, stage = 95, "finishing"
    else:
        pct, stage = int(frames_done / total * 95), "rendering"
        if state == "rendering" and pct < 1:
            pct = 1
    return {"progress": pct, "frames_done": min(frames_done, total), "frames_total": total, "stage": stage}


def run_job(jid, version, prompt, credit_identity=None, credit_daily=0, credit_promo=0, seconds=6):
    with LOCK:  # one render at a time (engines are CPU-heavy)
        set_status(jid, state="rendering", started=time.time())
        script = os.path.join(GEN, f"{version}_gen.py")
        job_dir = os.path.join(JOBS, jid)
        video = os.path.join(job_dir, "video.mp4")
        try:
            _env = dict(os.environ)
            if seconds and seconds != 6:
                _env["TOWNAI_DUR"] = str(seconds)
            r = subprocess.run([sys.executable, script, job_dir, prompt],
                               cwd=GEN, capture_output=True, text=True, timeout=600 + (seconds or 6) * 20, env=_env)
            ok = r.returncode == 0 and os.path.exists(video)
            err = None if ok else ((r.stderr or "") + (r.stdout or ""))[-1500:]
            set_status(jid, state="done" if ok else "error", error=err, finished=time.time())
            if not ok and credit_identity and (credit_daily or credit_promo):
                _refund(credit_identity, credit_daily, credit_promo)
                print(f"[job {jid}] refunded {credit_daily + credit_promo} credits (render failed)", flush=True)
            print(f"[job {jid}] {version} -> {'done' if ok else 'ERROR'}\n{err or ''}", flush=True)
        except Exception as e:
            set_status(jid, state="error", error=str(e) + "\n" + traceback.format_exc()[-1200:],
                       finished=time.time())
            if credit_identity and (credit_daily or credit_promo):
                _refund(credit_identity, credit_daily, credit_promo)
                print(f"[job {jid}] refunded {credit_daily + credit_promo} credits (exception)", flush=True)
            print(f"[job {jid}] EXCEPTION {e}", flush=True)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        print(f"{self.command} {self.path} - {fmt % args}", flush=True)

    # ---- helpers -------------------------------------------------------
    def send_json(self, obj, code=200, extra_headers=None):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        if extra_headers:
            for _k, _v in extra_headers:
                self.send_header(_k, _v)
        self.end_headers()
        self.wfile.write(body)

    def serve_file(self, path, mime=None):
        if not os.path.isfile(path):
            self.send_response(404)
            self.end_headers()
            self.wfile.write(b"not found")
            return
        mime = mime or mimetypes.guess_type(path)[0] or "application/octet-stream"
        size = os.path.getsize(path)
        rng = self.headers.get("Range", "")
        if rng.startswith("bytes=") and size > 0:
            try:
                a, b = rng[6:].split("-", 1)
                start = int(a) if a else 0
                end = int(b) if b else size - 1
                end = min(end, size - 1)
                with open(path, "rb") as f:
                    f.seek(start)
                    data = f.read(end - start + 1)
                self.send_response(206)
                self.send_header("Content-Type", mime)
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.send_header("Accept-Ranges", "bytes")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            except Exception:
                pass
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Content-Length", str(size))
        self.end_headers()
        with open(path, "rb") as f:
            while True:
                chunk = f.read(262144)
                if not chunk:
                    break
                self.wfile.write(chunk)

    def site_path(self, rel):
        p = os.path.normpath(os.path.join(SITE, unquote(rel).lstrip("/")))
        return p if p.startswith(os.path.normpath(SITE)) else None


    # ---- password gate -------------------------------------------------
    def _session_token(self):
        for part in (self.headers.get("Cookie", "") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == "townai_session":
                return v
        return ""
    def _cookie_value(self, name):
        for part in (self.headers.get("Cookie", "") or "").split(";"):
            k, _, v = part.strip().partition("=")
            if k == name:
                return v
        return ""

    def _ensure_device_cookie(self):
        # Retro-link: accounts created before device cookies existed get
        # one tied to their account on their first /api/me call.
        if self._is_owner():
            return None
        tok = self._session_token()
        if not tok or not _valid_permanent(tok):
            return None
        ident = _identity_for_token(tok)
        if _is_banned(ident):
            return None
        presented = self._cookie_value("townai_device")
        rec = _device_record(presented)
        if rec and rec.get("identity") == ident:
            return None
        uname = _username_of(ident)
        ip_hash, ua = _request_fingerprint(self)
        if presented and _valid_device(presented):
            if _link_device(presented, ident, uname, ip_hash, ua):
                return _device_cookie_value(presented)
            return None
        fresh = _device_token()
        if _link_device(fresh, ident, uname, ip_hash, ua):
            return _device_cookie_value(fresh)
        return None


    def _authed(self):
        if PASSWORD is None:
            return True
        tok = self._session_token()
        if not tok:
            return False
        with SESSION_LOCK:
            if tok in OWNER_TOKENS:
                return True
        if tok and _valid_permanent(tok):
            return not _is_banned(_identity_for_token(tok))
        with SESSION_LOCK:
            return tok in SESSIONS

    def _identity(self):
        return _identity_for_token(self._session_token())

    def _is_owner(self):
        tok = self._session_token()
        with SESSION_LOCK:
            return tok in OWNER_TOKENS

    def _me_payload(self):
        if self._is_owner():
            return {"owner": True, "balance": None, "daily": DAILY_CREDITS, "daily_balance": None, "promo_balance": None, "premium": True, "max_seconds": 150, "free_versions": sorted(FREE_VERSIONS), "premium_versions": sorted(PREMIUM_VERSIONS), "username": "Owner", "premium_permanent": True, "premium_until": 0, "plan": "diamond", "plan_until": 0, "features": [f for f, _l in FEATURE_OPTIONS], "feature_slots": 0, "fizzy": {"points": 9999, "owned": list(FIZZY_ITEMS), "cosmetics": {"theme": None, "hat": "crown", "title": "champion", "sparkle": True}, "bronze": True}}
        total, daily_bal, promo_bal = _balance_parts(self._identity())
        _p_active, _p_perm, _p_until = _premium_info(self._identity())
        prem = _p_active
        _feats, _slots = _feature_info(self._identity())
        _plan = ""
        _plan_until = 0.0
        _daily = DAILY_CREDITS
        _fizzy = {"points": 0, "owned": [], "cosmetics": {"theme": None, "hat": None, "title": None, "sparkle": False}, "bronze": False}
        with CREDIT_LOCK:
            _cd, _ce = _credit_state(self._identity())
            _plan_until = float(_ce.get("plan_until", 0) or 0)
            if _plan_until > time.time():
                _plan = str(_ce.get("plan", "") or "")
            _daily = _daily_for(_ce)
            _fizzy = {"points": int(_ce.get("fizzy_points", 0) or 0), "owned": list(_ce.get("fizzy_owned", [])), "cosmetics": dict(_ce.get("fizzy_cosmetics", {})), "bronze": bool(_ce.get("bronze", False)) and float(_ce.get("bronze_until", 0) or 0) > time.time(), "bronze_until": float(_ce.get("bronze_until", 0) or 0)}
        return {"owner": False, "balance": total, "daily": _daily,
                "daily_balance": daily_bal, "promo_balance": promo_bal,
                "premium": prem, "max_seconds": 150 if (prem or "long" in _feats) else 60,
                "free_versions": sorted(FREE_VERSIONS), "premium_versions": sorted(PREMIUM_VERSIONS),
                "username": _username_of(self._identity()), "premium_permanent": _p_perm, "premium_until": _p_until, "features": _feats, "feature_slots": _slots, "plan": _plan, "plan_until": _plan_until, "fizzy": _fizzy}

    def _redirect(self, loc, cookie=None):
        self.send_response(302)
        self.send_header("Location", loc)
        if cookie:
            for _c in (cookie if isinstance(cookie, (list, tuple)) else [cookie]):
                self.send_header("Set-Cookie", _c)
        self.end_headers()

    def _require_auth(self, u):
        if self._authed():
            return True
        if u.startswith("/api/"):
            self.send_json({"error": "login required"}, 401)
        else:
            self._redirect("/login")
        return False

    def _auth_route(self, u):  # GET /login (page) and GET /logout
        if PASSWORD is None:
            return self._redirect("/")
        if u == "/logout":
            with SESSION_LOCK:
                SESSIONS.discard(self._session_token())
            return self._redirect("/login", "townai_session=; Path=/; HttpOnly; SameSite=Lax; Max-Age=0")
        if self._authed():
            return self._redirect("/")
        errv = (parse_qs(urlparse(self.path).query).get("err", [""])[0] or "")
        who = (parse_qs(urlparse(self.path).query).get("who", [""])[0] or "")[:20]
        who = who.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
        if errv == "used":
            errmsg = '<p class="err">This code was already used. Each code works only once — please use a new code.</p>'
        elif errv == "1":
            errmsg = '<p class="err">That code is not valid. Please try again.</p>'
        elif errv == "user_missing":
            errmsg = '<p class="err">Please choose a username first (3-20 letters, numbers or underscores), then enter your code.</p>'
        elif errv == "user_bad":
            errmsg = '<p class="err">That username is not allowed - use 3-20 letters, numbers or underscores, starting with a letter. No bad words or fake staff/admin names.</p>'
        elif errv == "user_taken":
            errmsg = '<p class="err">That username is already taken. Please choose another one.</p>'
        elif errv == "user_banned":
            errmsg = '<p class="err">That username is banned and cannot be used again.</p>'
        elif errv == "two_accounts":
            errmsg = '<p class="err">This browser/device already has an account' + (f' (<b>@{who}</b>)' if who else '') + '. One account per person - having two accounts is not allowed. Please log in with your first account instead (ask the owner if you forgot it).</p>'
        else:
            errmsg = ""
        uname = (parse_qs(urlparse(self.path).query).get("u", [""])[0] or "")[:20]
        uname = uname.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
        body = LOGIN_HTML.replace("%%ERROR%%", errmsg).replace("%%USERNAME%%", uname).encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _do_login(self):
        try:
            n = int(self.headers.get("Content-Length", "0"))
            form = parse_qs(self.rfile.read(n).decode() or "")
            pw = (form.get("password") or [""])[0]
            uname = (form.get("username") or [""])[0]
        except Exception:
            pw = ""
            uname = ""
        if PASSWORD is None:
            return self._redirect("/")
        ch = _code_hash(pw)
        if ch in ACCESS_CODE_HASHES:
            with CODE_LOCK:
                consumed = _load_consumed()
                if ch in consumed:
                    time.sleep(0.5)
                    return self._redirect("/login?err=used")
                if not self._is_owner():
                    _cur_tok = self._session_token()
                    if _cur_tok and _valid_permanent(_cur_tok):
                        return self._redirect("/login?err=two_accounts")
                    _drec = _device_record(self._cookie_value("townai_device"))
                    if _drec and _drec.get("identity"):
                        _who = quote(str(_drec.get("username") or ""), safe="")
                        return self._redirect(f"/login?err=two_accounts&u={quote(uname.strip(), safe='')}&who={_who}")
                problem = _validate_username(uname)
                if problem:
                    return self._redirect(f"/login?err=user_{problem}&u={quote(uname.strip(), safe='')}")
                tok = _permanent_token()
                _new_ident = _identity_for_token(tok)
                if not _register_username(_new_ident, uname):
                    return self._redirect(f"/login?err=user_taken&u={quote(uname.strip(), safe='')}")
                consumed.add(ch)
                _save_consumed(consumed)
                if ch in PREMIUM_CODE_AMOUNTS or ch in PROMO_CODE_AMOUNTS or ch in PASS_CODE_AMOUNTS or ch in FEATURE_PASS_CODE_AMOUNTS or ch in PLAN_CODE_AMOUNTS:
                    _redeem_promo(_new_ident, pw)
                cookie = (f"townai_session={tok}; Path=/; HttpOnly; "
                          f"SameSite=Lax; Max-Age={PERMANENT_MAX_AGE}")
                _ip_hash, _ua = _request_fingerprint(self)
                _dev_tok = self._cookie_value("townai_device")
                _cookies = [cookie]
                if _dev_tok and _valid_device(_dev_tok):
                    if _link_device(_dev_tok, _new_ident, uname.strip(), _ip_hash, _ua):
                        _cookies.append(_device_cookie_value(_dev_tok))
                else:
                    _fresh_dev = _device_token()
                    if _link_device(_fresh_dev, _new_ident, uname.strip(), _ip_hash, _ua):
                        _cookies.append(_device_cookie_value(_fresh_dev))
                return self._redirect("/", _cookies)
        if hmac.compare_digest(pw.encode(), PASSWORD.encode()):
            tok = secrets.token_hex(32)
            with SESSION_LOCK:
                SESSIONS.add(tok)
                OWNER_TOKENS.add(tok)
            return self._redirect("/", f"townai_session={tok}; Path=/; HttpOnly; SameSite=Lax; Max-Age=2592000")
        time.sleep(1.0)
        return self._redirect("/login?err=1")

    # ---- routes --------------------------------------------------------
    def do_GET(self):
        u = urlparse(self.path).path
        if u in ("/login", "/logout"):
            return self._auth_route(u)
        if not self._require_auth(u):
            return
        if u == "/" or u == "/index.html":
            return self.serve_file(os.path.join(SITE, "index.html"), "text/html")
        if u == "/api/me":
            _payload = self._me_payload()
            _dev_cookie = self._ensure_device_cookie()
            return self.send_json(_payload, extra_headers=[("Set-Cookie", _dev_cookie)] if _dev_cookie else None)
        if u == "/api/health/deps":
            if not self._is_owner():
                return self.send_json({"error": "owner only"}, 403)
            report = {}
            for mod in ("numpy", "PIL", "scipy", "playwright", "imageio_ffmpeg"):
                try:
                    _m = __import__(mod)
                    report[mod] = "OK " + str(getattr(_m, "__version__", getattr(_m, "__file__", "")))
                except Exception as _e:
                    report[mod] = f"MISSING ({_e})"
            try:
                import imageio_ffmpeg as _iff
                _ff = _iff.get_ffmpeg_exe()
                report["ffmpeg"] = "OK" if os.path.exists(_ff) else "MISSING"
            except Exception as _e:
                report["ffmpeg"] = f"MISSING ({_e})"
            report["playwright_browsers"] = os.environ.get("PLAYWRIGHT_BROWSERS_PATH", "default")
            report["python"] = sys.executable
            for _rel in ("roblox_chess/engine/film.py", "roblox_chess/fonts/LuckiestGuy.ttf",
                         "Version1_Engine/fonts/Fredoka-Bold.ttf", "Version3_Engine/rickchar.py"):
                _found = "MISSING"
                for _root in ("/home/user", "/app", os.path.normpath(os.path.join(HERE, ".."))):
                    if os.path.exists(os.path.join(_root, _rel)):
                        _found = "OK " + os.path.join(_root, _rel); break
                report[_rel] = _found
            try:
                import glob as _glob
                _chrom = None
                for _pat in ("/ms-playwright/chromium-*/chrome-linux64/chrome",
                             "/opt/playwright/browsers/chromium-*/chrome-linux64/chrome",
                             os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome"),
                             "/root/.cache/ms-playwright/chromium-*/chrome-linux64/chrome"):
                    _hits = sorted(_glob.glob(_pat))
                    if _hits:
                        _chrom = _hits[0]; break
                report["chromium"] = ("OK " + _chrom) if _chrom else "MISSING (playwright default will be tried)"
            except Exception as _e:
                report["chromium"] = f"ERR ({_e})"
            return self.send_json(report)
        if u == "/api/admin/users":
            if not self._is_owner():
                return self.send_json({"error": "owner only"}, 403)
            return self.send_json({"users": _all_users_for_admin()})
        if u.startswith("/api/jobs/"):
            rest = u[len("/api/jobs/"):]
            if rest.endswith("/video.mp4"):
                jid = rest[:-len("/video.mp4")].strip("/")
                return self.serve_file(os.path.join(JOBS, jid, "video.mp4"), "video/mp4")
            jid = rest.strip("/")
            st = get_status(jid)
            if st is None:
                return self.send_json({"state": "missing"}, 404)
            st.update(_job_progress(jid, st))
            if st.get("state") == "done":
                st["video_url"] = f"/api/jobs/{jid}/video.mp4"
            return self.send_json(st)
        p = self.site_path(u)
        if p:
            return self.serve_file(p)
        self.send_response(404)
        self.end_headers()
        self.wfile.write(b"not found")

    def do_POST(self):
        u = urlparse(self.path).path
        if u == "/login":
            return self._do_login()
        if not self._require_auth(u):
            return
        if u in ("/api/chat", "/api/chat/fix"):
            try:
                n = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(n).decode() or "{}")
            except Exception:
                return self.send_json({"error": "bad JSON"}, 400)
            message = str(data.get("message", "")).strip()
            version = str(data.get("version", "")).lower()
            prompt = str(data.get("prompt", "")).strip()
            if not message:
                return self.send_json({"error": "Type a message for Fizzy first."}, 400)
            if u == "/api/chat":
                skey = "owner" if self._is_owner() else self._identity()
                reply, revised, intents, options = _fizzy_chat_reply(message, version if version in VERSIONS else "", prompt, skey)
                if not self._is_owner():
                    _quest_progress(self._identity(), "chat_fizzy", 1)
                    if len(message.split()) >= 10:
                        _quest_progress(self._identity(), "wordy_friend", 1)
                return self.send_json({"reply": reply, "revised_prompt": revised, "intents": intents, "options": options})
            if version not in VERSIONS:
                return self.send_json({"error": "Pick a version first, then ask Fizzy to fix its video."}, 400)
            if not prompt:
                return self.send_json({"error": "Generate a video first, then Fizzy can fix it."}, 400)
            _fix_identity = None if self._is_owner() else self._identity()
            if version in PREMIUM_VERSIONS and not (self._is_owner() or _is_premium(_fix_identity) or _has_feature(_fix_identity, version)):
                return self.send_json({"error": f"🔒 {version.upper()} is Premium. Versions 1-3 are free for everyone - redeem a premium promo code in Settings to unlock Versions 4-8. or unlock just this version forever with a Feature Pass in the Shop. (Fizzy chat itself is still free.)", "premium_required": True, "premium_version": True}, 403)
            revised, intents = _fizzy_revise_for_fix(prompt, message, "owner" if self._is_owner() else self._identity())
            if not revised:
                return self.send_json({"error": "Tell Fizzy what to change in the video."}, 400)
            cost = CREDIT_COSTS.get(version, 10)
            identity = None if self._is_owner() else self._identity()
            credit_daily = credit_promo = 0
            if identity is not None:
                charged, balance, credit_daily, credit_promo = _charge(identity, cost)
                if not charged:
                    return self.send_json({"error": "Not enough credits for Fizzy to re-render right now. Credits refill tomorrow — or redeem a promo code in Settings!", "balance": balance}, 402)
            jid = uuid.uuid4().hex[:10]
            os.makedirs(os.path.join(JOBS, jid), exist_ok=True)
            set_status(jid, state="queued", version=version, prompt=revised, created=time.time(), fizzy_fix=True)
            threading.Thread(target=run_job, args=(jid, version, revised, identity, credit_daily, credit_promo), daemon=True).start()
            print(f"[fizzy] fix job {jid} queued {version}: {revised!r}", flush=True)
            _quest_progress(identity, "fix_video", 1)
            what = ", ".join(intents) if intents else "your change"
            reply = f"On it! Re-rendering with {what}: \"" + revised + "\" — that used credits, and if the render fails they come right back."
            return self.send_json({"job_id": jid, "state": "queued", "version": version,
                                   "revised_prompt": revised, "reply": reply})
        if u == "/api/set-username":
            try:
                n = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(n).decode() or "{}")
            except Exception:
                return self.send_json({"error": "bad JSON"}, 400)
            if self._is_owner():
                return self.send_json({"error": "Owner account does not need a username."}, 400)
            ident = self._identity()
            if _username_of(ident):
                return self.send_json({"error": "Your username is already set and cannot be changed.", "username": _username_of(ident)}, 400)
            problem = _validate_username(str(data.get("username", "")), ident)
            if problem:
                _msgs = {"missing": "Please enter a username.", "bad": "That username is not allowed - use 3-20 letters, numbers or underscores, starting with a letter. No bad words or fake staff/admin names.", "taken": "That username is already taken.", "banned": "That username is banned and cannot be used again."}
                return self.send_json({"error": _msgs.get(problem, "Invalid username."), "reason": problem}, 400)
            if not _register_username(ident, str(data.get("username", ""))):
                return self.send_json({"error": "That username is already taken.", "reason": "taken"}, 400)
            return self.send_json({"ok": True, "username": _username_of(ident)})
        if u in ("/api/admin/ban", "/api/admin/unban", "/api/admin/unlink-device"):
            if not self._is_owner():
                return self.send_json({"error": "owner only"}, 403)
            try:
                n = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(n).decode() or "{}")
            except Exception:
                return self.send_json({"error": "bad JSON"}, 400)
            target = str(data.get("identity", "")).strip()
            if not target:
                return self.send_json({"error": "No user selected."}, 400)
            if target == self._identity():
                return self.send_json({"error": "You cannot ban yourself."}, 400)
            if target not in _load_users() and target not in _load_credits():
                return self.send_json({"error": "Unknown user."}, 404)
            if u.endswith("/unlink-device"):
                return self.send_json({"ok": True, "identity": target, "unlinked": _unlink_device_for_identity(target)})
            e = _set_banned(target, u.endswith("/ban"))
            return self.send_json({"ok": True, "identity": target, "username": e.get("username"), "banned": bool(e.get("banned"))})
        if u == "/api/redeem-promo":
            try:
                n = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(n).decode() or "{}")
            except Exception:
                return self.send_json({"error": "bad JSON"}, 400)
            if self._is_owner():
                return self.send_json({"error": "Owner account is unlimited — no credits needed.", "balance": None}, 400)
            ok, amount, balance, why, is_prem = _redeem_promo(self._identity(), str(data.get("code", "")))
            if not ok:
                msg = "That promo code was already redeemed by you." if why == "used" else "That promo code is not valid."
                return self.send_json({"error": msg, "balance": balance}, 400)
            _feats, _slots = _feature_info(self._identity())
            _d_daily = DAILY_CREDITS
            with CREDIT_LOCK:
                _dd, _ee = _credit_state(self._identity())
                _d_daily = _daily_for(_ee)
            return self.send_json({"ok": True, "amount": amount, "balance": balance, "premium": is_prem, "kind": why, "features": _feats, "feature_slots": _slots, "daily": _d_daily})
        if u in ("/api/fizzy/quests", "/api/fizzy/event", "/api/fizzy/buy"):
            try:
                n = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(n).decode() or "{}") if n > 0 else {}
            except Exception:
                return self.send_json({"error": "bad JSON"}, 400)
            _fident = "owner" if self._is_owner() else self._identity()
            if u == "/api/fizzy/event":
                _ev = str(data.get("event", "") or "")
                if _ev in ("visit_shop", "visit_settings", "visit_home"):
                    _quest_progress(_fident, _ev, 1)
            elif u == "/api/fizzy/buy":
                _okb, _whyb, _pts = _fizzy_buy(_fident, str(data.get("item", "")), free=self._is_owner())
                if not _okb:
                    _msgb = "That fun item doesn't exist in Fizzy's Shop." if _whyb == "invalid" else "Not enough ✨ Fizzy Points yet - finish today's quests!"
                    _pl = _fizzy_payload(_fident)
                    return self.send_json({"error": _msgb, "points": _pl["points"]}, 400)
                _quest_progress(_fident, "spender", 1)
            _payload = _fizzy_payload(_fident)
            if self._is_owner():
                _payload["points"] = 9999
            return self.send_json(_payload)
        if u == "/api/unlock-feature":
            try:
                n = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(n).decode() or "{}")
            except Exception:
                return self.send_json({"error": "bad JSON"}, 400)
            if self._is_owner():
                return self.send_json({"error": "Owner already has every feature unlocked.", "features": [f for f, _l in FEATURE_OPTIONS], "feature_slots": 0}, 400)
            ok, balance, why, feats, slots = _unlock_feature(self._identity(), str(data.get("feature", "")))
            if not ok:
                _msgs = {"invalid_feature": "Pick a valid feature: Version 4, 5, 6, 7, 8, or Long videos.",
                         "already": "That feature is already free forever for you.",
                         "no_slot": "No Feature Pass pick waiting - redeem a Feature Pass code first (see Shop)."}
                return self.send_json({"error": _msgs.get(why, "Could not unlock that feature."), "features": feats, "feature_slots": slots, "balance": balance}, 400)
            return self.send_json({"ok": True, "features": feats, "feature_slots": slots, "balance": balance})
        if u != "/api/generate":
            return self.send_json({"error": "not found"}, 404)
        try:
            n = int(self.headers.get("Content-Length", "0"))
            data = json.loads(self.rfile.read(n).decode() or "{}")
        except Exception:
            return self.send_json({"error": "bad JSON"}, 400)
        version = str(data.get("version", "")).lower()
        prompt = str(data.get("prompt", "")).strip()
        if version not in VERSIONS:
            return self.send_json({"error": f"unknown version {version!r}"}, 400)
        if not prompt:
            return self.send_json({"error": "prompt is empty"}, 400)
        if len(prompt) > 2000:
            prompt = prompt[:2000]
        try:
            seconds = int(data.get("seconds") or 6)
        except Exception:
            seconds = 6
        seconds = max(6, min(150, seconds))
        identity = None if self._is_owner() else self._identity()
        _prem = self._is_owner() or (identity is not None and _is_premium(identity))
        _feats, _slots = _feature_info(identity)
        if version in PREMIUM_VERSIONS and not (_prem or version in _feats):
            return self.send_json({"error": f"🔒 {version.upper()} is Premium. Versions 1-3 are free for everyone - redeem a premium promo code in Settings to unlock Versions 4-8, or unlock just this version forever with a Feature Pass in the Shop.", "premium_required": True, "premium_version": True}, 403)
        _limit = 150 if (_prem or "long" in _feats) else 60
        if seconds > _limit:
            return self.send_json({"error": "Videos over 60 seconds are Premium (up to 2.5 minutes) - redeem a premium promo code in Settings, or pick Long videos with a Feature Pass in the Shop.", "premium_required": True}, 403)
        base_cost = CREDIT_COSTS.get(version, 10)
        cost = (base_cost * seconds + 5) // 6  # longer renders cost more (never itemized in UI)
        credit_daily = credit_promo = 0
        if identity is not None:
            charged, balance, credit_daily, credit_promo = _charge(identity, cost)
            if not charged:
                return self.send_json({"error": f"Not enough credits. You have {balance} credits left. Credits refill tomorrow — or redeem a promo code in Settings!", "balance": balance}, 402)
        jid = uuid.uuid4().hex[:10]
        os.makedirs(os.path.join(JOBS, jid), exist_ok=True)
        set_status(jid, state="queued", version=version, prompt=prompt, created=time.time(), seconds=seconds)
        threading.Thread(target=run_job, args=(jid, version, prompt, identity, credit_daily, credit_promo, seconds), daemon=True).start()
        print(f"[job {jid}] queued {version}: {prompt!r}", flush=True)
        if identity is not None:
            _quest_progress(identity, "create_video", 1)
            _quest_progress(identity, "marathon", 1)
            if seconds >= 20:
                _quest_progress(identity, "long_video", 1)
            if len(prompt) >= 80:
                _quest_progress(identity, "big_prompt", 1)
            _quest_version_tour(identity, version)
        return self.send_json({"job_id": jid, "state": "queued", "version": version})


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"TownAI listening on 0.0.0.0:{PORT} (site={SITE})", flush=True)
    srv.serve_forever()
