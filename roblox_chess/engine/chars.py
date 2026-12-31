"""R6 avatars, the alien, the robot, the dog and the crown. Units are studs; everything faces +z at yaw 0."""
import math
import random
from functools import lru_cache

import numpy as np

from engine import (CHAR, NOSHADOW, NOAO, TEXTURED, NOISE, UNLIT, STUD, TWOSIDED, TEX, T, Rx, Ry, Rz, S, apply, lin,
                    box, rbox, cyl, cone, ball, quad, star, clamp, _mesh)

PI = math.pi


def crown(add, M, k=1.0):
    """Gold crown with five points; M sits at the bottom of the band."""
    M = M @ S(k)
    gold, dark = "#ffc928", "#d99a10"
    add(cyl(0.66, 0.34, 20), M @ T(0, 0.17, 0), gold, emis=0.12)
    add(cyl(0.69, 0.09, 20), M @ T(0, 0.05, 0), dark, emis=0.08)
    for i in range(5):
        a = i / 5 * 2 * PI
        x, z = 0.54 * math.sin(a), 0.54 * math.cos(a)
        add(cone(0.22, 0.52, 8), M @ T(x, 0.58, z), gold, emis=0.12)
        add(ball(0.1), M @ T(x, 0.88, z), "#fff1b0", emis=0.25)
    add(ball(0.14, 0.17, 0.09), M @ T(0, 0.19, 0.67), "#e8304a", emis=0.3)
    for s in (-1, 1):
        add(ball(0.09), M @ T(0.6 * s, 0.19, 0.32), "#3fb8ff", emis=0.3)


def mixc(a, b, u):
    return lin(a) * (1 - u) + lin(b) * u


@lru_cache(maxsize=None)
def _smooth_cyl(r, h, e, seg=36):
    """Cylinder with rounded top/bottom rims and smooth normals everywhere (no sharp edges)."""
    hh = h / 2
    rings = [(0.0, -hh, 0.0, -1.0), (r - e, -hh, 0.0, -1.0)]
    for deg in (-60, -30, 0):
        t = math.radians(deg)
        rings.append((r - e + e * math.cos(t), -hh + e + e * math.sin(t), math.cos(t), math.sin(t)))
    rings.append((r, hh - e, 1.0, 0.0))
    for deg in (30, 60, 90):
        t = math.radians(deg)
        rings.append((r - e + e * math.cos(t), hh - e + e * math.sin(t), math.cos(t), math.sin(t)))
    rings.append((0.0, hh, 0.0, 1.0))
    P, N = [], []
    def pt(ring, i):
        rad, y, nr, ny = ring
        a = 2 * math.pi * i / seg
        return (rad * math.sin(a), y, rad * math.cos(a)), (nr * math.sin(a), ny, nr * math.cos(a))
    for j in range(len(rings) - 1):
        for i in range(seg):
            q = [pt(rings[j], i), pt(rings[j], i + 1), pt(rings[j + 1], i + 1), pt(rings[j + 1], i)]
            for tri in ((0, 1, 2), (0, 2, 3)):
                tri_pts = [q[k] for k in tri]
                v1 = np.array(tri_pts[1][0]) - np.array(tri_pts[0][0])
                v2 = np.array(tri_pts[2][0]) - np.array(tri_pts[0][0])
                if np.linalg.norm(np.cross(v1, v2)) < 1e-9:
                    continue
                P.append([p for p, _ in tri_pts]); N.append([n for _, n in tri_pts])
    return _mesh(P, N)


@lru_cache(maxsize=None)
def _cyl_face(r, h, span):
    """Face decal wrapped on a cylinder front (angle span, centred on +z), UVs sliced across strips."""
    P, N, U = [], [], []
    n, y0, y1 = 12, -h / 2, h / 2
    for i in range(n):
        a0 = -span / 2 + span * i / n
        a1 = -span / 2 + span * (i + 1) / n
        u0, u1 = i / n, (i + 1) / n
        pts = [(r * math.sin(a0), y0, r * math.cos(a0)), (r * math.sin(a1), y0, r * math.cos(a1)),
               (r * math.sin(a1), y1, r * math.cos(a1)), (r * math.sin(a0), y1, r * math.cos(a0))]
        ns = [(math.sin(a0), 0, math.cos(a0)), (math.sin(a1), 0, math.cos(a1)),
              (math.sin(a1), 0, math.cos(a1)), (math.sin(a0), 0, math.cos(a0))]
        uv = [(u0, 1), (u1, 1), (u1, 0), (u0, 0)]
        for tri in ((0, 1, 2), (0, 2, 3)):
            P.append([pts[j] for j in tri]); N.append([ns[j] for j in tri]); U.append([uv[j] for j in tri])
    return _mesh(P, N, U)


@lru_cache(maxsize=None)
def _oval_ring(rx, ry, line, depth, dent=0.0, ang=0.85, wid=0.95, seg=56):
    """Flat oval outline ring in the XY plane (for the Version 3 stickman bean head).
    dent = kidney-bean dimple depth (fraction) centred at angle `ang`, width `wid` rad."""
    P, N = [], []
    hz = depth / 2
    def pt(a, rr_x, rr_y, z):
        d = (a - ang + PI) % (2 * PI) - PI
        u = 1.0 - dent * math.exp(-(d / wid) ** 2)
        return (rr_x * u * math.cos(a), rr_y * u * math.sin(a), z)
    def quad(p1, p2, p3, p4, n):
        for tri in ((p1, p2, p3), (p1, p3, p4)):
            P.append(list(tri)); N.append([n] * 3)
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        am = (a0 + a1) / 2
        n_out = (math.cos(am), math.sin(am), 0)
        n_in = (-math.cos(am), -math.sin(am), 0)
        o0f, o1f = pt(a0, rx, ry, hz), pt(a1, rx, ry, hz)
        i0f, i1f = pt(a0, rx - line, ry - line, hz), pt(a1, rx - line, ry - line, hz)
        o0b, o1b = pt(a0, rx, ry, -hz), pt(a1, rx, ry, -hz)
        i0b, i1b = pt(a0, rx - line, ry - line, -hz), pt(a1, rx - line, ry - line, -hz)
        quad(i0f, i1f, o1f, o0f, (0, 0, 1))       # front
        quad(o0b, o1b, i1b, i0b, (0, 0, -1))      # back
        quad(o0b, o1b, o1f, o0f, n_out)           # outer wall
        quad(i1b, i0b, i0f, i1f, n_in)            # inner wall
    return _mesh(P, N)


@lru_cache(maxsize=None)
def _bean_fill(rx, ry, depth, dent=0.17, ang=0.85, wid=0.95, seg=56):
    """Flat filled bean (kidney) disc matching _oval_ring's inner edge: fan faces + thin wall."""
    P, N = [], []
    hz = depth / 2
    def pt(a, z):
        d = (a - ang + PI) % (2 * PI) - PI
        u = 1.0 - dent * math.exp(-(d / wid) ** 2)
        return (rx * u * math.cos(a), ry * u * math.sin(a), z)
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        p0f, p1f = pt(a0, hz), pt(a1, hz)
        p0b, p1b = pt(a0, -hz), pt(a1, -hz)
        cf, cb = (0, 0, hz), (0, 0, -hz)
        P.append([cf, p0f, p1f]); N.append([(0, 0, 1)] * 3)
        P.append([cb, p1b, p0b]); N.append([(0, 0, -1)] * 3)
        pm = pt((a0 + a1) / 2, 0)
        n = np.array([pm[0] / max(rx, 1e-6), pm[1] / max(ry, 1e-6), 0])
        n = tuple(n / np.linalg.norm(n))
        for tri in ((p0b, p1b, p1f), (p0b, p1f, p0f)):
            P.append(list(tri)); N.append([n] * 3)
    return _mesh(P, N)


@lru_cache(maxsize=None)
def _flat_poly(pts, depth):
    """Flat extruded 2D polygon in the XY plane (paper-cutout shapes: crown, heart...).
    Fan-triangulated from the centroid, so pts should be simple and star-shaped."""
    P, N = [], []
    hz = depth / 2
    cx = sum(q[0] for q in pts) / len(pts)
    cy = sum(q[1] for q in pts) / len(pts)
    cf, cb = (cx, cy, hz), (cx, cy, -hz)
    n = len(pts)
    for i in range(n):
        x0, y0 = pts[i]
        x1, y1 = pts[(i + 1) % n]
        p0f, p1f = (x0, y0, hz), (x1, y1, hz)
        p0b, p1b = (x0, y0, -hz), (x1, y1, -hz)
        P.append([cf, p0f, p1f]); N.append([(0, 0, 1)] * 3)
        P.append([cb, p1b, p0b]); N.append([(0, 0, -1)] * 3)
        ex, ey = (x0 + x1) / 2 - cx, (y0 + y1) / 2 - cy
        L = max(math.hypot(ex, ey), 1e-6)
        nn = (ex / L, ey / L, 0)
        for tri in ((p0b, p1b, p1f), (p0b, p1f, p0f)):
            P.append(list(tri)); N.append([nn] * 3)
    return _mesh(P, N)


@lru_cache(maxsize=None)
def _super_pts(rx, ry, n=3.0, seg=22):
    """Rounded-rectangle (superellipse) outline points: the Ricks Clips capsule torso/shirts."""
    pts = []
    for i in range(seg):
        t = 2 * PI * i / seg
        ct, st = math.cos(t), math.sin(t)
        pts.append((rx * math.copysign(abs(ct) ** (2 / n), ct), ry * math.copysign(abs(st) ** (2 / n), st)))
    return tuple(pts)


