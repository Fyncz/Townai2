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
from urllib.parse import parse_qs, unquote, urlparse

HERE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.join(HERE, "site")
GEN = os.path.join(HERE, "gen")
JOBS = os.path.join(HERE, "jobs")
os.makedirs(JOBS, exist_ok=True)
VERSIONS = {"v1", "v2", "v3", "v4", "v5", "v6"}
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
    exp = int(time.time()) + PERMANENT_MAX_AGE
    sig = hmac.new(_ACCESS_SECRET, f"townai-permanent:{exp}".encode(), hashlib.sha256).hexdigest()
    return f"{exp}.{sig}"

def _valid_permanent(tok):
    try:
        exp_s, sig = tok.split(".", 1)
        exp = int(exp_s)
    except Exception:
        return False
    if exp < int(time.time()):
        return False
    expect = hmac.new(_ACCESS_SECRET, f"townai-permanent:{exp}".encode(), hashlib.sha256).hexdigest()
    return hmac.compare_digest(sig, expect)

# ---- daily credits + promo codes --------------------------------------
DAILY_CREDITS = 100
CREDIT_COSTS = {"v1": 10, "v2": 10, "v3": 5, "v4": 12, "v5": 20, "v6": 15}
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
}
for _pair in (os.environ.get("TOWNAI_PROMO_CODES") or "").split(","):
    _pair = _pair.strip()
    if ":" in _pair:
        _code, _amt = _pair.split(":", 1)
        try:
            PROMO_CODE_AMOUNTS[_promo_hash(_code)] = int(_amt)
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

def _credit_state(identity):
    data = _load_credits()
    today = _today_str()
    e = data.get(identity)
    if not isinstance(e, dict):
        e = {"date": today, "balance": DAILY_CREDITS, "promo": 0, "promos_used": []}
        data[identity] = e
    if e.get("date") != today:
        e["date"] = today
        e["balance"] = DAILY_CREDITS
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
    with CREDIT_LOCK:
        data, e = _credit_state(identity)
        total = e["balance"] + e.get("promo", 0)
        if amt is None:
            _save_credits(data)
            return False, 0, total, "invalid"
        if h in e["promos_used"]:
            _save_credits(data)
            return False, 0, total, "used"
        e["promos_used"].append(h)
        e["promo"] = e.get("promo", 0) + amt
        _save_credits(data)
        return True, amt, e["balance"] + e["promo"], "ok"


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
<p class="sub">Enter your one-time access code to continue.<br>After redeeming, this browser stays signed in for good.</p>
%%ERROR%%
<input type="password" name="password" placeholder="Access code" autocomplete="off" required autofocus>
<button type="submit">Enter Website</button>
<p class="hint">Codes work only once. No code? Ask the owner.</p>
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


