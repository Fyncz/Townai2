"""TownAI adapter — Version 6 (first-person POV, Version 5 3D arms).

The camera IS the viewer walking through the real 3D square (roblox_chess
engine render), head-bobbing — with two blocky Version 5-style 3D arms (chunky sleeve
blocks only, NO hands) attached to the camera as a first-person
viewmodel and composited over the world.
Real 3D arms, no 2D overlay. Prompt words appear as burned-in captions.

  python3 v6_gen.py <job_dir> "<prompt>"
"""
import functools
import json
import math
import os
import subprocess
import sys
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

for _root in ("/home/user", "/app", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))):
    _cand = os.path.join(_root, "roblox_chess/engine")
    if os.path.isdir(_cand) and _cand not in sys.path:
        sys.path.insert(0, _cand)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from PIL import Image

from common import draw_word_caption, encode_frames, parse_prompt
import film
from film import Frame, cam_at, V
from sets import get_set
from art import init_textures
from engine import render

DUR, FPS, W, H = 6.0, 24, 540, 960
try:
    import os as _os_dur
    DUR = float(_os_dur.environ.get("TOWNAI_DUR", DUR))
except Exception:
    pass
job_dir, prompt = sys.argv[1], sys.argv[2]
P = parse_prompt(prompt)
frames_dir = os.path.join(job_dir, "frames")
arms_dir = os.path.join(job_dir, "arms")
os.makedirs(frames_dir, exist_ok=True)
os.makedirs(arms_dir, exist_ok=True)
pal = P["palette"]

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "v5assets")
def _find_chromium():
    import glob as _glob
    cands = ["/opt/playwright/browsers/chromium-1243/chrome-linux64/chrome"]
    for pat in ("/ms-playwright/chromium-*/chrome-linux64/chrome",
                "/opt/playwright/browsers/chromium-*/chrome-linux64/chrome",
                os.path.expanduser("~/.cache/ms-playwright/chromium-*/chrome-linux64/chrome"),
                "/root/.cache/ms-playwright/chromium-*/chrome-linux64/chrome"):
        cands += sorted(_glob.glob(pat))
    for c in cands:
        if os.path.exists(c):
            return c
    return ""

CHROMIUM = _find_chromium()

init_textures()
SQ = get_set("square")
PRESET = film.NIGHT if (P["night"] and hasattr(film, "NIGHT")) else (getattr(film, "DAY", None) or film.env_base())


def cam_keys():
    pos, tgt = [], []
    tt = 0.0
    speed = 1.5 if P["action"] == "run" else 0.95
    while tt <= DUR + 1e-6:
        bob = 0.055 * math.sin(tt * (7.5 if P["action"] == "run" else 4.4))
        px = 0.55 * math.sin(tt * 0.5)
        pz = 8.5 - speed * tt
        py = 1.62 + bob
        pos.append((tt, V(px, py, pz)))
        tgt.append((tt, V(px + 0.35 * math.sin(tt * 0.33), py - 0.28, pz - 3.0)))
        tt += 0.4
    return pos, tgt


POSK, TGTK = cam_keys()


def composite_base(t):
    """The 3D POV world only (arms are composited in afterwards)."""
    cam = cam_at(t, POSK, TGTK, fov=55, shake=0.012)
    f = Frame("square", t, cam, PRESET)
    img = Image.fromarray(np.asarray(
        render(SQ.geom(), list(SQ.lights) + list(f.lights), cam, f.env, [], W, H, 1.25)))
    return img.convert("RGB")