class Char:
    def __init__(self, skin, shirt, pants, shoes="#22242c", hair="#5a3a22", style="short", scale=1.0, extras=(),
                 shorts=False, sleeve=None, hair2="#a8662e", bulk=1.0, body="classic",
                 head_shape=None, arm_shape=None, hand_shape=None, leg_shape=None,
                 shoulder=1.5, leg_len=1.0, torso_len=1.0, arm_thick=1.0, hand_size=1.0, head_size=1.0):
        self.skin, self.shirt, self.pants, self.shoes = skin, shirt, pants, shoes
        self.hair, self.hair2, self.style, self.scale = hair, hair2, style, scale
        self.extras, self.shorts, self.sleeve = set(extras), shorts, sleeve or shirt
        self.bulk = bulk
        self.body_style = body
        # body-design knobs (None = follow body_style defaults: V2 box limbs + cylinder head, V3 round limbs + wide head)
        self.head_shape, self.arm_shape = head_shape, arm_shape
        self.hand_shape, self.leg_shape = hand_shape, leg_shape
        self.shoulder, self.leg_len, self.torso_len = shoulder, leg_len, torso_len
        self.arm_thick, self.hand_size, self.head_size = arm_thick, hand_size, head_size

    def but(self, **kw):
        """A copy wearing something else: same body, face and colours unless given."""
        d = dict(skin=self.skin, shirt=self.shirt, pants=self.pants, shoes=self.shoes, hair=self.hair,
                 style=self.style, scale=self.scale, extras=tuple(self.extras), shorts=self.shorts,
                 sleeve=None if self.sleeve == self.shirt else self.sleeve, hair2=self.hair2, bulk=self.bulk, body=self.body_style,
                 head_shape=self.head_shape, arm_shape=self.arm_shape, hand_shape=self.hand_shape, leg_shape=self.leg_shape,
                 shoulder=self.shoulder, leg_len=self.leg_len, torso_len=self.torso_len,
                 arm_thick=self.arm_thick, hand_size=self.hand_size, head_size=self.head_size)
        add = kw.pop("add", ())
        d.update(kw)
        d["extras"] = tuple(d["extras"]) + tuple(add)
        return Char(**d)

    # -- very first version (the "3 hearts" town characters), rebuilt with their own proportions --
    def _build_first(self, b, pos=(0, 0, 0), yaw=0.0, *, bob=0.0, lean=0.0, twist=0.0, arm_l=(0.0, 0.07), arm_r=(0.0, 0.07),
                     leg_l=0.0, leg_r=0.0, head=(0.0, 0.0, 0.0), face="smile", talk=False, root=None, squash=1.0):
        """Conforming first-version body: town_short proportions scaled into this scene (F=1.78).

        Shorter than Classic (hip 1.42 vs 2.0), narrower/shorter torso, thin rounded limbs and a
        relatively large rounded head -- not a tall body with a smaller head.
        """
        F = 1.78
        ex = self.extras
        if root is None:
            root = T(*pos) @ Ry(yaw) @ S(self.scale, self.scale * squash, self.scale)
        else:
            root = root @ S(self.scale)
        hips = root @ T(0, 0.80 * F + bob, 0)

        def add(mesh, M, color, mat=CHAR, tex=-1, emis=0.0):
            b.add(mesh, M, color, mat, tex, emis)

        # legs (town proportions: hip height 0.80, shoe bottom at 0)
        for side, pitch in ((-1, leg_l), (1, leg_r)):
            leg = hips @ T(0.19 * F * side, 0, 0) @ Rx(-pitch)
            if "dress" in ex:
                add(rbox(0.27 * F, 0.74 * F, 0.29 * F, 0.07 * F), leg @ T(0, -0.37 * F, 0), self.skin)
            elif self.shorts:
                add(rbox(0.36 * F, 0.44 * F, 0.39 * F, 0.06 * F), leg @ T(0, -0.20 * F, 0), self.pants)
                add(rbox(0.30 * F, 0.42 * F, 0.32 * F, 0.07 * F), leg @ T(0, -0.55 * F, 0), self.skin)
            else:
                add(rbox(0.35 * F, 0.78 * F, 0.38 * F, 0.06 * F), leg @ T(0, -0.38 * F, 0), self.pants)
            add(rbox(0.37 * F, 0.17 * F, 0.47 * F, 0.06 * F), leg @ T(0, -0.715 * F, 0.04 * F), self.shoes)

        torso = hips @ Rx(lean) @ Ry(twist)
        add(rbox(0.82 * F, 0.80 * F, 0.47 * F, 0.09 * F), torso @ T(0, 0.40 * F, 0), self.shirt)
        self._clothes_first(add, torso, F)

        # arms: thin rounded sleeves ending in small smooth cylinder hands
        hands, hand_m = [], []
        for side, (pitch, out) in ((-1, arm_l), (1, arm_r)):
            sh = torso @ T(0.55 * F * side, 0.68 * F, 0) @ Rz(out * side) @ Rx(-pitch)
            add(rbox(0.30 * F, 0.56 * F, 0.32 * F, 0.08 * F), sh @ T(0.02 * F * side, -0.20 * F, 0), self.sleeve)
            add(cyl(0.15 * F, 0.26 * F, 18), sh @ T(0.02 * F * side, -0.58 * F, 0), self.skin)
            hands.append(apply(sh, (0.02 * F * side, -0.62 * F, 0)))
            hand_m.append(sh @ T(0.02 * F * side, -0.62 * F, 0))

        neck = torso @ T(0, 0.81 * F, 0)
        hy, hp, hr = head
        hd = neck @ Ry(hy) @ Rx(hp) @ Rz(hr)
        add(rbox(0.72 * F, 0.68 * F, 0.68 * F, 0.17 * F), hd @ T(0, 0.34 * F, 0), self.skin)  # Version 1 rounded head
        tex = ("talk_" if talk else "face_") + face
        if tex not in TEX:
            tex = "face_" + face
        b.add(quad(0.56 * F, 0.49 * F), hd @ T(0, 0.305 * F, 0.346 * F), lin("#ffffff"),
              CHAR | TEXTURED | NOSHADOW | NOAO, TEX[tex])
        self._hair_first(add, hd, F)
        return {"head": apply(hd, (0, 0.34 * F, 0)), "top": apply(hd, (0, 0.72 * F, 0)), "hands": hands,
                "hand_m": hand_m, "chest": apply(torso, (0, 0.45 * F, 0.26 * F)), "torso": torso, "hd": hd,
                "root": root, "mouth": apply(hd, (0, 0.20 * F, 0.36 * F))}

    def _clothes_first(self, add, torso, F):
        ex = self.extras
        front = 0.245 * F
        if "belt" in ex:
            add(rbox(0.84 * F, 0.12 * F, 0.49 * F, 0.03 * F), torso @ T(0, 0.10 * F, 0), "#2a2224")
            add(box(0.18 * F, 0.12 * F, 0.03 * F), torso @ T(0, 0.10 * F, front + 0.005 * F), "#e8c040")
        if "suit" in ex:
            add(box(0.34 * F, 0.44 * F, 0.02 * F), torso @ T(0, 0.56 * F, front), "#f4f2f8")
            for s in (-1, 1):
                add(box(0.16 * F, 0.52 * F, 0.03 * F), torso @ T(0.20 * F * s, 0.54 * F, front) @ Rz(-0.30 * s), self.shirt)
        if "tie" in ex:
            add(box(0.13 * F, 0.48 * F, 0.03 * F), torso @ T(0, 0.42 * F, front + 0.005 * F), "#d9363a")
            add(box(0.18 * F, 0.12 * F, 0.04 * F), torso @ T(0, 0.68 * F, front + 0.005 * F), "#b02a2e")
            for s in (-1, 1):
                add(box(0.22 * F, 0.10 * F, 0.03 * F), torso @ T(0.17 * F * s, 0.76 * F, front) @ Rz(-0.35 * s), "#ffffff")
        if "star" in ex:
            add(star(0.20 * F, 0.09 * F, 0.03 * F), torso @ T(0.01 * F, 0.50 * F, front + 0.01 * F), "#ffd21f")
        if "stripes" in ex:
            for yy in (0.24, 0.48):
                add(rbox(0.84 * F, 0.09 * F, 0.49 * F, 0.03 * F), torso @ T(0, yy * F, 0), "#f4f4f6")
        if "apron" in ex:
            add(rbox(0.62 * F, 0.72 * F, 0.05 * F, 0.02 * F), torso @ T(0, 0.40 * F, front + 0.01 * F), "#fdf6ea")
            add(box(0.30 * F, 0.18 * F, 0.02 * F), torso @ T(0, 0.18 * F, front + 0.02 * F), "#8a5a30")
            for s_ in (-1, 1):
                add(box(0.08 * F, 0.30 * F, 0.02 * F), torso @ T(0.20 * F * s_, 0.72 * F, front + 0.01 * F), "#fdf6ea")
        if "chain" in ex:
            for s_ in (-1, 1):
                add(box(0.05 * F, 0.49 * F, 0.03 * F), torso @ T(0.15 * F * s_, 0.57 * F, front + 0.01 * F) @ Rz(-0.64 * s_), "#f2c21f")
            add(cyl(0.12 * F, 0.04 * F, 12), torso @ T(0, 0.34 * F, front + 0.02 * F) @ Rx(PI / 2), "#ffd738", emis=0.12)
        if "whistle" in ex:
            for s_ in (-1, 1):
                add(box(0.02 * F, 0.36 * F, 0.016 * F), torso @ T(0.09 * F * s_, 0.66 * F, front + 0.03 * F) @ Rz(0.5 * s_), "#20242e")
            add(box(0.12 * F, 0.07 * F, 0.07 * F), torso @ T(0, 0.49 * F, front + 0.05 * F), "#cfd6dd", emis=0.1)

    def _hair_first(self, add, hd, F):
        st, hc = self.style, self.hair

        def rb(w, h, d, r, x, y, z, col):
            add(rbox(w * F, h * F, d * F, r * F), hd @ T(x * F, y * F, z * F), col)

        handled = True
        if st == "elder":
            rb(0.77, 0.30, 0.20, 0.08, 0, 0.45, -0.30, hc)
            for s in (-1, 1):
                rb(0.12, 0.26, 0.42, 0.05, 0.45 * s, 0.45, -0.08, hc)
        elif st in ("short", "bob", "long", "fringe", "pigtails", "bun", "headphones"):
            long_back = st in ("bob", "long")
            rb(0.77, 0.22, 0.73, 0.09, 0, 0.66, -0.01, hc)
            rb(0.77, 0.72 if long_back else 0.46, 0.18, 0.07, 0, 0.36 if long_back else 0.47, -0.31, hc)
            for s in (-1, 1):
                rb(0.09, 0.30, 0.44, 0.03, 0.362 * s, 0.50, -0.09, hc)
                if long_back:
                    rb(0.13, 0.72, 0.30, 0.05, 0.39 * s, 0.27, -0.12, hc)
            if st == "short":
                rb(0.66, 0.10, 0.10, 0.04, 0, 0.64, 0.31, hc)
            elif st == "bob":
                rb(0.70, 0.14, 0.12, 0.04, 0, 0.62, 0.31, hc)
            elif st == "fringe":
                rb(0.38, 0.17, 0.12, 0.05, -0.17, 0.61, 0.32, hc)
                rb(0.32, 0.13, 0.12, 0.05, 0.17, 0.645, 0.325, hc)
            elif st == "pigtails":
                for s in (-1, 1):
                    add(ball(0.19 * F, 0.23 * F, 0.19 * F), hd @ T(0.52 * F * s, 0.33 * F, -0.08 * F), hc)
            elif st == "bun":
                add(ball(0.23 * F), hd @ T(0, 0.84 * F, -0.14 * F), hc)
            elif st == "headphones":
                rb(0.86, 0.09, 0.14, 0.04, 0, 0.82, 0, "#f04e6a")
                for s in (-1, 1):
                    rb(0.14, 0.30, 0.30, 0.06, 0.42 * s, 0.36, 0, "#2b2b33")
        else:
            handled = False
        if not handled:
            rb(0.77, 0.22, 0.73, 0.09, 0, 0.66, -0.01, hc)
            rb(0.77, 0.46, 0.18, 0.07, 0, 0.47, -0.31, hc)
        if "brows_white" in self.extras:
            for s_ in (-1, 1):
                add(box(0.20 * F, 0.06 * F, 0.03 * F), hd @ T(0.15 * F * s_, 0.52 * F, 0.35 * F) @ Rz(-0.12 * s_), "#f2f2f6")
        if "mustache" in self.extras:
            for s_ in (-1, 1):
                add(box(0.22 * F, 0.09 * F, 0.04 * F), hd @ T(0.11 * F * s_, 0.20 * F, 0.36 * F) @ Rz(-0.28 * s_), "#f2f2f6")
                add(box(0.10 * F, 0.08 * F, 0.04 * F), hd @ T(0.24 * F * s_, 0.16 * F, 0.35 * F) @ Rz(-0.7 * s_), "#f2f2f6")
        if "glasses" in self.extras:
            for s_ in (-1, 1):
                for dx, dy, w, h in ((0, 0.085, 0.20, 0.022), (0, -0.085, 0.20, 0.022), (-0.10, 0, 0.022, 0.19), (0.10, 0, 0.022, 0.19)):
                    add(box(w * F, h * F, 0.02 * F), hd @ T((0.13 * s_ + dx) * F, (0.355 + dy) * F, 0.36 * F), "#17171f")
            add(box(0.06 * F, 0.03 * F, 0.02 * F), hd @ T(0, 0.355 * F, 0.36 * F), "#17171f")

    # -- Version 3: 2D stickman beanhead characters living in the 3D world --
    def _build_stick(self, b, pos=(0, 0, 0), yaw=0.0, *, bob=0.0, lean=0.0, twist=0.0, arm_l=(0.0, 0.07), arm_r=(0.0, 0.07),
                     leg_l=0.0, leg_r=0.0, head=(0.0, 0.0, 0.0), face="smile", talk=False, root=None, hip=2.0, squash=1.0):
        """Flat paper-thin stick figure in the 3D scene: white bean head with a thick black
        oval outline, the head joined straight onto the white torso (no neck gap), thin
        all-black stick arms/legs/hands/shoes. New characters = new suits, hats, hair."""
        INK, WHITE = "#101016", "#ffffff"
        if root is None:
            root = T(*pos) @ Ry(yaw) @ S(self.scale, self.scale * squash, self.scale)
        else:
            root = root @ S(self.scale)
        hips = root @ T(0, hip * self.leg_len * 1.3 + bob, 0)

        def add(mesh, M, color, mat=CHAR, tex=-1, emis=0.0):
            b.add(mesh, M, color, mat, tex, emis)

        # legs: all black sticks, black shoes (white suit legs for the astro outfit)
        limb = "#eef1f6" if "astro" in self.extras else INK
        for side, pitch in ((-1, leg_l), (1, leg_r)):
            leg = hips @ S(1, self.leg_len * 1.3, 1) @ T(0.26 * side, 0, 0) @ Rx(-pitch)
            add(box(0.17, 1.86, 0.09), leg @ T(0, -0.95, 0), limb)
            add(box(0.24, 0.12, 0.10), leg @ T(0, -1.94, 0.06), INK)

        torso = hips @ Rx(lean) @ Ry(twist)
        chest = torso @ S(1, self.torso_len, 1)
        # oval torso (Ricks Clips body, ~1.2x bigger, NOT a square)
        add(_flat_poly(_super_pts(0.76, 1.20, 2.5), 0.09), chest @ T(0, 0.92, -0.02), INK)
        add(_flat_poly(_super_pts(0.70, 1.14, 2.5), 0.11), chest @ T(0, 0.92, 0.02), WHITE)
        self._stick_clothes(add, chest)

        # arms: all black sticks with black dot hands
        hands, hand_m = [], []
        for side, (pitch, out) in ((-1, arm_l), (1, arm_r)):
            sh = chest @ T(0.72 * side, 1.48, 0) @ Rz(out * side) @ Rx(-pitch)
            add(box(0.15, 1.35, 0.09), sh @ T(0, -0.65, 0), limb)
            add(_bean_fill(0.13, 0.13, 0.10, 0.0), sh @ T(0, -1.38, 0), INK)
            hands.append(apply(sh, (0, -1.38, 0)))
            hand_m.append(sh @ T(0, -1.38, 0))

        # head connected straight onto the torso: hd origin is the torso top and the
        # bean head overlaps it, so there is no neck gap.
        neck = torso @ T(0, 2.0 * self.torso_len, 0)
        hy, hp, hr = head
        hd = neck @ Ry(hy) @ Rx(hp) @ Rz(hr)
        hs = self.head_size * 1.2
        HC = hd @ T(0, 0.60, 0.05) @ S(hs, hs, hs)   # head-centre space: bean rx 0.70, ry 0.76, dimple upper-right (x1.2), slightly forward
        add(_oval_ring(0.70, 0.76, 0.13, 0.20, 0.17, 0.85, 0.95), HC, INK)          # black bean outline
        add(_bean_fill(0.57, 0.63, 0.16, 0.17, 0.85, 0.95), HC, WHITE)              # flat white bean head
        tex = ("talk_" if talk else "face_") + face
        if tex not in TEX:
            tex = "face_" + face
        b.add(quad(1.0, 1.18), HC @ T(0, 0, 0.09), lin("#ffffff"), CHAR | TEXTURED | NOSHADOW | NOAO, TEX[tex])
        self._stick_hair(add, HC)
        return {"head": apply(hd, (0, 0.60, 0)), "top": apply(hd, (0, 1.42, 0)), "hands": hands, "hand_m": hand_m,
                "chest": apply(torso, (0, 1.2, 0.15)), "torso": torso, "hd": hd, "root": root,
                "mouth": apply(hd, (0, 0.30, 0.2))}

    def _stick_clothes(self, add, torso):
        """Flat outfit panels on the white torso (torso space: y 0..2, front z ~0.08)."""
        ex = self.extras
        c = self.shirt

        def panel(w, h, x, y, col=None, z=0.10):
            w *= 0.82
            add(_flat_poly(_super_pts(w / 2 + 0.045, h / 2 + 0.045, 3.8), 0.04), torso @ T(x, y, z - 0.015), "#101016")  # bold single outline
            add(_flat_poly(_super_pts(w / 2, h / 2, 3.8), 0.05), torso @ T(x, y, z), c if col is None else col)

        def stubs(col=None, drop=0.0):
            for s_ in (-1, 1):
                M = torso @ T(0.54 * s_, 1.62 - drop, 0.10) @ Rz(-0.35 * s_)
                add(_bean_fill(0.19, 0.16, 0.05, 0.0), M @ T(0, 0, -0.015), "#101016")
                add(_bean_fill(0.15, 0.12, 0.06, 0.0), M, c if col is None else col)

        def dots(col, pts, r=0.07, z=0.13):
            for x_, y_ in pts:
                add(_bean_fill(r, r, 0.06, 0.0), torso @ T(x_, y_, z), col)
        # full-coverage garment: the outfit covers the ENTIRE oval body (no bare white belly)
        if ex & {"tee", "tank", "vest", "jacket", "sweater", "jersey", "denshirt", "camo", "racing",
                 "hoodie", "crop", "dress", "blouse", "sundress", "turtleneck", "sailor", "offshoulder",
                 "cardigan", "hearttee", "polka", "suit", "overalls", "apron", "stripes", "star",
                 "lifecross", "chain", "whistle", "belt", "tie", "bowtie"}:
            gc = self.pants if "denshirt" in ex else c
            add(_flat_poly(_super_pts(0.74, 1.18, 2.5), 0.05), torso @ T(0, 0.92, 0.085), gc)
        if "cape" in ex:
            panel(2.18, 2.6, 0, 0.75, "#c81e3a", z=-0.15)
            panel(1.56, 0.3, 0, 1.95, "#f6f2ea", z=0.06)
            add(cyl(0.13, 0.06, 10), torso @ T(0, 1.68, 0.12) @ Rx(PI / 2), "#ffd738", emis=0.15)
        if "suit" in ex:
            panel(0.52, 1.25, 0, 1.38, "#f4f2f8", z=0.09)       # white shirt front
            for s in (-1, 1):                                                     # coloured lapels
                add(box(0.44, 1.2, 0.05), torso @ T(0.36 * s, 1.36, 0.12) @ Rz(-0.32 * s), self.shirt)
        if "tie" in ex:
            add(box(0.18, 0.95, 0.05), torso @ T(0, 1.22, 0.14), "#d9363a")
            add(box(0.26, 0.20, 0.05), torso @ T(0, 1.78, 0.14), "#b02a2e")
        if "bowtie" in ex:
            add(_flat_poly(((0, 0.11), (-0.36, 0.0), (0, -0.11)), 0.07), torso @ T(0, 1.80, 0.13), "#e0304a")
            add(_flat_poly(((0, -0.11), (0.36, 0.0), (0, 0.11)), 0.07), torso @ T(0, 1.80, 0.13), "#e0304a")
            add(_bean_fill(0.10, 0.10, 0.08, 0.0), torso @ T(0, 1.80, 0.15), "#b81c34")
        if "stripes" in ex:
            for yy in (0.62, 1.28):
                panel(1.42, 0.24, 0, yy, self.shirt, z=0.02)
        if "star" in ex:
            add(star(0.36, 0.16, 0.05), torso @ T(0, 1.18, 0.12), "#ffd21f", emis=0.08)
        if "apron" in ex:
            panel(1.12, 1.45, 0, 0.78, "#fdf6ea", z=0.11)
            for s in (-1, 1):
                add(box(0.16, 0.65, 0.05), torso @ T(0.44 * s, 1.72, 0.11), "#fdf6ea")
            panel(0.62, 0.42, 0, 0.45, "#8a5a30", z=0.14)
        if "overalls" in ex:
            panel(1.08, 1.05, 0, 0.55, self.pants, z=0.11)
            for s in (-1, 1):
                add(box(0.20, 0.95, 0.05), torso @ T(0.44 * s, 1.45, 0.11), self.pants)
                add(_bean_fill(0.07, 0.07, 0.06, 0.0), torso @ T(0.44 * s, 1.02, 0.15), "#ffd738")
            panel(0.55, 0.38, 0, 0.55, "#356a3c", z=0.14)
        if "hoodie" in ex:
            panel(1.44, 1.45, 0, 1.20)                                             # body (ends mid-torso)
            panel(1.44, 0.16, 0, 0.52, self.pants)                                 # hem band
            panel(0.85, 0.48, 0, 0.85, self.pants, z=0.12)                         # kangaroo pocket
            panel(0.60, 0.22, 0, 1.90, self.pants)                                 # neck band
            for s in (-1, 1):
                add(box(0.07, 0.42, 0.05), torso @ T(0.16 * s, 1.62, 0.13) @ Rz(0.10 * s), "#f4f4f6")
            stubs()
        if "lifecross" in ex:
            add(box(0.24, 0.72, 0.05), torso @ T(0, 1.15, 0.12), "#e0322f")
            add(box(0.72, 0.24, 0.05), torso @ T(0, 1.15, 0.12), "#e0322f")
        if "belt" in ex:
            panel(1.42, 0.22, 0, 0.14, "#101016", z=0.03)
            add(box(0.30, 0.20, 0.06), torso @ T(0, 0.14, 0.12), "#e8c040")
        if "chain" in ex:
            for s in (-1, 1):
                add(box(0.09, 1.05, 0.05), torso @ T(0.30 * s, 1.45, 0.12) @ Rz(0.55 * s), "#f2c21f")
            add(cyl(0.20, 0.06, 12), torso @ T(0, 1.02, 0.14) @ Rx(PI / 2), "#ffd738", emis=0.12)

        # ---- 2D shirts: partial-coverage tops (white body shows above/below) ----
        if "tee" in ex:  # B1 classic tee, ends mid-torso
            panel(1.44, 1.25, 0, 1.32)
            panel(1.44, 0.12, 0, 0.74, self.pants, z=0.11)
            panel(0.52, 0.16, 0, 1.93, "#ffffff", z=0.12)
            stubs()
        if "tank" in ex:  # B2 tank top
            panel(0.95, 1.35, 0, 1.28)
            panel(0.95, 0.12, 0, 0.66, self.pants, z=0.11)
            panel(0.55, 0.34, 0, 1.86, "#ffffff", z=0.12)
        if "vest" in ex:  # B3 open vest over white
            for s in (-1, 1):
                panel(0.44, 1.55, 0.40 * s, 1.18)
                add(box(0.30, 0.55, 0.06), torso @ T(0.34 * s, 1.72, 0.12) @ Rz(-0.5 * s), c)
            dots("#ffd738", [(0.24, y) for y in (0.75, 1.15, 1.55)] + [(-0.24, y) for y in (0.75, 1.15, 1.55)], r=0.05)
        if "jacket" in ex:  # B4 zip jacket
            panel(1.44, 1.62, 0, 1.17)
            panel(1.44, 0.14, 0, 0.43, self.pants, z=0.11)
            panel(1.0, 0.22, 0, 1.90, self.pants, z=0.11)
            panel(0.07, 1.45, 0, 1.16, "#d8d8de", z=0.13)
            add(_bean_fill(0.06, 0.06, 0.06, 0.0), torso @ T(0, 1.78, 0.14), "#ffd738")
            stubs()
        if "sweater" in ex:  # B5 sweater with chest stripe
            panel(1.44, 1.45, 0, 1.22)
            panel(1.44, 0.18, 0, 1.45, "#f4f4f6", z=0.11)
            panel(1.44, 0.15, 0, 0.56, self.pants, z=0.11)
            panel(0.58, 0.16, 0, 1.90, self.pants, z=0.12)
            stubs()
        if "jersey" in ex:  # B6 sports jersey
            panel(1.44, 1.32, 0, 1.29)
            for s in (-1, 1):
                add(box(0.13, 1.32, 0.06), torso @ T(0.48 * s, 1.29, 0.12), "#ffffff")
                add(box(0.30, 0.07, 0.05), torso @ T(0.30 * s, 1.82, 0.13) @ Rz(-0.65 * s), "#ffffff")
            add(star(0.24, 0.10, 0.05), torso @ T(0, 1.18, 0.13), "#ffffff")
            panel(1.44, 0.12, 0, 0.68, "#ffffff", z=0.11)
            stubs()
        if "denshirt" in ex:  # B7 denim button shirt (panel = pants colour)
            panel(1.40, 1.52, 0, 1.19, self.pants)
            panel(0.15, 1.52, 0, 1.19, self.shirt, z=0.12)
            panel(0.36, 0.32, 0.38, 1.32, self.shirt, z=0.12)
            dots("#ffffff", [(0, y) for y in (0.62, 0.95, 1.28, 1.61)], r=0.05, z=0.14)
            for s in (-1, 1):
                add(box(0.34, 0.16, 0.06), torso @ T(0.24 * s, 1.90, 0.12) @ Rz(-0.45 * s), self.pants)
            stubs(self.pants)
        if "camo" in ex:  # B8 camo tee
            panel(1.44, 1.25, 0, 1.32, "#66744a")
            panel(1.44, 0.12, 0, 0.74, self.pants, z=0.11)
            panel(0.52, 0.16, 0, 1.93, "#ffffff", z=0.12)
            for bx, by, bcol in ((-0.45, 1.65, "#4a5a34"), (-0.1, 1.15, "#8a6a42"), (0.4, 1.5, "#3d4a26"),
                                 (-0.5, 0.95, "#8a6a42"), (0.15, 0.85, "#4a5a34"), (0.5, 1.05, "#a08458"),
                                 (-0.25, 1.8, "#3d4a26")):
                add(_bean_fill(0.20, 0.13, 0.06, 0.0), torso @ T(bx, by, 0.12) @ Rz(bx), bcol)
            stubs("#66744a")
        if "racing" in ex:  # B9 racing jacket with stripes
            panel(1.44, 1.55, 0, 1.20)
            panel(1.44, 0.20, 0, 1.58, "#ffffff", z=0.12)
            panel(1.44, 0.20, 0, 0.68, "#ffffff", z=0.12)
            panel(0.60, 0.18, 0, 1.92, self.pants, z=0.12)
            panel(0.07, 1.4, 0, 1.18, self.pants, z=0.13)
            stubs()
        # ---- girls ----
        if "crop" in ex:  # G1 crop top (white midriff shows)
            panel(1.30, 0.62, 0, 1.66)
            panel(1.30, 0.10, 0, 1.40, self.pants, z=0.11)
            panel(0.46, 0.14, 0, 1.94, "#ffffff", z=0.12)
            for s in (-1, 1):
                add(_bean_fill(0.17, 0.13, 0.06, 0.0), torso @ T(0.56 * s, 1.84, 0.10) @ Rz(-0.4 * s), c)
        if "dress" in ex:  # G2 dress: bodice + flared skirt over the legs
            panel(1.90, 1.55, 0, 0.32, c)
            panel(1.15, 0.95, 0, 1.52)
            panel(1.20, 0.16, 0, 1.10, self.pants, z=0.13)
            add(_bean_fill(0.09, 0.09, 0.06, 0.0), torso @ T(0, 1.10, 0.15), "#ffd738")
            add(star(0.17, 0.075, 0.05), torso @ T(0, 1.62, 0.13), "#ffffff")
            for s in (-1, 1):
                add(_bean_fill(0.15, 0.12, 0.06, 0.0), torso @ T(0.54 * s, 1.86, 0.10) @ Rz(-0.35 * s), c)
        if "blouse" in ex:  # G3 blouse: puff sleeves, collar, bow, lace hem
            panel(1.44, 1.32, 0, 1.27)
            panel(1.44, 0.12, 0, 0.67, "#ffffff", z=0.11)
            for s in (-1, 1):
                add(_bean_fill(0.20, 0.18, 0.08, 0.0), torso @ T(0.58 * s, 1.82, 0.11), c)
                add(_bean_fill(0.22, 0.12, 0.07, 0.0), torso @ T(0.24 * s, 1.93, 0.13) @ Rz(-0.4 * s), "#ffffff")
            add(_flat_poly(((0, 0.10), (-0.32, 0.0), (0, -0.10)), 0.07), torso @ T(0, 1.78, 0.14), self.pants)
            add(_flat_poly(((0, -0.10), (0.32, 0.0), (0, 0.10)), 0.07), torso @ T(0, 1.78, 0.14), self.pants)
            add(_bean_fill(0.08, 0.08, 0.07, 0.0), torso @ T(0, 1.78, 0.15), self.pants)
            dots("#ffffff", [(x, 0.74) for x in (-0.6, -0.4, -0.2, 0.0, 0.2, 0.4, 0.6)], r=0.06)
        if "sundress" in ex:  # G4 sundress: straps + skirt
            panel(1.72, 1.55, 0, 0.32, c)
            panel(1.10, 0.62, 0, 1.42)
            panel(1.14, 0.15, 0, 1.14, self.pants, z=0.13)
            for s in (-1, 1):
                panel(0.15, 0.45, 0.42 * s, 1.80)
            add(_bean_fill(0.16, 0.10, 0.06, 0.0), torso @ T(0, 1.70, 0.12), "#ffffff")
            add(star(0.14, 0.06, 0.05), torso @ T(0, 1.42, 0.13), "#ffffff")
        if "turtleneck" in ex:  # G5 turtleneck sweater
            panel(1.44, 1.55, 0, 1.18)
            panel(1.44, 0.14, 0, 0.47, self.pants, z=0.11)
            panel(0.62, 0.30, 0, 1.94, c, z=0.02)
            for s in (-1, 1):
                panel(0.05, 1.3, 0.32 * s, 1.2, self.pants, z=0.12)
            stubs()
        if "sailor" in ex:  # G6 sailor top
            panel(1.44, 1.28, 0, 1.29, "#eef1f6")
            panel(1.44, 0.14, 0, 0.71, "#2a4a8a", z=0.11)
            panel(1.0, 0.36, 0, 1.88, "#2a4a8a", z=0.12)
            panel(1.0, 0.08, 0, 1.73, "#ffffff", z=0.13)
            add(_flat_poly(((0, 0.09), (-0.28, 0.0), (0, -0.09)), 0.07), torso @ T(0, 1.58, 0.14), "#e0322f")
            add(_flat_poly(((0, -0.09), (0.28, 0.0), (0, 0.09)), 0.07), torso @ T(0, 1.58, 0.14), "#e0322f")
            add(_bean_fill(0.07, 0.07, 0.07, 0.0), torso @ T(0, 1.58, 0.15), "#c22a28")
            stubs("#eef1f6")
        if "offshoulder" in ex:  # G7 off-shoulder top (white shoulders show)
            panel(1.50, 0.85, 0, 1.25)
            panel(1.50, 0.16, 0, 1.62, self.pants, z=0.12)
            panel(1.50, 0.12, 0, 0.88, self.pants, z=0.11)
            for s in (-1, 1):
                add(_bean_fill(0.17, 0.24, 0.06, 0.0), torso @ T(0.74 * s, 1.42, 0.10) @ Rz(0.45 * s), c)
        if "cardigan" in ex:  # G8 open cardigan over white
            for s in (-1, 1):
                panel(0.42, 1.52, 0.41 * s, 1.20)
                panel(0.30, 0.24, 0.41 * s, 0.68, self.pants, z=0.12)
                add(_bean_fill(0.19, 0.13, 0.06, 0.0), torso @ T(0.36 * s, 1.88, 0.11) @ Rz(-0.5 * s), c)
            panel(1.44, 0.15, 0, 0.50, self.pants, z=0.11)
            dots("#ffd738", [(-0.28, y) for y in (0.85, 1.25, 1.65)], r=0.05)
        if "hearttee" in ex:  # G9 graphic heart tee
            panel(1.44, 1.25, 0, 1.32)
            panel(1.44, 0.12, 0, 0.74, self.pants, z=0.11)
            panel(0.52, 0.16, 0, 1.93, "#ffffff", z=0.12)
            hp = []
            for i in range(26):
                t = 2 * PI * i / 26
                hp.append((16 * math.sin(t) ** 3 * 0.017,
                           (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) * 0.017))
            add(_flat_poly(tuple(hp), 0.06), torso @ T(0, 1.30, 0.13), self.pants)
            stubs()
        if "polka" in ex:  # G10 polka-dot top
            panel(1.44, 1.35, 0, 1.25)
            panel(1.44, 0.14, 0, 0.64, "#ffffff", z=0.11)
            panel(0.60, 0.18, 0, 1.90, "#ffffff", z=0.12)
            dots("#ffffff", [(x, y) for y in (0.92, 1.32, 1.68) for x in (-0.48, -0.16, 0.16, 0.48)] +
                 [(x, y) for y in (1.12, 1.52) for x in (-0.32, 0.0, 0.32)], r=0.085)
            stubs()

    def _stick_hair(self, add, hc):
        """Flat hair + hats in head-centre space (bean clip head rx 0.70, ry 0.76, dimple upper-right)."""
        st, col, h2 = self.style, self.hair, self.hair2
        ex = self.extras
        hat = next((h for h in ("tophat", "chef", "fire", "crown", "cap", "flatcap", "party", "bow") if h in ex), None)

        def capc(off=0.15, c=None):
            """Hair cap: a bean disc offset up BEHIND the white head, so only a crescent
            peeks out along the top arc -- the flat clip-style hairline."""
            add(_bean_fill(0.74, 0.80, 0.05, 0.17, 0.85, 0.95), hc @ T(-0.02, off, -0.02), "#101016")  # bold outline
            add(_bean_fill(0.70, 0.76, 0.07, 0.17, 0.85, 0.95), hc @ T(-0.02, off + 0.015, 0.0), col if c is None else c)

        def strands(n=3, y0=0.60, ln=0.38, c=None):
            """Thin strand tufts sticking up from the crown (clip-style hair)."""
            for i in range(n):
                fx = (i - (n - 1) / 2) * 0.17
                rz = ((n - 1) / 2 - i) * 0.38
                add(box(0.055, ln, 0.06), hc @ T(fx, y0 + 0.12, 0.02) @ Rz(rz), col if c is None else c)

        def panel(w, ln, x, y, z, c=None):
            add(box(w, ln, 0.06), hc @ T(x, y, z), col if c is None else c)

        if st == "bald":
            pass
        elif st == "spiky":
            capc(0.10)
            for phi in (0.85, 1.15, 1.57, 2.0, 2.3):
                px, py = 0.56 * math.cos(phi), 0.56 * math.sin(phi)
                add(_flat_poly(((-0.15, 0.0), (0.15, 0.0), (0.0, 0.40)), 0.08),
                    hc @ T(px, py, 0.02) @ Rz(phi - PI / 2), col)
        elif st == "bacon":
            capc(0.16, h2)
            for dx, c, rz in ((-0.38, col, 0.3), (0.0, h2, 0.05), (0.38, col, -0.3)):
                add(box(0.42, 0.22, 0.07), hc @ T(dx, 0.48, 0.16) @ Rz(rz), c)
            for dx, c in ((-0.4, col), (-0.13, h2), (0.14, col), (0.4, h2)):
                add(box(0.3, 0.16, 0.09), hc @ T(dx, 0.72, 0.0) @ Rz(0.12 * (1 if dx < 0 else -1)), c)
            for s in (-1, 1):
                panel(0.16, 0.55, 0.64 * s, 0.35, 0.08, h2)
        elif st == "bob":
            panel(1.52, 1.5, 0, -0.12, -0.16)
            capc(0.19)
            add(box(1.0, 0.18, 0.06), hc @ T(-0.05, 0.46, 0.16), col)
            for s in (-1, 1):
                panel(0.24, 1.05, 0.62 * s, -0.28, 0.10)
        elif st == "long":
            panel(1.56, 2.9, 0, -0.78, -0.16)
            capc(0.19)
            for s in (-1, 1):
                panel(0.26, 1.9, 0.60 * s, -0.58, 0.14)
        elif st == "pigtails":
            capc(0.16)
            add(box(0.95, 0.16, 0.06), hc @ T(-0.05, 0.46, 0.16), col)
            for s in (-1, 1):
                add(_bean_fill(0.35, 0.47, 0.06, 0.0), hc @ T(0.82 * s, 0.10, 0.02), "#101016")
                add(_bean_fill(0.30, 0.42, 0.09, 0.0), hc @ T(0.82 * s, 0.10, 0.06), col)
                add(_bean_fill(0.11, 0.11, 0.07, 0.0), hc @ T(0.66 * s, 0.48, 0.13), "#ffd738")
        elif st == "bun":
            capc(0.16)
            add(box(0.92, 0.16, 0.06), hc @ T(-0.05, 0.48, 0.16), col)
            add(_bean_fill(0.32, 0.32, 0.06, 0.0), hc @ T(0, 0.84, 0.0), "#101016")
            add(_bean_fill(0.27, 0.27, 0.09, 0.0), hc @ T(0, 0.84, 0.04), col)
        elif st == "pixie":
            capc(0.16)
            add(box(0.55, 0.18, 0.07), hc @ T(-0.28, 0.47, 0.17) @ Rz(0.35), col)
            for s in (-1, 1):
                panel(0.14, 0.4, 0.60 * s, 0.35, 0.10)
        else:  # short: thin crescent cap + clip-style strand tufts
            capc(0.18)
            strands(3)

        if "mustache" in ex:
            for s in (-1, 1):
                add(box(0.34, 0.13, 0.06), hc @ T(0.17 * s, -0.34, 0.15) @ Rz(-0.3 * s), "#d8d8de")
        if "glasses" in ex:
            for s in (-1, 1):
                cx = 0.27 * s
                add(box(0.36, 0.05, 0.04), hc @ T(cx, 0.20, 0.15), "#17171f")
                add(box(0.36, 0.05, 0.04), hc @ T(cx, -0.10, 0.15), "#17171f")
                add(box(0.05, 0.34, 0.04), hc @ T(cx - 0.18, 0.05, 0.15), "#17171f")
                add(box(0.05, 0.34, 0.04), hc @ T(cx + 0.18, 0.05, 0.15), "#17171f")
            add(box(0.16, 0.05, 0.04), hc @ T(0, 0.15, 0.15), "#17171f")

        # hats (flat versions, drawn over the hair)
        if hat == "tophat":
            add(box(1.52, 0.10, 0.10), hc @ T(0, 0.68, 0.03), "#1c1a24")
            add(box(0.95, 0.85, 0.12), hc @ T(0, 1.10, 0.03), "#1c1a24")
            add(box(0.97, 0.20, 0.13), hc @ T(0, 0.86, 0.03), self.pants)
        elif hat == "cap":
            add(_bean_fill(0.73, 0.41, 0.06, 0.0), hc @ T(0, 0.52, 0.04), "#101016")
            add(_bean_fill(0.68, 0.36, 0.09, 0.0), hc @ T(0, 0.52, 0.08), "#e0322f")
            add(box(0.98, 0.16, 0.07), hc @ T(0.06, 0.42, 0.11) @ Rz(-0.05), "#c22a28")
        elif hat == "flatcap":
            add(_bean_fill(0.77, 0.35, 0.06, 0.0), hc @ T(0, 0.56, 0.04), "#101016")
            add(_bean_fill(0.72, 0.30, 0.09, 0.0), hc @ T(0, 0.56, 0.08), "#6f747c")
            add(box(1.02, 0.14, 0.07), hc @ T(0.07, 0.46, 0.11) @ Rz(-0.04), "#5c6068")
        elif hat == "party":
            add(_flat_poly(((-0.36, 0.0), (0.36, 0.0), (0.0, 0.92)), 0.08), hc @ T(0.12, 0.62, 0.05) @ Rz(-0.16), "#8a4de0")
            add(_bean_fill(0.13, 0.13, 0.08, 0.0), hc @ T(0.27, 1.55, 0.06), "#ffd738")
            add(_bean_fill(0.07, 0.07, 0.06, 0.0), hc @ T(0.05, 1.15, 0.11), "#ffd738")
            add(_bean_fill(0.07, 0.07, 0.06, 0.0), hc @ T(0.20, 1.38, 0.09), "#ffffff")
        elif hat == "chef":
            add(box(1.18, 0.28, 0.10), hc @ T(0, 0.62, 0.03), "#fbfbf8")
            add(box(1.34, 0.55, 0.10), hc @ T(0, 1.0, 0.03), "#fbfbf8")
            for dx, dy in ((-0.38, 1.32), (0.0, 1.42), (0.38, 1.32)):
                add(_bean_fill(0.34, 0.30, 0.09, 0.0), hc @ T(dx, dy, 0.03), "#fbfbf8")
        elif hat == "crown":
            add(_flat_poly(((-0.58, 0.0), (0.58, 0.0), (0.50, 0.44), (0.28, 0.20), (0.15, 0.52),
                            (0.0, 0.24), (-0.15, 0.52), (-0.28, 0.20), (-0.50, 0.44)), 0.09),
                hc @ T(0, 0.66, 0.06), "#ffc928", emis=0.10)
            for dx, jc in ((-0.30, "#e8304a"), (0.0, "#3fb8ff"), (0.30, "#e8304a")):
                add(_bean_fill(0.07, 0.07, 0.06, 0.0), hc @ T(dx, 0.14, 0.11), jc, emis=0.2)
            for dx in (-0.42, -0.14, 0.14, 0.42):
                add(_bean_fill(0.06, 0.06, 0.06, 0.0), hc @ T(dx, 0.47, 0.06), "#fff1b0", emis=0.2)
        elif hat == "fire":
            add(_bean_fill(0.77, 0.47, 0.06, 0.0), hc @ T(0, 0.56, 0.04), "#101016")
            add(_bean_fill(0.72, 0.42, 0.09, 0.0), hc @ T(0, 0.56, 0.08), "#d8262a")
            add(box(1.68, 0.12, 0.10), hc @ T(0, 0.42, 0.06), "#b81c22")
            add(box(0.18, 0.24, 0.10), hc @ T(0, 0.96, 0.03), "#d8262a")
            add(star(0.15, 0.065, 0.05), hc @ T(0, 0.56, 0.20), "#ffd738")
        elif hat == "bow":
            add(_flat_poly(((0, 0.13), (-0.44, 0.0), (0, -0.13)), 0.07), hc @ T(0, 0.72, 0.13), "#ff5f8f")
            add(_flat_poly(((0, -0.13), (0.44, 0.0), (0, 0.13)), 0.07), hc @ T(0, 0.72, 0.13), "#ff5f8f")
            add(_bean_fill(0.11, 0.11, 0.08, 0.0), hc @ T(0, 0.72, 0.16), "#e83a6e")

    def build(self, b, pos=(0, 0, 0), yaw=0.0, *, bob=0.0, lean=0.0, twist=0.0, arm_l=(0.0, 0.03), arm_r=(0.0, 0.03),
              leg_l=0.0, leg_r=0.0, head=(0.0, 0.0, 0.0), face="smile", talk=False, root=None, hip=2.0, squash=1.0):
        if self.body_style == "hearts":
            return self._build_first(b, pos, yaw, bob=bob, lean=lean, twist=twist, arm_l=arm_l, arm_r=arm_r,
                                     leg_l=leg_l, leg_r=leg_r, head=head, face=face, talk=talk, root=root, squash=squash)
        if self.body_style in ("v3", "stick"):
            return self._build_stick(b, pos, yaw, bob=bob, lean=lean, twist=twist, arm_l=arm_l, arm_r=arm_r,
                                     leg_l=leg_l, leg_r=leg_r, head=head, face=face, talk=talk, root=root,
                                     hip=hip, squash=squash)
        ex = self.extras
        if root is None:
            root = T(*pos) @ Ry(yaw) @ S(self.scale, self.scale * squash, self.scale)
        else:
            root = root @ S(self.scale)
        hips = root @ T(0, hip * self.leg_len + bob, 0)

        def add(mesh, M, color, mat=CHAR, tex=-1, emis=0.0):
            b.add(mesh, M, color, mat, tex, emis)

        # legs
        leg_shape = self.leg_shape or ("cyl" if self.body_style == "v3" else "box")
        for side, pitch in ((-1, leg_l), (1, leg_r)):
            leg = hips @ S(self.bulk, self.leg_len, self.bulk) @ T(0.5 * side, 0, 0) @ Rx(-pitch)
            if self.shorts:
                if leg_shape == "cyl":
                    add(cyl(0.37, 0.9, 20), leg @ T(0, -0.45, 0), self.pants)
                    add(cyl(0.33, 0.76, 20), leg @ T(0, -1.28, 0), self.skin)
                else:
                    add(box(0.98, 0.9, 1.0), leg @ T(0, -0.45, 0), self.pants)
                    add(box(0.96, 0.76, 0.98), leg @ T(0, -1.28, 0), self.skin)
            else:
                if self.body_style == "hearts":
                    add(box(0.92, 0.84, 0.95), leg @ T(0, -0.42, 0), self.pants)
                    add(box(0.80, 0.82, 0.86), leg @ T(0, -1.25, 0), self.pants)
                elif leg_shape == "cyl":
                    add(cyl(0.35, 1.66, 20), leg @ T(0, -0.83, 0), self.pants)
                else:
                    add(box(0.98, 1.66, 1.0), leg @ T(0, -0.83, 0), self.pants)
            if leg_shape == "cyl":
                add(rbox(0.88, 0.34, 1.12, 0.15), leg @ T(0, -1.83, 0.02), self.shoes)
            else:
                add(box(1.0, 0.34, 1.06), leg @ T(0, -1.83, 0.02), self.shoes)
        torso = hips @ Rx(lean) @ Ry(twist)
        chest_m = torso @ S(self.bulk, self.torso_len, self.bulk)
        if self.body_style == "v3":
            add(rbox(2.02, 2.02, 1.02, 0.10), chest_m @ T(0, 1.0, 0), self.shirt)
        else:
            add(box(2.0, 2.0, 1.0), chest_m @ T(0, 1.0, 0), self.shirt)
        self._clothes(add, chest_m)
        if self.body_style == "hearts":
            add(box(2.04, 0.20, 1.04), chest_m @ T(0, 0.35, 0), "#e8355a")

        # arms
        arm_shape = self.arm_shape or ("cyl" if self.body_style == "v3" else "box")
        hand_shape = self.hand_shape or ("ball" if self.body_style == "v3" else "box")  # Version 2: square block hands
        at_, hs2 = self.arm_thick, self.hand_size
        hands, hand_m = [], []
        for side, (pitch, out) in ((-1, arm_l), (1, arm_r)):
            sh = chest_m @ T(self.shoulder * side, 1.5, 0) @ Rz(out * side) @ Rx(-pitch)
            if self.body_style == "hearts":
                add(box(0.88, 1.42, 0.88), sh @ T(0, -0.21, 0), self.sleeve)
            elif arm_shape == "cyl":
                add(cyl(0.37 * at_, 1.42, 20), sh @ T(0, -0.21, 0), self.sleeve)  # round sleeve
            else:
                add(box(0.98 * at_, 1.42, 0.98 * at_), sh @ T(0, -0.21, 0), self.sleeve)
            if self.body_style == "hearts":
                add(cyl(0.42, 0.58, 20), sh @ T(0, -1.21, 0), self.skin)  # smooth cylinder hand
            elif hand_shape == "ball":
                add(ball(0.47 * hs2), sh @ T(0, -1.21, 0), self.skin)  # round ball hand
            elif hand_shape == "cyl":
                add(cyl(0.48 * hs2, 0.58 * hs2, 24), sh @ T(0, -1.21, 0), self.skin)  # cylinder stump hand
            elif hand_shape == "box":
                add(box(0.96 * hs2, 0.58 * hs2, 0.96 * hs2), sh @ T(0, -1.21, 0), self.skin)  # sharp square hand, same width as the arm
            else:
                add(rbox(0.92 * hs2, 0.58 * hs2, 0.92 * hs2, 0.24 * hs2), sh @ T(0, -1.21, 0), self.skin)  # rounded-square hand
            if "coat" in ex:
                add(box(1.02, 0.2, 1.02), sh @ T(0, -0.66, 0), "#e8f25a")
                add(box(1.03, 0.07, 1.03), sh @ T(0, -0.66, 0), "#c9d2d6")
            hands.append(apply(sh, (0, -1.3, 0)))
            hand_m.append(sh @ T(0, -1.3, 0))

        neck = torso @ T(0, 2.0 * self.torso_len, 0)
        hy, hp, hr = head
        hd = neck @ Ry(hy) @ Rx(hp) @ Rz(hr)
        tex = ("talk_" if talk else "face_") + face
        if tex not in TEX:
            tex = "face_" + face
        FDEC = CHAR | TEXTURED | NOSHADOW | NOAO
        if self.body_style == "hearts":
            add(cyl(0.24, 0.26, 12), neck @ T(0, 0.05, 0), self.skin)
            add(rbox(0.98, 0.92, 0.92, 0.30), hd @ T(0, 0.55, 0), self.skin)  # 3-hearts first-version head
            b.add(quad(0.88, 0.82), hd @ T(0, 0.52, 0.475), lin("#ffffff"), FDEC, TEX[tex])
            self._hair(add, hd @ S(0.78, 0.78, 0.78))
        else:
            shape = self.head_shape or ("ellipse" if self.body_style == "v3" else "cyl")
            hs = self.head_size
            add(cyl(0.30, 0.32, 12), neck @ T(0, 0.08, 0), self.skin)          # neck cylinder
            if shape == "ellipse":
                add(_smooth_cyl(0.66, 1.28, 0.26), hd @ T(0, 0.65, 0) @ S(1.12 * hs, hs, 0.88 * hs), self.skin)
                b.add(_cyl_face(0.675, 1.18, 1.95), hd @ T(0, 0.65, 0) @ S(1.12 * hs, hs, 0.88 * hs), lin("#ffffff"), FDEC, TEX[tex])
                self._hair(add, hd @ S(1.12 * hs, hs, 0.92 * hs))  # hair + glasses/mustache follow the wider head
            elif shape == "box":  # Roblox-style blocky head (Version 2 default)
                add(rbox(1.18, 1.08, 1.12, 0.10), hd @ T(0, 0.60, 0) @ S(hs, hs, hs), self.skin)
                b.add(quad(0.98, 0.88), hd @ T(0, 0.60, 0.575) @ S(hs, hs, hs), lin("#ffffff"), FDEC, TEX[tex])
                self._hair(add, hd @ T(0, 0.58, 0) @ S(hs * 0.96, hs * 0.94, hs * 0.96) @ T(0, -0.62, 0))
            elif shape == "sphere":
                add(ball(0.70), hd @ T(0, 0.68, 0) @ S(hs, hs * 1.06, hs), self.skin)
                b.add(quad(1.04, 1.04), hd @ T(0, 0.68, 0.71) @ S(hs, hs * 1.06, hs), lin("#ffffff"), FDEC, TEX[tex])
                self._hair(add, hd @ T(0, 0.68, 0) @ S(hs, hs * 1.06, hs) @ T(0, -0.68, 0))
            elif shape == "tallcyl":
                add(_smooth_cyl(0.54, 1.6, 0.24), hd @ T(0, 0.72, 0) @ S(hs, hs, hs), self.skin)
                b.add(_cyl_face(0.555, 1.45, 1.95), hd @ T(0, 0.72, 0) @ S(hs, hs, hs), lin("#ffffff"), FDEC, TEX[tex])
                self._hair(add, hd @ T(0, 0.72, 0) @ S(hs, hs, hs) @ T(0, -0.72, 0))
            elif shape == "widecyl":
                add(_smooth_cyl(0.76, 1.02, 0.28), hd @ T(0, 0.58, 0) @ S(hs, hs, hs), self.skin)
                b.add(_cyl_face(0.775, 0.95, 1.95), hd @ T(0, 0.58, 0) @ S(hs, hs, hs), lin("#ffffff"), FDEC, TEX[tex])
                self._hair(add, hd @ T(0, 0.58, 0) @ S(hs, hs, hs) @ T(0, -0.58, 0))
            else:  # "cyl" — Version 2 smooth cylinder head
                add(_smooth_cyl(0.63, 1.2, 0.24), hd @ T(0, 0.62, 0) @ S(hs, hs, hs), self.skin)
                b.add(_cyl_face(0.645, 1.12, 1.95), hd @ T(0, 0.62, 0) @ S(hs, hs, hs), lin("#ffffff"), FDEC, TEX[tex])
                self._hair(add, hd @ T(0, 0.62, 0) @ S(hs, hs, hs) @ T(0, -0.62, 0))
        return {"head": apply(hd, (0, 0.62, 0)), "top": apply(hd, (0, 1.55, 0)), "hands": hands, "hand_m": hand_m,
                "chest": apply(torso, (0, 1.1, 0.5)), "torso": torso, "hd": hd, "root": root,
                "mouth": apply(hd, (0, 0.34, 0.65))}

    def _clothes(self, add, torso):
        ex = self.extras
        front = 0.515
        if "star" in ex:
            add(star(0.46, 0.2, 0.05), torso @ T(0.02, 1.18, 0.52), "#ffd21f")
        if "chain" in ex:
            for s in (-1, 1):
                add(box(0.12, 1.22, 0.05), torso @ T(0.38 * s, 1.42, front) @ Rz(0.64 * s), "#f2c21f")
            add(cyl(0.3, 0.1, 10), torso @ T(0, 0.86, 0.56) @ Rx(PI / 2), "#ffd738", emis=0.12)
            add(star(0.18, 0.08, 0.04), torso @ T(0, 0.86, 0.63), "#a86d08")
        if "suit" in ex:
            add(box(0.62, 0.8, 0.04), torso @ T(0, 1.6, 0.5), "#f4f2f8")
            for s in (-1, 1):
                add(box(0.26, 1.16, 0.07), torso @ T(0.38 * s, 1.5, 0.5) @ Rz(-0.3 * s), "#4a2a72")
        if "overalls" in ex:
            add(box(1.34, 1.06, 0.06), torso @ T(0, 0.55, front), self.pants)
            add(box(2.04, 0.34, 1.04), torso @ T(0, 0.17, 0), self.pants)
            for s in (-1, 1):
                add(box(0.24, 1.0, 0.07), torso @ T(0.52 * s, 1.52, front), self.pants)
                add(box(0.2, 0.2, 0.09), torso @ T(0.52 * s, 1.0, 0.54), "#ffd738")
            add(box(0.6, 0.4, 0.04), torso @ T(0, 0.55, 0.56), "#356a3c")
        if "tie" in ex:
            add(box(0.24, 1.16, 0.05), torso @ T(0, 1.26, front), "#d9363a")
            add(box(0.34, 0.2, 0.08), torso @ T(0, 1.86, front), "#b02a2e")
            for s in (-1, 1):
                add(box(0.44, 0.22, 0.06), torso @ T(0.27 * s, 1.92, 0.51) @ Rz(-0.35 * s), "#ffffff")
        if "apron" in ex:
            add(box(1.5, 1.9, 0.07), torso @ T(0, 0.55, front + 0.01), "#fbf7ee")
            add(box(0.16, 0.6, 0.05), torso @ T(-0.5, 1.7, front), "#fbf7ee")
            add(box(0.16, 0.6, 0.05), torso @ T(0.5, 1.7, front), "#fbf7ee")
            add(box(0.7, 0.4, 0.06), torso @ T(0, 0.45, 0.56), "#e8e0d0")
        if "lifecross" in ex:
            add(box(0.3, 0.86, 0.05), torso @ T(0, 1.2, front), "#e0322f")
            add(box(0.86, 0.3, 0.05), torso @ T(0, 1.2, front), "#e0322f")
        if "whistle" in ex:
            for s in (-1, 1):
                add(box(0.05, 0.9, 0.04), torso @ T(0.22 * s, 1.66, 0.55) @ Rz(0.5 * s), "#20242e")
            add(box(0.3, 0.18, 0.18), torso @ T(0, 1.22, 0.62), "#cfd6dd", emis=0.1)
        if "coat" in ex:
            add(box(2.05, 0.22, 1.05), torso @ T(0, 0.5, 0), "#e8f25a")
            add(box(2.06, 0.08, 1.06), torso @ T(0, 0.5, 0), "#c9d2d6")
            add(box(0.08, 1.9, 0.04), torso @ T(0, 1.0, front), "#3a3020")
            for yy in (0.85, 1.25, 1.65):
                add(box(0.14, 0.14, 0.06), torso @ T(0.16, yy, 0.52), "#2a2a30")
            add(box(1.1, 0.2, 1.08), torso @ T(0, 2.0, 0), "#e0a81a")
        if "stripes" in ex:
            for yy in (0.6, 1.3):
                add(box(2.02, 0.24, 1.02), torso @ T(0, yy, 0), "#f4f4f6")
        if "cape" in ex:
            drape = torso @ T(0, 1.98, -0.62) @ Rx(0.13)
            add(box(2.5, 3.7, 0.12), drape @ T(0, -1.84, 0), "#c81e3a")
            add(box(2.56, 0.34, 0.18), drape @ T(0, -3.62, 0), "#f6f2ea")
            add(box(2.36, 0.36, 1.34), torso @ T(0, 2.02, -0.04), "#f6f2ea")
            for x in (-0.9, -0.3, 0.3, 0.9):
                add(box(0.12, 0.12, 0.05), torso @ T(x, 2.02, 0.65), "#2a2430")
            add(cyl(0.2, 0.08, 10), torso @ T(0, 1.72, 0.57) @ Rx(PI / 2), "#ffd738", emis=0.15)
        if "labcoat" in ex:
            add(box(2.08, 0.95, 1.08), torso @ T(0, -0.35, 0), self.shirt)
            add(box(0.08, 2.9, 0.04), torso @ T(0, 0.55, front + 0.03), "#b9c0cc")
            for yy in (0.35, 0.85, 1.35):
                add(box(0.14, 0.14, 0.05), torso @ T(0.2, yy, 0.54), "#4a5060")
        if "hoodie" in ex:
            dark = "#b92336"
            add(box(2.06, 0.3, 1.06), torso @ T(0, 0.15, 0), dark)
            add(box(1.24, 0.56, 0.08), torso @ T(0, 0.55, front), dark)                 # pocket
            add(box(1.36, 0.2, 1.1), torso @ T(0, 1.95, 0), dark)                       # collar
            add(rbox(1.56, 0.8, 0.6, 0.24), torso @ T(0, 1.92, -0.74) @ Rx(-0.2), dark)  # hood
            for s in (-1, 1):
                add(box(0.07, 0.6, 0.05), torso @ T(0.2 * s, 1.6, front + 0.03), "#f4f4f6")
                add(box(0.11, 0.12, 0.07), torso @ T(0.2 * s, 1.27, front + 0.03), "#f4f4f6")
            # a little rook on his chest (the clue)
            gold = "#ffd23a"
            add(box(0.5, 0.1, 0.05), torso @ T(0.52, 0.99, front + 0.01), gold, emis=0.12)
            add(box(0.32, 0.36, 0.05), torso @ T(0.52, 1.2, front + 0.01), gold, emis=0.12)
            add(box(0.46, 0.1, 0.05), torso @ T(0.52, 1.42, front + 0.01), gold, emis=0.12)
            for dx in (-0.18, 0.0, 0.18):
                add(box(0.1, 0.12, 0.05), torso @ T(0.52 + dx, 1.53, front + 0.01), gold, emis=0.12)
        if "belt" in ex:
            add(box(2.04, 0.22, 1.04), torso @ T(0, 0.12, 0), "#2a2224")
            add(box(0.3, 0.2, 0.06), torso @ T(0, 0.12, front + 0.01), "#e8c040")

    def _hair(self, add, hd):
        st, hc, h2 = self.style, self.hair, self.hair2
        ex = self.extras
        hat = next((h for h in ("fire", "chef", "tophat", "flatcap", "cap", "party", "crown") if h in ex), None)

        def cap(col, back=0.9):
            add(box(1.36, 0.3, 1.3), hd @ T(0, 1.22, -0.02), col)
            add(box(1.36, back, 0.22), hd @ T(0, 1.3 - back / 2, -0.62), col)
            for s in (-1, 1):
                add(box(0.14, 0.62, 0.78), hd @ T(0.66 * s, 0.98, -0.2), col)

        # --- helpers for the Ultimate Hair Collection styles ---
        def backpanel(col, w, ln, z=-0.60, thick=0.24):
            add(box(w * 1.25, ln, thick), hd @ T(0, 1.30 - ln / 2, z), col)  # wide, so the hair shows past the torso

        def lock(col, s_, ln, x=0.60, z=0.34, w=0.24):
            add(box(w, ln, 0.20), hd @ T(x * s_, 1.24 - ln / 2, max(z, 0.52)), col)  # in front of the chest so long hair shows

        def fringe(col, kind):
            if kind == "straight":
                add(box(1.16, 0.24, 0.10), hd @ T(0, 1.10, 0.60), col)
            elif kind == "full":
                add(box(1.22, 0.34, 0.10), hd @ T(0, 1.04, 0.60), col)
            elif kind == "side":
                add(box(1.05, 0.22, 0.10), hd @ T(0.10, 1.12, 0.60) @ Rz(0.20), col)
            elif kind == "swept":
                add(box(1.10, 0.22, 0.10), hd @ T(-0.08, 1.12, 0.60) @ Rz(-0.22), col)
            elif kind == "wispy":
                for dx in (-0.42, -0.14, 0.14, 0.42):
                    add(box(0.20, 0.30, 0.08), hd @ T(dx, 1.08, 0.61), col)
            elif kind == "curtain":
                for s_ in (-1, 1):
                    add(box(0.55, 0.26, 0.10), hd @ T(0.27 * s_, 1.12, 0.59) @ Rz(0.38 * s_), col)
            elif kind == "choppy":
                for dx, dy, rz in ((-0.45, 1.09, 0.10), (-0.15, 1.14, -0.06), (0.15, 1.07, 0.08), (0.45, 1.12, -0.10)):
                    add(box(0.26, 0.26, 0.09), hd @ T(dx, dy, 0.60) @ Rz(rz), col)
            elif kind == "separated":
                for dx in (-0.36, 0.0, 0.36):
                    add(box(0.24, 0.28, 0.09), hd @ T(dx, 1.09, 0.60) @ Rz(0.08 * (1 if dx > 0 else -1)), col)
            elif kind == "curved":
                add(box(1.12, 0.24, 0.10), hd @ T(0, 1.12, 0.60) @ Rx(0.28), col)
            elif kind == "middlepart":
                for s_ in (-1, 1):
                    add(box(0.58, 0.24, 0.10), hd @ T(0.28 * s_, 1.13, 0.59) @ Rz(-0.30 * s_), col)

        def curls(col, n=4, x=0.62, z=0.10, y0=0.85, dy=0.42, r=0.20):
            z = max(z, 0.42)
            for s_ in (-1, 1):
                for i in range(n):
                    add(ball(r), hd @ T(x * s_ + (0.06 if i % 2 else -0.04) * s_, y0 - i * dy, z + (0.10 if i % 2 else -0.05)), col)

        if st == "bacon":
            cap(hc, 1.12)
            if hat is None:
                for i, (x, col, rz, yy, w) in enumerate(((-0.46, h2, 0.34, 1.28, 0.52), (-0.08, hc, 0.22, 1.36, 0.6),
                                                          (0.34, h2, -0.28, 1.3, 0.56))):
                    add(box(w, 0.2, 0.3), hd @ T(x, yy, 0.56) @ Rz(rz), col)
                for i, x in enumerate((-0.5, -0.17, 0.17, 0.5)):
                    col = h2 if i % 2 else "#6b4020"
                    add(box(0.3, 0.16, 0.62), hd @ T(x, 1.44, 0.2) @ Rx(-0.14) @ Rz(0.12 * (-1) ** i), col)
                    add(box(0.3, 0.16, 0.7), hd @ T(x, 1.4, -0.34) @ Rx(0.22) @ Rz(-0.1 * (-1) ** i), col)
                for x in (-0.36, 0.3):
                    add(box(0.22, 0.95, 0.12), hd @ T(x, 0.78, -0.74) @ Rz(0.14 * (1 if x < 0 else -1)), h2)
            for s in (-1, 1):
                add(box(0.14, 0.5, 0.3), hd @ T(0.68 * s, 0.82, -0.36) @ Rx(0.2), h2)
        elif st == "short":
            cap(hc)
            if hat is None:
                add(box(1.1, 0.18, 0.16), hd @ T(-0.06, 1.18, 0.6) @ Rz(0.06), hc)
        elif st == "pigtails":
            cap(hc, 0.9)
            add(box(1.2, 0.2, 0.16), hd @ T(0, 1.19, 0.6), hc)
            for s in (-1, 1):
                add(box(0.5, 0.82, 0.52), hd @ T(0.95 * s, 0.62, -0.18) @ Rz(0.34 * s), hc)
                add(box(0.26, 0.22, 0.56), hd @ T(0.78 * s, 1.02, -0.18) @ Rz(0.5 * s), "#3fd0e0")
        elif st == "spiky":
            cap(hc, 0.6)
            for i, x in enumerate((-0.46, -0.15, 0.17, 0.48)):
                for j, z in enumerate((0.42, 0.0, -0.42)):
                    add(cone(0.22, 0.46 + 0.1 * ((i + j) % 2), 4), hd @ T(x, 1.56, z) @ Rz(-x * 0.5) @ Rx(z * 0.5), hc)
        elif st == "bun":
            cap(hc, 0.95)
            add(box(1.18, 0.16, 0.14), hd @ T(0.04, 1.19, 0.6) @ Rz(-0.08), hc)
            add(rbox(0.66, 0.56, 0.56, 0.2), hd @ T(0, 0.86, -0.96), hc)
        elif st == "bob":
            cap(hc, 1.3)
            add(box(1.26, 0.24, 0.16), hd @ T(0, 1.17, 0.6), hc)
            for s in (-1, 1):
                add(box(0.18, 1.2, 0.9), hd @ T(0.68 * s, 0.66, -0.14), hc)
        elif st == "pixie":  # Soft Pixie
            cap(hc, 0.55)
            fringe(hc, "side")
            for dx, rz in ((-0.35, 0.35), (0.0, 0.1), (0.35, -0.3)):
                add(box(0.30, 0.34, 0.30), hd @ T(dx, 1.42, 0.05) @ Rz(rz), hc)
        elif st == "cherrybob":  # Cherry Bob
            cap(hc, 0.95)
            fringe(hc, "straight")
            for s_ in (-1, 1):
                add(box(0.20, 0.85, 0.85), hd @ T(0.66 * s_, 0.80, -0.08), hc)
        elif st == "koreanbob":  # Korean Short Cut
            cap(hc, 1.15)
            fringe(hc, "wispy")
            backpanel(hc, 1.24, 1.05, z=-0.58, thick=0.20)
            for s_ in (-1, 1):
                lock(hc, s_, 0.95, x=0.60, z=0.22)
        elif st == "lavfluff":  # Lavender Fluff
            cap(hc, 1.0)
            fringe(hc, "curved")
            add(rbox(1.45, 0.55, 1.35, 0.25), hd @ T(0, 1.35, -0.04), hc)
            for dx, dz in ((-0.45, 0.3), (0.4, 0.25), (0.0, -0.35)):
                add(ball(0.30), hd @ T(dx, 1.52, dz), hc)
            for s_ in (-1, 1):
                lock(hc, s_, 0.85, x=0.64, z=0.18, w=0.30)
        elif st == "sunshine":  # Golden Sunshine
            cap(hc, 1.35)
            fringe(hc, "swept")
            for s_ in (-1, 1):
                lock(hc, s_, 1.25, x=0.60, z=0.28)
                add(box(0.26, 0.30, 0.22), hd @ T(0.62 * s_, 0.05, 0.26), hc)
        elif st == "princess":  # Princess Waves
            cap(hc, 1.2)
            fringe(hc, "curtain")
            backpanel(hc, 1.34, 2.9, z=-0.60)
            backpanel(hc, 1.10, 2.45, z=-0.78)
            for s_ in (-1, 1):
                lock(hc, s_, 2.1, x=0.62, z=0.26)
                for i, yy in enumerate((0.75, 0.15, -0.45)):
                    add(box(0.28, 0.26, 0.24), hd @ T((0.64 + 0.05 * (i % 2)) * s_, yy, 0.24), hc)
        elif st == "mermaid":  # Midnight Mermaid
            cap(hc, 1.25)
            fringe(hc, "wispy")
            backpanel(hc, 1.48, 3.1, z=-0.62, thick=0.30)
            for s_ in (-1, 1):
                lock(hc, s_, 2.3, x=0.66, z=0.24, w=0.30)
        elif st == "cottontails":  # Cotton Candy twin tails (pink + blue)
            add(box(0.70, 0.30, 1.30), hd @ T(-0.34, 1.22, -0.02), hc)
            add(box(0.70, 0.30, 1.30), hd @ T(0.34, 1.22, -0.02), h2)
            add(box(1.36, 0.85, 0.22), hd @ T(0, 0.88, -0.62), hc)
            fringe(hc, "straight")
            for s_, col in ((-1, hc), (1, h2)):
                add(ball(0.17), hd @ T(0.70 * s_, 1.05, 0.30), "#ffd738")
                for i in range(4):
                    add(rbox(0.42 - 0.03 * i, 0.55, 0.42 - 0.03 * i, 0.16),
                        hd @ T((0.78 + 0.03 * i) * s_, 0.72 - i * 0.48, 0.42) @ Rz(0.10 * s_), col)
        elif st == "royallav":  # Royal Lavender spiral curls
            cap(hc, 1.2)
            fringe(hc, "curtain")
            backpanel(hc, 1.30, 2.5, z=-0.62)
            curls(hc, n=5, y0=0.85, dy=0.45, r=0.20)
        elif st == "autumn":  # Autumn Beauty curls
            cap(hc, 1.25)
            fringe(hc, "side")
            backpanel(hc, 1.32, 2.2, z=-0.60)
            curls(hc, n=4, y0=0.80, dy=0.42, r=0.21, z=0.16)
        elif st == "snowangel":  # Snow Angel straight silk
            cap(hc, 1.3)
            fringe(hc, "full")
            backpanel(hc, 1.36, 3.0, z=-0.60, thick=0.26)
            for s_ in (-1, 1):
                lock(hc, s_, 2.2, x=0.63, z=0.28, w=0.26)
        elif st == "fluffyboy":  # Fluffy Boy
            cap(hc, 0.7)
            fringe(hc, "separated")
            for dx, dz, rz in ((-0.42, 0.15, 0.3), (-0.12, -0.1, -0.15), (0.22, 0.18, 0.2), (0.48, -0.12, -0.35)):
                add(box(0.38, 0.30, 0.38), hd @ T(dx, 1.44, dz) @ Rz(rz), hc)
        elif st == "silverwolf":  # Silver Wolf
            cap(hc, 1.1)
            fringe(hc, "choppy")
            for s_ in (-1, 1):
                lock(hc, s_, 0.95, x=0.62, z=0.20, w=0.28)
                add(box(0.28, 0.35, 0.30), hd @ T(0.60 * s_, 0.32, -0.05) @ Rz(0.15 * s_), hc)
            add(box(0.9, 0.5, 0.3), hd @ T(0, 1.42, -0.15) @ Rz(0.12), hc)
        elif st == "oceanboy":  # Ocean Breeze
            cap(hc, 0.75)
            fringe(hc, "swept")
            for dx, dz, rz in ((-0.4, 0.2, 0.25), (0.05, 0.1, 0.35), (0.45, -0.05, 0.45)):
                add(box(0.36, 0.26, 0.36), hd @ T(dx, 1.42, dz) @ Rz(rz), hc)
            add(box(0.30, 0.55, 0.55), hd @ T(-0.66, 0.95, 0.05), hc)
        elif st == "shadowspike":  # Black Shadow
            cap(hc, 0.65)
            fringe(hc, "choppy")
            for dx, dz, hgt, rz in ((-0.45, 0.0, 0.55, 0.35), (-0.15, 0.15, 0.7, 0.1), (0.18, -0.1, 0.62, -0.15), (0.48, 0.05, 0.5, -0.4)):
                add(cone(0.20, hgt, 6), hd @ T(dx, 1.45 + hgt / 2, dz) @ Rz(rz), hc)
        elif st == "caramelboy":  # Caramel Boy
            add(rbox(1.40, 0.55, 1.34, 0.24), hd @ T(0, 1.28, -0.03), hc)
            add(box(1.36, 0.55, 0.22), hd @ T(0, 1.02, -0.62), hc)
            fringe(hc, "curved")
            for s_ in (-1, 1):
                add(box(0.16, 0.55, 0.80), hd @ T(0.67 * s_, 0.95, -0.18), hc)
        elif st == "princewolf":  # Prince Wolf
            cap(hc, 1.45)
            fringe(hc, "curtain")
            for s_ in (-1, 1):
                lock(hc, s_, 1.35, x=0.62, z=0.24, w=0.28)
            add(box(0.95, 0.55, 0.4), hd @ T(0, 1.45, -0.12) @ Rz(0.1), hc)
        elif st == "cloudprince":  # Cloud Prince
            cap(hc, 1.3)
            fringe(hc, "middlepart")
            add(rbox(1.48, 0.6, 1.38, 0.26), hd @ T(0, 1.38, -0.04), hc)
            for s_ in (-1, 1):
                lock(hc, s_, 1.30, x=0.64, z=0.24, w=0.30)
                add(ball(0.28), hd @ T(0.55 * s_, 1.52, 0.15), hc)
            add(ball(0.30), hd @ T(0, 1.60, -0.15), hc)
        elif st == "moonhair":  # Moonlight
            cap(hc, 1.3)
            fringe(hc, "swept")
            backpanel(hc, 1.30, 1.9, z=-0.60)
            for s_ in (-1, 1):
                lock(hc, s_, 1.55, x=0.62, z=0.26, w=0.26)
        elif st == "goldenrebel":  # Golden Rebel
            cap(hc, 1.35)
            fringe(hc, "choppy")
            backpanel(hc, 1.28, 1.55, z=-0.62)
            backpanel(hc, 1.05, 1.15, z=-0.80)
            for s_ in (-1, 1):
                lock(hc, s_, 1.20, x=0.62, z=0.22, w=0.27)
                add(box(0.32, 0.35, 0.32), hd @ T(0.35 * s_, 1.45, 0.1) @ Rz(0.3 * s_), hc)
        elif st == "cherryprince":  # Cherry Prince
            cap(hc, 1.4)
            fringe(hc, "curtain")
            add(rbox(1.42, 0.5, 1.34, 0.22), hd @ T(0, 1.36, -0.04), hc)
            for s_ in (-1, 1):
                lock(hc, s_, 1.25, x=0.63, z=0.24, w=0.29)
        elif st == "bald":
            add(box(1.34, 0.56, 0.22), hd @ T(0, 0.82, -0.6), hc)
            for s in (-1, 1):
                add(box(0.16, 0.5, 0.82), hd @ T(0.65 * s, 0.86, -0.18), hc)
                add(box(0.22, 0.3, 0.3), hd @ T(0.7 * s, 0.95, 0.06), hc)

        if "mustache" in ex:
            for s in (-1, 1):
                add(box(0.4, 0.17, 0.12), hd @ T(0.2 * s, 0.42, 0.66) @ Rz(-0.28 * s), "#f2f2f6")
                add(box(0.2, 0.14, 0.11), hd @ T(0.42 * s, 0.33, 0.65) @ Rz(-0.7 * s), "#f2f2f6")
        if "brows_white" in ex:
            for s in (-1, 1):
                add(box(0.34, 0.11, 0.09), hd @ T(0.26 * s, 0.9, 0.63) @ Rz(-0.12 * s), "#f2f2f6")
        if "glasses" in ex:
            # curved frames that follow the smooth cylinder head (Version 2)
            R = 0.665
            for s in (-1, 1):
                ac = 0.40 * s
                for dy in (0.22, -0.22):
                    for k in range(-2, 3):
                        a = ac + k * 0.15
                        add(box(0.16, 0.05, 0.035), hd @ T(R * math.sin(a), 0.72 + dy, R * math.cos(a)) @ Ry(a), "#17171f")
                for da in (-0.33, 0.33):
                    a = ac + da
                    add(box(0.05, 0.48, 0.035), hd @ T(R * math.sin(a), 0.72, R * math.cos(a)) @ Ry(a), "#17171f")
                a = ac + 0.55 * s
                add(box(0.05, 0.05, 0.34), hd @ T(R * math.sin(a), 0.80, R * math.cos(a) - 0.14) @ Ry(a), "#17171f")
            add(box(0.14, 0.05, 0.035), hd @ T(0, 0.78, R), "#17171f")

        if "beard" in ex:
            bc = self.hair
            add(box(1.18, 0.50, 0.10), hd @ T(0, -0.03, 0.615), bc)          # chin beard, below the mouth
            add(box(1.32, 0.30, 1.10), hd @ T(0, 0.12, -0.02), bc)           # jaw wrap
            for s_ in (-1, 1):
                add(box(0.22, 0.62, 0.09), hd @ T(0.52 * s_, 0.38, 0.615), bc)   # cheeks framing the mouth
                add(box(0.14, 0.62, 0.78), hd @ T(0.63 * s_, 0.42, -0.05), bc)   # sideburns

        if "headset" in ex:
            shell, led = "#1d1f2a", "#35e8ff"
            add(box(1.52, 0.15, 0.24), hd @ T(0, 1.6, 0.0), shell)
            for s in (-1, 1):
                add(box(0.15, 0.82, 0.24), hd @ T(0.74 * s, 1.24, 0.0), shell)
                add(rbox(0.3, 0.68, 0.66, 0.14), hd @ T(0.76 * s, 0.7, 0.0), shell)
                add(box(0.05, 0.36, 0.36), hd @ T(0.92 * s, 0.7, 0.0), led, emis=0.75)
            add(box(0.08, 0.08, 0.74), hd @ T(-0.82, 0.4, 0.38), shell)
            add(box(0.4, 0.08, 0.08), hd @ T(-0.66, 0.4, 0.74), shell)
            add(ball(0.13), hd @ T(-0.44, 0.4, 0.74), "#343846")
        if "bigstache" in ex:
            for s in (-1, 1):
                add(box(0.5, 0.2, 0.14), hd @ T(0.24 * s, 0.42, 0.67) @ Rz(-0.24 * s), self.hair)
                add(box(0.3, 0.16, 0.13), hd @ T(0.55 * s, 0.36, 0.64) @ Rz(0.55 * s), self.hair)
        if hat == "crown":
            crown(add, hd @ T(0, 1.34, -0.03))
        elif hat == "tophat":
            add(cyl(0.98, 0.1, 18), hd @ T(0, 1.38, -0.02), "#23202c")
            add(cyl(0.6, 0.92, 18), hd @ T(0, 1.86, -0.02), "#23202c")
            add(cyl(0.62, 0.2, 18, caps=False), hd @ T(0, 1.54, -0.02), "#a35ce0")
        elif hat == "chef":
            add(cyl(0.6, 0.55, 14), hd @ T(0, 1.55, -0.02), "#fbfbf8")
            for dx, dz, r in ((-0.34, 0.1, 0.42), (0.34, 0.1, 0.42), (0, -0.3, 0.44), (0, 0.16, 0.5)):
                add(ball(r, r * 0.86, r, 10, 7), hd @ T(dx, 1.98, dz), "#fbfbf8")
        elif hat == "fire":
            add(rbox(1.5, 0.66, 1.46, 0.3), hd @ T(0, 1.42, -0.02), "#d8262a")
            add(box(1.72, 0.12, 1.86), hd @ T(0, 1.17, -0.1), "#b81c22")
            add(box(0.16, 0.14, 1.34), hd @ T(0, 1.78, -0.04), "#f04a40")
            add(box(0.46, 0.42, 0.08), hd @ T(0, 1.45, 0.73), "#ffd738", emis=0.1)
            add(star(0.16, 0.07, 0.04), hd @ T(0, 1.46, 0.79), "#c0281c")
        elif hat == "flatcap":
            add(box(1.42, 0.3, 1.44), hd @ T(0, 1.34, 0.0) @ Rx(0.08), "#6f747c")
            add(box(1.22, 0.14, 0.4), hd @ T(0, 1.22, 0.78) @ Rx(0.12), "#5c6068")
        elif hat == "cap":
            add(box(1.36, 0.42, 1.3), hd @ T(0, 1.33, -0.02), "#e0322f")
            add(box(0.9, 0.12, 0.62), hd @ T(0, 1.18, 0.82), "#c22a28")
        elif hat == "party":
            add(cone(0.42, 0.95, 12), hd @ T(0.12, 1.82, -0.05) @ Rz(-0.18), "#8a4de0")
            add(ball(0.14), hd @ T(0.21, 2.33, -0.05), "#ffd738")
            add(cyl(0.31, 0.14, 12, r2=0.25, caps=False), hd @ T(0.14, 1.68, -0.05) @ Rz(-0.18), "#ffd738")


