"""TownAI adapter — Version 8 (Rick's Clips 1.1).

The kit-style Rick, DIFFERENT from Version 3's Rick Doodle:
  * TWO-character cast designed from the prompt (main + reactor buddy,
    new colours/outfits/weights every video) — V3 has one fixed character.
  * Kit proportions: head_scale=1.0 big wide head (V3 uses the 0.8 shrink),
    thick brush outline, chunky brown limbs, pear body w/ painted clothes.
  * Vector face system in motion: expression changes on a beat grid,
    blinks, eye darts (look), talk flap while a character "speaks".
  * Blendable pose library (point/holdup/wave/up/thumb/chin/hip/cross...)
    changing per beat; buddy reacts (laugh lean, point, bend).
  * One continuous camera flight: macro star prop -> wide two-shot ->
    face push-ins, composition changes ~every 1.6s, gentle roll.
  * Living layer: drifting clouds, birds, bobbing crowd extras, a joke
    sign that pops the current word, sparkles, face-glow post pass.
  * One-word-at-a-time pop captions (Lilita One) synced to beats.

  python3 v8_gen.py <job_dir> "<prompt>"
  V8_STILLS=1 python3 v8_gen.py <job_dir> "<prompt>"   # stills only
"""
import hashlib
import math
import os
import random
import sys
import time
import wave

for _root in ("/home/user", "/app", os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))):
    for _sub in ("Version3_Engine", "roblox_chess/engine", "Version1_Engine"):
        _cand = os.path.join(_root, _sub)
        if os.path.isdir(_cand) and _cand not in sys.path:
            sys.path.insert(0, _cand)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

import rickchar
from rickchar import draw_rick_tile, draw_caption, clamp, lerp, smooth, ease_out_back
from common import encode_frames, parse_prompt
import film
from film import Frame, cam_at
from sets import get_set
from art import init_textures
from engine import render

DUR, FPS, W, H = 6.0, 24, 540, 960
try:
    DUR = float(os.environ.get("TOWNAI_DUR", DUR))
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
        LILITA = _p
        break
if not LILITA:
    LILITA = "/home/user/Version3_Engine/fonts/LilitaOne-Regular.ttf"
if os.path.exists(LILITA):
    rickchar.FONT_PATH = LILITA

DAY = getattr(film, "DAY", None) or film.env_base()
if P.get("night") and getattr(film, "NIGHT", None):
    DAY = film.NIGHT
init_textures()
SQ = get_set("square")

# ------------------------------------------------------------------ cast
_seed = int(hashlib.md5((prompt or "rick").encode()).hexdigest()[:8], 16)
_rng = random.Random(_seed)
_low = (prompt or "").lower()

def _cap4(c):
    return tuple(c) + (255,)

def _make_cfg(shirts, weights):
    dome, band = _rng.choice([
        ((250, 240, 210), (124, 62, 168)), ((200, 222, 246), (35, 55, 140)),
        ((247, 243, 232), (217, 32, 38)), ((254, 243, 199), (22, 163, 74))])
    return dict(
        shirt=_rng.choice(shirts), cap_dome=dome, cap_band=_cap4(band),
        hair_col=_rng.choice([(62, 36, 20), (124, 74, 38), (202, 162, 82), (35, 35, 35), (185, 90, 40)]),
        outfit=_rng.choice(["classic", "stripes", "vest", "hoodie", "jacket"]),
        accent=_rng.choice([(178, 58, 48), (35, 45, 90), (190, 30, 30), (22, 110, 70), (90, 60, 160)]),
        glasses=False, weight=_rng.choice(weights))

MAIN_CFG = _make_cfg([(245, 200, 70), (238, 105, 55), (59, 130, 246), (244, 114, 182), (34, 197, 94)], [0.9, 1.0, 1.1])
BUDDY_CFG = _make_cfg([(20, 178, 166), (168, 85, 247), (239, 68, 68), (14, 165, 233), (234, 179, 8)], [0.95, 1.15, 1.05])
MAIN_CFG["glasses"] = ("glasses" in _low) or (_seed % 3 == 0)
BUDDY_CFG["glasses"] = ("glasses" in _low) or (_seed % 4 == 1)
EXTRA_CFGS = [_make_cfg([(59, 130, 246), (34, 197, 94), (244, 114, 182)], [0.9]),
              _make_cfg([(238, 105, 55), (168, 85, 247), (20, 178, 166)], [1.1])]

words = P["words"] or ["wow"]
cap_words = words[:120]
NB = max(2, int(round(DUR / 1.6)))
BEAT = DUR / NB

MOOD_EXPRS = {
    "happy": ["grin", "beam", "laugh", "smirk"],
    "wow": ["shock", "grin", "beam", "laugh"],
    "funny": ["laugh", "grin", "beam", "wink"],
    "scared": ["nervous", "shock", "think", "stern"],
    "angry": ["angry", "stern", "smirk", "sly"],
    "sad": ["nervous", "think", "bored", "sleepy"],
    "sleepy": ["sleepy", "bored", "think", "neutral"],
}
MAIN_EXPRS = MOOD_EXPRS.get(P["mood"], MOOD_EXPRS["happy"])
BUDDY_EXPRS = ["laugh", "shock", "beam", "grin", "wink", "smirk"]
MAIN_POSES = ["point", "holdup", "wave", "up", "thumb", "chin", "hip", "wave"]

def beat_at(t):
    return min(NB - 1, int(t / BEAT))

def blink_at(t, off):
    ph = (t + off) % 3.1
    return smooth(0.0, 0.05, ph) * (1 - smooth(0.09, 0.17, ph))

def beat_frac(t):
    return (t - beat_at(t) * BEAT) / BEAT

