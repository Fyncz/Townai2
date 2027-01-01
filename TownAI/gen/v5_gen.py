"""TownAI adapter — Version 5 (new Three.js engine: kit.js + people.js civ()).

Copies of the engine live in gen/v5assets/ (originals untouched). This adapter
writes a small scene page, drives it headlessly with Playwright/Chromium,
steps time in 1/12s increments capturing real rendered frames, and encodes
them to MP4. Prompt words appear as burned-in captions.

  python3 v5_gen.py <job_dir> "<prompt>"
"""
import json
import os
import subprocess
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from common import parse_prompt

HERE = os.path.dirname(os.path.abspath(__file__))
ASSETS = os.path.join(HERE, "v5assets")
DUR, FPS = 6.0, 12
try:
    import os as _os_dur
    DUR = float(_os_dur.environ.get("TOWNAI_DUR", DUR))
except Exception:
    pass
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

PAGE = r"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
html,body{margin:0;height:100%;overflow:hidden;background:#000}
canvas{display:block}
#cap{position:fixed;left:0;right:0;bottom:7%;text-align:center;pointer-events:none;
  font-family:Arial Black,Arial,sans-serif;font-weight:900;font-size:58px;color:#fff;
  text-shadow:3px 3px 0 #000,-2px -2px 0 #000,2px -2px 0 #000,-2px 2px 0 #000,0 4px 0 #000}
</style>
<script type="importmap">
{"imports":{"three":"./vendor/three/build/three.module.js","three/addons/":"./vendor/three/examples/jsm/"}}
</script></head><body>
<div id="cap"></div>
<script type="module">
import * as THREE from 'three';
import { civ } from './people.js';
const CFG = window.__CFG || {};
const renderer = new THREE.WebGLRenderer({antialias:true, preserveDrawingBuffer:true});
renderer.setPixelRatio(1); renderer.setSize(innerWidth, innerHeight);
renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
document.body.appendChild(renderer.domElement);
const scene = new THREE.Scene();
scene.background = new THREE.Color(CFG.bg ?? 0x87b5e0);
scene.fog = new THREE.Fog(CFG.bg ?? 0x87b5e0, 30, 75);
scene.add(new THREE.HemisphereLight(0xdfeaff, 0x8a7a5f, 0.85));
const key = new THREE.DirectionalLight(0xfff1dd, 2.1);
key.position.set(-6, 12, 9); key.castShadow = true;
key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0004;
scene.add(key);
const rim = new THREE.DirectionalLight(0x8fb8ff, 0.7); rim.position.set(8, 6, -8); scene.add(rim);
const ground = new THREE.Mesh(new THREE.CircleGeometry(24, 48),
  new THREE.MeshStandardMaterial({color: CFG.ground ?? 0x7fae5a, roughness: 1}));
ground.rotation.x = -Math.PI/2; ground.receiveShadow = true; scene.add(ground);
// a few simple set blocks (houses/trees) for depth
import { mat, rb, cy, sp, cap } from './kit.js';
import { Build } from './kit.js';
const setB = new Build();
// full town backdrop: house row with roofs/windows/doors, side houses, trees, lamps, hedges, plaza path
const winEi = ((CFG.bg ?? 0x87b5e0) === 0x1b2540) ? 1.15 : 0.3;
const houseCols = [0xe8dcc3, 0xf2c9a4, 0xa8d5ba, 0xaac6e8, 0xf4b8c1, 0xf7e3a1, 0xd9c2e9, 0xe8dcc3];
const roofCols = [0xb5503a, 0x6b4a8a, 0x3a6b8a, 0x8a5a3a, 0xa03a4a, 0x4a7d5a];
function house(x, z, w, h, d, ci) {
  setB.add(rb(w, h, d, .14), mat(houseCols[ci % houseCols.length], {r:.9}), x, h/2, z);
  setB.add(new THREE.ConeGeometry(Math.max(w, d) * .8, h * .48, 4), mat(roofCols[ci % roofCols.length], {r:.85}), x, h + h * .24, z, 0, Math.PI/4, 0);
  setB.add(rb(w * .22, h * .44, .1, .04), mat(0x6b4a2f, {r:.8}), x, h * .22, z + d/2 + .04);
  const rows = h > 3.4 ? 2 : 1;
  for (let r = 0; r < rows; r++) for (const sx of [-1, 1])
    setB.add(rb(w * .2, h * .24, .08, .03), mat(0xfff2b8, {r:.35, e:0xffca66, ei:winEi}), x + sx * w * .27, h * (.52 + r * .3), z + d/2 + .04);
}
house(-9.5, -9.0, 3.4, 3.2, 3.0, 0); house(-5.6, -9.6, 3.0, 4.1, 3.0, 1);
house(-1.8, -9.0, 3.6, 3.5, 3.2, 2); house(2.2, -9.6, 3.0, 4.5, 3.0, 4);
house(6.0, -9.0, 3.4, 3.2, 3.0, 5); house(9.7, -9.6, 3.2, 3.9, 3.0, 6);
house(-8.6, -4.2, 3.0, 2.9, 3.0, 3); house(8.9, -4.6, 3.2, 3.5, 3.0, 7);
function tree(x, z, s = 1) {
  setB.add(cy(.16 * s, .24 * s, 1.7 * s, 10), mat(0x7a5230, {r:.95}), x, .85 * s, z);
  setB.add(sp(1.15 * s), mat(0x3f8f3a, {r:.95}), x, 2.3 * s, z);
  setB.add(sp(.8 * s), mat(0x4da344, {r:.95}), x + .62 * s, 1.75 * s, z + .2);
  setB.add(sp(.7 * s), mat(0x57b34e, {r:.95}), x - .6 * s, 1.9 * s, z - .15);
}
tree(-3.9, -5.2, 1.1); tree(4.3, -5.4, 1.2); tree(-7.1, -1.6, 1.0); tree(7.5, -1.4, 1.05); tree(0.4, -6.9, .9);
function lamp(x, z) {
  setB.add(cy(.07, .09, 3.4, 10), mat(0x2b303b, {r:.6}), x, 1.7, z);
  setB.add(sp(.32), mat(0xffe9a8, {r:.4, e:0xffc95e, ei:winEi + .5}), x, 3.55, z);
}
lamp(-4.9, -2.9); lamp(5.1, -3.1);
for (let i = -4; i <= 4; i++) { if (i === 0) continue;
  setB.add(rb(1.7, .85, .5, .2), mat(0x4a7d3a, {r:.95}), i * 2.05, .42, -4.3); }
setB.add(rb(5.4, .07, 18, .03), mat(0xd9c9a3, {r:1}), 0.3, .035, -1.2);
setB.to(scene);
const hairShort = b => { const m = mat(CFG.hair ?? 0x3a2418, {r:.75}); cap(b, m); b.add(rb(1.08, .24, .3, .1), m, 0, 1.06, .46); };
const hairLong = b => { const m = mat(CFG.hair2 ?? 0x17110e, {r:.7}); cap(b, m); b.add(rb(1.36, 1.6, .42, .2), m, 0, .3, -.5).add(rb(.3, 1.2, .6, .12), m, .62, .5, -.05).add(rb(.3, 1.2, .6, .12), m, -.62, .5, -.05).add(rb(.9, .26, .3, .12), m, 0, 1.06, .5); };
const A = civ({shirt: CFG.c1, pants: CFG.p1, shoe: 0xf4f4f6, skin: CFG.skin, i: 0, hat: hairShort});
const B = civ({shirt: CFG.c2, pants: CFG.p2, shoe: 0xffffff, skin: CFG.skin2, i: 1, hat: hairLong});
scene.add(A.g); scene.add(B.g);
const camera = new THREE.PerspectiveCamera(42, innerWidth/innerHeight, 0.1, 120);
const capDiv = document.getElementById('cap');
function wordAt(t){
  const ws = CFG.words || []; if(!ws.length) return '';
  const seg = (CFG.dur || 6) / ws.length;
  return ws[Math.min(ws.length-1, Math.floor(t/seg))].toUpperCase();
}
window.__setTime = (t) => {
  const clamp01 = v => Math.max(0, Math.min(1, v));
  const sstep = v => { v = clamp01(v); return v*v*(3-2*v); };
  const lerp = (a,b,u) => a+(b-a)*u;
  const angLerp = (a,b,u) => a + Math.atan2(Math.sin(b-a), Math.cos(b-a))*u;
  const dance = CFG.action === 'dance' && t > 3.0;
  const walkU = sstep(t/((CFG.dur||6)*0.467));
  const ax = lerp(-2.7, -1.3, walkU), az = lerp(1.3, 1.1, walkU);
  // far, gentle arc camera (characters are ~5.4 units tall: keep ~14 units away)
  const ca = -0.55 + t*0.05;
  camera.position.set(Math.sin(ca)*16.4, 4.9 + 0.3*Math.sin(t*0.4), Math.cos(ca)*16.4);
  camera.lookAt(0.2, 2.3, 0.4);
  const faceCamA = Math.atan2(camera.position.x-ax, camera.position.z-az);
  let yawA = angLerp(1.45, faceCamA, sstep((t-(CFG.dur||6)*0.383)/1.1));
  if (dance) yawA = faceCamA + 0.85*Math.sin(t*2.2);
  A.at(ax, az, yawA);
  if (CFG.action === 'sleep') { A.idle(t); A.look(0.38, 0, 0.18); }
  else if (dance) {
    A.walk(t*9, .38);
    A.arm('lA', -0.55 + .3*Math.sin(t*6), 2.38 + .22*Math.sin(t*6+.7));
    A.arm('rA', -0.55 + .3*Math.sin(t*6+1.6), -(2.38 + .22*Math.sin(t*6+2.3)));
    A.look(0, .25*Math.sin(t*2.2), 0);
  } else if (t < 2.8) {
    if (CFG.action === 'run') A.walk(t*11, .95); else A.walk(t*7);
    A.look(0, 0, 0);
  } else {
    A.idle(t);
    if (CFG.action === 'wave') A.arm('rA', -0.3, -(2.82 + .16*Math.sin(t*7)));
    if (CFG.action === 'point') A.arm('rA', -1.5, -0.15);
  }
  const faceCamB = Math.atan2(camera.position.x-2.9, camera.position.z+0.7);
  const yawToA = Math.atan2(ax-2.9, az+0.7);
  const yawB = angLerp(yawToA, faceCamB, sstep((t-(CFG.dur||6)*0.433)/1.2));
  B.at(2.9, -0.7, yawB);
  B.idle(t+2);
  if (dance) {
    B.arm('lA', -0.45 + .25*Math.sin(t*6+1), 2.25 + .20*Math.sin(t*6+1.8));
    B.arm('rA', -0.45 + .25*Math.sin(t*6+2.5), -(2.25 + .20*Math.sin(t*6+3.1)));
  }
  if (CFG.action === 'wave') B.arm('rA', -0.3, -(2.75 + .16*Math.sin(t*7+1)));
  capDiv.textContent = wordAt(t);
  renderer.render(scene, camera);
};
window.__setTime(0);
window.__ready = true;
</script></body></html>
"""


def hx(s):
    return int(s.lstrip("#"), 16)


def main():
    job_dir, prompt = sys.argv[1], sys.argv[2]
    P = parse_prompt(prompt)
    frames_dir = os.path.join(job_dir, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    pal = P["palette"]
    cfg = dict(
        c1=hx(pal["shirt"]), p1=hx(pal["pants"]), c2=hx(P["accent"]), p2=hx(pal["pants"]),
        skin=hx(pal["skin"]), skin2=hx(pal["skin"]),
        hair=hx(pal["hair"]), hair2=0x17110e,
        bg=0x1b2540 if P["night"] else 0x87b5e0,
        ground=0x2c3a2e if P["night"] else 0x7fae5a,
        house=hx(pal["shirt"]), house2=hx(P["accent"]),
        words=P["caption_words"], dur=DUR, action=P["action"],
    )
    page_path = os.path.join(ASSETS, "page.html")
    with open(page_path, "w") as f:
        f.write(PAGE)

    from playwright.sync_api import sync_playwright
    import imageio_ffmpeg

    t0 = time.time()
    launch_kw = dict(args=["--no-sandbox", "--disable-dev-shm-usage",
                           "--use-angle=swiftshader", "--enable-unsafe-swiftshader"])
    if os.path.exists(CHROMIUM):
        launch_kw["executable_path"] = CHROMIUM
    frames = int(DUR * FPS)
    # Serve the assets over local HTTP: ES modules are CORS-blocked on file://
    import functools
    import threading
    from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass

    httpd = ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(Quiet, directory=ASSETS))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    port = httpd.server_address[1]
    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(**launch_kw)
            page = browser.new_page(viewport={"width": 720, "height": 960})
            page.on("pageerror", lambda e: print("PAGEERROR", str(e)[:400], flush=True))
            page.on("console", lambda m: print("CONSOLE", m.type, m.text[:300], flush=True) if m.type == "error" else None)
            page.add_init_script(f"window.__CFG = {json.dumps(cfg)};")
            page.goto(f"http://127.0.0.1:{port}/page.html")
            page.wait_for_function("window.__ready === true", timeout=45000)
            for i in range(frames):
                t = i / FPS
                page.evaluate(f"window.__setTime({t})")
                page.screenshot(path=os.path.join(frames_dir, f"f_{i + 1:05d}.png"))
            browser.close()
    finally:
        httpd.shutdown()
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.check_call([ff, "-y", "-loglevel", "error", "-f", "image2", "-framerate", str(FPS),
                           "-i", os.path.join(frames_dir, "f_%05d.png"),
                           "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "23",
                           "-preset", "medium", "-movflags", "+faststart",
                           os.path.join(job_dir, "video.mp4")])
    print(f"v5 done {time.time() - t0:.0f}s action={P['action']}", flush=True)


if __name__ == "__main__":
    main()