# ------------------------------------------------------------------ the cat (Mittens)
class Cat:
    """Mittens: a talking orange cat who sits up like a person. White paws ("mittens"), pink bow, collar bell.
    Units are studs; faces +z at yaw 0. Total height ~3.9 before scale."""

    def __init__(self, fur="#f5d3a0", cream="#fff6e9", stripe="#eab676", scale=0.92):
        self.fur, self.cream, self.stripe, self.scale = fur, cream, stripe, scale

    def build(self, b, pos=(0, 0, 0), yaw=0.0, *, bob=0.0, lean=0.0, twist=0.0, arm_l=(0.0, 0.03), arm_r=(0.0, 0.03),
              leg_l=0.0, leg_r=0.0, head=(0.0, 0.0, 0.0), face="smile", talk=False, root=None, hip=0.0, squash=1.0,
              tail=0.0):
        fur, cream, stripe = self.fur, self.cream, self.stripe
        if root is None:
            root = T(*pos) @ Ry(yaw) @ S(self.scale, self.scale * squash, self.scale)
        else:
            root = root @ S(self.scale)

        def add(mesh, M, color, mat=CHAR, tex=-1, emis=0.0):
            b.add(mesh, M, color, mat, tex, emis)

        # sitting haunches and white-paw feet (the mittens)
        add(rbox(1.95, 0.95, 1.55, 0.32), root @ T(0, 0.48, -0.12), fur)
        for s_ in (-1, 1):
            leg = root @ T(0.55 * s_, 0.34, 0.55) @ Rx(-0.5 - leg_l if s_ < 0 else -0.5 - leg_r)
            add(rbox(0.62, 0.55, 0.95, 0.2), leg @ T(0, -0.05, 0.28), fur)
            add(rbox(0.66, 0.30, 0.62, 0.12), leg @ T(0, -0.18, 0.78), cream)          # white paw foot
            for ti in (-1, 0, 1):
                add(box(0.13, 0.07, 0.22), leg @ T(0.2 * ti, -0.12, 1.12), "#e8a0a8")  # toe beans hint

        torso = root @ T(0, 0.85 + bob, 0) @ Rx(lean) @ Ry(twist)
        add(rbox(1.70, 1.75, 1.18, 0.38), torso @ T(0, 0.82, 0), fur)
        add(ball(0.44, 0.56, 0.12, 14, 10), torso @ T(0, 0.68, 0.56), cream)             # oval belly

        # arms with white paw hands
        hands, hand_m = [], []
        for side, (pitch, out) in ((-1, arm_l), (1, arm_r)):
            sh = torso @ T(0.98 * side, 1.45, 0.05) @ Rz(out * side) @ Rx(-pitch)
            add(rbox(0.52, 1.05, 0.52, 0.18), sh @ T(0, -0.48, 0), fur)
            add(rbox(0.56, 0.52, 0.56, 0.16), sh @ T(0, -1.12, 0), cream)               # paw hand
            for ti in (-1, 1):
                add(box(0.12, 0.10, 0.16), sh @ T(0.14 * ti, -1.38, 0.10), "#e8a0a8")
            hands.append(apply(sh, (0, -1.25, 0)))
            hand_m.append(sh)

        # tail curling round the right side, tip wagging
        seg = root @ T(0.72, 0.42, -0.72) @ Ry(0.7 + 0.25 * math.sin(tail))
        for i in range(3):
            seg = seg @ T(0, 0, -0.52) @ Ry(0.55 + 0.12 * math.sin(tail * 1.7 + i))
            add(rbox(0.34, 0.34, 0.58, 0.14), seg, fur if i < 2 else cream)


        # head
        neck = torso @ T(0, 1.72, 0)
        hy, hp, hr = head
        hd = neck @ Ry(hy) @ Rx(hp) @ Rz(hr)
        add(rbox(1.92, 1.58, 1.62, 0.46), hd @ T(0, 0.82, 0), fur)
        add(rbox(1.02, 0.64, 0.30, 0.12), hd @ T(0, 0.42, 0.80), cream)                 # muzzle
        for i, dx in enumerate((-0.34, 0.0, 0.34)):                                    # forehead stripes
            add(box(0.14, 0.22, 0.06), hd @ T(dx, 1.38, 0.73) @ Rx(0.30), stripe)
        # ears (flattened cones, pink inners) and a bow on the left one
        for s_ in (-1, 1):
            ear = hd @ T(0.66 * s_, 1.78, -0.08) @ Rz(-0.22 * s_) @ S(1, 1, 0.55)
            add(cone(0.46, 0.92, 4), ear, fur)
            add(cone(0.28, 0.58, 4), ear @ T(0, -0.06, 0.16), "#ffb3c2")

        # eyes by expression: tall ovals, dark pupils, a highlight; happy-closed eyes are little arches
        closed = face in ("joy", "content", "sleep")
        wide = face in ("wow", "surprised", "scared")
        for s_ in (-1, 1):
            cx = 0.44 * s_
            if closed:
                for dx, rz in ((-0.11, 0.6), (0.11, -0.6)):
                    add(box(0.26, 0.09, 0.06), hd @ T(cx + dx, 1.04, 0.86) @ Rz(rz), "#241612")
            else:
                add(ball(0.20, 0.30, 0.12), hd @ T(cx, 1.02, 0.82), "#2e7d46")
                pr = 0.115 if wide else 0.095
                add(ball(pr, pr * 1.7, 0.06), hd @ T(cx, 1.02, 0.93), "#10151a")
                add(ball(0.065), hd @ T(cx + 0.06, 1.15, 0.99), "#ffffff", emis=0.6)
                if face == "smug":
                    add(box(0.40, 0.08, 0.06), hd @ T(cx, 1.27, 0.90) @ Rz(-0.20 * s_), "#241612")   # relaxed lids (outer corners down)
                elif face in ("determined", "stern"):
                    add(box(0.44, 0.09, 0.06), hd @ T(cx, 1.28, 0.90) @ Rz(0.28 * s_), "#241612")   # fierce lids (inner corners down)
        add(cone(0.16, 0.20, 4), hd @ T(0, 0.66, 0.98) @ Rx(PI / 2) @ Rz(PI / 4), "#ff7d9c")  # nose

        # mouth: a cat omega smile, a sad flip, or an open talker
        if talk or face == "scream":
            add(box(0.46, 0.34, 0.07), hd @ T(0, 0.30, 0.97), "#4a1420")
            add(box(0.30, 0.14, 0.05), hd @ T(0, 0.20, 1.0), "#ff8fa3")
            add(box(0.34, 0.08, 0.05), hd @ T(0, 0.45, 0.98), "#ffffff")
        elif face in ("sad", "worried", "cry"):
            for s_ in (-1, 1):
                add(box(0.30, 0.07, 0.05), hd @ T(0.16 * s_, 0.30, 0.97) @ Rz(-0.45 * s_), "#241612")
        elif face in ("wow", "surprised"):
            add(ball(0.16, 0.20, 0.07), hd @ T(0, 0.30, 0.97), "#4a1420")
        else:
            for s_ in (-1, 1):
                add(box(0.25, 0.07, 0.05), hd @ T(0.14 * s_, 0.34, 0.97) @ Rz(0.38 * s_), "#241612")   # happy double-smile (omega)
        # whiskers
        for s_ in (-1, 1):
            for i, dy in enumerate((-0.06, 0.06, 0.18)):
                add(box(0.92, 0.035, 0.035), hd @ T(0.92 * s_, 0.52 + dy, 0.78) @ Ry(-0.34 * s_) @ Rz(0.10 * (i - 1) * s_),
                    "#ffffff")

        return {"head": apply(hd, (0, 0.82, 0)), "top": apply(hd, (0, 1.95, 0)), "hands": hands, "hand_m": hand_m,
                "chest": apply(torso, (0, 0.9, 0.6)), "torso": torso, "hd": hd, "root": root,
                "mouth": apply(hd, (0, 0.32, 1.0))}