# ---------------------------------------------------------------- camera flight
KEYS_FR = [
    (0.00, (1.05, 0.85, 3.5), (0.90, 0.15, 0.6)),    # macro: star fills frame
    (0.14, (1.15, 0.95, 3.8), (0.90, 0.20, 0.6)),    # macro drift
    (0.30, (-0.60, 2.90, 10.2), (0.85, 1.55, -0.4)),  # wide two-shot reveal
    (0.48, (1.30, 2.75, 9.0), (1.45, 1.70, -0.5)),   # push to main face
    (0.65, (0.10, 3.00, 10.0), (0.85, 1.60, -0.5)),  # wide drift
    (0.82, (-0.20, 2.70, 9.0), (0.10, 1.65, -0.5)),  # buddy face
    (1.00, (0.85, 2.80, 9.4), (1.00, 1.65, -0.5)),   # final two-shot push
]
KEYS = [(f * DUR, p, g) for f, p, g in KEYS_FR]

def cam_pose(t):
    if t <= KEYS[0][0]:
        return KEYS[0][1], KEYS[0][2]
    for i in range(len(KEYS) - 1):
        t0, p0, g0 = KEYS[i]
        t1, p1, g1 = KEYS[i + 1]
        if t0 <= t <= t1:
            u = (t - t0) / max(1e-6, t1 - t0)
            s = u * u * (3 - 2 * u)
            return tuple(lerp(p0[k], p1[k], s) for k in range(3)), tuple(lerp(g0[k], g1[k], s) for k in range(3))
    return KEYS[-1][1], KEYS[-1][2]

POSK, TGTK = [], []
_tt = 0.0
while _tt <= DUR + 1e-6:
    _p, _g = cam_pose(_tt)
    POSK.append((_tt, _p))
    TGTK.append((_tt, _g))
    _tt += 0.2

def bg_frame(t):
    cam = cam_at(t, POSK, TGTK, 46, shake=0.015)
    try:
        cam.roll = 0.045 * math.sin(t * 0.45) * smooth(0.8, 2.0, t)
    except Exception:
        pass
    f = Frame("square", t, cam, DAY)
    img = render(SQ.geom(), list(SQ.lights) + list(f.lights), cam, f.env, [], W, H, 1.25)
    return Image.fromarray(np.asarray(img)).convert("RGBA")

# ---------------------------------------------------------------- sprites
def radial_sprite(w, h, rgb, a_max):
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    a = np.clip(1.0 - d, 0, 1) ** 1.6 * a_max
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = rgb
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")

SHADOW_SPR = radial_sprite(256, 80, (10, 8, 6), 120)
SPARK_SPR = radial_sprite(128, 128, (255, 205, 60), 230)

def make_cloud_sprite():
    img = Image.new("RGBA", (512, 256), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for (x0, y0, x1, y1) in [(60, 110, 300, 200), (170, 60, 430, 180), (250, 110, 470, 190), (110, 130, 230, 190)]:
        d.ellipse([x0, y0, x1, y1], fill=(255, 255, 255, 205))
    return img.filter(ImageFilter.GaussianBlur(10))

CLOUD_SPR = make_cloud_sprite()

def make_star_sprite():
    S = 512
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    cx = cy = S / 2
    R, r = S * 0.46, S * 0.20
    pts = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        rad = R if i % 2 == 0 else r
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts, fill=(255, 193, 7, 255), outline=(110, 64, 0, 255))
    d.line(pts + [pts[0]], fill=(110, 64, 0, 255), width=16, joint="curve")
    pts2 = []
    for i in range(10):
        ang = math.radians(-90 + i * 36)
        rad = R * 0.72 if i % 2 == 0 else r * 0.72
        pts2.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    d.polygon(pts2, fill=(255, 214, 64, 255))
    d.ellipse([cx - 52, cy - 78, cx - 18, cy - 34], fill=(255, 240, 170, 220))
    return img

STAR_SPR = make_star_sprite()

# ---------------------------------------------------------------- prompt props (every noun gets a visual)
def _detect_prop():
    import re as _re
    _toks = set(_re.findall(r"[a-z']+", _low))
    def _has(*ks):
        return any(k in _toks or (k + "s") in _toks or (k + "es") in _toks for k in ks)
    if _has("chess", "checkmate", "gotham", "pawn", "rook", "bishop", "knight"):
        return "chess"
    if _has("robot", "bot", "machine"):
        return "robot"
    if _has("sky", "falling", "fell", "cloud"):
        return "star"
    if _has("cat", "dog", "penguin", "bird"):
        return "paw"
    if _has("dance", "dancing", "sing", "singing", "music", "song"):
        return "notes"
    if _has("coin", "money", "gold", "treasure", "rich"):
        return "coins"
    if _has("book", "read", "school", "study"):
        return "book"
    return "star"

PROP_KIND = _detect_prop()