# ---------------------------------------------------------------- arms layer
PAGE = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
html,body{margin:0;height:100%;overflow:hidden;background:transparent}
canvas{display:block}
</style>
<script type="importmap">
{"imports":{"three":"./vendor/three/build/three.module.js","three/addons/":"./vendor/three/examples/jsm/"}}
</script></head><body>
<script type="module">
import * as THREE from 'three';
import { Build, mat, rb } from './kit.js';
const CFG = window.__CFG || {};
const renderer = new THREE.WebGLRenderer({antialias:true, alpha:true, preserveDrawingBuffer:true});
renderer.setPixelRatio(1); renderer.setSize(innerWidth, innerHeight);
renderer.setClearColor(0x000000, 0);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.add(new THREE.HemisphereLight(0xdfeaff, 0x8a7a5f, 0.9));
const key = new THREE.DirectionalLight(0xfff1dd, 2.0); key.position.set(-2, 4, 1); scene.add(key);
const rim = new THREE.DirectionalLight(0x8fb8ff, 0.7); rim.position.set(2, 1, -3); scene.add(rim);
// first-person camera (identity rotation, looks down -z) with the V5 arms attached
const camera = new THREE.PerspectiveCamera(50, innerWidth/innerHeight, 0.05, 50);
scene.add(camera);
const rig = new THREE.Group(); camera.add(rig);
// two blocky V5-style arms ONLY: chunky sleeve blocks with a cuff band, NO hands
function blockyArm(colHex, cuffHex) {
  const piv = new THREE.Group, q = new THREE.Group; piv.add(q); piv.q = q;
  new Build()
    .add(rb(.94, 1.7, .94, .10), mat(colHex, {r:.75}), 0, -.75, 0)
    .add(rb(1.02, .42, 1.02, .12), mat(cuffHex, {r:.7}), 0, -1.55, 0)
    .to(q);
  return piv;
}
const armL = blockyArm(CFG.c1, CFG.p1), armR = blockyArm(CFG.c2, CFG.p2);
rig.add(armL); rig.add(armR);
function pose(piv, side, t) {
  const act = CFG.action || 'walk';
  const ph = t * (act === 'run' ? 7.5 : 4.4) + (side > 0 ? Math.PI : 0);
  let rx, rzD, y = -1.33;
  if (act === 'dance') {
    rx = 2.05 + 0.28 * Math.sin(t * 6 + (side > 0 ? 1.6 : 0));
    rzD = 0.40 + 0.15 * Math.sin(t * 6 + (side > 0 ? 2.3 : 0.7));
    y = -1.43 + 0.09 * Math.abs(Math.sin(t * 6));
  } else if (act === 'wave' && side > 0) {
    rx = 2.0; rzD = 0.35 - 0.30 * Math.sin(t * 7); y = -1.40;
  } else if (act === 'point' && side > 0) {
    rx = 1.45; rzD = 0.15;
  } else if (act === 'sleep') {
    rx = 0.35; rzD = 0.15; y = -1.58;
  } else {
    rx = 0.95 + (act === 'run' ? 0.26 : 0.19) * Math.sin(ph);
    rzD = 0.38;
    y = -1.33 + (act === 'run' ? 0.11 : 0.06) * Math.sin(2 * ph);
  }
  piv.position.set(side * 1.70, y, -4.0);
  piv.rotation.set(rx, 0, -side * rzD);   // rzD>0 angles the hand inward
  if (piv.q) piv.q.rotation.set(0.38 + 0.12 * Math.sin(ph), 0, 0);  // soft elbow bend
}
window.__setTime = (t) => { pose(armL, -1, t); pose(armR, 1, t); renderer.render(scene, camera); };
window.__setTime(0);
window.__ready = true;
</script></body></html>
"""


def hx(s):
    return int(s.lstrip("#"), 16)


def capture_arms():
    cfg = dict(c1=hx(pal["shirt"]), p1=hx(pal["pants"]), c2=hx(P["accent"]),
               p2=hx(pal["pants"]), skin=hx(pal["skin"]), action=P["action"])
    with open(os.path.join(ASSETS, "page6.html"), "w") as fh:
        fh.write(PAGE)

    from playwright.sync_api import sync_playwright

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ASSETS))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    port = httpd.server_address[1]
    total = int(DUR * FPS)
    launch_kw = dict(args=["--no-sandbox", "--disable-dev-shm-usage",
                           "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    if os.path.exists(CHROMIUM):
        launch_kw["executable_path"] = CHROMIUM
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(**launch_kw)
            page = browser.new_page(viewport={"width": W, "height": H})
            page.on("pageerror", lambda e: print("PAGEERROR", str(e)[:400], flush=True))
            page.on("console", lambda m: print("CONSOLE", m.type, m.text[:300], flush=True) if m.type == "error" else None)
            page.add_init_script(f"window.__CFG = {json.dumps(cfg)};")
            page.goto(f"http://127.0.0.1:{port}/page6.html")
            page.wait_for_function("window.__ready === true", timeout=45000)
            for i in range(total):
                page.evaluate(f"window.__setTime({i / FPS})")
                try:
                    page.screenshot(path=os.path.join(arms_dir, f"f_{i + 1:05d}.png"),
                                    omit_background=True)
                except TypeError:
                    page.screenshot(path=os.path.join(arms_dir, f"f_{i + 1:05d}.png"))
            browser.close()
    finally:
        httpd.shutdown()


def main():
    t0 = time.time()
    total = int(DUR * FPS)
    # 1) roblox POV world frames
    for fr in range(1, total + 1):
        composite_base((fr - 1) / FPS).save(
            os.path.join(frames_dir, f"f_{fr:05d}.jpg"), quality=92)
    # 2) transparent V5-3D-arms frames
    capture_arms()
    # 3) composite arms over the world + captions
    for fr in range(1, total + 1):
        base = Image.open(os.path.join(frames_dir, f"f_{fr:05d}.jpg")).convert("RGBA")
        arms = Image.open(os.path.join(arms_dir, f"f_{fr:05d}.png")).convert("RGBA")
        if arms.size != base.size:
            arms = arms.resize(base.size, Image.LANCZOS)
        base.alpha_composite(arms)
        img = draw_word_caption(base.convert("RGB"), P["caption_words"],
                                (fr - 1) / FPS, DUR, y_frac=0.78)
        img.save(os.path.join(frames_dir, f"f_{fr:05d}.jpg"), quality=90)
    encode_frames(frames_dir, os.path.join(job_dir, "video.mp4"), FPS)
    print(f"v6 done {time.time() - t0:.0f}s action={P['action']} night={P['night']}", flush=True)


if __name__ == "__main__":
    main()