# ------------------------------------------------------------------ the dog
class Puppy:
    def build(self, b, pos, yaw=0.0, *, scale=1.0, phase=0.0, walk=0.0, wag=0.0, sniff=0.0, boop=0.0,
              fur="#c98a4b", patch="#fbeedb", ear="#7e4a26"):
        root = T(*pos) @ Ry(yaw) @ S(scale)
        bob = abs(math.sin(phase)) * 0.12 * walk
        b.add(rbox(0.98, 0.86, 1.5, 0.18), root @ T(0, 1.05 + bob, -0.1), fur, CHAR)
        b.add(box(0.7, 0.4, 0.1), root @ T(0, 0.9 + bob, 0.66), patch, CHAR)
        for sx in (-1, 1):
            for i, sz in enumerate((0.42, -0.62)):
                sw = math.sin(phase + (0 if (sx > 0) == (i == 0) else PI)) * 0.55 * walk
                leg = root @ T(0.32 * sx, 0.82 + bob, sz) @ Rx(-sw)
                b.add(box(0.3, 0.8, 0.32), leg @ T(0, -0.4, 0), fur, CHAR)
                b.add(box(0.34, 0.18, 0.4), leg @ T(0, -0.75, 0.03), patch, CHAR)
        hd = root @ T(0, 1.52 + bob - sniff * 0.3 + boop * 0.2, 0.6 + boop * 0.3) @ Rx(sniff * 0.35 - boop * 0.35)
        b.add(rbox(1.0, 0.9, 0.86, 0.18), hd @ T(0, 0.28, 0.14), fur, CHAR)
        b.add(box(0.6, 0.38, 0.42), hd @ T(0, 0.1, 0.72), patch, CHAR)
        b.add(box(0.24, 0.17, 0.12), hd @ T(0, 0.22, 0.97), "#241712", CHAR)
        b.add(box(0.18, 0.08, 0.22), hd @ T(0, -0.1, 0.84), "#f07884", CHAR)
        for sx in (-1, 1):
            b.add(box(0.13, 0.18, 0.05), hd @ T(0.23 * sx, 0.42, 0.59), "#17121a", CHAR)
            b.add(box(0.05, 0.05, 0.02), hd @ T(0.25 * sx + 0.01, 0.46, 0.62), "#ffffff", CHAR, -1, 0.6)
            b.add(box(0.26, 0.62, 0.34), hd @ T(0.6 * sx, 0.34, 0.06) @ Rz(0.3 * sx), ear, CHAR)
        b.add(box(1.02, 0.16, 0.9), root @ T(0, 1.42 + bob, 0.62), "#2a7fd9", CHAR)
        tail = root @ T(0, 1.36 + bob, -0.84) @ Ry(math.sin(wag) * 0.7) @ Rx(0.75)
        b.add(box(0.2, 0.2, 0.7), tail @ T(0, 0, -0.3), fur, CHAR)
        b.add(box(0.22, 0.22, 0.22), tail @ T(0, 0, -0.68), patch, CHAR)