def _piece_sprite(kind, body, trim=(245, 178, 11)):
    S = 256
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    OL = (35, 28, 22, 255); body = tuple(body) + (255,); trim = tuple(trim) + (255,)
    def face(cx, cy, s=1.0):
        d.ellipse([cx - 26*s, cy - 8*s, cx - 10*s, cy + 8*s], fill=OL)
        d.ellipse([cx + 10*s, cy - 8*s, cx + 26*s, cy + 8*s], fill=OL)
        d.arc([cx - 20*s, cy + 4*s, cx + 20*s, cy + 30*s], 15, 165, fill=OL, width=max(3, int(6*s)))
    if kind == "pawn":
        d.polygon([(78, 226), (178, 226), (158, 150), (98, 150)], fill=body, outline=OL, width=9)
        d.ellipse([96, 132, 160, 170], fill=trim, outline=OL, width=8)
        d.ellipse([86, 62, 170, 146], fill=body, outline=OL, width=9)
        face(128, 102, 0.9)
    elif kind == "rook":
        d.polygon([(74, 226), (182, 226), (168, 140), (88, 140)], fill=body, outline=OL, width=9)
        d.rectangle([72, 96, 184, 146], fill=body, outline=OL, width=9)
        for x0 in (72, 110, 148):
            d.rectangle([x0, 58, x0 + 36, 100], fill=body, outline=OL, width=8)
        d.rectangle([72, 150, 184, 166], fill=trim, outline=OL, width=6)
        face(128, 120, 0.95)
    elif kind == "bishop":
        d.polygon([(74, 226), (182, 226), (160, 158), (96, 158)], fill=body, outline=OL, width=9)
        d.ellipse([88, 120, 168, 172], fill=trim, outline=OL, width=8)
        d.pieslice([82, 44, 174, 164], 180, 360, fill=body, outline=OL, width=9)
        d.line([(128, 84), (128, 128)], fill=OL, width=7)
        d.ellipse([116, 30, 140, 54], fill=trim, outline=OL, width=6)
        face(128, 132, 0.8)
    else:
        d.polygon([(70, 226), (186, 226), (164, 146), (92, 146)], fill=body, outline=OL, width=9)
        d.rectangle([86, 128, 170, 158], fill=trim, outline=OL, width=7)
        d.polygon([(84, 128), (84, 66), (110, 98), (128, 52), (146, 98), (172, 66), (172, 128)], fill=trim, outline=OL, width=9)
        d.line([(128, 30), (128, 56)], fill=trim, width=8)
        d.line([(114, 42), (142, 42)], fill=trim, width=8)
        face(128, 112, 0.85)
    return img

