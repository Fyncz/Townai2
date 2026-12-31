#!/usr/bin/env python3
"""TownAI server — serves the website and runs real generations.

Static site (site/) + tiny job API that calls each version's real engine
adapter (gen/vN_gen.py). Original project files are never modified; adapters
only import them. Renders are queued one at a time.

  python3 server.py            # listens on 0.0.0.0:8791 (env PORT overrides)
"""
import hmac
import json
import mimetypes
import os
import secrets
import string
import subprocess
import sys
import threading
import time
import traceback
import uuid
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

LOGIN_HTML = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>TownAI — Password Required</title>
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
<p class="sub">This website is password protected.<br>Enter the password to continue.</p>
%%ERROR%%
<input type="password" name="password" placeholder="Password" autocomplete="current-password" required autofocus>
<button type="submit">Enter Website</button>
<p class="hint">Wrong password? Ask the owner for the correct one.</p>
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


def run_job(jid, version, prompt):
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
            print(f"[job {jid}] {version} -> {'done' if ok else 'ERROR'}\n{err or ''}", flush=True)
        except Exception as e:
            set_status(jid, state="error", error=str(e) + "\n" + traceback.format_exc()[-1200:],
                       finished=time.time())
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
        if not tok:
            return False
        with SESSION_LOCK:
            return tok in SESSIONS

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
        err = "1" in parse_qs(urlparse(self.path).query).get("err", [])
        body = LOGIN_HTML.replace("%%ERROR%%",
            '<p class="err">Wrong password — please try again.</p>' if err else "").encode()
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
        if hmac.compare_digest(pw.encode(), PASSWORD.encode()):
            tok = secrets.token_hex(32)
            with SESSION_LOCK:
                SESSIONS.add(tok)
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
        jid = uuid.uuid4().hex[:10]
        os.makedirs(os.path.join(JOBS, jid), exist_ok=True)
        set_status(jid, state="queued", version=version, prompt=prompt, created=time.time())
        threading.Thread(target=run_job, args=(jid, version, prompt), daemon=True).start()
        print(f"[job {jid}] queued {version}: {prompt!r}", flush=True)
        return self.send_json({"job_id": jid, "state": "queued", "version": version})


if __name__ == "__main__":
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"TownAI listening on 0.0.0.0:{PORT} (site={SITE})", flush=True)
    srv.serve_forever()
