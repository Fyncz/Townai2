"""TownAI adapter — Version 4 (big human-size chess pieces).

Giant two-eyed chess-piece characters (pawn / rook / knight / bishop / queen /
king built to human height, ~4.3 units) on the chess stadium set, built with
the REAL roblox_chess engine primitives. The hero piece hops across the board
to face the enemy king. Originals untouched.

  python3 v4_gen.py <job_dir> "<prompt>"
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

from common import draw_word_caption, encode_frames, parse_prompt
from film import Frame, DAY, cam_at, parab, V
from sets import get_set
from art import init_textures
from engine import Rx, Ry, Rz, S, T, ball, box, cone, concat, cyl, render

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
SQ = None
for name in ("chess", "stadium", "board", "square"):
    try:
        SQ = get_set(name)
        SET_NAME = name
        break
    except Exception:
        continue
if SQ is None:
    raise RuntimeError("no chess/square set found")

# which piece the hero is (from the prompt words), enemy is the opposing royal
_low = prompt.lower()
HERO_KIND = ("knight" if "knight" in _low else
             "queen" if "queen" in _low else
             "king" if "king" in _low else
             "rook" if ("rook" in _low or "castle" in _low) else
             "bishop" if "bishop" in _low else "pawn")
ENEMY_KIND = "queen" if HERO_KIND == "king" else "king"

# hero path: idle -> hop -> hop toward the enemy (smoothstep segments)
WAY = [(0.0, (-2.4, 1.7)), (1.0, (-2.4, 1.7)), (1.8, (-0.9, 0.6)),
       (3.0, (-0.9, 0.6)), (3.8, (0.9, -0.7)), (6.0, (0.9, -0.7))]
ENEMY_POS = (2.7, -1.9)


def hero_pos(t):
    for i in range(len(WAY) - 1):
        t0, p0 = WAY[i]
        t1, p1 = WAY[i + 1]
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            s = u * u * (3 - 2 * u)
            return (p0[0] * (1 - s) + p1[0] * s, p0[1] * (1 - s) + p1[1] * s)
    return WAY[-1][1]


def draw_face(f, M, hy, front_z, look=(0.3, 0.12), brows=True):
    """Two cartoon eyes + pupils + glints + smile on the +z face of a head."""
    for sx in (-1, 1):
        ex = sx * 0.25
        f.add(ball(0.175, 0.205, 0.10), M @ T(ex, hy + 0.10, front_z - 0.03), "#ffffff")
        px, py = ex + look[0] * 0.07, hy + 0.10 + look[1] * 0.06
        f.add(ball(0.09, 0.105, 0.06), M @ T(px, py, front_z + 0.055), "#14161c")
        f.add(ball(0.035), M @ T(px + 0.032, py + 0.045, front_z + 0.10), "#ffffff", emis=0.3)
        f.add(ball(0.095, 0.07, 0.045), M @ T(sx * 0.39, hy - 0.15, front_z - 0.10), "#f2a0a0")
        if brows:
            f.add(box(0.20, 0.055, 0.05), M @ T(ex, hy + 0.34, front_z - 0.04) @ Rz(-sx * 0.32),
                    "#23242c")
    f.add(box(0.24, 0.055, 0.05), M @ T(0, hy - 0.27, front_z + 0.005), "#23242c")


def draw_piece(f, x, z, body_col, kind="pawn", s=1.0, hop_y=0.0, tilt=0.0,
               yaw=0.0, look=(0.3, 0.12), accent="#e8b13a"):
    """One big human-size chess-piece character (~4.3 units tall at s=1)."""
    M = T(x, hop_y, z) @ Ry(yaw) @ Rz(tilt) @ S(s, s, s)
    # pedestal base + tapered stem + collar (classic chess-piece silhouette)
    f.add(cyl(0.88, 0.34, 24), M @ T(0, 0.17, 0), body_col)
    f.add(cyl(0.70, 0.22, 24), M @ T(0, 0.45, 0), accent)
    f.add(cyl(0.50, 1.55, 20, r2=0.42), M @ T(0, 1.32, 0), body_col)
    f.add(cyl(0.66, 0.30, 20), M @ T(0, 2.22, 0), accent)
    f.add(cyl(0.44, 0.34, 16), M @ T(0, 2.52, 0), body_col)
    hy = 3.18
    if kind == "rook":
        f.add(cyl(0.60, 1.05, 20), M @ T(0, hy, 0), body_col)
        f.add(cyl(0.68, 0.24, 20), M @ T(0, hy + 0.62, 0), body_col)
        for sx in (-1, 1):
            for sz in (-1, 1):
                f.add(box(0.24, 0.36, 0.24), M @ T(sx * 0.44, hy + 0.88, sz * 0.44), body_col)
        draw_face(f, M, hy, 0.58, look)
    elif kind == "king":
        f.add(cyl(0.58, 1.0, 20), M @ T(0, hy, 0), body_col)
        f.add(cyl(0.64, 0.22, 20), M @ T(0, hy + 0.56, 0), accent, emis=0.15)
        for sx in (-1, 1):
            for sz in (-1, 1):
                f.add(box(0.16, 0.38, 0.16), M @ T(sx * 0.40, hy + 0.82, sz * 0.40), accent, emis=0.15)
        f.add(box(0.14, 0.52, 0.14), M @ T(0, hy + 1.08, 0), accent, emis=0.2)
        f.add(box(0.38, 0.14, 0.14), M @ T(0, hy + 1.14, 0), accent, emis=0.2)
        draw_face(f, M, hy, 0.56, look)
    elif kind == "queen":
        f.add(ball(0.60), M @ T(0, hy, 0), body_col)
        f.add(cyl(0.54, 0.20, 20), M @ T(0, hy + 0.50, 0), accent, emis=0.15)
        for i in range(5):
            a = 2 * math.pi * i / 5 + 0.31
            cx, cz = 0.42 * math.cos(a), 0.42 * math.sin(a)
            f.add(box(0.12, 0.34, 0.12), M @ T(cx, hy + 0.76, cz), accent, emis=0.15)
            f.add(ball(0.11), M @ T(cx, hy + 0.99, cz), accent, emis=0.25)
        draw_face(f, M, hy, 0.56, look)
    elif kind == "bishop":
        f.add(ball(0.55, 0.74, 0.55), M @ T(0, hy + 0.08, 0), body_col)
        f.add(ball(0.18), M @ T(0, hy + 0.82, 0), accent, emis=0.15)
        f.add(cyl(0.60, 0.18, 20), M @ T(0, hy - 0.52, 0), accent)
        draw_face(f, M, hy - 0.08, 0.52, look, brows=False)
    elif kind == "knight":
        head_m = M @ T(0, hy + 0.05, 0.02) @ Rx(0.20)
        f.add(box(0.78, 1.18, 1.0), head_m, body_col)
        f.add(box(0.58, 0.52, 0.85), M @ T(0, hy - 0.28, 0.60) @ Rx(0.12), body_col)
        for sx in (-1, 1):
            f.add(cone(0.14, 0.36, 10), M @ T(sx * 0.26, hy + 0.78, -0.12), body_col)
        for i, yy in enumerate((0.45, 0.05, -0.35)):
            f.add(box(0.22, 0.52, 0.20), M @ T(0, hy + yy, -0.58) @ Rx(0.15 + i * 0.06), "#8a5a2a")
        draw_face(f, M, hy + 0.22, 0.50, look, brows=False)
    else:  # pawn
        f.add(ball(0.62), M @ T(0, hy, 0), body_col)
        f.add(ball(0.21), M @ T(0, hy + 0.70, 0), accent, emis=0.1)
        draw_face(f, M, hy, 0.58, look)


def cam_keys():
    pos, tgt = [], []
    tt = 0.0
    while tt <= DUR + 1e-6:
        a = -0.55 + tt * 0.16
        pos.append((tt, V(math.sin(a) * 11.8, 3.7 - tt * 0.08, math.cos(a) * 11.8)))
        tgt.append((tt, V(0.2, 1.85, -0.4)))
        tt += 0.5
    return pos, tgt


POSK, TGTK = cam_keys()
EX, EZ = ENEMY_POS


def composite(t):
    cam = cam_at(t, POSK, TGTK, fov=52, shake=0.006)
    f = Frame(SET_NAME, t, cam, DAY)
    hx, hz = hero_pos(t)
    hop = parab(t, 1.0, 0.8, 0.55) + parab(t, 3.0, 0.8, 0.55)
    look = (0.55 + 0.25 * math.sin(t * 1.1), 0.15 + 0.12 * math.sin(t * 1.7))
    hero_yaw = math.atan2(EX - hx, EZ - hz)
    cam_yaw = math.atan2(float(cam.pos[0]) - hx, float(cam.pos[2]) - hz)
    hero_yaw = hero_yaw + math.atan2(math.sin(cam_yaw - hero_yaw), math.cos(cam_yaw - hero_yaw)) * 0.65
    draw_piece(f, hx, hz, pal["shirt"], kind=HERO_KIND, s=1.0, hop_y=hop,
               tilt=0.08 * math.sin(t * 2.3) * (1 if hop > 0.05 else 0.3),
               yaw=hero_yaw, look=look)
    # enemy royal piece waits across the board, facing the hero
    draw_piece(f, EX, EZ, "#23242c", kind=ENEMY_KIND, s=1.12,
               yaw=math.atan2(hx - EX, hz - EZ), look=(-0.5, 0.05), accent="#e8b13a")
    # two watching pieces at the side
    draw_piece(f, -2.15, -2.7, pal["pants"], kind="pawn", s=0.88,
               yaw=math.atan2(hx + 2.15, hz + 2.7), look=(0.4, 0.25))
    draw_piece(f, -2.95, -1.15, P["accent"], kind="rook", s=0.82,
               yaw=math.atan2(hx + 2.95, hz + 1.15), look=(-0.3, 0.1))
    geom = concat(SQ.geom(), f.b.arrays())
    img = Image.fromarray(np.asarray(
        render(geom, list(SQ.lights) + list(f.lights), cam, f.env, f.sprites, W, H, 1.25)))
    return draw_word_caption(img.convert("RGB"), P["caption_words"], t, DUR, y_frac=0.86)


def main():
    t0 = time.time()
    total = int(DUR * FPS)
    for fr in range(1, total + 1):
        composite((fr - 1) / FPS).save(os.path.join(frames_dir, f"f_{fr:05d}.jpg"), quality=88)
    encode_frames(frames_dir, os.path.join(job_dir, "video.mp4"), FPS)
    print(f"v4 done {time.time() - t0:.0f}s set={SET_NAME} hero={HERO_KIND}", flush=True)


if __name__ == "__main__":
    main()