def _coin_sprite():
    img = Image.new("RGBA", (192, 192), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    d.ellipse([14, 14, 178, 178], fill=(250, 204, 21, 255), outline=(35, 28, 22, 255), width=10)
    d.ellipse([42, 42, 150, 150], outline=(180, 120, 10, 255), width=8)
    try:
        f = ImageFont.truetype(rickchar.FONT_PATH, 84)
    except Exception:
        f = ImageFont.load_default()
    d.text((96, 104), "$", font=f, fill=(150, 95, 5, 255), anchor="mm")
    return img

def _note_sprite():
    img = Image.new("RGBA", (192, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    OL = (35, 28, 22, 255)
    d.ellipse([28, 168, 108, 224], fill=(244, 114, 182, 255), outline=OL, width=9)
    d.line([(104, 190), (104, 40)], fill=OL, width=12)
    d.polygon([(104, 40), (172, 62), (172, 122), (104, 96)], fill=(244, 114, 182, 255), outline=OL, width=8)
    return img

def _paw_sprite():
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    OL = (35, 28, 22, 255); C = (217, 119, 38, 255)
    d.ellipse([58, 120, 198, 232], fill=C, outline=OL, width=10)
    for (x, y, w) in [(34, 84, 52), (102, 52, 56), (170, 60, 56), (216, 104, 48)]:
        d.ellipse([x, y, x + w, y + w * 0.85], fill=C, outline=OL, width=8)
    return img

def _book_sprite():
    img = Image.new("RGBA", (384, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    OL = (35, 28, 22, 255)
    d.polygon([(40, 40), (344, 24), (344, 196), (40, 220)], outline=(178, 58, 48, 255), width=10)
    d.polygon([(192, 60), (192, 210), (52, 178), (52, 44)], fill=(255, 248, 225, 255), outline=OL, width=9)
    d.polygon([(192, 60), (332, 44), (332, 178), (192, 210)], fill=(255, 240, 200, 255), outline=OL, width=9)
    d.line([(192, 60), (192, 210)], fill=OL, width=8)
    for i in range(4):
        yy = 88 + i * 26
        d.line([(74, yy), (172, yy + 14)], fill=(150, 130, 100, 255), width=6)
        d.line([(212, yy - 12), (312, yy - 26)], fill=(150, 130, 100, 255), width=6)
    return img

def _robot_sprite():
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    OL = (35, 28, 22, 255); B = (148, 163, 184, 255); D2 = (71, 85, 105, 255)
    d.line([(128, 44), (128, 18)], fill=OL, width=9)
    d.ellipse([108, 2, 148, 34], fill=(239, 68, 68, 255), outline=OL, width=7)
    d.rounded_rectangle([48, 44, 208, 150], radius=26, fill=B, outline=OL, width=10)
    d.rounded_rectangle([70, 66, 186, 128], radius=16, fill=(15, 23, 42, 255))
    d.ellipse([96, 80, 120, 104], fill=(125, 211, 252, 255))
    d.ellipse([140, 80, 164, 104], fill=(125, 211, 252, 255))
    d.arc([104, 96, 152, 124], 10, 170, fill=(125, 211, 252, 255), width=7)
    d.polygon([(58, 238), (198, 238), (178, 158), (78, 158)], fill=D2, outline=OL, width=9)
    d.ellipse([104, 182, 152, 224], fill=(250, 204, 21, 255), outline=OL, width=7)
    d.line([(58, 172), (26, 206)], fill=B, width=16)
    d.line([(198, 172), (230, 206)], fill=B, width=16)
    return img

def _leaf_sprite():
    img = Image.new("RGBA", (256, 256), (0, 0, 0, 0)); d = ImageDraw.Draw(img)
    for (x, y, w, h, col) in [(30, 90, 150, 80, (74, 180, 80, 200)), (110, 60, 170, 90, (52, 160, 70, 200)), (70, 130, 180, 84, (96, 200, 100, 190))]:
        d.ellipse([x, y, x + w, y + h], fill=col)
    return img.filter(ImageFilter.GaussianBlur(8))

PROP_SPRITES = {
    "pawn_w": _piece_sprite("pawn", (240, 238, 230)), "pawn_b": _piece_sprite("pawn", (34, 32, 40)),
    "rook_b": _piece_sprite("rook", (34, 32, 40)), "bishop_w": _piece_sprite("bishop", (240, 238, 230)),
    "king_b": _piece_sprite("king", (34, 32, 40)),
    "coin": _coin_sprite(), "note": _note_sprite(), "paw": _paw_sprite(),
    "book": _book_sprite(), "robot": _robot_sprite(), "leaf": _leaf_sprite(),
}

def draw_prop(img, t, AX, gy, u, beat):
    appear = smooth(DUR * 0.26, DUR * 0.40, t)
    if appear < 0.02 or PROP_KIND == "star":
        return
    sc = ease_out_back(clamp((t - DUR * 0.26) / 0.45)) * appear
    cx = AX(0.85)
    if PROP_KIND == "chess":
        bw, bh = 40 * u * sc, 20 * u * sc
        cy = gy + 15 * u
        TL = (cx - bw, cy - bh * 0.4); TR = (cx + bw, cy - bh * 0.4)
        BR = (cx + bw * 1.18, cy + bh * 0.75); BL = (cx - bw * 1.18, cy + bh * 0.75)
        def bp(a, b):
            top = (lerp(TL[0], TR[0], a), lerp(TL[1], TR[1], a))
            bot = (lerp(BL[0], BR[0], a), lerp(BL[1], BR[1], a))
            return (lerp(top[0], bot[0], b), lerp(top[1], bot[1], b))
        dd = ImageDraw.Draw(img)
        for i in range(8):
            for j in range(8):
                col = (232, 205, 170, 255) if (i + j) % 2 == 0 else (122, 82, 44, 255)
                dd.polygon([bp(i/8, j/8), bp((i+1)/8, j/8), bp((i+1)/8, (j+1)/8), bp(i/8, (j+1)/8)], fill=col)
        dd.polygon([TL, TR, BR, BL], outline=(35, 28, 22, 255), width=max(2, int(2.5 * u)))
        pieces = [("king_b", 1.5, 2.5), ("rook_b", 5.5, 1.5), ("pawn_w", 3.5, 4.5), ("bishop_w", 6.5, 4.5), ("pawn_b", 2.5, 6.0)]
        bf = beat_frac(t)
        for idx, (key, c0, r0) in enumerate(pieces):
            px, py = bp(c0 / 8, r0 / 8)
            ph = 17 * u * sc
            hop = 6.5 * u * math.sin(math.pi * bf) if beat == idx + 1 else 0.0
            spr = PROP_SPRITES[key].resize((max(6, int(ph)), max(6, int(ph))), Image.LANCZOS)
            img.alpha_composite(spr, (int(px - spr.size[0] / 2), int(py - spr.size[1] - hop)))
    elif PROP_KIND == "coins":
        for i in range(5):
            px = cx + (i - 2) * 15 * u * sc
            py = gy - 6 * u - abs(i - 2) * 3 * u - 5 * u * abs(math.sin(t * 3 + i * 1.3)) * sc
            paste_center(img, PROP_SPRITES["coin"], px, py, (17 * u * sc) / 192)
    elif PROP_KIND == "book":
        paste_center(img, PROP_SPRITES["book"], cx, gy - 15 * u, (80 * u * sc) / 384, rot_deg=3 * math.sin(t * 1.5))
    elif PROP_KIND == "robot":
        bob = 5 * u * abs(math.sin(t * 3.2)) * sc
        paste_center(img, PROP_SPRITES["robot"], cx, gy - 21 * u - bob, (44 * u * sc) / 256, rot_deg=3 * math.sin(t * 2))
    elif PROP_KIND == "paw":
        px = cx + 10 * u * sc * math.sin(t * 1.8)
        pulse = 27 * u * sc * (1 + 0.08 * math.sin(t * 6))
        paste_center(img, PROP_SPRITES["paw"], px, gy - 11 * u, pulse / 256, rot_deg=8 * math.sin(t * 2.4))
    if P["action"] == "point":
        rr = (17 + 3 * math.sin(t * 6)) * u * sc
        ImageDraw.Draw(img).ellipse([cx - rr, gy - 8 * u - rr * 0.55, cx + rr, gy - 8 * u + rr * 0.55],
                                     outline=(255, 193, 7, 255), width=max(2, int(3 * u)))

def draw_floaters(img, t, AX, gy, u, main_wx, buddy_wx):
    appear = smooth(DUR * 0.26, DUR * 0.40, t)
    if appear > 0.05 and (PROP_KIND == "notes" or P["action"] == "dance"):
        for i in range(4):
            base_x = AX(main_wx if i % 2 == 0 else buddy_wx)
            phase = (t * 0.32 + i * 0.27) % 1.0
            nx = base_x + (34 if i % 2 else -30) * u + 4 * u * math.sin(t * 2 + i)
            ny = gy - 26 * u - phase * 64 * u
            paste_center(img, PROP_SPRITES["note"], nx, ny, (19 * u) / 192,
                         rot_deg=12 * math.sin(t * 2 + i), alpha=int(220 * (1 - phase) * appear))
    if P["action"] == "sleep":
        lay = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ld = ImageDraw.Draw(lay)
        hx = AX(main_wx)
        for i in range(3):
            phase = (t * 0.45 + i / 3.0) % 1.0
            zx = hx + (26 + phase * 44) * u
            zy = gy - 92 * u - phase * 52 * u
            try:
                zf = ImageFont.truetype(LILITA, max(10, int((16 + phase * 20) * u)))
            except Exception:
                zf = ImageFont.load_default()
            ld.text((zx, zy), "Z", font=zf, fill=(90, 120, 200, int(200 * (1 - phase))), anchor="mm")
        img.alpha_composite(lay)



_SIGN_CACHE = {}
def make_sign_sprite(text):
    key = text
    if key in _SIGN_CACHE:
        return _SIGN_CACHE[key]
    img = Image.new("RGBA", (512, 384), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([36, 30, 476, 270], radius=26, fill=(245, 232, 200, 255), outline=(40, 26, 18, 255), width=12)
    d.rectangle([228, 260, 284, 384], fill=(122, 82, 44, 255), outline=(40, 26, 18, 255), width=8)
    try:
        font = ImageFont.truetype(rickchar.FONT_PATH, 62)
    except Exception:
        font = ImageFont.load_default()
    lines, cur = [], ""
    for w_ in text.upper().split():
        trial = (cur + " " + w_).strip()
        if len(trial) <= 9 or not cur:
            cur = trial
        else:
            lines.append(cur)
            cur = w_
    if cur:
        lines.append(cur)
    y = 150 - len(lines) * 36
    for ln in lines[:3]:
        d.text((256, y), ln, font=font, fill=(190, 30, 30, 255), anchor="mm",
               stroke_width=3, stroke_fill=(245, 232, 200, 255))
        y += 72
    _SIGN_CACHE[key] = img
    return img

_VIG = {}
def vignette(w, h):
    if (w, h) in _VIG:
        return _VIG[(w, h)]
    yy, xx = np.mgrid[0:h, 0:w]
    d = np.sqrt(((xx - w / 2) / (w * 0.62)) ** 2 + ((yy - h / 2) / (h * 0.62)) ** 2)
    a = np.clip((d - 0.62) / 0.55, 0, 1) ** 1.7 * 105
    arr = np.zeros((h, w, 4), np.uint8)
    arr[..., 3] = a.astype(np.uint8)
    img = Image.fromarray(arr, "RGBA")
    _VIG[(w, h)] = img
    return img

# ---------------------------------------------------------------- paste helpers
def paste_tile(img, tile, ox, oy, cx, gy, rot_deg, pivot_dy=0.0):
    if abs(rot_deg) < 0.05:
        img.alpha_composite(tile, (int(cx - ox), int(gy - oy)))
        return
    Pp = 150
    canvas = Image.new("RGBA", (tile.size[0] + 2 * Pp, tile.size[1] + 2 * Pp), (0, 0, 0, 0))
    canvas.alpha_composite(tile, (Pp, Pp))
    r = canvas.rotate(rot_deg, resample=Image.BICUBIC, center=(Pp + ox, Pp + oy - pivot_dy))
    img.alpha_composite(r, (int(cx - ox - Pp), int(gy - oy - Pp)))

def paste_center(img, spr, cx, cy, scale, rot_deg=0.0, alpha=255):
    w = max(4, int(spr.size[0] * scale))
    h = max(4, int(spr.size[1] * scale))
    s = spr.resize((w, h), Image.LANCZOS)
    if rot_deg:
        s = s.rotate(rot_deg, resample=Image.BICUBIC, expand=True)
    if alpha < 255:
        a = s.split()[3].point(lambda v: int(v * alpha / 255))
        s.putalpha(a)
    img.alpha_composite(s, (int(cx - s.size[0] / 2), int(cy - s.size[1] / 2)))

def draw_shadow(img, cx, gy, w_px):
    sh = SHADOW_SPR.resize((max(8, int(w_px)), max(6, int(w_px * 0.3))), Image.LANCZOS)
    img.alpha_composite(sh, (int(cx - sh.size[0] / 2), int(gy - sh.size[1] * 0.72)))

# ---------------------------------------------------------------- composite
def composite(t):
    img = bg_frame(t)
    pos, tgt = cam_pose(t)
    push = clamp(10.7 / max(2.0, pos[2]), 0.88, 1.22)
    h_px = int(0.42 * H * push)
    u = h_px / 100.0
    gy = 0.755 * H + (1.7 - tgt[1]) * H * 0.09 + (push - 1) * H * 0.025

    def AX(wx):
        return W * 0.5 + (wx - tgt[0]) * (26 * u) - 0.04 * W

    t_in = min(2.2, DUR * 0.38)
    main_wx = lerp(4.0, 1.9, smooth(0.25, t_in, t))
    main_walk = smooth(0.25, 0.5, t) * (1 - smooth(max(0.3, t_in - 0.3), t_in + 0.15, t))
    main_phase = max(0.0, 4.0 - main_wx) * 4.6
    buddy_wx = lerp(-3.6, -0.15, smooth(0.15, t_in * 0.9, t))
    buddy_walk = smooth(0.15, 0.4, t) * (1 - smooth(max(0.3, t_in * 0.9 - 0.3), t_in * 0.9 + 0.15, t))
    buddy_phase = max(0.0, buddy_wx + 3.6) * 4.6

    beat = beat_at(t)
    bf = beat_frac(t)
    main_expr = MAIN_EXPRS[beat % len(MAIN_EXPRS)]
    buddy_expr = BUDDY_EXPRS[(beat + 2) % len(BUDDY_EXPRS)]

    # living environment: clouds + birds
    env_k = smooth(DUR * 0.18, DUR * 0.34, t)
    if env_k > 0.02:
        for i in range(3):
            cw = W * (0.55 + 0.12 * i)
            cxp = ((t * (7 + 3 * i) + i * 330) % (W + cw)) - cw / 2
            cyp = H * (0.07 + 0.045 * i)
            paste_center(img, CLOUD_SPR, cxp, cyp, cw / CLOUD_SPR.size[0], alpha=int(115 * env_k))
        ov = ImageDraw.Draw(img)
        for i in range(2):
            bx = ((t * 34 + i * 270) % (W + 160)) - 80
            by = H * (0.13 + 0.035 * i) + 7 * math.sin(t * 0.9 + i * 2.1)
            flap = 4.5 * math.sin(t * 9 + i * 2.0) * (H / 960)
            sc = H / 960
            ov.line([(int(bx - 13 * sc), int(by + flap)), (int(bx), int(by - 3 * sc)),
                     (int(bx + 13 * sc), int(by + flap))],
                    fill=(34, 32, 44, int(190 * env_k)), width=max(1, int(H * 0.0018)))

    # foreground parallax sweep (corner leaves only, depth during close camera moves)
    if push > 1.08:
        fk2 = clamp((push - 1.08) / 0.2)
        for i, lx in enumerate((W * 0.02, W * 0.99)):
            ly = H * 1.0 + 8 * math.sin(t * 0.9 + i * 2.2)
            paste_center(img, PROP_SPRITES["leaf"], lx, ly, (52 * u) / 256, rot_deg=15 * math.sin(t + i), alpha=int(80 * fk2))

    # crowd extras (bobbing mini cast at the edges)
    if t > 0.9:
        for i, wx in enumerate([-1.9, 3.15]):
            cx = AX(wx)
            if cx < 0.02 * W or cx > 0.98 * W:
                continue
            eh = int(h_px * 0.5)
            bob = 4 * math.sin(t * 3.0 + i * 2.0) * (H / 960)
            etile, eox, eoy = draw_rick_tile(
                eh, ss=1, phase=t * 2.0 + i, walk_amt=0.15, bend=0.0, t=t,
                expr=("beam" if (beat + i) % 2 else "laugh"), head_scale=1.0,
                blink=blink_at(t, i * 1.3), look=0.4 * math.sin(t * 1.3 + i),
                pose_n="wave" if i == 0 else "hang", **EXTRA_CFGS[i])
            draw_shadow(img, cx, gy + bob, eh * 0.55)
            img.alpha_composite(etile, (int(cx - eox), int(gy + bob - eoy)))

    # star prop: macro -> anchored on the ground between the cast
    anc_x, anc_y = AX(0.85), gy - 2.2 * u
    fk = smooth(DUR * 0.06, DUR * 0.24, t)
    star_cx = lerp(W * 0.5, anc_x, fk)
    star_cy = lerp(H * 0.80, anc_y, fk)
    star_r = lerp(W * 0.17, (6.5 if PROP_KIND == "star" else 3.2) * u, fk)
    draw_shadow(img, star_cx, star_cy + star_r * 0.82, star_r * 2.3)
    paste_center(img, STAR_SPR, star_cx, star_cy, (2 * star_r) / STAR_SPR.size[0],
                 rot_deg=9 * math.sin(t * 2.2) * (1 - fk))

    # joke sign pops with the current word
    if t > BEAT * 1.15:
        word_now = cap_words[min(len(cap_words) - 1, int(t / DUR * len(cap_words)))]
        sign_k = ease_out_back(clamp((t - beat * BEAT) / 0.3))
        if sign_k > 0.02:
            spr = make_sign_sprite(word_now)
            sw = W * 0.32 * sign_k
            paste_center(img, spr, AX(3.15), (gy - H * 0.13) - spr.size[1] * (sw / spr.size[0]) * 0.5,
                         sw / spr.size[0], rot_deg=-4.0)

    draw_prop(img, t, AX, gy, u, beat)

    # ---- character states
    main_talk = smooth(0.0, 0.08, bf) * (1 - smooth(0.55, 0.7, bf))
    buddy_talk = (smooth(0.0, 0.08, bf) * (1 - smooth(0.4, 0.55, bf))) if beat % 4 == 3 else 0.0
    cur_pose = MAIN_POSES[beat % len(MAIN_POSES)]
    if beat > 0:
        prev_pose = MAIN_POSES[(beat - 1) % len(MAIN_POSES)]
        pose_nt = clamp((t - beat * BEAT) / 0.35)
    else:
        prev_pose, pose_nt = "hang", smooth(0.8, 1.3, t)
    laugh_main = main_expr in ("laugh", "beam")
    main_squash = 0.13 * abs(math.sin(t * 6.0)) if laugh_main else 0.02 * math.sin(t * 2.0)
    buddy_bend = 0.55 * math.sin(math.pi * clamp(bf)) if beat % 4 == 2 else 0.04 * math.sin(t * 2.0)
    buddy_rot = (6.0 * math.sin(t * 3.4) if buddy_expr in ("laugh", "beam") else 1.5 * math.sin(t * 1.6))

    def draw_char(cfg, wx, phase, walk, expr, look, talk, tilt, squash, bend, pose_kw, rot, is_buddy):
        cx = AX(wx)
        gyy = gy
        if cx < -0.7 * W or cx > 1.7 * W:
            return None
        tile, ox, oy = draw_rick_tile(
            h_px, ss=2, phase=phase, walk_amt=walk, bend=bend, t=t, expr=expr,
            head_scale=1.0, blink=blink_at(t, 0.9 if is_buddy else 0.0),
            look=look, talk=talk, head_tilt=tilt, squash_amt=squash, **cfg, **pose_kw)
        draw_shadow(img, cx, gyy, 30 * u)
        tile = tile.resize((tile.size[0] // 2, tile.size[1] // 2), Image.LANCZOS)
        # bridge the transparent torso/leg band (head_scale=1.0 standing pose)
        try:
            _shp = np.array(tile)
            _al = _shp[:, :, 3]
            _rows = _al.max(axis=1) > 10
            _idx = np.where(_rows)[0]
            if len(_idx):
                _best = (0, 0, 0); _in = False; _st = 0
                for _yy in range(int(_idx[0]), int(_idx[-1])):
                    if not _rows[_yy] and not _in:
                        _in = True; _st = _yy
                    elif _rows[_yy] and _in:
                        if _yy - _st > _best[2]:
                            _best = (_st, _yy - 1, _yy - _st)
                        _in = False
                if _best[2] >= 3:
                    _g0, _g1 = _best[0], _best[1]
                    _below = _shp[_g1 + 1:_g1 + 41]
                    _has_below = (_below[:, :, 3] > 10).any(axis=0)
                    _first = np.argmax(_below[:, :, 3] > 10, axis=0)
                    for _xx in np.where(_has_below)[0]:
                        _shp[_g0:_g1 + 1, _xx] = _below[_first[_xx], _xx]
                    _above = _shp[max(0, _g0 - 4)]
                    _cols = np.where(_above[:, 3] > 10)[0]
                    for _xx in _cols:
                        _shp[max(0, _g0 - 2):_g1 + 3, _xx] = _above[_xx]
                    tile = Image.fromarray(_shp, "RGBA")
        except Exception:
            pass
        paste_tile(img, tile, ox / 2, oy / 2, cx, gyy, rot, pivot_dy=(40 * u if is_buddy else 0.0))
        return cx, gyy

    buddy_pose_n2 = "point" if beat % 3 == 1 else "up"
    buddy_pose_nt = smooth(0.0, 0.35, bf) if beat % 3 == 1 else 0.35 + 0.15 * math.sin(t * 1.8)
    draw_char(BUDDY_CFG, buddy_wx, buddy_phase, buddy_walk, buddy_expr,
              look=clamp(-0.55 * math.sin(t * 1.6 + 1.0), -1, 1), talk=buddy_talk,
              tilt=0.05 * math.sin(t * 1.7 + 1), squash=0.10 * abs(math.sin(t * 5.2)) if buddy_expr == "laugh" else 0.0,
              bend=buddy_bend,
              pose_kw=dict(pose_n="hang", pose_n2=buddy_pose_n2, pose_nt=clamp(buddy_pose_nt),
                           pose_f="hang", pose_f2="holdup", pose_ft=0.55 + 0.2 * math.sin(t * 1.8)),
              rot=buddy_rot, is_buddy=True)
    mpos = draw_char(MAIN_CFG, main_wx, main_phase, main_walk, main_expr,
                     look=clamp(0.7 * math.sin(t * 1.6), -1, 1), talk=main_talk,
                     tilt=0.06 * math.sin(t * 1.4), squash=clamp(main_squash, 0, 1), bend=0.0,
                     pose_kw=dict(pose_n=prev_pose, pose_n2=cur_pose, pose_nt=clamp(pose_nt),
                                  pose_f="hang", pose_f2="hip", pose_ft=0.55),
                     rot=(7.0 * math.sin(t * 6.0) if P["action"] == "dance" else (2.5 * math.sin(t * 2.6) if laugh_main else 0.0)), is_buddy=False)

    draw_floaters(img, t, AX, gy, u, main_wx, buddy_wx)

    # sparkles around the anchored star
    if fk > 0.85:
        for i in range(3):
            ang = t * 2.4 + i * 2.1
            sxp = star_cx + math.cos(ang) * star_r * 1.7
            syp = star_cy + math.sin(ang) * star_r * 0.9 - star_r * 0.4
            a = int(160 * (0.5 + 0.5 * math.sin(t * 5 + i * 2.0)))
            if a > 25:
                paste_center(img, SPARK_SPR, sxp, syp, (5 * u) / SPARK_SPR.size[0], alpha=a)

    # mood grade (night blue / warm sunset / sad desat) — faces re-lit by the glow pass below
    if P.get("night") or P["mood"] in ("sad", "sleepy") or any(k in _low for k in ("sunset", "golden hour", "warm")):
        _arr = np.asarray(img.convert("RGB")).astype(np.float32)
        if P.get("night"):
            _arr *= np.array([0.55, 0.65, 1.05], np.float32)
            _arr += np.array([4, 8, 26], np.float32)
        elif P["mood"] in ("sad", "sleepy"):
            _gray = _arr.mean(axis=2, keepdims=True)
            _arr = _arr * 0.72 + _gray * 0.28
        else:
            _arr *= np.array([1.08, 1.0, 0.88], np.float32)
        img = Image.fromarray(np.clip(_arr, 0, 255).astype(np.uint8)).convert("RGBA")

    # face glow pass (heads only, faces stay bright in every light)
    rgb = img.convert("RGB")
    mask = Image.new("L", img.size, 0)
    md = ImageDraw.Draw(mask)
    for cx in (AX(buddy_wx), AX(main_wx)):
        hy = gy - 78.5 * u
        md.ellipse([cx - 28 * u, hy - 24 * u, cx + 28 * u, hy + 24 * u], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(max(2, int(H * 0.006))))
    blurred = rgb.filter(ImageFilter.GaussianBlur(max(4, int(H * 0.008))))
    bright = ImageChops.screen(rgb, blurred.point(lambda v: int(v * 0.55)))
    img = Image.composite(bright.convert("RGBA"), img, mask)

    img.alpha_composite(vignette(W, H))

    # one-word pop caption timed to beats
    seg = DUR / max(1, len(cap_words))
    wi = min(len(cap_words) - 1, int(t / seg))
    lt = t - wi * seg
    pop = clamp(lt / 0.16)
    if lt > seg - 0.12:
        pop = min(pop, clamp((seg - lt) / 0.12 + 0.15))
    draw_caption(img, cap_words[wi].upper(), cx=W * 0.5, cy=int(H * 0.70), size=int(H * 0.066), pop=pop)
    return img.convert("RGB")



# ---------------------------------------------------------------- procedural soundtrack (kit audio rules)
SR = 44100

def _pluck(freq, dur=0.4, bright=1.0):
    tt = np.arange(int(dur * SR)) / SR
    env = np.exp(-tt * 9.0) * np.minimum(1.0, tt / 0.004)
    return (np.sin(2 * np.pi * freq * tt)
            + 0.35 * bright * np.sin(4 * np.pi * freq * tt) * np.exp(-tt * 5.0)
            + 0.12 * bright * np.sin(6 * np.pi * freq * tt) * np.exp(-tt * 11.0)) * env

def _bass(freq, dur=0.42):
    tt = np.arange(int(dur * SR)) / SR
    env = np.exp(-tt * 5.5) * np.minimum(1.0, tt / 0.005)
    return (np.sin(2 * np.pi * freq * tt) + 0.3 * np.sin(4 * np.pi * freq * tt)) * env

def _ding(dur=0.5, f=1568.0):
    tt = np.arange(int(dur * SR)) / SR
    return (np.sin(2 * np.pi * f * tt) + 0.5 * np.sin(3 * np.pi * f * tt)) * np.exp(-tt * 7.0)

def _whoosh(dur, rng):
    tt = np.arange(int(dur * SR)) / SR
    nz = rng.standard_normal(len(tt))
    k = int(len(tt) * 0.02) + 1
    sm = np.convolve(nz, np.ones(k) / k, mode="same")
    sig = 0.5 * nz + 0.8 * sm
    env = np.sin(np.pi * np.minimum(1.0, tt / dur)) ** 1.5
    return sig * env

def _pop(dur=0.16):
    tt = np.arange(int(dur * SR)) / SR
    ph = 2 * np.pi * np.cumsum(300 + 500 * np.exp(-tt * 22)) / SR
    return np.sin(ph) * np.exp(-tt * 14)

def make_soundtrack(path):
    rng = np.random.default_rng(_seed % (2 ** 31))
    N = int(DUR * SR)
    music = np.zeros(N); sfx = np.zeros(N)
    def place(buf, sig, t0, gain=1.0):
        s0 = int(t0 * SR)
        if s0 >= N:
            return
        s1 = min(N, s0 + len(sig))
        buf[s0:s1] += gain * sig[:s1 - s0]
    SCALE = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5, 1174.7]
    seg = DUR / max(1, len(cap_words))
    ni = _rng.randrange(len(SCALE))
    for wi in range(len(cap_words)):
        place(music, _pluck(SCALE[ni % len(SCALE)], 0.42), wi * seg, 0.5)
        ni += _rng.choice([-2, -1, -1, 0, 1, 1, 2])
    roots = [130.81, 110.0, 174.61, 196.0]
    for b in range(NB):
        place(music, _bass(roots[(b // 2) % 4], 0.5), b * BEAT, 0.5)
    for f, _p, _g in KEYS_FR[2:]:
        place(sfx, _whoosh(0.55, rng), max(0.0, f * DUR - 0.25), 0.35)
    place(sfx, _ding(0.5, 1568.0), DUR * 0.24, 0.22)
    place(sfx, _ding(0.4, 2349.0), DUR * 0.96, 0.16)
    for b in range(1, NB):
        place(sfx, _pop(), b * BEAT, 0.30)
    place(sfx, _pop(0.22), DUR * 0.30, 0.4)
    mix = music + sfx
    fade = np.ones(N)
    fi = int(0.15 * SR); fo = int(0.4 * SR)
    fade[:fi] = np.linspace(0, 1, fi); fade[-fo:] = np.linspace(1, 0, fo)
    mix *= fade
    rms = float(np.sqrt(np.mean(mix ** 2)) + 1e-9)
    mix *= (10 ** (-14 / 20)) / rms * 0.6
    peak = float(np.max(np.abs(mix))) + 1e-9
    if peak > 0.89:
        mix *= 0.89 / peak
    stereo = np.stack([mix, mix], axis=1)
    pcm = (np.clip(stereo, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())

def main():
    t0 = time.time()
    if os.environ.get("V8_STILLS"):
        out_dir = os.path.join(job_dir, "stills")
        os.makedirs(out_dir, exist_ok=True)
        for i, fr in enumerate([0.08, 0.3, 0.5, 0.72, 0.95]):
            composite(DUR * fr).save(os.path.join(out_dir, f"still_{i}.png"))
        print(f"v8 stills done {time.time() - t0:.0f}s", flush=True)
        return
    total = int(DUR * FPS)
    for fr in range(1, total + 1):
        composite((fr - 1) / FPS).save(os.path.join(frames_dir, f"f_{fr:05d}.jpg"), quality=88)
    silent = os.path.join(job_dir, "video_silent.mp4")
    encode_frames(frames_dir, silent, FPS)
    wav_path = os.path.join(job_dir, "soundtrack.wav")
    try:
        make_soundtrack(wav_path)
        import imageio_ffmpeg as _iff
        import subprocess as _sp
        _sp.check_call([_iff.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-i", silent, "-i", wav_path,
                        "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "160k",
                        "-shortest", os.path.join(job_dir, "video.mp4")])
        os.remove(silent)
    except Exception as _e:
        print("[v8] audio mux failed, keeping silent:", _e, flush=True)
        if os.path.exists(silent):
            os.rename(silent, os.path.join(job_dir, "video.mp4"))
    print(f"v8 done {time.time() - t0:.0f}s mood={P['mood']} main={MAIN_CFG['outfit']}/{MAIN_CFG['shirt']} buddy={BUDDY_CFG['outfit']}/{BUDDY_CFG['shirt']}", flush=True)


if __name__ == "__main__":
    main()