# ------------------------------------------------------------------ aliens
class Alien:
    """Big head, huge eyes, two antennae. face_key picks the face set that matches the skin."""

    def __init__(self, skin="#7ed646", key="z", suit="#cdd8ea", trim="#8fa0c0", legs="#6b4ad0", boots="#f4f4f8",
                 ribbon=False, scale=0.62, tip="#ffe23a"):
        self.skin, self.key, self.suit, self.trim, self.legs, self.boots = skin, key, suit, trim, legs, boots
        self.ribbon, self.scale, self.tip = ribbon, scale, tip

    def build(self, b, pos=(0, 0, 0), yaw=0.0, *, bob=0.0, lean=0.0, twist=0.0, arm_l=(0.0, 0.12), arm_r=(0.0, 0.12),
              leg_l=0.0, leg_r=0.0, head=(0.0, 0.0, 0.0), face="smile", talk=False, squash=1.0, scale=None, root=None,
              wiggle=0.0):
        k = self.scale if scale is None else scale
        if root is None:
            root = T(*pos) @ Ry(yaw) @ S(k * (2 - squash) ** 0.5, k * squash, k * (2 - squash) ** 0.5)
        hips = root @ T(0, 1.22 + bob, 0)

        def add(mesh, M, color, mat=CHAR, tex=-1, emis=0.0):
            b.add(mesh, M, color, mat, tex, emis)

        for side, pitch in ((-1, leg_l), (1, leg_r)):
            leg = hips @ T(0.38 * side, 0, 0) @ Rx(-pitch)
            add(box(0.6, 0.92, 0.62), leg @ T(0, -0.46, 0), self.legs)
            add(rbox(0.72, 0.36, 0.9, 0.12), leg @ T(0, -1.04, 0.08), self.boots)
        torso = hips @ Rx(lean) @ Ry(twist)
        add(rbox(1.6, 1.5, 1.0, 0.24), torso @ T(0, 0.75, 0), self.suit)
        add(box(1.62, 0.2, 1.02), torso @ T(0, 0.16, 0), self.trim)
        add(box(0.08, 1.2, 0.04), torso @ T(0, 0.82, 0.505), "#5a6480")
        add(box(0.18, 0.18, 0.08), torso @ T(0, 1.36, 0.52), self.tip, emis=0.2)
        add(cyl(0.52, 0.18, 16), torso @ T(0, 1.52, 0), self.trim)
        if self.ribbon:
            b.add(quad(0.72, 0.96), torso @ T(-0.42, 0.72, 0.54), lin("#ffffff"), TEXTURED | NOSHADOW | NOAO,
                  TEX["ribbon"], 0.12)
        hands = []
        for side, (pitch, out) in ((-1, arm_l), (1, arm_r)):
            sh = torso @ T(1.02 * side, 1.28, 0) @ Rz(out * side) @ Rx(-pitch)
            add(rbox(0.44, 1.14, 0.48, 0.14), sh @ T(0, -0.42, 0), self.suit)
            add(ball(0.3), sh @ T(0, -1.12, 0), self.skin)
            hands.append(apply(sh, (0, -1.12, 0)))
        neck = torso @ T(0, 1.55, 0)
        add(cyl(0.3, 0.24, 10), neck @ T(0, 0.08, 0), self.skin)
        hy, hp, hr = head
        hd = neck @ Ry(hy) @ Rx(hp) @ Rz(hr)
        add(rbox(2.5, 2.05, 1.85, 0.5), hd @ T(0, 1.16, 0), self.skin)
        tex = ("talk_" if talk else "face_") + self.key + "_" + face
        if tex not in TEX:
            tex = "face_%s_smile" % self.key
        b.add(quad(2.16, 2.16), hd @ T(0, 1.1, 0.932), lin("#ffffff"), CHAR | TEXTURED | NOSHADOW | NOAO, TEX[tex])
        for side in (-1, 1):
            stem = hd @ T(0.62 * side, 2.15, 0) @ Rz(-0.34 * side + wiggle * side)
            add(cyl(0.07, 0.86, 8), stem @ T(0, 0.42, 0), self.skin)
            add(ball(0.22), stem @ T(0, 0.94, 0), self.tip, emis=0.45)
        return {"head": apply(hd, (0, 1.16, 0)), "top": apply(hd, (0, 2.19, 0)), "hands": hands, "torso": torso, "hd": hd,
                "root": root, "chest": apply(torso, (0, 0.8, 0.55)), "ribbon": apply(torso, (-0.42, 0.72, 0.56))}


