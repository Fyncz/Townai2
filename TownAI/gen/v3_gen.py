"""TownAI adapter — Version 3 (Rick doodle over the 3D square).

Renders a 6s video: the (old-head, same-body) V3 character walks into the
plaza, then performs the prompt's action while prompt words pop as captions.
Uses the REAL rickchar renderer + the real 3D square set.

  python3 v3_gen.py <job_dir> "<prompt>"
"""
import math
import os
import sys
import time

for _root in ("/home/user", "/app", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))):
    for _sub in ("Version3_Engine", "roblox_chess/engine", "Version1_Engine"):
        _cand = os.path.join(_root, _sub)
        if os.path.isdir(_cand) and _cand not in sys.path:
            sys.path.insert(0, _cand)
# (engine paths resolved above for any deploy layout)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import rickchar
from rickchar import draw_rick_tile, clamp, smooth
from common import FONT_LUCKIEST, draw_word_caption, encode_frames, hex2rgb, parse_prompt
import film
from film import Frame, cam_at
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
os.makedirs(frames_dir, exist_ok=True)

LILITA = ""
for _root in ("/home/user", "/app", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))):
    _p = os.path.join(_root, "Version3_Engine/fonts/LilitaOne-Regular.ttf")
    if os.path.exists(_p):
        LILITA = _p; break
if not LILITA:
    LILITA = "/home/user/Version3_Engine/fonts/LilitaOne-Regular.ttf"
if os.path.exists(LILITA):
    rickchar.FONT_PATH = LILITA

pal = P["palette"]
OUTFITS = ["classic", "stripes", "vest", "hoodie", "jacket"]
outfit = OUTFITS[P["palette_idx"] % len(OUTFITS)]
cfg = dict(shirt=hex2rgb(pal["shirt"]), cap_dome=hex2rgb("#f7f3e8"),
           cap_band=hex2rgb(P["accent"])[:3] + (255,), hair_col=hex2rgb(pal["hair"]),
           outfit=outfit, accent=hex2rgb(P["accent"]), glasses=("glasses" in prompt.lower()))

DAY = getattr(film, "DAY", None) or film.env_base()
init_textures()
SQ = get_set("square")


def speed_at(t):
    return 1.35 * smooth(0.05, 0.6, t) * (1 - smooth(2.3, 2.9, t))


def integrate_to(t_end):
    x, phase, t = -6.0, 0.0, 0.0
    dt = 1 / 60
    while t < t_end - 1e-9:
        s = speed_at(t)
        x += s * dt
        phase += s * 5.2 * dt
        t += dt
    return x, phase


def cam_keys():
    pos, tgt = [], []
    tt = 0.0
    while tt <= DUR + 1e-6:
        x, _ = integrate_to(tt)
        push = 1.0 - 0.12 * smooth(3.0, 6.0, tt)
        pos.append((tt, (x - 0.7, 3.3, 10.8 * push)))
        tgt.append((tt, (x + 0.35, 1.75, -0.5)))
        tt += 0.4
    return pos, tgt


POSK, TGTK = cam_keys()


def mood_expr(t):
    m = P["mood"]
    if P["action"] == "dance" and t > 2.6:
        return "beam"
    if P["action"] == "point" and t > 2.4:
        return "shock"
    if t > 2.6:
        return {"happy": "grin", "funny": "laugh", "wow": "shock", "scared": "shock",
                "sad": "nervous", "angry": "angry", "sleepy": "sleepy", "excited": "beam"}.get(m, "smug")
    return "smug"


def composite(t):
    cam = cam_at(t, POSK, TGTK, 46, shake=0.02)
    f = Frame("square", t, cam, DAY)
    img = Image.fromarray(np.asarray(
        render(SQ.geom(), list(SQ.lights) + list(f.lights), cam, f.env, [], W, H, 1.25))).convert("RGBA")

    _, phase = integrate_to(t)
    walk_amt = clamp(speed_at(t) / 1.35)
    expr = mood_expr(t)
    act = P["action"]
    pose_kw = {}
    wave = 0.0
    squash = 0.0
    if act == "dance" and t > 2.6:
        pose_kw = dict(pose_n="hang", pose_n2="up", pose_nt=0.5 + 0.5 * math.sin(t * 6.0),
                       pose_f="hang", pose_f2="up", pose_ft=0.5 + 0.5 * math.sin(t * 6.0 + 1.2))
        walk_amt = 0.65
        phase = t * 9.0
        squash = 0.22 * abs(math.sin(t * 6.0))
    elif act == "point":
        pose_kw = dict(pose_n="point", pose_nt=smooth(2.4, 2.9, t))
    elif act == "wave":
        wave = smooth(2.8, 3.3, t)
    elif act == "run":
        walk_amt = clamp(walk_amt * 1.6 + smooth(2.4, 2.8, t) * 0.9)
        phase = t * 11.0 if t > 2.4 else phase
    elif act == "sleep":
        expr = "sleepy"
        pose_kw = dict(pose_n="chin")
    if P["mood"] == "funny" and t > 3.0 and act not in ("dance", "point"):
        pose_kw = dict(pose_n="hang", pose_n2="hip", pose_nt=smooth(3.0, 3.6, t))
        if expr == "smug":
            expr = "laugh"

    cx, gy = 0.46 * W, 0.755 * H
    h_px = int(0.54 * H)
    u = h_px / 100.0
    sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.ellipse([cx - 26 * u, gy - 3.2 * u, cx + 26 * u, gy + 3.2 * u], fill=(0, 0, 0, 100))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))

    tile, ox, oy = draw_rick_tile(h_px, ss=2, phase=phase, walk_amt=walk_amt, bend=0.0, t=t,
                                  expr=expr, wave=wave, squash_amt=squash, **cfg, **pose_kw)
    tile = tile.resize((tile.size[0] // 2, tile.size[1] // 2), Image.LANCZOS)
    img.alpha_composite(tile, (int(cx - ox / 2), int(gy - oy / 2)))
    out = draw_word_caption(img.convert("RGB"), P["caption_words"], t, DUR, y_frac=0.88)
    return out


def main():
    t0 = time.time()
    total = int(DUR * FPS)
    for fr in range(1, total + 1):
        composite((fr - 1) / FPS).save(os.path.join(frames_dir, f"f_{fr:05d}.jpg"), quality=88)
    encode_frames(frames_dir, os.path.join(job_dir, "video.mp4"), FPS)
    print(f"v3 done {time.time() - t0:.0f}s action={P['action']} mood={P['mood']} outfit={outfit}", flush=True)


if __name__ == "__main__":
    main()
