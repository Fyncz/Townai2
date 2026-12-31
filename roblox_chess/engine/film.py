"""Acting, cameras, light and effects for THE LAST CHECKMATE (120s)."""
import math
import os
import random

import numpy as np
from scipy.io import wavfile

from engine import (Builder, NOSHADOW, NOAO, CHAR, TEX, TEXTURED, T, Rx, Ry, Rz, S, apply, lin, box, rbox, cyl, cone, ball,
                    prism, quad, Camera, concat, sprite, clamp, smooth, ease_out_back, lerp)
from chars import Char
from sets import get_set
from timeline import *

PI = math.pi
AUDIO = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "audio")
V = lambda *a: np.array(a, float)


# ------------------------------------------------------------------ helpers
def kf(t, keys):
    if t <= keys[0][0]:
        return np.asarray(keys[0][1], float)
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            u = smooth(t0, t1, t)
            return np.asarray(v0, float) * (1 - u) + np.asarray(v1, float) * u
    return np.asarray(keys[-1][1], float)


def klin(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * (t - t0) / max(1e-6, t1 - t0)
    return keys[-1][1]


def cam_at(t, pos, tgt, fov=48, shake=0.012):
    p = kf(t, pos) + V(math.sin(t * 1.3) + 0.5 * math.sin(t * 2.9), math.sin(t * 1.7 + 1), 0) * shake
    return Camera(p, kf(t, tgt), fov)


def quake(cam, t, t0, amp=0.3, dur=0.5):
    a = t - t0
    if 0 <= a < dur:
        k = amp * (1 - a / dur) ** 2
        d = V(math.sin(a * 77), math.sin(a * 91 + 2), 0) * k
        return Camera(cam.pos + d, cam.target + d * 0.6, cam.fov, cam.roll + math.sin(a * 60) * k * 0.05)
    return cam


def parab(t, t0, dur, h):
    u = (t - t0) / dur
    return 4 * h * u * (1 - u) if 0 < u < 1 else 0.0


def face_to(a, b):
    return math.atan2(b[0] - a[0], b[2] - a[2])


def tube(f, p1, p2, r, col, mat=CHAR):
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    d = p2 - p1
    ln = float(np.linalg.norm(d)) + 1e-6
    dn = d / ln
    a = math.atan2(dn[0], dn[2])
    bb = math.acos(max(-1.0, min(1.0, dn[1])))
    f.add(cyl(r, 1.0, 7), T(*((p1 + p2) / 2)) @ Ry(a) @ Rx(bb) @ S(1, ln, 1), col, mat)


_ENV = {}


def talking(who, t):
    for clip, a, b, at, sp, _ in VO:
        if sp == who and at <= t < at + (b - a):
            if clip not in _ENV:
                sr, x = wavfile.read(os.path.join(AUDIO, "vo", clip + ".wav"))
                x = x.astype(np.float32) / 32768.0
                hop = sr // 100
                e = np.array([np.sqrt(np.mean(x[i:i + hop * 3] ** 2)) for i in range(0, len(x), hop)])
                _ENV[clip] = e / (e.max() + 1e-9)
            i = int((a + t - at) * 100)
            return i < len(_ENV[clip]) and _ENV[clip][i] > 0.14
    return False


def walk_pose(phase, amt=1.0):
    s = math.sin(phase)
    return dict(leg_l=0.55 * s * amt, leg_r=-0.55 * s * amt,
                arm_l=(-0.5 * s * amt - 0.10, 0.12), arm_r=(0.5 * s * amt - 0.10, 0.12),
                bob=abs(math.cos(phase)) * 0.07)


def walk_dyn(keys, t, seed=0.0, stride=1.7, ref_speed=0.5):
    """Walk pose driven by the path itself: phase = travelled distance (no foot-slide,
    no marching on the spot), amplitude = smoothed real speed (eases in/out at stops)."""
    t0, t1 = keys[0][0], keys[-1][0]
    if t <= t0:
        return walk_pose(seed), seed, 0.0
    te = min(t, t1)
    n = 40
    prev = klin(t0, keys)
    dist = 0.0
    for i in range(1, n + 1):
        p = klin(t0 + (te - t0) * i / n, keys)
        dist += float(np.linalg.norm(p - prev))
        prev = p
    a_t, b_t = max(t0, t - 0.35), min(t1, t + 0.35)
    speed = float(np.linalg.norm(klin(b_t, keys) - klin(a_t, keys))) / max(0.1, b_t - a_t)
    amp = clamp(speed / ref_speed, 0.0, 1.0)
    phase = dist / stride * 2 * PI + seed
    return walk_pose(phase, amp), phase, amp


def path_yaw(t, keys, default=0.0):
    p1 = klin(max(keys[0][0], t - 0.2), keys)
    p2 = klin(min(keys[-1][0], t + 0.2), keys)
    if np.linalg.norm(p2 - p1) < 1e-3:
        return default
    return face_to(p1, p2)


# ------------------------------------------------------------------ light
def env_base(**kw):
    e = dict(sundir=(-0.35, 0.74, 0.58), suncol=(1.55, 1.42, 1.22), zenith=lin("#2f86ea"), horizon=lin("#c2e8ff"),
             ambsky=(0.47, 0.56, 0.80), ambgnd=(0.36, 0.31, 0.24), fog=lin("#cbe6ff"), fogd=0.0032, fogs=80.0,
             exposure=0.86, sat=1.17, stars=0.0, time=0.0, bloom=0.2, thresh=1.2, vig=0.2, sext=28.0,
             scen=(0.0, 0.0, 0.0), sundisc=0.0, moon=0.0, ao=0.85, aor=1.2, water=0.26, refl=0.0, focus=0.0,
             dofmax=0.0, tint=(1.0, 1.0, 1.0), shstr=0.8, clouds=0.95)
    e.update(kw)
    return {k: (np.asarray(v, np.float32) if isinstance(v, (tuple, list, np.ndarray)) else v) for k, v in e.items()}


NIGHT = env_base(sundir=(0.45, 0.38, -0.55), suncol=(0.38, 0.46, 0.66), zenith=lin("#04060d"),
                 horizon=lin("#131c2c"), fog=lin("#0a0f16"), fogd=0.0045, exposure=0.66, sat=0.85,
                 stars=0.75, moon=0.8, clouds=0.35, water=0.5, vig=0.5, bloom=0.32, thresh=1.0,
                 ambsky=(0.11, 0.13, 0.21), ambgnd=(0.05, 0.045, 0.06), shstr=0.5)
DAWN = env_base(sundir=(-0.4, 0.3, 0.6), suncol=(0.55, 0.52, 0.5), zenith=lin("#3a4150"), horizon=lin("#6a7078"),
                fog=lin("#454c56"), fogd=0.006, exposure=0.72, sat=0.7, stars=0.0, moon=0.0, clouds=0.8,
                water=0.4, vig=0.45, bloom=0.2, ambsky=(0.3, 0.32, 0.38), ambgnd=(0.16, 0.15, 0.14), shstr=0.6)




class Frame:
    def __init__(self, setname, t, cam, preset=NIGHT, **kw):
        e = dict(preset)
        e["time"] = t
        dist = float(np.linalg.norm(cam.pos - cam.target))
        e["scen"] = np.asarray(cam.target, np.float32)
        e["sext"] = clamp(dist * 1.05, 13.0, 60.0)
        for k, v in kw.items():
            e[k] = np.asarray(v, np.float32) if isinstance(v, (tuple, list, np.ndarray)) else v
        self.set, self.env, self.cam, self.t = setname, e, cam, t
        self.b = Builder()
        self.lights, self.sprites, self.overlays = [], [], []

    def add(self, mesh, M, color, mat=CHAR, tex=-1, emis=0.0):
        self.b.add(mesh, M, color, mat, tex, emis)

    def focus(self, p, k=8.0):
        self.env["focus"] = float(np.linalg.norm(self.cam.pos - np.asarray(p, float)))
        self.env["dofmax"] = k

    def light(self, p, col, r):
        self.lights.append([p[0], p[1], p[2], col[0], col[1], col[2], r])

    def screen(self, p):
        pr = self.cam.project(p)
        return (540, 960) if pr is None else (pr[0], pr[1])


def night_frame(t, cam, **kw):
    kw.setdefault("fogd", 0.0038 + 0.0075 * fog_amt(t))
    return Frame("fair", t, cam, NIGHT, **kw)


# ------------------------------------------------------------------ particles / fog
def fog_bank(f, t, amt, seed=3, tint=(0.40, 0.44, 0.54), n=26, ybase=0.55):
    if amt <= 0.01:
        return
    rnd = random.Random(seed)
    for i in range(n):
        bx = rnd.uniform(-26, 26)
        bz = rnd.uniform(-28, 38)
        by = ybase + (i % 4) * 0.5
        size = rnd.uniform(10, 20)
        x = bx + math.sin(t * 0.13 + i * 1.7) * 4.0 + t * 0.22 % 9 - 4
        z = bz + math.cos(t * 0.09 + i) * 3.0
        a = amt * 0.24 * (0.65 + 0.35 * math.sin(t * 0.4 + i * 2.1))
        f.sprites.append(sprite(V(x, by, z), size, size * 0.55, "smoke%d" % (i % 3), max(0.0, a), 1,
                                t * 0.03 * (1 if i % 2 else -1) + i, tint))


def smoke_rise(f, t, pos, n=7, size=2.6, tint=(0.55, 0.55, 0.6), alpha=0.4, seed=5, life=3.2):
    rnd = random.Random(seed)
    for i in range(n):
        u = ((t / life) + i / n + rnd.uniform(-0.03, 0.03)) % 1.0
        p = np.asarray(pos, float) + V(math.sin(u * 9 + i) * 0.5 * u, u * 6.5, math.cos(u * 7 + i * 2) * 0.5 * u)
        s = size * (0.5 + u * 1.6)
        f.sprites.append(sprite(p, s, s, "smoke%d" % (i % 3), alpha * (1 - u), 1, t * 0.2 + i, tint))


# ------------------------------------------------------------------ cast
SAM = Char(skin="#dfa97e", shirt="#2e6b6a", pants="#33313e", shoes="#cfd0d4", hair="#4a2e1c",
           style="short", scale=0.80)
COLE = Char(skin="#d99a68", shirt="#a12334", pants="#2b2f3a", shoes="#e8e8ea", hair="#1d1a22",
            style="short", scale=0.85, bulk=1.12)
WREN = Char(skin="#eec39c", shirt="#b98a2e", pants="#3a2c3e", shoes="#d8cfc0", hair="#6e4526",
            style="short", scale=0.71, bulk=0.92)
WREN_WOOD = WREN.but(skin="#9a6c3c")


def kid(f, t, ch, pos, yaw, **kw):
    kw.setdefault("talk", False)
    r = ch.build(f.b, tuple(pos), yaw, **kw)
    if getattr(ch, "body_style", None) == "hearts":
        hearts_over(f, t, r["head"])
    return r


def ringmaster(f, t, pos, yaw, face="deadpan", arm_r=(0.15, 0.15), arm_l=(0.1, 0.12), head=(0.0, 0.0, 0.0)):
    r = Char(skin="#cfc8bd", shirt="#17161c", pants="#17161c", shoes="#0c0b10", hair="#101014",
             style="short", scale=1.32).build(f.b, tuple(pos), yaw, face=face, arm_r=arm_r, arm_l=arm_l,
                                              head=head, bob=0.03 * math.sin(t * 0.8))
    hd = r["hd"]
    f.add(cyl(0.88, 0.09, 14), hd @ T(0, 1.34, 0), "#121118")
    f.add(cyl(0.54, 0.92, 14), hd @ T(0, 1.82, 0), "#121118")
    f.add(box(2.1, 1.8, 1.15), r["torso"] @ T(0, 0.45, -0.08), "#121118")   # long coat skirts
    hm = r["hand_m"][1]
    f.add(cyl(0.05, 2.6, 7), hm @ T(0, -1.15, 0.12) @ Rx(0.15), "#241a12")
    f.add(ball(0.13), hm @ T(0, 0.12, 0.16), "#c9a227", CHAR, -1, 0.3)
    return r


def clown(f, t, pos, yaw, pose="hang", head_pitch=0.0, glide=0.0):
    """The unhuman clown: huge head, spring eye, coat-rack body, sharp teeth."""
    root = T(*pos) @ Ry(yaw) @ Rz(0.035 * math.sin(t * 0.8 + glide)) @ Rx(0.03 * math.sin(t * 0.63))
    pants, top, skinw = "#4a2a44", "#5e2440", "#efe9dc"
    for sx in (-1, 1):
        f.add(box(0.30, 2.7, 0.34), root @ T(0.28 * sx, 1.35, 0) @ Rz(-0.05 * sx), pants)
        f.add(box(0.44, 0.28, 0.92), root @ T(0.30 * sx, 0.14, 0.28), "#9c2233")
    f.add(rbox(1.08, 2.25, 0.64, 0.16), root @ T(0, 3.82, 0), top)
    for yy in (3.25, 4.35):
        f.add(box(1.11, 0.30, 0.67), root @ T(0, yy, 0), "#7a3a52")
    for i in range(3):
        f.add(ball(0.09), root @ T(0, 3.35 + i * 0.55, 0.35), "#e8e2d2")
    hands = {}
    for sx in (-1, 1):
        if pose == "measure" and sx > 0:
            pitch, out = 1.32, 0.12
        elif pose == "lunge":
            pitch, out = 1.25, 0.62
        elif pose == "reach":
            pitch, out = 0.95, 0.3
        else:
            pitch, out = 0.12 + 0.06 * math.sin(t * 0.9 + sx), 0.16
        sh = root @ T(0.64 * sx, 4.62, 0) @ Rz(out * sx) @ Rx(-pitch)
        f.add(box(0.24, 2.5, 0.26), sh @ T(0, -1.18, 0), top)
        hd_ = sh @ T(0, -2.5, 0)
        f.add(box(0.37, 0.55, 0.22), hd_ @ T(0, -0.22, 0.02), skinw)
        for fi in (-1, 0, 1):
            f.add(box(0.08, 0.46, 0.08), hd_ @ T(0.12 * fi, -0.62, 0.04) @ Rz(0.18 * fi), skinw)
        hands[sx] = apply(sh, (0, -2.55, 0.1))
    hd = root @ T(0, 4.95, 0) @ Rx(head_pitch) @ Rz(0.16 * math.sin(t * 0.55 + glide))
    f.add(cyl(0.22, 0.55, 8), root @ T(0, 4.95, 0), skinw)
    f.add(ball(0.88, 1.02, 0.90), hd @ T(0, 0.62, 0), skinw)
    f.add(ball(0.21), hd @ T(0, 0.48, 0.86), "#c1272d")
    f.add(ball(0.17), hd @ T(-0.35, 0.80, 0.80), "#f6f2e6")
    f.add(ball(0.08), hd @ T(-0.35, 0.81, 0.95), "#14100c")
    f.add(ball(0.20), hd @ T(0.37, 0.80, 0.76), "#17110d")                    # empty socket
    ex, ey, ez = 0.60, 0.16, 0.84
    f.add(ball(0.205), hd @ T(ex, ey, ez), "#f6f2e6")
    f.add(ball(0.095), hd @ T(ex, ey + 0.02, ez + 0.17), "#14100c")
    p0 = np.array([0.37, 0.74, 0.82])
    p1 = np.array([ex, ey + 0.20, ez])
    for i in range(8):
        u = (i + 0.5) / 8
        pp = p0 * (1 - u) + p1 * u
        pp[0] += 0.13 * math.sin(u * PI)
        pp[1] -= 0.05 * math.sin(u * PI)
        f.add(box(0.11, 0.055, 0.11), hd @ T(*pp) @ Ry(u * 3), "#8f97a2")
    for sx in (-1, 1):
        f.add(box(0.44, 0.09, 0.08), hd @ T(0.35 * sx, 1.06, 0.84) @ Rz(-0.42 * sx), "#241a12")
        f.add(ball(0.15), hd @ T(0.88 * sx, 0.55, 0), skinw)
        f.add(cone(0.32, 0.95, 7), hd @ T(0.84 * sx, 0.92, -0.05) @ Rz(-0.55 * sx), "#d86a26")
    f.add(cone(0.26, 0.72, 7), hd @ T(0.05, 1.62, -0.05) @ Rz(0.18), "#d86a26")
    f.add(box(0.98, 0.38, 0.12), hd @ T(0, 0.02, 0.82), "#380d13")
    for i in range(9):
        xx = -0.39 + i * 0.0975
        yy = 0.10 + 0.20 * (xx / 0.39) ** 2
        f.add(cone(0.052, 0.26, 6), hd @ T(xx, yy, 0.90) @ Rx(PI), "#f4eedd")
        if i % 2 == 0:
            f.add(cone(0.045, 0.18, 6), hd @ T(xx + 0.04, yy - 0.30, 0.89), "#efe6d2")
    return {"hand_r": hands[1], "hand_l": hands[-1], "head": apply(hd, (0, 0.62, 0))}


def monster(f, t, pos, yaw, thrash=0.0):
    root = T(*pos) @ Ry(yaw) @ Rx(0.16 + 0.05 * math.sin(t * 0.7))
    if thrash:
        root = root @ Rz(0.16 * thrash * math.sin(t * 17)) @ Ry(0.22 * thrash * math.sin(t * 13.7))
    moss, dark = "#33402e", "#232d1f"
    for sx in (-1, 1):
        f.add(cyl(0.30, 2.2, 8), root @ T(0.42 * sx, -0.5, 0.05), dark)
        sh = root @ T(0.82 * sx, 1.55, 0.1) @ Rx(-0.55 - 0.25 * math.sin(t * 0.8 + sx)) @ Rz(0.2 * sx)
        f.add(box(0.40, 2.7, 0.44), sh @ T(0, -1.25, 0), moss)
        for fi in (-1, 0, 1):
            f.add(cone(0.09, 0.55, 6), sh @ T(0.16 * fi, -2.85, 0.1) @ Rx(PI), "#5a6650")
    f.add(rbox(1.55, 1.95, 1.05, 0.3), root @ T(0, 1.45, 0), moss)
    for i in range(4):
        f.add(cone(0.16, 0.55, 6), root @ T(0, 2.35 - i * 0.1, -0.42 - i * 0.16) @ Rx(-0.5), dark)
    for i, sx in enumerate((-0.5, -0.2, 0.25, 0.55)):
        f.add(box(0.13, 0.9 + 0.2 * math.sin(t * 1.3 + i), 0.08), root @ T(sx, 2.15, -0.3) @ Rz(0.15 * sx), "#22331d")
    hd = root @ T(0, 2.55, 0.28) @ Rx(0.25)
    f.add(ball(0.56, 0.62, 0.62), hd, "#3d4a36")
    for sx in (-1, 1):
        f.add(ball(0.095), hd @ T(0.24 * sx, 0.10, 0.55), "#ffd94a", CHAR, -1, 2.2)
    f.add(box(0.62, 0.16, 0.1), hd @ T(0, -0.26, 0.56), "#10130c")
    for i in range(3):
        f.add(box(0.11, 0.7, 0.07), hd @ T(-0.3 + i * 0.3, 0.55, -0.1) @ Rz(0.3 - i * 0.3), "#22331d")


def cage(f, pos, yaw=0.0, bent=False, jitter=0.0):
    root = T(*pos) @ Ry(yaw)
    if jitter:
        root = root @ Rz(0.02 * jitter * math.sin(f.t * 31)) @ Rx(0.015 * jitter * math.sin(f.t * 27))
    col = "#4a5058"
    W2, H = 2.75, 5.3
    for sx in (-1, 1):
        for sz in (-1, 1):
            f.add(box(0.22, H, 0.22), root @ T(W2 * sx, H / 2, W2 * sz), col)
    nb = 7
    for i in range(nb):
        u = -W2 + 2 * W2 * i / (nb - 1)
        for (ax, az, ry) in ((u, W2, 0), (u, -W2, 0), (W2, u, PI / 2), (-W2, u, PI / 2)):
            rot = Rz(0.35) if (bent and i == 3 and az == W2) else Rz(0)
            f.add(box(0.13, H, 0.13), root @ T(ax, H / 2, az) @ Ry(ry) @ rot, col)
    for yy in (0.35, H - 0.3, H * 0.55):
        for sx, sz, ry, ln in ((0, W2, 0, 2 * W2), (0, -W2, 0, 2 * W2), (W2, 0, PI / 2, 2 * W2), (-W2, 0, PI / 2, 2 * W2)):
            f.add(box(ln, 0.18, 0.18), root @ T(sx, yy, sz) @ Ry(ry), col)
    for zz in (-W2, -W2 / 2, 0, W2 / 2, W2):
        f.add(box(2 * W2, 0.16, 0.16), root @ T(0, H, zz), col)
    if bent:
        f.add(box(0.5, 0.5, 0.5), root @ T(2.6, 0.25, 2.6) @ Rz(0.6), "#7a4a2c")


def net_over(f, t, pos, sag):
    root = T(*pos)
    if sag >= 1:
        for i in range(-2, 3):
            f.add(box(4.6, 0.09, 0.12), root @ T(0, 1.7 + 0.12 * math.sin(t * 2 + i), i * 0.95) @ Rz(0.06 * math.sin(t * 1.7 + i)), "#6e5a3c")
            f.add(box(0.12, 0.09, 4.6), root @ T(i * 0.95, 1.78, 0), "#77633f")


# ------------------------------------------------------------------ fairground rigs
def ferris(f, t, face_point=None):
    C = V(-17, 11.0, -13)
    Rr = 8.2
    ang0 = 0.045 * t
    rim = []
    for i in range(13):
        a = ang0 + i / 12 * 2 * PI
        rim.append(C + V(Rr * math.cos(a), Rr * math.sin(a), 0))
    for i in range(12):
        tube(f, rim[i], rim[i + 1], 0.09, "#4a525e")
    for i in range(8):
        a = ang0 + i / 8 * 2 * PI
        tube(f, C, C + V(Rr * math.cos(a), Rr * math.sin(a), 0), 0.045, "#39404a")
    f.add(cyl(0.5, 1.2, 10), T(*C) @ Rx(PI / 2), "#565e6a")
    cols = ("#571c2c", "#22303e", "#4a2c16", "#2c2c38")
    for i in range(8):
        a = ang0 + i / 8 * 2 * PI
        gp = C + V(Rr * math.cos(a), Rr * math.sin(a), 0)
        base_yaw = face_to(gp, face_point) if face_point is not None else PI
        f.add(box(0.12, 1.1, 0.12), T(gp[0], gp[1] - 0.55, gp[2]), "#39404a")
        cab = T(gp[0], gp[1] - 1.85, gp[2])
        f.add(box(2.1, 1.6, 1.7), cab, cols[i % 4])
        f.add(box(2.3, 0.18, 1.9), cab @ T(0, 0.85, 0), "#2c2620")
        fyaw = base_yaw
        f.add(box(0.85, 1.15, 0.5), cab @ T(0, -0.1, 0.15) @ Ry(fyaw), "#191922")
        f.add(ball(0.30, 0.34, 0.30), cab @ T(0, 0.72, 0.15) @ Ry(fyaw) @ T(0, 0, 0.35), "#0d0d12")


def carousel_rig(f, t, ang, wren=None, wren_wood=False):
    C = V(0, 0, -2)
    roof = T(*C) @ T(0, 8.15, 0) @ Ry(ang)
    f.add(cone(7.7, 3.1, 14), roof, "#571c2c")
    f.add(ball(0.45), roof @ T(0, 1.75, 0), "#c9a227", CHAR, -1, 0.3)
    for i in range(14):
        a = i / 14 * 2 * PI
        f.add(ball(0.13), roof @ T(7.55 * math.cos(a), -1.35, 7.55 * math.sin(a)), "#ffca7a", NOSHADOW, -1, 1.2)
    f.add(cyl(0.16, 5.9, 8), T(0, 4.1, -2) @ Ry(ang), "#8a8f98")
    horses = []
    for k in range(6):
        a = ang + k * PI / 3
        px, pz = 5.3 * math.cos(a), -2 + 5.3 * math.sin(a)
        yaw = math.atan2(-math.sin(a), math.cos(a)) + PI / 2
        bob = 0.35 * math.sin(a * 0 + t * 2.2 + k * 1.3) if wren is not None else 0.3 * math.sin(t * 0.9 + k)
        f.add(cyl(0.06, 5.6, 6), T(px, 3.9, pz), "#9aa0a8")
        hg = T(px, 3.15 + bob, pz) @ Ry(yaw)
        horses.append((px, pz, yaw, bob))
        f.add(box(1.55, 0.78, 0.55), hg, ("#cfc4ae", "#7a3a2e", "#3e4a5a")[k % 3])
        f.add(box(0.5, 0.95, 0.42), hg @ T(0.85, 0.55, 0) @ Rz(-0.4), ("#cfc4ae", "#7a3a2e", "#3e4a5a")[k % 3])
        f.add(box(0.75, 0.4, 0.36), hg @ T(1.25, 1.0, 0) @ Rz(-0.25), ("#cfc4ae", "#7a3a2e", "#3e4a5a")[k % 3])
        f.add(box(0.16, 0.8, 0.2), hg @ T(0.62, 0.95, 0) @ Rz(-0.5), "#241a12")
        f.add(cone(0.16, 0.8, 6), hg @ T(-0.9, 0.15, 0) @ Rz(1.2), "#241a12")
        for lx, lz, lp in ((0.55, 0.18, -0.7), (0.55, -0.18, -0.2), (-0.55, 0.18, 0.6), (-0.55, -0.18, 0.25)):
            f.add(box(0.14, 0.95, 0.14), hg @ T(lx, -0.65, lz) @ Rz(lp), "#241a12")
        f.add(box(0.85, 0.3, 0.62), hg @ T(-0.05, 0.5, 0), "#7c2a3e")
    return horses


def bonfire(f, t, pos=V(-34, 0, 19)):
    for i in range(6):
        a = i / 6 * PI
        f.add(cyl(0.16, 3.2, 7), T(*pos) @ T(0, 0.9, 0) @ Ry(a) @ Rz(0.85), "#2c1c12")
    fl = 1 + 0.16 * math.sin(t * 11) + 0.09 * math.sin(t * 23 + 2)
    f.add(cone(1.25, 3.0, 9), T(*pos) @ T(0, 1.7 * fl, 0), "#ff8a2a", CHAR, -1, 1.5)
    f.add(cone(0.8, 2.2, 9), T(*pos) @ T(0.15, 1.5 * fl, 0.1), "#ffc44a", CHAR, -1, 1.9)
    f.add(cone(0.42, 1.3, 8), T(*pos) @ T(-0.1, 1.25 * fl, -0.05), "#ff5a1a", CHAR, -1, 2.2)
    f.light(pos + V(0, 2.2, 0), (1.0, 0.55, 0.22), 17 * fl)
    smoke_rise(f, t, pos + V(0, 3.2, 0), n=6, size=2.2, alpha=0.32, seed=9)


def audience(f, t, spots, applause_at=None):
    cols = ("#3a3542", "#2e3440", "#42332c", "#2c2c34", "#382e3a")
    for i, (x, z, yaw) in enumerate(spots):
        M = T(x, 0, z) @ Ry(yaw) @ Rz(0.02 * math.sin(t * 0.7 + i * 1.9))
        f.add(box(0.98, 1.55, 0.55), M @ T(0, 1.55, 0), cols[i % len(cols)])
        f.add(ball(0.36, 0.40, 0.36), M @ T(0, 2.72, 0), "#b8ab9c")
        f.add(quad(0.52, 0.52), M @ T(0, 2.70, 0.37), "#ffffff", CHAR | TEXTURED | NOSHADOW | NOAO, TEX["face_content"])
        clap = 0.0
        if applause_at is not None:
            clap = smooth(applause_at + 0.28 + (i % 4) * 0.07, applause_at + 0.45 + (i % 4) * 0.07, t) * (1 - smooth(T_CAROUSEL - 0.5, T_CAROUSEL, t))
        for sx in (-1, 1):
            f.add(box(0.26, 1.25, 0.28), M @ T(0.62 * sx, 1.75, 0) @ Rz(0.12 * sx + clap * 0.7 * sx) @ Rx(-clap * 1.1), "#8d8272")


AUD_SPOTS = [(-6.5, 3.2, -PI / 2), (-6.0, 5.4, -PI / 2 + 0.15), (-6.8, 7.6, -PI / 2 - 0.1), (-5.8, 9.8, -PI / 2),
             (-6.4, 12.0, -PI / 2 + 0.2), (10.5, 6.5, -PI / 2 + 0.4), (11.5, 10.5, -PI / 2 - 0.3), (-9.5, 20.5, 2.6)]


def breath(f, t, head, yaw, seed=0):
    """Cold-night breath: a small vapour puff drifting from the mouth."""
    u = ((t / 2.9) + seed * 0.37) % 1.0
    fwd = V(math.sin(yaw), 0, math.cos(yaw))
    pp = np.asarray(head, float) + fwd * (0.42 + 0.55 * u) + V(0, 0.10 + 0.22 * u, 0)
    ss = 0.38 + 0.75 * u
    f.sprites.append(sprite(pp, ss, ss * 0.8, "smoke1", 0.30 * (1 - u) * smooth(0, 0.15, u), 1, t * 0.3 + seed, (0.78, 0.81, 0.88)))


def lerp_col(a, b, u):
    ca = [int(a[i:i + 2], 16) for i in (1, 3, 5)]
    cb = [int(b[i:i + 2], 16) for i in (1, 3, 5)]
    return "#%02x%02x%02x" % tuple(round(x + (y - x) * u) for x, y in zip(ca, cb))


def climb_pose(t, t0, wp):
    """Blend walk pose into a fence-climb pose. Returns pose kwargs + y offset + blend."""
    u1 = smooth(t0, t0 + 0.9, t)
    u2 = smooth(t0 + 0.9, t0 + 1.8, t)
    u3 = smooth(t0 + 1.8, t0 + 2.95, t)
    b = smooth(t0 - 0.35, t0 + 0.35, t) * (1 - smooth(t0 + 2.75, t0 + 3.15, t))
    y = 2.05 * u1 + 0.55 * u2 - 2.6 * u3
    arm_p = -2.15 + (-0.15) * u2 + 1.4 * u3 * u2
    arm_o = 0.28 + 0.08 * u3
    leg_l = 1.0 * u2 * (1 - u3)
    leg_r = -0.55 * u2 * (1 - u3)
    lean = 0.28 * u1 + 0.12 * u2 - 0.18 * u3
    kw = dict(
        arm_l=(arm_p + (wp["arm_l"][0] - arm_p) * (1 - b) * 0.0 + (arm_p - arm_p) * 0, arm_o),
        arm_r=(arm_p, arm_o),
        leg_l=leg_l + wp["leg_l"] * (1 - b),
        leg_r=leg_r + wp["leg_r"] * (1 - b),
        lean=lean + 0.06 * (1 - b),
        bob=wp["bob"] * (1 - b),
    )
    kw["arm_l"] = (arm_p + (wp["arm_l"][0] - arm_p) * (1 - b), arm_o + (wp["arm_l"][1] - arm_o) * (1 - b))
    kw["arm_r"] = (arm_p + (wp["arm_r"][0] - arm_p) * (1 - b), arm_o + (wp["arm_r"][1] - arm_o) * (1 - b))
    return kw, y, b



# ------------------------------------------------------------------ THE LAST CHECKMATE cast/props/shots
from pieces import Toy, WHITE as PWHITE, BLACK as PBLACK

TOY = Toy()
SILVER = ("#d9dee6", "#93a7bd")   # Grandpa's silver knight

LILA = Char(skin="#b97a4e", shirt="#e8a91c", pants="#2f3e57", shoes="#f2f2f2", hair="#241611",
            style="bob", scale=0.94, bulk=0.95, sleeve="#d98a06", extras=("belt",), body="classic")
HAROLD = Char(skin="#dfc3a5", shirt="#33313d", pants="#23222a", shoes="#15151a", hair="#b9b9b9",
              style="short", scale=1.03, bulk=1.0, sleeve="#23222a",
              extras=("tie", "glasses", "mustache", "brows_white"), body="hearts")
BG1 = Char(skin="#eec39c", shirt="#3f9e56", pants="#7a5a38", shoes="#4a3421", hair="#7a4a22",
           style="bun", scale=0.9, sleeve="#2f7d43", extras=("apron",))
BG2 = Char(skin="#8a5a3c", shirt="#1c78d0", pants="#eef0f2", shoes="#d81f3c", hair="#17110d",
           style="short", scale=0.98, sleeve="#f2f2f2", shorts=True, extras=("stripes", "whistle"))


def fog_amt(t):
    a = 0.06 + 0.52 * smooth(T_TRY1, T_LAMPS + 5, t)
    a *= 1 - 0.62 * smooth(T_MATED, T_FREE + 3, t)
    a += 0.22 * smooth(T_HOME, T_PHONE + 2, t)
    return max(0.05, min(0.85, a))


def hearts_over(f, t, anchor):
    """The 3 floating hearts from the town_short (3-hearts) characters."""
    for i in range(3):
        p = np.asarray(anchor, float) + V((i - 1) * 0.52, 1.18 + 0.07 * math.sin(t * 2.2 + i * 2.1), 0)
        f.sprites.append(sprite(p, 0.5, 0.5, "heart", 1.0, 1, 0.08 * math.sin(t * 1.7 + i * 1.3), (1, 1, 1)))


def look_local(pos, yaw, target, max_yaw=0.65):
    """Local head yaw so a character turns their (cylinder) head toward a target, Roblox-style."""
    d = face_to(pos, target) - yaw
    d = math.atan2(math.sin(d), math.cos(d))
    return clamp(d, -max_yaw, max_yaw)


def lamp_u(t):
    return smooth(T_LAMPS - 1.0, T_LAMPS + 2.0, t)


def park_frame(t, cam):
    dim = smooth(T_SIT, T_LAMPS + 8, t) * (1 - smooth(T_MATED, T_FREE + 2, t))
    dusk = smooth(T_HOME, T_PHONE + 4, t)
    bright = smooth(T_MATED, T_MATED + 2.5, t) * (1 - dusk)
    expo = 0.94 - 0.22 * dim - 0.12 * dusk + 0.08 * bright
    def _l3(a, b, u):
        return tuple(a[i] + (b[i] - a[i]) * u for i in range(3))
    sun = _l3((1.55, 1.42, 1.22), (0.92, 1.0, 1.08), dim)
    sun = _l3(sun, (1.15, 0.78, 0.52), dusk)
    return Frame("square", t, cam, DAY, exposure=expo, suncol=tuple(sun),
                 fogd=0.0032 + 0.0035 * dim + 0.0015 * dusk)


DAY = env_base()
TABLE_Z = 2.5
SQB = 0.91
TOP = 1.82
PSCALE = 0.35
LILA_POS = V(0.85, 0, TABLE_Z + 5.5)
HAROLD_POS = V(-0.85, 0, TABLE_Z - 5.5)


def sqpos(code):
    fi = "abcdefgh".index(code[0])
    rk = int(code[1])
    return V((fi - 3.5) * SQB, TOP, TABLE_Z + (3.5 - (rk - 1)) * SQB)


def _glide(t, t0, dur, a, b, arc=0.0):
    u = smooth(t0, t0 + dur, t)
    return a * (1 - u) + b * u + V(0, parab(t, t0, dur, arc), 0)


def _pulse(t, t0, t1):
    return smooth(t0, t0 + 0.5, t) * (1 - smooth(t1 - 0.5, t1, t))


def draw_pieces(f, t):
    bk = sqpos("h8")
    # --- white knight: try-short, reset, final leap to f7
    home_n, f7 = sqpos("h6"), sqpos("f7")
    if t < T_TRY1:
        pn, tip_n = home_n, 0.0
    elif t < T_RESET1:
        pn = _glide(t, T_TRY1, 2.2, home_n, f7, 0.85)
        tip_n = (PI / 2) * smooth(T_ROOKCAP1 + 0.3, T_ROOKCAP1 + 1.0, t)
    elif t < T_KNIGHT:
        pn = _glide(t, T_RESET1, 2.0, f7, home_n, 0.3)
        tip_n = (PI / 2) * (1 - smooth(T_RESET1, T_RESET1 + 1.2, t))
    else:
        pn = _glide(t, T_KNIGHT, 2.4, home_n, f7, 1.0)
        tip_n = 0.0
    u_n = smooth(T_KNIGHT, T_KNIGHT + 2.4, t) if t >= T_KNIGHT else 0.0
    yaw_n = face_to(pn, bk)
    TOY.build(f.b, "knight", pn, SILVER, yaw=yaw_n, tip=tip_n, tip_dir=yaw_n,
              spin=0.5 * math.sin(u_n * PI), scale=PSCALE)
    # --- white queen: try-short on g8, reset, final sacrifice on g8
    home_q, g8 = sqpos("d5"), sqpos("g8")
    if t < T_TRY2:
        pq, tip_q = home_q, 0.0
    elif t < T_RESET2:
        pq = _glide(t, T_TRY2, 1.6, home_q, g8, 0.2)
        tip_q = (PI / 2) * smooth(T_ROOKCAP2 + 0.3, T_ROOKCAP2 + 1.0, t)
    elif t < T_QUEEN:
        pq = _glide(t, T_RESET2, 2.2, g8, home_q, 0.2)
        tip_q = (PI / 2) * (1 - smooth(T_RESET2, T_RESET2 + 1.2, t))
    else:
        pq = _glide(t, T_QUEEN, 1.7, home_q, g8, 0.25)
        tip_q = (PI / 2) * smooth(T_ROOKCAP + 0.95, T_ROOKCAP + 1.75, t)
    TOY.build(f.b, "queen", pq, PWHITE, yaw=face_to(pq, bk), tip=tip_q, tip_dir=face_to(pq, bk), scale=PSCALE)
    # --- black rook: captures on f7 (try1), g8 (try2 + finale)
    home_r, f8, f7s, g8s = sqpos("f8"), sqpos("f8"), sqpos("f7"), sqpos("g8")
    if t < T_ROOKCAP1:
        pr = home_r
    elif t < T_RESET1:
        pr = _glide(t, T_ROOKCAP1, 0.9, f8, f7s)
    elif t < T_ROOKCAP2:
        pr = _glide(t, T_RESET1, 2.0, f7s, f8)
    elif t < T_RESET2:
        pr = _glide(t, T_ROOKCAP2, 0.9, f8, g8s)
    elif t < T_ROOKCAP:
        pr = _glide(t, T_RESET2, 2.2, g8s, f8)
    else:
        pr = _glide(t, T_ROOKCAP, 1.0, f8, g8s)
    TOY.build(f.b, "rook", pr, PBLACK, yaw=0.3, scale=PSCALE)
    # --- static pieces
    TOY.build(f.b, "king", sqpos("g1"), PWHITE, yaw=PI, scale=PSCALE)
    shake = smooth(T_MATED, T_MATED + 0.2, t) * (1 - smooth(T_MATED + 1.2, T_MATED + 3.2, t))
    bk_shake = bk + V(0.012 * math.sin(t * 43), 0, 0.012 * math.cos(t * 37)) * shake
    TOY.build(f.b, "king", bk_shake, PBLACK, yaw=0.12 * math.sin(t * 29) * shake, scale=PSCALE)
    TOY.build(f.b, "pawn", sqpos("g7"), PBLACK, yaw=0.2, scale=PSCALE)
    TOY.build(f.b, "pawn", sqpos("h7"), PBLACK, yaw=-0.15, scale=PSCALE)
    # black king's purple eyes (front, facing Lila/+z); they dim at mate
    eyes = (0.9 + 0.1 * math.sin(t * 2.2)) * (1 - 0.85 * smooth(T_MATED, T_MATED + 0.8, t))
    for sx in (-1, 1):
        f.add(ball(0.055, 0.07 * (0.25 + 0.75 * eyes), 0.04),
              T(*(bk_shake + V(0.13 * sx, 1.22, 0.30))), "#b46bff", CHAR, -1, 2.2 * eyes)
    # --- trophies: captured knight/queen slide to Harold's west edge on each reset
    if t > T_ROOKCAP1 + 0.9:
        spot = V(-4.0, TOP, TABLE_Z - 0.2)
        pp = _glide(t, T_RESET1, 1.9, f7, spot, 0.15) if t >= T_RESET1 else f7
        TOY.build(f.b, "knight", pp, SILVER, yaw=0.6, tip=PI / 2 * 0.9, tip_dir=0.6, scale=PSCALE)
    if t > T_ROOKCAP2 + 1.0:
        spot = V(-4.0, TOP, TABLE_Z - 1.5)
        pp = _glide(t, T_RESET2, 2.0, g8s, spot, 0.15) if t >= T_RESET2 else g8s
        TOY.build(f.b, "queen", pp, PWHITE, yaw=0.4, tip=PI / 2 * 0.9, tip_dir=0.4, scale=PSCALE)


def draw_clock(f, t):
    C = V(4.85, 1.98, TABLE_Z + 2.6)
    yaw = 0.62
    f.add(box(1.9, 1.45, 0.85), T(4.85, 0.75, TABLE_Z + 2.6), "#6a6f78")
    f.add(box(2.05, 0.14, 1.0), T(4.85, 1.52, TABLE_Z + 2.6), "#8a8f98")
    root = T(*C) @ Ry(yaw)
    f.add(box(1.55, 0.72, 0.34), root, "#3a2a1a")
    f.add(box(0.22, 0.16, 0.2), root @ T(-0.42, 0.44, 0), "#8a8f98")
    f.add(box(0.22, 0.16, 0.2), root @ T(0.42, 0.44, 0), "#8a8f98")
    xdir = V(math.cos(yaw), 0, -math.sin(yaw))
    nrm = V(math.sin(yaw), 0, math.cos(yaw))
    frozen = min(t, T_MATED)
    for k, (off, ang) in enumerate(((-0.39, frozen * 0.55 + 0.8), (0.39, -frozen * 2.4))):
        ctr = C + xdir * off + nrm * 0.19
        f.add(cyl(0.27, 0.05, 18), T(*ctr) @ Ry(yaw) @ Rx(PI / 2), "#f4ecd9")
        d = xdir * math.sin(ang) + V(0, math.cos(ang), 0)
        tube(f, ctr + nrm * 0.04, ctr + nrm * 0.04 + d * 0.21, 0.028, "#1c1c26" if k else "#b02a2e")
        f.add(ball(0.045), T(*(ctr + nrm * 0.05)), "#3a2a1a")


def draw_lamps(f, t):
    u = lamp_u(t)
    for sx in (-1, 1):
        base = V(sx * 5.4, 0, TABLE_Z + 0.4)
        tube(f, base, base + V(0, 4.3, 0), 0.09, "#2c2f36")
        tube(f, base + V(0, 4.3, 0), V(sx * 4.0, 4.55, TABLE_Z + 0.4), 0.07, "#2c2f36")
        bp = V(sx * 4.0, 4.38, TABLE_Z + 0.4)
        f.add(cone(0.42, 0.34, 12), T(*(bp + V(0, 0.28, 0))), "#274435")
        f.add(ball(0.17), T(*bp), "#ffe9a8", CHAR, -1, 0.15 + 2.4 * u)
        if u > 0.03:
            f.light(bp, (1.0, 0.82, 0.55), 17 * u)


def draw_table(f, t):
    f.add(box(3.4, 1.42, 3.4), T(0, 0.71, TABLE_Z), "#6a6f78")
    f.add(box(8.6, 0.22, 8.6), T(0, 1.51, TABLE_Z), "#8a8f98")
    f.add(box(7.9, 0.14, 7.9), T(0, 1.69, TABLE_Z), "#4a2e1a")
    for fi in range(8):
        for rk in range(8):
            col = "#dec48e" if (fi + rk) % 2 else "#77502e"
            f.add(box(SQB - 0.035, 0.06, SQB - 0.035),
                  T((fi - 3.5) * SQB, 1.79, TABLE_Z + (3.5 - rk) * SQB), col)
    draw_pieces(f, t)
    draw_clock(f, t)
    draw_lamps(f, t)


def draw_decor_table(f, x, z):
    f.add(box(2.6, 1.42, 2.6), T(x, 0.71, z), "#6a6f78")
    f.add(box(6.4, 0.2, 6.4), T(x, 1.5, z), "#8a8f98")
    f.add(box(5.6, 0.12, 5.6), T(x, 1.66, z), "#4a2e1a")
    for fi in range(4):
        for rk in range(4):
            col = "#e8d5a8" if (fi + rk) % 2 else "#77502e"
            f.add(box(1.38, 0.06, 1.38), T(x + (fi - 1.5) * 1.4, 1.75, z + (1.5 - rk) * 1.4), col)
    TOY.build(f.b, "pawn", V(x - 1.2, 1.78, z - 1.4), PWHITE, yaw=PI, scale=0.24)
    TOY.build(f.b, "pawn", V(x + 0.4, 1.78, z - 2.0), PBLACK, yaw=0, scale=0.24)
    TOY.build(f.b, "rook", V(x + 1.6, 1.78, z + 1.2), PWHITE, yaw=PI + 0.4, scale=0.24)
    TOY.build(f.b, "knight", V(x - 0.6, 1.78, z + 1.8), PBLACK, yaw=0.5, scale=0.24)


def lila_arm(t):
    up = max(_pulse(t, T_TRY1, T_ROOKCAP1 + 0.8), _pulse(t, T_TRY2, T_ROOKCAP2 + 0.8),
             _pulse(t, T_QUEEN, T_ROOKCAP + 1.6), _pulse(t, T_KNIGHT, T_MATED + 0.6),
             _pulse(t, T_GRANDPA, T_GRANDPA + 3.2))
    return (0.55 + 0.75 * up, 0.18 + 0.15 * up)


def harold_arm(t):
    up = max(_pulse(t, T_ROOKCAP1, T_ROOKCAP1 + 1.4), _pulse(t, T_ROOKCAP2, T_ROOKCAP2 + 1.4),
             _pulse(t, T_ROOKCAP, T_ROOKCAP + 1.8))
    return (0.38 + 0.55 * up, 0.30)


def reset_face(t):
    if (T_RESET1 - 0.3 <= t < T_RESET1 + 1.6) or (T_RESET2 - 0.3 <= t < T_RESET2 + 1.6):
        return "wow"
    return "content"


def add_card(f, t, t0, text, icon, black):
    age = t - t0
    if 0 <= age < 2.3:
        f.overlays.append(("card", text, age, icon, black))


def add_flash(f, t, t0, amp):
    age = t - t0
    if 0 <= age < 1.2:
        f.overlays.append(("flash", (1.0, 0.98, 0.92), amp * math.exp(-age * 3.2)))


def walker(f, t, ch, keys, seed=0.0, face="smile"):
    pos = klin(t, keys)
    yaw = path_yaw(t, keys, PI)
    wp, phase, amp = walk_dyn(keys, t, seed=seed * 2.7)
    return kid(f, t, ch, pos, yaw, face=face, talk=False,
               arm_l=wp["arm_l"], arm_r=wp["arm_r"], leg_l=wp["leg_l"], leg_r=wp["leg_r"],
               bob=wp["bob"], lean=0.06,
               head=(0.03 + 0.03 * math.sin(2 * phase) * amp, 0.1 * math.sin(t * 0.7 + seed), 0.04 * math.sin(phase) * amp))


def decor_players(f, t):
    if t >= T_LAMPS:
        return
    kid(f, t, BG1, V(-11.8, 0, TABLE_Z + 3.9), PI, face="content", talk=False,
        arm_r=(0.7, 0.15), head=(0.3, 0, 0), lean=0.08)
    kid(f, t, BG2, V(-10.2, 0, TABLE_Z - 3.9), 0.15, face="content", talk=False,
        arm_l=(0.7, 0.15), head=(0.3, 0, 0), lean=0.08)
    kid(f, t, BG2, V(11.9, 0, TABLE_Z + 3.9), PI - 0.2, face="smile", talk=False,
        arm_r=(0.5, 0.2), head=(0.25, 0, 0), lean=0.06)


def s_open(t):
    cam = cam_at(t, [(0.0, (1.5, 6.5, 26.0)), (T_SIT, (1.0, 5.0, 22.0))],
                 [(0.0, (0, 2.2, TABLE_Z)), (T_SIT, (0, 2.4, TABLE_Z + 1))],
                 54, shake=0.010)
    f = park_frame(t, cam)
    draw_table(f, t)
    draw_decor_table(f, -11, TABLE_Z)
    draw_decor_table(f, 11, TABLE_Z)
    decor_players(f, t)
    keys = [(0.0, V(4.8, 0, 17.0)), (T_HAROLD, V(3.2, 0, 12.0)), (T_SIT, LILA_POS)]
    pos = klin(t, keys)
    wp, ph, amp = walk_dyn(keys, t)
    byaw = path_yaw(t, keys, PI)
    li = kid(f, t, LILA, pos, byaw, face="content", talk=talking("lila", t),
             arm_l=(wp["arm_l"][0] + 0.12, 0.15), arm_r=(wp["arm_r"][0] + 0.15, 0.15),
             leg_l=wp["leg_l"], leg_r=wp["leg_r"], bob=wp["bob"],
             lean=0.05, head=(0.10 + 0.03 * math.sin(2 * ph) * amp, look_local(pos, byaw, HAROLD_POS, 0.55), 0.04 * math.sin(ph) * amp))
    hv = kid(f, t, HAROLD, HAROLD_POS, face_to(HAROLD_POS, LILA_POS), face="deadpan", talk=False,
             arm_l=harold_arm(t), arm_r=(0.38, 0.30), head=(0.30, 0.04 * math.sin(t * 0.4), 0), lean=0.04)
    walker(f, t, BG1, [(0.0, V(-14, 0, -7.0)), (8.0, V(-6, 0, -8.0)), (19.3, V(6, 0, -8.5))], seed=1.3)
    walker(f, t, BG2, [(0.0, V(13, 0, -8.0)), (10.0, V(5, 0, -7.5)), (19.3, V(-3, 0, -7.0))], seed=4.1, face="content")
    fog_bank(f, t, fog_amt(t) * 0.7, seed=5)
    f.focus(hv["head"], 3.4)
    if t < TITLE_END:
        f.overlays.append(("title", t))
    return f


def s_talk(t):
    cam = cam_at(t, [(T_SIT, (-5.5, 4.6, TABLE_Z + 15.5)), (T_TRY1, (-4.8, 4.0, TABLE_Z + 13.5))],
                 [(T_SIT, (0.2, 2.1, TABLE_Z)), (T_TRY1, (0, 2.0, TABLE_Z))], 54, shake=0.010)
    f = park_frame(t, cam)
    draw_table(f, t)
    draw_decor_table(f, -11, TABLE_Z)
    draw_decor_table(f, 11, TABLE_Z)
    li = kid(f, t, LILA, LILA_POS, face_to(LILA_POS, HAROLD_POS),
             face=reset_face(t), talk=talking("lila", t),
             arm_r=lila_arm(t), arm_l=(0.30, 0.25), head=(0.34, 0.06 * math.sin(t * 0.8), 0), lean=0.10)
    hv = kid(f, t, HAROLD, HAROLD_POS, face_to(HAROLD_POS, LILA_POS),
             face="deadpan" if not talking("harold", t) else "content", talk=talking("harold", t),
             arm_l=harold_arm(t), arm_r=(0.38, 0.30),
             head=(0.28 + 0.10 * _pulse(t, T_CLOCK, T_TRY1), 0.05 * math.sin(t * 0.5), 0), lean=0.06)
    fog_bank(f, t, fog_amt(t) * 0.8, seed=9)
    warm = smooth(T_GRANDPA - 6, T_GRANDPA + 1, t)
    if warm > 0.02:
        f.light(V(0, 4.6, TABLE_Z + 3.5), (1.0, 0.8, 0.5), 14 * warm)
    f.focus(li["head"], 3.2)
    return f


def s_loop(t):
    cam = cam_at(t, [(T_TRY1, (-6.8, 4.4, TABLE_Z + 7.0)), (T_LAMPS, (-5.8, 3.8, TABLE_Z + 6.0)),
                     (T_HINT, (-4.9, 3.3, TABLE_Z + 5.2))],
                 [(T_TRY1, (0, 1.9, TABLE_Z)), (T_HINT, (0.3, 1.9, TABLE_Z))], 52, shake=0.011)
    f = park_frame(t, cam)
    draw_table(f, t)
    draw_decor_table(f, -11, TABLE_Z)
    draw_decor_table(f, 11, TABLE_Z)
    li = kid(f, t, LILA, LILA_POS, face_to(LILA_POS, HAROLD_POS),
             face=reset_face(t), talk=talking("lila", t),
             arm_r=lila_arm(t), arm_l=(0.30, 0.25),
             head=(0.34 + 0.10 * smooth(T_MEMORY, T_LAMPS, t), 0.06 * math.sin(t * 0.8), 0.03 * math.sin(t * 1.3)), lean=0.11)
    hv = kid(f, t, HAROLD, HAROLD_POS, face_to(HAROLD_POS, LILA_POS),
             face="deadpan" if not talking("harold", t) else "content", talk=talking("harold", t),
             arm_l=harold_arm(t), arm_r=(0.38, 0.30), head=(0.28, 0.05 * math.sin(t * 0.5), 0), lean=0.06)
    # the park empties as the loop tightens
    ex = smooth(T_LAMPS - 4, T_LAMPS + 6, t)
    kid(f, t, BG1, V(-11.8, 0, TABLE_Z + 3.9 - 9 * ex), PI - 0.5 * ex, face="content", talk=False,
        arm_r=(0.6, 0.15), head=(0.25, 0, 0), lean=0.10)
    kid(f, t, BG2, V(11.9, 0, TABLE_Z + 3.9 - 9 * ex), PI - 0.4 * ex, face="smile", talk=False,
        arm_l=(0.6, 0.15), head=(0.25, 0, 0), lean=0.10)
    add_card(f, t, T_TRY1, "Nf7?!", "horse", False)
    add_card(f, t, T_ROOKCAP1, "Rxf7", "rook", True)
    add_card(f, t, T_TRY2, "Qg8?!", "queen", False)
    add_card(f, t, T_ROOKCAP2, "Rxg8", "rook", True)
    add_flash(f, t, T_RESET1, 0.50)
    add_flash(f, t, T_RESET2, 0.45)
    fog_bank(f, t, fog_amt(t), seed=13)
    f.focus(sqpos("h8"), 3.6)
    return f


def s_hint(t):
    cam = cam_at(t, [(T_HINT, (-5.2, 3.4, TABLE_Z + 6.8)), (T_QUEEN, (-4.2, 2.9, TABLE_Z + 5.6))],
                 [(T_HINT, (2.4, 1.9, TABLE_Z - 2.2)), (T_QUEEN, sqpos("g8"))], 50, shake=0.010)
    f = park_frame(t, cam)
    draw_table(f, t)
    li = kid(f, t, LILA, LILA_POS, face_to(LILA_POS, HAROLD_POS),
             face="content", talk=talking("lila", t),
             arm_r=lila_arm(t), arm_l=(0.30, 0.25), head=(0.36, 0, 0), lean=0.12)
    hv = kid(f, t, HAROLD, HAROLD_POS, face_to(HAROLD_POS, LILA_POS),
             face="content" if talking("harold", t) else "deadpan", talk=talking("harold", t),
             arm_l=harold_arm(t), arm_r=(0.55, 0.22), head=(0.30, 0, 0), lean=0.08)
    warm = smooth(T_GRANDPA - 1.5, T_GRANDPA + 1.5, t)
    if warm > 0.02:
        f.light(V(0, 4.8, TABLE_Z + 3.0), (1.0, 0.8, 0.5), 16 * warm)
    fog_bank(f, t, fog_amt(t) * 0.85, seed=17)
    f.focus(sqpos("h8"), 2.8)
    return f


def s_mate(t):
    cam = cam_at(t, [(T_QUEEN, (5.4, 7.4, TABLE_Z + 8.6)), (T_MATED, (4.4, 6.2, TABLE_Z + 7.4)),
                     (T_FREE, (5.8, 4.6, TABLE_Z + 8.0))],
                 [(T_QUEEN, (0.8, 1.9, TABLE_Z - 0.8)), (T_MATED, (1.6, 1.9, TABLE_Z - 1.4)),
                  (T_FREE, (0, 2.0, TABLE_Z))], 54, shake=0.011)
    cam = quake(cam, t, T_ROOKCAP + 1.0, 0.16, 0.45)
    cam = quake(cam, t, T_MATED, 0.24, 0.55)
    f = park_frame(t, cam)
    draw_table(f, t)
    li = kid(f, t, LILA, LILA_POS, face_to(LILA_POS, HAROLD_POS),
             face="content", talk=talking("lila", t),
             arm_r=lila_arm(t), arm_l=(0.35, 0.25), head=(0.36, 0, 0), lean=0.12)
    hv = kid(f, t, HAROLD, HAROLD_POS, face_to(HAROLD_POS, LILA_POS),
             face="content" if talking("harold", t) else "deadpan", talk=talking("harold", t),
             arm_l=harold_arm(t), arm_r=(0.38, 0.30), head=(0.32, 0, 0), lean=0.07)
    add_card(f, t, T_QUEEN, "Qg8+", "queen", False)
    add_card(f, t, T_ROOKCAP, "Rxg8", "rook", True)
    add_card(f, t, T_KNIGHT, "Nf7# !!", "horse", False)
    add_flash(f, t, T_MATED, 0.65)
    if t >= T_MATED:
        f.light(sqpos("h8") + V(0, 3.2, 2.2), (1.0, 0.9, 0.65), 20 * (1 - smooth(T_MATED + 1.5, T_FREE, t) * 0.6))
    fog_bank(f, t, fog_amt(t) * 0.8, seed=21)
    f.focus(sqpos("f7"), 2.8)
    return f


def s_free(t):
    cam = cam_at(t, [(T_FREE, (-12.0, 5.0, TABLE_Z + 15.0)), (T_HOME, (-11.5, 4.6, TABLE_Z + 14.5)),
                     (DUR, (-11.0, 4.4, TABLE_Z + 15.0))],
                 [(T_FREE, (0, 2.0, TABLE_Z)), (T_HOME, (1.0, 1.9, TABLE_Z - 1)),
                  (T_PHONE, (-1.8, 2.0, TABLE_Z + 5.5)), (DUR, (-2.8, 2.0, TABLE_Z + 7.5))], 52, shake=0.009)
    f = park_frame(t, cam)
    draw_table(f, t)
    draw_decor_table(f, -11, TABLE_Z)
    draw_decor_table(f, 11, TABLE_Z)
    # Harold walks away north-east into the light
    hkeys = [(T_FREE, HAROLD_POS), (T_HOME, V(3.4, 0, TABLE_Z - 6.0)),
             (T_PHONE, V(7.0, 0, -5.5)), (DUR, V(10.0, 0, -8.5))]
    hpos = klin(t, hkeys)
    wp, ph, amp = walk_dyn(hkeys, t)
    hyaw = path_yaw(t, hkeys, 0.5)
    hv = kid(f, t, HAROLD, hpos, hyaw,
             face="content", talk=talking("harold", t),
             arm_l=(wp["arm_l"][0] * 0.6, 0.12), arm_r=(wp["arm_r"][0] * 0.6, 0.12),
             leg_l=wp["leg_l"], leg_r=wp["leg_r"], bob=wp["bob"],
             head=(-0.05 + 0.03 * math.sin(2 * ph) * amp, look_local(hpos, hyaw, LILA_POS, 0.85), 0.03 * math.sin(ph) * amp), lean=0.03)
    # Lila: stands watching, then walks south with her phone
    lkeys = [(T_FREE, LILA_POS), (T_HOME, LILA_POS), (T_PHONE, V(-2.0, 0, TABLE_Z + 6.8)),
             (DUR, V(-3.2, 0, TABLE_Z + 8.4))]
    lpos = klin(t, lkeys)
    walk_amt = smooth(T_HOME, T_HOME + 1.0, t)
    wp2, ph2, amp2 = walk_dyn(lkeys, t)
    phone_up = smooth(T_HOME, T_HOME + 1.5, t)
    li = kid(f, t, LILA, lpos, path_yaw(t, lkeys, PI),
             face="content", talk=talking("lila", t),
             arm_l=(wp2["arm_l"][0] * walk_amt + 0.15, 0.15),
             arm_r=(0.35 + 0.55 * phone_up + wp2["arm_r"][0] * walk_amt * (1 - phone_up), 0.15),
             leg_l=wp2["leg_l"] * walk_amt, leg_r=wp2["leg_r"] * walk_amt, bob=wp2["bob"] * walk_amt,
             head=(0.12 + 0.28 * smooth(T_PHONE - 0.5, T_PHONE + 0.5, t) + 0.03 * math.sin(2 * ph2) * amp2, 0, 0), lean=0.04)
    if t >= T_HOME:
        hm = li["hand_m"][1]
        f.add(box(0.34, 0.62, 0.07), hm @ T(0, -0.18, 0.10) @ Rx(0.5), "#10131c")
        emis = 1.6 if t >= T_PHONE else 0.35
        f.add(box(0.28, 0.52, 0.02), hm @ T(0, -0.16, 0.16) @ Rx(0.5), "#9fd8ff", CHAR, -1, emis)
        if t >= T_PHONE:
            f.light(np.asarray(li["head"], float) + V(0.4, 0.5, 1.2), (0.62, 0.78, 1.0), 7)
    fog_bank(f, t, fog_amt(t) * 0.8, seed=25)
    if t >= T_ENDMSG:
        f.overlays.append(("phone", t - T_ENDMSG, "H. Vale", "YOUR MOVE."))
    if t >= T_ENDCARD:
        f.overlays.append(("endcard", t - T_ENDCARD))
    f.focus(li["head"], 4.0)
    return f


SHOTS = [
    (0.0, s_open), (T_SIT, s_talk), (T_TRY1, s_loop), (T_HINT, s_hint),
    (T_QUEEN, s_mate), (T_FREE, s_free),
]


def frame(t):
    func = SHOTS[0][1]
    for start, fn in SHOTS:
        if t >= start - 1e-6:
            func = fn
    f = func(t)
    s = get_set(f.set)
    geom = concat(s.geom(), f.b.arrays())
    return geom, s.lights + f.lights, f.cam, f.env, f.sprites, f.overlays