# ------------------------------------------------------------------ the robot
class Robot:
    def build(self, b, pos, yaw=0.0, *, face="on", apart=0.0, bob=0.0, scale=1.0, arm=0.0, seed=4):
        rnd = random.Random(seed)
        root = T(*pos) @ Ry(yaw) @ S(scale)

        def part(mesh, M, color, mat=CHAR, tex=-1, emis=0.0):
            dx, dy, dz = rnd.uniform(-1, 1), rnd.uniform(0.3, 1), rnd.uniform(-1, 1)
            if apart > 0:
                c = apply(M, (0, 0, 0))
                drop = max(0.3, c[1] + dy * 5.2 * apart - 8.5 * apart * apart)
                M = T(dx * 3.4 * apart, drop - c[1], dz * 2.4 * apart) @ M @ Rz(dx * 4 * apart) @ Rx(dz * 3 * apart)
            b.add(mesh, M, color, mat, tex, emis)

        steel, dark = "#9fb0c4", "#5b6778"
        for s in (-1, 1):
            part(box(0.66, 1.6, 0.7), root @ T(0.55 * s, 1.0, 0), dark)
            part(box(0.86, 0.3, 1.1), root @ T(0.55 * s, 0.15, 0.1), steel)
        part(rbox(2.2, 2.0, 1.25, 0.2), root @ T(0, 2.85 + bob, 0), steel)
        part(box(1.3, 0.8, 0.08), root @ T(0, 2.9 + bob, 0.66), dark)
        for i, col in enumerate(("#ff5a5a", "#ffd21f", "#4ae070")):
            part(ball(0.13), root @ T(-0.34 + 0.34 * i, 2.9 + bob, 0.72), col, emis=0.5)
        for s in (-1, 1):
            sh = root @ T(1.4 * s, 3.55 + bob, 0) @ Rz(0.14 * s) @ Rx(-arm)
            part(box(0.44, 1.7, 0.5), sh @ T(0, -0.72, 0), dark)
            part(box(0.6, 0.5, 0.64), sh @ T(0, -1.72, 0), steel)
        part(cyl(0.3, 0.3, 10), root @ T(0, 4.0 + bob, 0), dark)
        part(rbox(1.7, 1.45, 1.3, 0.2), root @ T(0, 4.82 + bob, 0), steel)
        part(quad(1.45, 1.45), root @ T(0, 4.82 + bob, 0.665), lin("#ffffff"), TEXTURED | NOSHADOW | NOAO,
             TEX["face_bot_" + face], 0.25)
        part(cyl(0.07, 0.66, 8), root @ T(0, 5.82 + bob, 0), dark)
        part(ball(0.2), root @ T(0, 6.2 + bob, 0), "#ff5a5a", emis=0.6)
        return {"head": apply(root, (0, 4.82 + bob, 0)), "top": apply(root, (0, 6.3 + bob, 0))}