def run_job(jid, version, prompt, credit_identity=None, credit_daily=0, credit_promo=0):
    with LOCK:  # one render at a time (engines are CPU-heavy)
        set_status(jid, state="rendering", started=time.time())
        script = os.path.join(GEN, f"{version}_gen.py")
        job_dir = os.path.join(JOBS, jid)
        video = os.path.join(job_dir, "video.mp4")
        try:
            r = subprocess.run([sys.executable, script, job_dir, prompt],
                               cwd=GEN, capture_output=True, text=True, timeout=1500)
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
    def send_json(self, obj, code=200):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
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

    def _authed(self):
        if PASSWORD is None:
            return True
        tok = self._session_token()
        if tok and _valid_permanent(tok):
            return True
        if not tok:
            return False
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
            return {"owner": True, "balance": None, "daily": DAILY_CREDITS, "daily_balance": None, "promo_balance": None}
        total, daily_bal, promo_bal = _balance_parts(self._identity())
        return {"owner": False, "balance": total, "daily": DAILY_CREDITS,
                "daily_balance": daily_bal, "promo_balance": promo_bal}

    def _redirect(self, loc, cookie=None):
        self.send_response(302)
        self.send_header("Location", loc)
        if cookie:
            self.send_header("Set-Cookie", cookie)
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
        if errv == "used":
            errmsg = '<p class="err">This code was already used. Each code works only once — please use a new code.</p>'
        elif errv == "1":
            errmsg = '<p class="err">That code is not valid. Please try again.</p>'
        else:
            errmsg = ""
        body = LOGIN_HTML.replace("%%ERROR%%", errmsg).encode()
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
        except Exception:
            pw = ""
        if PASSWORD is None:
            return self._redirect("/")
        ch = _code_hash(pw)
        if ch in ACCESS_CODE_HASHES:
            with CODE_LOCK:
                consumed = _load_consumed()
                if ch not in consumed:
                    consumed.add(ch)
                    _save_consumed(consumed)
                    cookie = (f"townai_session={_permanent_token()}; Path=/; HttpOnly; "
                              f"SameSite=Lax; Max-Age={PERMANENT_MAX_AGE}")
                    return self._redirect("/", cookie)
            time.sleep(1.0)
            return self._redirect("/login?err=used")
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
            return self.send_json(self._me_payload())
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
            return self.send_json(report)
        if u.startswith("/api/jobs/"):
            rest = u[len("/api/jobs/"):]
            if rest.endswith("/video.mp4"):
                jid = rest[:-len("/video.mp4")].strip("/")
                return self.serve_file(os.path.join(JOBS, jid, "video.mp4"), "video/mp4")
            jid = rest.strip("/")
            st = get_status(jid)
            if st is None:
                return self.send_json({"state": "missing"}, 404)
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
                return self.send_json({"reply": reply, "revised_prompt": revised, "intents": intents, "options": options})
            if version not in VERSIONS:
                return self.send_json({"error": "Pick a version first, then ask Fizzy to fix its video."}, 400)
            if not prompt:
                return self.send_json({"error": "Generate a video first, then Fizzy can fix it."}, 400)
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
            what = ", ".join(intents) if intents else "your change"
            reply = f"On it! Re-rendering with {what}: \"" + revised + "\" — that used credits, and if the render fails they come right back."
            return self.send_json({"job_id": jid, "state": "queued", "version": version,
                                   "revised_prompt": revised, "reply": reply})
        if u == "/api/redeem-promo":
            try:
                n = int(self.headers.get("Content-Length", "0"))
                data = json.loads(self.rfile.read(n).decode() or "{}")
            except Exception:
                return self.send_json({"error": "bad JSON"}, 400)
            if self._is_owner():
                return self.send_json({"error": "Owner account is unlimited — no credits needed.", "balance": None}, 400)
            ok, amount, balance, why = _redeem_promo(self._identity(), str(data.get("code", "")))
            if not ok:
                msg = "That promo code was already redeemed by you." if why == "used" else "That promo code is not valid."
                return self.send_json({"error": msg, "balance": balance}, 400)
            return self.send_json({"ok": True, "amount": amount, "balance": balance})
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
        if len(prompt) > 300:
            prompt = prompt[:300]
        cost = CREDIT_COSTS.get(version, 10)
        identity = None if self._is_owner() else self._identity()
        credit_daily = credit_promo = 0
        if identity is not None:
            charged, balance, credit_daily, credit_promo = _charge(identity, cost)
            if not charged:
                return self.send_json({"error": f"Not enough credits. You have {balance} credits left. Credits refill tomorrow — or redeem a promo code in Settings!", "balance": balance}, 402)
        jid = uuid.uuid4().hex[:10]
        os.makedirs(os.path.join(JOBS, jid), exist_ok=True)
        set_status(jid, state="queued", version=version, prompt=prompt, created=time.time())
        threading.Thread(target=run_job, args=(jid, version, prompt, identity, credit_daily, credit_promo), daemon=True).start()
        print(f"[job {jid}] queued {version}: {prompt!r}", flush=True)
        return self.send_json({"job_id": jid, "state": "queued", "version": version})


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"TownAI listening on 0.0.0.0:{PORT} (site={SITE})", flush=True)
    srv.serve_forever()
