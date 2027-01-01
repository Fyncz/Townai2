"""TownAI adapter — Version 1 (Dec 22 original: hearts kid characters).

Uses the project's working V1 path exactly as adventure_film.py / clock_story.py
do: the shared engine with Char(body="hearts") (round hands, first-version
proportions), film.kid staging (klin/walk_dyn/path_yaw), 3 floating heart
sprites, Fredoka word captions. Originals untouched (import only).

  python3 v1_gen.py <job_dir> "<prompt>"
"""
import math
import os
import sys
import time

for _root in ("/home/user", "/app", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))):
    _cand = os.path.join(_root, "roblox_chess/engine")
    if os.path.isdir(_cand) and _cand not in sys.path:
        sys.path.insert(0, _cand)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from PIL import Image

from common import FONT_FREDOKA, draw_word_caption, encode_frames, filt_kwargs, parse_prompt
from film import Frame, DAY, cam_at, kid, klin, path_yaw, smooth, V, walk_dyn
from chars import Char
from sets import get_set
from art import init_textures
from engine import concat, render, sprite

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
pal = P["palette"]

init_textures()
SQ = get_set("square")
_char_kw = filt_kwargs(Char.__init__, dict(
    skin=pal["skin"], shirt=pal["shirt"], pants=pal["pants"], shoes=pal["shoes"],
    hair=pal["hair"], style="short", scale=1.0, body="hearts"))
CH = Char(**_char_kw)

# proven V1 face names (clock_story): wow / worried / joy / smile / content
FACES = {"happy": "joy", "funny": "smile", "wow": "wow", "scared": "worried",
         "sad": "worried", "angry": "worried", "sleepy": "content", "excited": "joy"}
KEYS = [(0.0, V(-4.2, 0, 2.4)), (2.6, V(-0.8, 0, 2.4)), (6.0, V(-0.8, 0, 2.4))]
POSK = [(0.0, V(-3.8, 3.0, 12.5)), (3.0, V(-2.0, 2.8, 11.5)), (6.0, V(-1.1, 2.7, 10.8))]
TGTK = [(0.0, V(-2.6, 1.5, 2.0)), (3.0, V(-1.0, 1.45, 2.2)), (6.0, V(-0.3, 1.45, 2.3))]


def arms_at(t, wp):
    act = P["action"]
    if t > 2.7:
        if act == "dance":
            return (0.55 + 0.35 * math.sin(t * 6), 2.05 + 0.30 * math.sin(t * 6 + 0.7)), \
                   (0.55 + 0.35 * math.sin(t * 6 + 1.6), 2.05 + 0.30 * math.sin(t * 6 + 2.3))
        if act == "wave":
            return (0.05, 0.14), (0.25, 2.55 + 0.28 * math.sin(t * 7))
        if act == "point":
            return (0.05, 0.14), (1.35, 0.18)
        if act == "sleep":
            return (0.35, 0.5), (0.35, 0.5)
        if P["mood"] in ("funny", "excited"):
            return (0.45, 1.95), (0.45, 1.95)
    return wp["arm_l"], wp["arm_r"]


def composite(t):
    cam = cam_at(t, POSK, TGTK, fov=50, shake=0.008)
    f = Frame("square", t, cam, DAY)
    pos = klin(t, KEYS)
    wp, ph, amp = walk_dyn(KEYS, t, seed=1.0)
    yp = path_yaw(t, KEYS, 0.0)
    yaw_idle = 0.30
    d = math.atan2(math.sin(yp - yaw_idle), math.cos(yp - yaw_idle))
    yaw = yaw_idle + d * min(1.0, max(0.0, amp * 2.5))
    arm_l, arm_r = arms_at(t, wp)
    bob = wp["bob"] + (0.10 * abs(math.sin(t * 6)) if P["action"] == "dance" and t > 2.7 else 0.0)
    face = FACES.get(P["mood"], "smile") if t > 2.4 else "smile"
    kid(f, t, CH, pos, yaw, face=face, talk=False,
        arm_l=arm_l, arm_r=arm_r, leg_l=wp["leg_l"], leg_r=wp["leg_r"],
        bob=bob, lean=0.05 * math.sin(t * 1.7),
        head=(0.0, 0.0, 0.03 * math.sin(2 * ph) * min(1.0, amp)))
    # three floating hearts (V1 signature trait)
    try:
        for i in range(3):
            hp = V(pos[0] + 0.55 * math.cos(t * 1.3 + i * 2.1),
                   2.35 + 0.18 * math.sin(t * 2.2 + i * 1.7),
                   pos[2] + 0.3)
            f.sprites.append(sprite(hp, 0.42, 0.42, "heart", 0.85, 1, 0.12 * math.sin(t + i), (1, 1, 1)))
    except Exception as e:
        print("hearts skipped:", e, flush=True)
    geom = concat(SQ.geom(), f.b.arrays())
    img = Image.fromarray(np.asarray(
        render(geom, list(SQ.lights) + list(f.lights), cam, f.env, f.sprites, W, H, 1.25)))
    return draw_word_caption(img.convert("RGB"), P["caption_words"], t, DUR,
                             font_path=FONT_FREDOKA, y_frac=0.86)


def main():
    t0 = time.time()
    total = int(DUR * FPS)
    for fr in range(1, total + 1):
        composite((fr - 1) / FPS).save(os.path.join(frames_dir, f"f_{fr:05d}.jpg"), quality=88)
    encode_frames(frames_dir, os.path.join(job_dir, "video.mp4"), FPS)
    print(f"v1 done {time.time() - t0:.0f}s action={P['action']} mood={P['mood']}", flush=True)


if __name__ == "__main__":
    main()
