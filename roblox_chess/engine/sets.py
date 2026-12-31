"""The chess stadium and the town square. Units are studs, floors are at y = 0."""
import math
import random

import numpy as np

from engine import (Builder, NOSHADOW, UNLIT, WATER, TEXTURED, TWOSIDED, NOAO, NOISE, CHAR, STUD, WOOD, BRICK, TEX,
                    T, Rx, Ry, Rz, S, lin, box, rbox, cyl, cone, ball, prism, quad)
from pieces import SQ, TOY, WHITE

PI = math.pi
FLAT = TEXTURED | NOSHADOW | NOAO
POND = (-22.0, 1.0)


class Set:
    def __init__(self):
        self.b = Builder()
        self.lights = []
        self._cache = None

    def geom(self):
        if self._cache is None:
            self._cache = self.b.arrays()
        return self._cache


def tree(s, x, z, k=1.0, leaf="#2f8a3c", leaf2="#3fa548", leaf3="#56bb52"):
    b = s.b
    b.add(box(1.15 * k, 4.6 * k, 1.15 * k), T(x, 2.3 * k, z), "#7a4e2c")
    b.add(box(4.6 * k, 1.7 * k, 4.6 * k), T(x, 4.9 * k, z), leaf, STUD)
    b.add(box(3.4 * k, 1.5 * k, 3.4 * k), T(x, 6.5 * k, z), leaf2, STUD)
    b.add(box(2.0 * k, 1.3 * k, 2.0 * k), T(x, 7.9 * k, z), leaf3, STUD)


def bush(s, x, z, k=1.0):
    s.b.add(box(1.8 * k, 1.2 * k, 1.6 * k), T(x, 0.6 * k, z), "#3fa548", STUD)
    s.b.add(box(1.1 * k, 0.8 * k, 1.1 * k), T(x + 0.5 * k, 1.5 * k, z), "#56bb52", STUD)


def flower(s, x, z, col):
    s.b.add(box(0.12, 0.6, 0.12), T(x, 0.3, z), "#2f8a3c", NOSHADOW)
    s.b.add(box(0.46, 0.22, 0.46), T(x, 0.7, z), col, NOSHADOW)
    s.b.add(box(0.2, 0.24, 0.2), T(x, 0.73, z), "#ffd21f", NOSHADOW)


def window(b, M, w=2.0, h=2.0, frame="#f4f4f4", glass="#8fd0f6"):
    b.add(box(w + 0.36, h + 0.36, 0.2), M, frame)
    b.add(box(w, h, 0.14), M @ T(0, 0, 0.1), glass, NOSHADOW, -1, 0.12)
    b.add(box(0.12, h, 0.08), M @ T(0, 0, 0.19), frame, NOSHADOW)
    b.add(box(w, 0.12, 0.08), M @ T(0, 0, 0.19), frame, NOSHADOW)


def house(s, x, z, yaw, w, h, d, wall, roof, gable=True, door="#8a5a30", trim="#f4f4f4"):
    b = s.b
    M = T(x, 0, z) @ Ry(yaw)
    b.add(box(w, h, d), M @ T(0, h / 2, 0), wall)
    b.add(box(w + 0.2, 0.5, d + 0.2), M @ T(0, 0.25, 0), "#8d9096")
    if gable:
        rh = w * 0.34
        b.add(prism(w + 1.4, rh, d + 1.2), M @ T(0, h, 0), roof)
        b.add(box(1.2, 2.6, 1.2), M @ T(w * 0.26, h + rh * 0.62, -d * 0.2), "#a8483c")
    else:
        b.add(box(w + 1.0, 0.8, d + 1.0), M @ T(0, h + 0.4, 0), roof, STUD)
    front = d / 2
    b.add(box(2.5, 3.9, 0.2), M @ T(0, 1.95, front), trim)
    b.add(box(2.1, 3.6, 0.22), M @ T(0, 1.8, front + 0.06), door)
    b.add(box(0.24, 0.24, 0.1), M @ T(0.6, 1.8, front + 0.2), "#ffd21f")
    for sx in (-1, 1):
        for yy in ([2.6] if h < 9 else [2.6, 7.0]):
            window(b, M @ T(sx * w * 0.31, yy, front), 2.0, 2.0, trim)
    if h >= 9:
        window(b, M @ T(0, 7.0, front), 2.0, 2.0, trim)


def lamp(s, x, z):
    b = s.b
    b.add(box(0.34, 6.4, 0.34), T(x, 3.2, z), "#2c2f38")
    b.add(box(0.8, 0.3, 0.8), T(x, 0.15, z), "#2c2f38")
    b.add(box(0.95, 0.95, 0.95), T(x, 6.85, z), "#fff1b0", NOSHADOW, -1, 0.25)
    b.add(box(1.2, 0.24, 1.2), T(x, 7.45, z), "#2c2f38")


def bench(s, x, z, yaw=0.0):
    M = T(x, 0, z) @ Ry(yaw)
    for k in range(3):
        s.b.add(box(4.2, 0.2, 0.42), M @ T(0, 1.3, -0.45 + k * 0.45), "#c07a3e")
    for k in range(2):
        s.b.add(box(4.2, 0.46, 0.2), M @ T(0, 2.0 + k * 0.6, -0.72), "#c07a3e")
    for sx in (-1.8, 1.8):
        s.b.add(box(0.3, 1.2, 1.3), M @ T(sx, 0.6, 0), "#3a3d46")
        s.b.add(box(0.2, 1.6, 0.2), M @ T(sx, 2.0, -0.85), "#3a3d46")


def fence(s, x0, x1, z, col="#f4f4f4"):
    n = int(abs(x1 - x0) / 1.3) + 1
    for i in range(n):
        x = x0 + (x1 - x0) * i / max(1, n - 1)
        s.b.add(box(0.42, 1.9, 0.26), T(x, 0.95, z), col)
    for y in (0.7, 1.4):
        s.b.add(box(abs(x1 - x0), 0.26, 0.14), T((x0 + x1) / 2, y, z), col)


def square():
    s = Set()
    b = s.b
    b.add(box(260, 1.0, 260), T(0, -0.5, -20), "#4aa045", STUD)
    b.add(box(30, 0.2, 19), T(0, -0.085, 1.5), "#c2c5cb", STUD)          # plaza
    for sx in (-1, 1):
        b.add(box(0.8, 0.24, 19), T(15.4 * sx, -0.09, 1.5), "#8f939c", STUD)
    b.add(box(31.6, 0.24, 0.8), T(0, -0.09, 11.4), "#8f939c", STUD)
    b.add(box(260, 0.12, 9), T(0, -0.035, -15.5), "#50535b")             # road
    for i in range(-30, 31):
        b.add(box(2.4, 0.1, 0.34), T(i * 4.4, -0.015, -15.5), "#f2d23a", NOSHADOW)
    for zz in (-9.6, -21.4):
        b.add(box(260, 0.2, 2.8), T(0, -0.06, zz), "#d4d6da", STUD)

    cols = [("#c8372d", "#3a3f4a"), ("#1c6fc0", "#9a2f28"), ("#f2c531", "#7a4a2a"), ("#eef0f2", "#c8372d"),
            ("#3f9e56", "#54412f"), ("#e07a3a", "#2e5a86"), ("#8a5cc0", "#3a3f4a"), ("#4ab8c8", "#8a3a2c")]
    for i, x in enumerate((-47, -33, -18.5, -4, 10.5, 25, 39.5, 54)):
        w, r = cols[i % len(cols)]
        house(s, x, -31, 0, 10.5, 9.5 if i % 3 else 7.0, 8, w, r, gable=(i % 4 != 2))
    for i, z in enumerate((-8, 7, 22)):
        w, r = cols[(i + 3) % len(cols)]
        house(s, -46, z, PI / 2, 10, 8, 8, w, r)
        w, r = cols[(i + 5) % len(cols)]
        house(s, 38, z, -PI / 2, 10, 9.5, 8, w, r)
    for i, x in enumerate((-60, -36, -12, 12, 36, 60)):
        house(s, x, -52, 0, 11, 12 if i % 2 else 9, 8, cols[(i + 6) % 8][0], cols[(i + 2) % 8][1])

    for x, z, k in ((-12.5, -7.6, 1.0), (12.8, -7.8, 1.05), (-39, -24, 1.2), (-25.5, -24, 0.95), (-11.2, -25, 1.05),
                    (3.4, -25, 0.9), (17.8, -24.5, 1.1), (32.2, -25, 1.0), (47, -24, 1.15), (-34, 14, 1.1),
                    (23, -7, 0.9), (24, 14, 1.15), (-36, -9, 1.0), (19, 24, 1.0), (-22, 22, 1.2), (0, -40, 1.3),
                    (-25, -40, 1.2), (24, -41, 1.25)):
        tree(s, x, z, k)
    for x, z in ((-15.8, -8.2), (16.4, -8.4), (-10.6, -8.8), (10.8, -8.8), (17.5, 10.5), (-17.5, 12)):
        bush(s, x, z, 0.9)
    rnd = random.Random(5)
    for _ in range(70):
        x, z = rnd.choice([(rnd.uniform(-34, -16.5), rnd.uniform(9, 20)), (rnd.uniform(16.5, 30), rnd.uniform(-6, 18)),
                           (rnd.uniform(-30, -14), rnd.uniform(-8.5, -6))])
        flower(s, x, z, rnd.choice(["#ff5a6e", "#ffffff", "#b070ff", "#ff9a2a"]))
    lamp(s, -8.8, -8.4)
    lamp(s, 8.8, -8.4)
    lamp(s, -30, -10)
    lamp(s, 24, -10)
    bench(s, -11.5, 2.0, PI / 2)
    fence(s, -31, -17, -8.2)
    fence(s, 17.5, 31, -8.2)

    # pond with a sand rim and a small dock
    px, pz = POND
    b.add(box(13.6, 0.5, 10.6), T(px, -0.02, pz), "#e2cd96", STUD)
    b.add(box(12.0, 0.1, 9.0), T(px, 0.21, pz), "#1e8fd0", WATER)
    for sx in (-1, 1):
        b.add(box(0.8, 0.5, 10.6), T(px + sx * 6.4, 0.25, pz), "#e2cd96", STUD)
    for sz in (-1, 1):
        b.add(box(13.6, 0.5, 0.8), T(px, 0.25, pz + sz * 4.9), "#e2cd96", STUD)
    for i in range(6):
        b.add(box(0.7, 0.18, 2.4), T(px + 3.0 + i * 0.76, 0.62, pz + 1.6), "#a8703a", WOOD)
    for i in (0, 5):
        for sz in (-1, 1):
            b.add(box(0.3, 0.8, 0.3), T(px + 3.0 + i * 0.76, 0.4, pz + 1.6 + sz * 1.05), "#7a4e2c")
    for x, z in ((px - 5.5, pz - 3.6), (px - 4.2, pz - 3.9), (px + 5.2, pz - 3.4)):
        for k in range(3):
            b.add(box(0.18, 1.6 + 0.4 * k, 0.18), T(x + k * 0.4, 0.9 + 0.2 * k, z + 0.2 * k), "#3fa548", NOSHADOW)

    # the wall Grandma cannot get past
    b.add(box(6.4, 5.4, 0.8), T(7.0, 2.7, -3.4), "#c4604a", BRICK)
    b.add(box(6.8, 0.34, 1.1), T(7.0, 5.55, -3.4), "#8a8e98", STUD)
    return s


# ------------------------------------------------------------------ the championship
SKINS = ("#eab892", "#c68a5e", "#8a5a3c", "#f3c6a2", "#f5cd30")
SHIRTS = ("#d9363a", "#1c78d0", "#2f9a54", "#f2a81e", "#8a5cc0", "#e8e8ec", "#ff6fa8", "#28a8b8", "#3a3f4a")


def spectator(s, x, y, z, yaw, rnd):
    b = s.b
    M = T(x, y, z) @ Ry(yaw)
    skin, shirt = rnd.choice(SKINS), rnd.choice(SHIRTS)
    b.add(box(0.86, 0.9, 0.52), M @ T(0, 0.45, 0), shirt, CHAR)
    b.add(rbox(0.6, 0.56, 0.56, 0.12), M @ T(0, 1.2, 0), skin, CHAR)
    face = rnd.choice(("smile", "grin", "wow", "joy", "content", "surprised"))
    b.add(quad(0.52, 0.52), M @ T(0, 1.19, 0.285), "#ffffff", CHAR | FLAT, TEX["face_" + face])
    b.add(box(0.66, 0.2, 0.64), M @ T(0, 1.54, -0.02), rnd.choice(("#3a2414", "#1d1a22", "#c98a3a", "#f2d25a", "#e04a3a")), CHAR)
    if rnd.random() < 0.3:
        for sx in (-1, 1):
            b.add(box(0.24, 0.8, 0.28), M @ T(0.58 * sx, 1.1, 0) @ Rz(-0.35 * sx), skin, CHAR)


def hall():
    s = Set()
    b = s.b
    rnd = random.Random(8)
    half = 4 * SQ
    b.add(box(300, 1.0, 300), T(0, -1.7, -20), "#4aa045", STUD)
    b.add(box(50, 0.6, 58), T(0, -0.95, -5), "#d8cfbd", STUD)
    b.add(box(2 * half + 2.2, 0.56, 2 * half + 2.2), T(0, -0.42, 0), "#5a3420")
    b.add(box(2 * half + 0.6, 0.6, 2 * half + 0.6), T(0, -0.41, 0), "#e0b23c", emis=0.05)
    for f in range(8):
        for r in range(8):
            col = "#a86b42" if (f + r) % 2 == 0 else "#f4e2bd"
            b.add(box(SQ, 0.14, SQ), T((f - 3.5) * SQ, -0.07, (3.5 - r) * SQ), col, NOAO)

    # the champion's dais and throne behind the black side
    b.add(box(9.4, 1.3, 4.4), T(0, -0.05, -14.1), "#7a1f34")
    b.add(box(9.8, 0.2, 4.8), T(0, 0.64, -14.1), "#e0b23c", emis=0.06)
    b.add(box(3.4, 0.35, 1.6), T(0, -0.45, -11.4), "#7a1f34")
    b.add(box(3.2, 1.2, 2.0), T(0, 1.34, -15.1), "#e0b23c", emis=0.06)
    b.add(box(3.4, 5.6, 0.6), T(0, 3.54, -16.2), "#e0b23c", emis=0.06)
    b.add(box(2.6, 4.6, 0.16), T(0, 3.5, -15.85), "#8a2440")
    for sx in (-1, 1):
        b.add(box(0.5, 1.9, 2.0), T(1.85 * sx, 1.7, -15.1), "#c8922a")
        b.add(ball(0.42), T(1.5 * sx, 6.6, -16.2), "#ffd738", 0, -1, 0.25)
    b.add(ball(0.55), T(0, 6.75, -16.2), "#e8304a", 0, -1, 0.3)

    # grandstands: three sides, packed
    for k in range(4):
        y = -0.65 + 1.35 * k
        z = -20.5 - 2.3 * k
        b.add(box(46, 1.35 * (k + 1), 2.3), T(0, -0.65 + 0.675 * (k + 1) - 0.0, z), "#8d93a5" if k % 2 else "#a2a8b8")
        for i in range(30):
            if rnd.random() < 0.9:
                spectator(s, -21.8 + i * 1.5 + rnd.uniform(-0.2, 0.2), -0.65 + 1.35 * (k + 1), z, 0.0, rnd)
    for sx in (-1, 1):
        for k in range(3):
            x = sx * (17.6 + 2.2 * k)
            top = -0.65 + 1.2 * (k + 1)
            b.add(box(2.2, 1.2 * (k + 1), 26), T(x, -0.65 + 0.6 * (k + 1), -5), "#8d93a5" if k % 2 else "#a2a8b8")
            for i in range(17):
                if rnd.random() < 0.85:
                    spectator(s, x, top, -17 + i * 1.5 + rnd.uniform(-0.2, 0.2), -sx * PI / 2, rnd)

    # banner and flags
    b.add(box(22.6, 3.4, 0.3), T(0, 12.2, -30.2), "#58288c")
    b.add(quad(22.2, 3.0), T(0, 12.2, -30.03), "#ffffff", FLAT, TEX["banner"], 0.1)
    for sx in (-1, 1):
        b.add(box(0.5, 13.0, 0.5), T(11.6 * sx, 5.8, -30.4), "#e8e8ee")
    for x in (-24.6, -17.5, 17.5, 24.6):
        z = -29.5
        b.add(box(0.3, 15, 0.3), T(x, 6.5, z), "#e8e8ee")
        b.add(box(2.6, 1.6, 0.1), T(x + 1.4, 13.0, z), rnd.choice(("#e0394a", "#ffd21f", "#2f9fff", "#8a4de0")), TWOSIDED)
    for sx in (-1, 1):
        for z in (-12.6, 2.0):
            b.add(box(1.0, 5.6, 1.0), T(14.6 * sx, 2.1, z), "#f2eee4")
            b.add(box(1.5, 0.4, 1.5), T(14.6 * sx, -0.45, z), "#c9c2b0", STUD)
            b.add(box(1.5, 0.4, 1.5), T(14.6 * sx, 5.05, z), "#c9c2b0", STUD)
            b.add(ball(0.55), T(14.6 * sx, 5.75, z), "#ffd738", 0, -1, 0.3)

    # the town beyond
    cols = [("#c8372d", "#3a3f4a"), ("#1c6fc0", "#9a2f28"), ("#f2c531", "#7a4a2a"), ("#eef0f2", "#c8372d"),
            ("#3f9e56", "#54412f"), ("#e07a3a", "#2e5a86"), ("#8a5cc0", "#3a3f4a")]
    for i, x in enumerate((-60, -44, -29, -14, 2, 18, 33, 48, 63)):
        house(s, x, -55 - 3 * (i % 2), 0, 11, 17 if i % 2 else 12, 8, *cols[i % 7])
    for i, z in enumerate((-30, -10, 10)):
        house(s, -42, z, PI / 2, 10, 10, 8, *cols[(i + 2) % 7])
        house(s, 42, z, -PI / 2, 10, 11, 8, *cols[(i + 4) % 7])
    for x, z in ((-31, -30), (31, -30), (-30, -12), (30, -12), (-30, 6), (30, 6), (-24, -36), (24, -36), (-8, -42),
                 (8, -42), (-31, 18), (31, 18), (-20, 22), (20, 22)):
        tree(s, x, z, 1.1)
    return s


# ------------------------------------------------------------------ the streamer's room
def room():
    """The streamer faces +z (the webcam): chair behind him, desk in front, neon on the wall."""
    s = Set()
    b = s.b
    b.add(box(30, 0.5, 30), T(0, -0.25, 0), "#2b2340", STUD)
    b.add(box(24, 16, 0.5), T(0, 7.0, -3.75), "#2c2452", NOAO)
    for x, col in ((-3.3, "#35e8ff"), (3.3, "#ff4fb8")):
        b.add(box(0.14, 8.4, 0.1), T(x, 4.6, -3.46), col, NOSHADOW | NOAO, -1, 0.85)
    b.add(box(6.6, 0.14, 0.1), T(0, 8.86, -3.46), "#8a6aff", NOSHADOW | NOAO, -1, 0.8)
    # neon sign and poster
    b.add(box(1.96, 0.98, 0.08), T(-1.98, 6.35, -3.48), "#14101f", NOAO)
    b.add(quad(1.86, 0.88), T(-1.98, 6.35, -3.43), "#ffffff", TEXTURED | NOSHADOW | NOAO, TEX["livesign"], 0.45)
    b.add(box(1.72, 2.12, 0.08), T(2.34, 5.95, -3.48), "#e0b23c", NOAO)
    b.add(quad(1.56, 1.95), T(2.34, 5.95, -3.43), "#ffffff", TEXTURED | NOSHADOW | NOAO, TEX["poster"], 0.14)
    # shelves: a golden rook and an alien plush with a red cross on it
    for x, y in ((-2.15, 4.05), (2.2, 3.55)):
        b.add(box(2.1, 0.14, 0.62), T(x, y, -3.18), "#6a4a3a", WOOD)
    TOY.build(b, "rook", (-2.55, 4.12, -3.18), ("#ffd23a", "#fff1b0"), scale=0.4, emis=0.1)
    b.add(rbox(0.72, 0.6, 0.5, 0.2), T(-1.6, 4.42, -3.18), "#7ed646")
    for sx in (-1, 1):
        b.add(ball(0.12, 0.16, 0.07), T(-1.6 + 0.17 * sx, 4.46, -2.92), "#140e22")
        b.add(box(0.05, 0.34, 0.05), T(-1.6 + 0.2 * sx, 4.86, -3.18) @ Rz(-0.35 * sx), "#7ed646")
        b.add(ball(0.09), T(-1.6 + 0.27 * sx, 5.04, -3.18), "#ffe23a", CHAR, -1, 0.4)
    for i, col in enumerate(("#e63950", "#1c78d0", "#f2a81e", "#2f9a54")):
        b.add(box(0.2, 0.78 + 0.08 * (i % 2), 0.5), T(1.55 + 0.23 * i, 4.02 + 0.04 * (i % 2), -3.18), col)
    b.add(cyl(0.24, 0.34, 16), T(2.85, 3.79, -3.18), "#f4f4f6")
    # gaming chair
    b.add(rbox(2.9, 4.6, 0.55, 0.26), T(0, 3.45, -1.02), "#1f1c2b")
    for sx in (-1, 1):
        b.add(box(0.26, 4.1, 0.08), T(1.06 * sx, 3.45, -0.73), "#e63950")
        b.add(box(0.46, 0.26, 1.7), T(2.02 * sx, 2.62, -0.05), "#1f1c2b")
    b.add(rbox(1.56, 0.9, 0.5, 0.22), T(0, 5.92, -0.98), "#e63950")
    # desk, keyboard, mouse, mug
    b.add(box(9.4, 0.22, 2.25), T(0, 2.3, 2.05), "#4a3428", WOOD)
    b.add(box(9.4, 0.08, 0.06), T(0, 2.24, 3.2), "#35e8ff", NOSHADOW | NOAO, -1, 0.85)
    b.add(box(9.4, 2.2, 0.14), T(0, 1.1, 3.08), "#241d30")
    b.add(box(2.35, 0.1, 0.8), T(-0.25, 2.47, 1.55), "#16161e")
    rainbow = ("#ff4f6a", "#ffb13a", "#ffe23a", "#5ae070", "#35e8ff", "#5a8aff", "#b070ff", "#ff4fb8")
    for i in range(10):
        for j in range(3):
            b.add(box(0.17, 0.06, 0.18), T(-1.21 + 0.214 * i, 2.54, 1.31 + 0.23 * j), rainbow[(i + j) % 8],
                  NOSHADOW, -1, 0.4)
    b.add(rbox(0.3, 0.16, 0.48, 0.07), T(1.5, 2.49, 1.55), "#e8e8ee")
    b.add(cyl(0.27, 0.56, 18), T(2.25, 2.69, 2.0), "#f4f4f6")
    b.add(box(0.1, 0.28, 0.14), T(2.57, 2.69, 2.0), "#f4f4f6")
    # microphone on a boom arm
    b.add(box(0.11, 1.5, 0.11), T(-2.75, 3.1, 1.55), "#16161e")
    b.add(box(1.5, 0.11, 0.11), T(-2.15, 3.84, 1.35) @ Ry(0.34) @ Rz(0.06), "#16161e")
    b.add(cyl(0.22, 0.62, 16), T(-1.5, 3.62, 1.1) @ Rz(-0.5), "#2e3140")
    b.add(ball(0.23, 0.17, 0.23), T(-1.35, 3.89, 1.1) @ Rz(-0.5), "#555a6e")
    s.lights += [[0.0, 4.6, 3.4, 0.35, 0.75, 1.05, 7.5], [-3.0, 6.0, -2.4, 0.95, 0.2, 0.75, 5.5],
                 [3.0, 5.2, -2.4, 0.3, 0.45, 1.2, 5.5]]
    return s



def _tube(b, p1, p2, r, col):
    p1, p2 = np.asarray(p1, float), np.asarray(p2, float)
    d = p2 - p1
    ln = float(np.linalg.norm(d)) + 1e-6
    dn = d / ln
    a = math.atan2(dn[0], dn[2])
    bb = math.acos(max(-1.0, min(1.0, dn[1])))
    b.add(cyl(r, 1.0, 6), T(*((p1 + p2) / 2)) @ Ry(a) @ Rx(bb) @ S(1, ln, 1), col)


def fair():
    """Night lot: abandoned circus on a black lake shore, houses and bonfire west."""
    import random as _rnd
    s = Set()
    b = s.b
    R = _rnd.Random(61)
    # ground + gravel lot
    b.add(box(170, 0.5, 190), T(0, -0.26, 10), "#211c26")
    b.add(box(58, 0.12, 62), T(0, -0.06, -1), "#2c2729")
    b.add(box(11, 0.1, 95), T(-31.5, -0.05, 4), "#1b1920")          # shore road
    # lake + shore
    b.add(box(190, 0.4, 85), T(0, -0.62, 74), "#0c1622", WATER)
    b.add(box(150, 0.5, 12), T(0, -0.16, 34.5) @ Rx(0.10), "#3d362c")
    for _i in range(26):
        x = R.uniform(-48, 48)
        if 0 < x < 11:
            continue
        z = R.uniform(31.5, 39)
        k = R.uniform(0.5, 1.7)
        b.add(ball(k, k * 0.62, k * 0.85), T(x, 0.1 * k, z), R.choice(("#4a4d52", "#3c4046", "#55504a")))
    for _i in range(42):
        x = R.uniform(-46, 46)
        if -1 < x < 12:
            continue
        z = R.uniform(36.5, 42)
        b.add(cone(0.30, R.uniform(1.4, 2.4), 6), T(x, 0.55, z), R.choice(("#22331d", "#2c4023", "#1b2a18")))
    # broken pier
    for px in (-5.5, 5.5):
        for pz in (38, 43, 48):
            b.add(cyl(0.24, 3.6, 8), T(px, 0.3, pz), "#3a2f24")
    b.add(box(11.5, 0.22, 2.2), T(0, 1.55, 39) @ Rx(0.05), "#4a3a2a")
    b.add(box(7.5, 0.22, 2.2), T(-1.5, 1.35, 44.5) @ Rz(0.07) @ Rx(-0.04), "#42332a")
    # perimeter fence (west entry gap + south shore gap)
    def frun(x0, z0, x1, z1):
        ln = math.hypot(x1 - x0, z1 - z0)
        yaw = math.atan2(x1 - x0, z1 - z0)
        n = max(2, int(ln / 3.4))
        for i in range(n + 1):
            u = i / n
            b.add(box(0.22, 4.6, 0.22), T(x0 + (x1 - x0) * u, 2.3, z0 + (z1 - z0) * u), "#3d4450")
        for yy in (4.25, 2.3):
            b.add(box(0.12, 0.16, ln), T((x0 + x1) / 2, yy, (z0 + z1) / 2) @ Ry(yaw), "#454e5c")
    frun(-27, -28, -27, 15); frun(-27, 23, -27, 30); frun(27, -28, 27, 30)
    frun(-27, -28, 27, -28); frun(-27, 30, 5, 30); frun(11, 30, 27, 30)
    for gx, gz in ((-27, 15), (-27, 23), (5, 30), (11, 30)):
        b.add(box(0.4, 5.4, 0.4), T(gx, 2.7, gz), "#454e5c")
    # big top
    cx, cz = 12.0, -18.0
    for i in range(16):
        an = i / 16 * 2 * PI
        b.add(box(3.7, 6.0, 0.32), T(cx + 9.05 * math.sin(an), 3.0, cz + 9.05 * math.cos(an)) @ Ry(an),
              "#571c2c" if i % 2 else "#7c2a3e")
    b.add(cone(10.4, 6.2, 18), T(cx, 9.1, cz), "#481826")
    for i in range(18):
        an = i / 18 * 2 * PI
        b.add(ball(0.38), T(cx + 10.15 * math.sin(an), 6.12, cz + 10.15 * math.cos(an)), "#8a744a")
    b.add(cyl(0.09, 3.4, 6), T(cx, 13.6, cz), "#2c2f38")
    b.add(box(1.7, 0.85, 0.08), T(cx + 0.9, 14.8, cz), "#7e1d2c")
    edir = np.array([-0.6, 0.8])
    ex, ez = cx + edir[0] * 9.0, cz + edir[1] * 9.0
    eyaw = math.atan2(edir[0], edir[1])
    b.add(box(4.6, 5.4, 0.5), T(ex, 2.7, ez) @ Ry(eyaw), "#0a0810")        # entrance darkness
    # troupe photo + roster beside the entrance
    pm = T(ex, 3.15, ez) @ Ry(eyaw) @ T(3.7, 0, 0.35)
    b.add(box(4.8, 3.5, 0.25), pm, "#3a2c1c")
    b.add(box(4.3, 3.0, 0.14), pm @ T(0, -0.1, 0.16), "#16110d")
    for i in range(7):
        px = -1.65 + i * 0.55
        b.add(box(0.42, 0.85, 0.1), pm @ T(px, -0.92, 0.28), "#050505")
        b.add(ball(0.21, 0.25, 0.12), pm @ T(px, -0.18, 0.28), "#050505")
    for px in (-0.55, 0.55, 1.65):
        b.add(ball(0.30, 0.38, 0.14), pm @ T(px, -0.20, 0.34), "#e8e2d2")
    rm = T(ex, 3.0, ez) @ Ry(eyaw) @ T(-3.4, 0, 0.30)
    b.add(box(2.7, 3.3, 0.2), rm, "#241a12")
    for r_ in range(3):
        b.add(box(2.1, 0.16, 0.08), rm @ T(0, 0.95 - r_ * 0.85, 0.14), "#c9b896")
    # ferris wheel supports (wheel itself is animated in film)
    for sx in (-1, 1):
        b.add(box(0.75, 13.2, 0.75), T(-17 + 2.5 * sx, 5.6, -13) @ Rz(-0.21 * sx), "#39404a")
    for yy in (2.6, 5.2):
        b.add(box(5.6, 0.3, 0.3), T(-17, yy, -13), "#39404a")
    b.add(cyl(0.55, 1.6, 10), T(-17, 11.0, -13) @ Rx(PI / 2), "#565e6a")
    # carousel: platform + drum (rig rotates in film)
    b.add(cyl(6.9, 0.8, 18), T(0, 0.4, -2), "#4f3a28")
    b.add(cyl(7.1, 0.28, 18), T(0, 0.82, -2), "#6e5238")
    b.add(cyl(1.7, 3.6, 10), T(0, 2.55, -2), "#7c2a3e")
    for i in range(6):
        an = i / 6 * 2 * PI
        b.add(box(1.1, 2.2, 0.14), T(1.72 * math.sin(an), 2.6, -2 + 1.72 * math.cos(an)) @ Ry(an), "#c9b896")
    # strongman booth
    sm = T(-13, 0, 7) @ Ry(PI / 2)
    b.add(box(6.4, 0.7, 4.8), sm @ T(0, 0.35, 0), "#5a4632")
    b.add(box(0.45, 5.6, 5.2), sm @ T(0, 3.4, -2.5), "#6e2233")
    for i in range(4):
        b.add(box(0.16, 5.6, 0.9), sm @ T(0.3, 3.4, -2.2 + i * 1.35), "#8a3049")
    for sx in (-1, 1):
        b.add(box(0.38, 8.2, 0.38), sm @ T(0.2, 4.1, -2.7 + (2.4 if sx > 0 else -2.4)), "#3a2c1c")
    b.add(box(0.4, 0.4, 5.6), sm @ T(0.2, 8.1, -2.5), "#3a2c1c")
    b.add(cone(0.58, 1.15, 10), sm @ T(0.2, 7.3, -2.5), "#c9a227", CHAR, -1, 0.15)
    b.add(box(0.7, 0.9, 1.6), sm @ T(0.45, 2.3, -2.2), "#a12334")
    # ticket booth + rules board
    tb = T(-21, 0, 15) @ Ry(PI / 2)
    b.add(box(4.6, 4.4, 3.6), tb @ T(0, 2.2, 0), "#472635")
    b.add(prism(5.2, 1.5, 4.2), tb @ T(0, 4.4, 0), "#2b1a24")
    b.add(box(0.16, 1.7, 2.7), tb @ T(1.85, 2.7, 0), "#0d0a10")
    b.add(box(0.8, 0.2, 3.1), tb @ T(2.1, 1.65, 0), "#5a4632")
    b.add(box(0.2, 1.35, 4.5), tb @ T(2.0, 5.3, 0), "#2e1a24")
    b.add(box(0.3, 3.4, 0.3), T(-18.4, 1.7, 18.5), "#3a2a20")
    b.add(box(0.2, 2.7, 3.8), T(-18.4, 3.4, 18.5) @ Ry(PI / 2), "#33241a")
    # ring toss booth
    rt = T(16, 0, 9) @ Ry(-PI / 2)
    b.add(box(5.2, 1.5, 1.3), rt @ T(0, 0.75, 0.8), "#4f3a28")
    b.add(box(5.2, 4.8, 0.35), rt @ T(0, 2.9, -1.6), "#3d2c4a")
    b.add(box(5.6, 0.18, 2.6), rt @ T(0, 5.5, -0.4) @ Rx(0.35), "#571c2c")
    for r_ in range(3):
        for i in range(5):
            b.add(cyl(0.14, 0.7, 7), rt @ T(-2 + i * 1.0, 1.9 + r_ * 1.15, -1.25),
                  ("#7c2a3e", "#c9a227", "#3fa08a")[ (i + r_) % 3 ])
    # string light poles + sagging bulbs
    poles = [(-20, 2), (-8, -9), (6, -14), (18, -5), (21, 11), (9, 17), (-7, 21), (-21, 22), (-24, 10)]
    for (px, pz) in poles:
        b.add(box(0.28, 6.8, 0.28), T(px, 3.4, pz), "#2c2620")
    links = [(0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (5, 6), (6, 7), (7, 8), (8, 0), (1, 6), (2, 5)]
    for (ia, ib) in links:
        p1 = np.array([poles[ia][0], 6.7, poles[ia][1]], float)
        p2 = np.array([poles[ib][0], 6.7, poles[ib][1]], float)
        ln = float(np.linalg.norm(p2 - p1))
        nb = max(2, int(ln / 1.35))
        prev = None
        for k in range(nb + 1):
            u = k / nb
            pos = p1 * (1 - u) + p2 * u
            pos[1] -= 1.25 * 4 * u * (1 - u)
            if prev is not None:
                _tube(b, prev, pos, 0.03, "#100d14")
            if R.random() < 0.82:
                b.add(ball(0.11), T(*(pos + [0, -0.14, 0])), "#ffca7a", NOSHADOW, -1, 1.25)
            prev = pos.copy()
    # houses along the shore road (west), bonfire pit stones, dead trees
    house(s, -40, -14, PI / 2, 10, 7, 9, "#453d4d", "#26222e", trim="#565c66")
    house(s, -41, -3, PI / 2, 9, 6, 8, "#3d3542", "#211d28", trim="#565c66")
    house(s, -40, 7, PI / 2, 11, 8, 9, "#4a3f38", "#2a2326", trim="#5a6068")
    house(s, -41, 27, PI / 2 + 0.12, 9, 6, 8, "#3a3444", "#211d28", trim="#565c66")
    house(s, -47, -25, PI / 2 - 0.2, 10, 7, 9, "#403842", "#26222e", trim="#565c66")
    for i in range(13):
        an = i / 13 * 2 * PI
        b.add(ball(R.uniform(0.35, 0.5)), T(-34 + 2.3 * math.cos(an), 0.25, 19 + 2.3 * math.sin(an)), "#4a4d52")
    for i in range(5):
        b.add(cyl(0.22, 3.4, 7), T(-37.5 + (i % 3) * 0.5, 0.25 + (i // 3) * 0.45, 16.5 + (i % 2) * 0.5) @ Rz(PI / 2) @ Ry(0.3 * i), "#3a2a1c")
    for (tx, tz) in ((24, -24), (25.5, 16), (-24, -25), (15, 25), (22, 2)):
        b.add(cyl(0.34, 5.2, 7), T(tx, 2.6, tz) @ Rz(0.06), "#17121c")
        for ba in (0.7, 2.4, 4.1):
            b.add(box(0.16, 2.6, 0.16), T(tx, 5.4, tz) @ Ry(ba) @ Rz(0.75), "#17121c")
    lamp(s, -29, -6); lamp(s, -29, 10); lamp(s, -29, 26)
    s.lights.append([-34, 2.6, 19, 1.0, 0.52, 0.24, 21])
    s.lights.append([0, 17, -4, 0.20, 0.25, 0.38, 95])
    return s



def ocean():
    """Open ocean for the Version 3 descent film: surface at y=0, seabed top at y=-30.
    Added for the V3 ocean story only; hall/square/room/fair (V1/V2 worlds) are unchanged."""
    s = Set()
    b = s.b
    rnd = random.Random(99)
    # seabed + terrain bumps
    b.add(box(900, 2, 900), T(0, -31, 0), "#4a463e", STUD)
    cols = ["#6a6050", "#55584e", "#756656", "#4e554e"]
    for _ in range(46):
        x = rnd.uniform(-70, 70); z = rnd.uniform(-60, 60); r = rnd.uniform(1.5, 5.0)
        if abs(x) < 8 and abs(z - 2) < 8:
            continue
        b.add(ball(r, r * 0.45, r * 0.8, 10, 6), T(x, -30 + r * 0.12, z), rnd.choice(cols))
    # rock pinnacles the descending ball passes (parallax = real downward movement)
    for (x, z, r, h) in ((-5.4, -7, 3.2, 15), (-5.8, -14, 3.8, 19), (5.4, -7, 3.2, 14),
                         (5.9, -14, 4.0, 20), (-6.2, 4, 2.8, 12), (6.3, 5, 2.9, 13)):
        b.add(cone(r, h, 9), T(x, -30 + h / 2, z), "#4e5a5e")
        b.add(cone(r * 0.55, h * 0.5, 8), T(x + r * 0.35, -30 + h * 1.05, z + 0.4), "#57645f")
        b.add(ball(r * 0.8, r * 0.5, r * 0.7, 9, 6), T(x + r * 0.5, -30 + r * 0.3, z + r * 0.6), "#5d665c")
    for (x, z, r, h) in ((-11, -28, 7, 30), (12, -30, 8, 34), (-12, -36, 9, 36), (11, -38, 8, 32)):
        b.add(cone(r, h, 8), T(x, -30 + h / 2, z), "#3d4c52")
    # shallow rocks just under the surface, with green clumps
    for (x, y, z, r) in ((-7.8, -5, -8, 2.2), (8.2, -6, -9, 2.5), (-8.4, -4, -2, 1.9), (8.6, -5, -1, 2.1)):
        b.add(ball(r, r * 0.7, r * 0.85, 10, 7), T(x, y, z), "#5a6a66")
        b.add(ball(r * 0.55, r * 0.3, r * 0.5, 8, 6), T(x, y + r * 0.55, z), "#3e7d46")
    # water surface (seen from above at the start/end, from below while descending)
    b.add(box(900, 0.15, 900), T(0, 0.075, 0), "#1e8fd0", WATER)
    # rocky islets at the edges of the wide surface shots
    b.add(cone(4.5, 5, 10), T(-8.5, 1.0, -16), "#55604c")
    b.add(ball(3.2, 1.4, 3.2, 10, 7), T(-8.5, 3.4, -16), "#4a7d3c")
    b.add(cone(5.5, 6.5, 10), T(11, 1.4, -21), "#505c46")
    b.add(ball(4.0, 1.7, 4.0, 10, 7), T(11, 4.6, -21), "#457538")
    # wave swells so the surface is undulating water, not a flat sheet
    for _ in range(22):
        x = rnd.uniform(-30, 30); z = rnd.uniform(-28, 22)
        if abs(x) < 7 and z > 3:
            continue   # keep the camera's descent corridor clear (no geometry at the lens)
        b.add(ball(rnd.uniform(5, 10), 0.55, rnd.uniform(1.4, 2.4), 12, 6), T(x, 0.05, z), rnd.choice(["#2a9fd8", "#1e8fd0", "#35a8de"]), WATER)
    # a sunken wreck on the seabed, right-background of the wide bottom shot
    b.add(box(7.5, 1.3, 2.6), T(14, -29.1, -10) @ Ry(0.5) @ Rz(0.10), "#4a3a2c", WOOD)
    b.add(cyl(0.22, 6.5, 8), T(15.5, -26.5, -11) @ Rz(0.35), "#5a4630", WOOD)
    b.add(box(2.6, 2.2, 0.12), T(13.2, -27.4, -9.2) @ Ry(0.5) @ Rz(0.15), "#8a7a5c")
    s.lights.append([0, -4, 14, 0.35, 0.55, 0.75, 70])
    s.lights.append([0, -24, 12, 0.20, 0.34, 0.50, 55])
    return s


def space():
    """Deep-space starfield for the Version 3 fact film: a far shell of stars and faint
    nebulae behind the action (camera looks toward -z; the near corridor stays empty).
    Added for the V3 space-facts film only; V1/V2 sets are unchanged."""
    s = Set()
    b = s.b
    rnd = random.Random(7)
    for _ in range(320):
        x = rnd.uniform(-95, 95); y = rnd.uniform(-50, 65); z = rnd.uniform(-140, -75)
        r = rnd.uniform(0.12, 0.45)
        b.add(ball(r, r, r, 8, 6), T(x, y, z), rnd.choice(["#ffffff", "#cfe4ff", "#ffe9b0", "#9fd0ff"]),
              emis=rnd.uniform(1.2, 2.6))
    for _ in range(26):  # a few bright stars
        x = rnd.uniform(-80, 80); y = rnd.uniform(-40, 55); z = rnd.uniform(-130, -80)
        b.add(ball(0.7, 0.7, 0.7, 8, 6), T(x, y, z), "#ffffff", emis=3.0)
    for (x, y, z, r, col) in ((-45, 18, -120, 16, "#2c356e"), (38, -22, -125, 20, "#173d4d"),
                             (55, 30, -130, 13, "#3d2358"), (-30, -34, -115, 12, "#26355e")):
        b.add(ball(r, r * 0.55, r * 0.3, 12, 8), T(x, y, z), col, emis=0.18)   # faint nebulae
    for (x, y, z, r) in ((-24, -13, -58, 2.6), (27, 9, -66, 3.2), (34, -19, -52, 2.0), (-33, 14, -70, 3.8)):
        b.add(ball(r, r * 0.85, r * 0.9, 10, 7), T(x, y, z), "#7a766c")       # distant rocky planetoids
        b.add(ball(r * 0.35, r * 0.2, r * 0.3, 8, 5), T(x + r * 0.4, y + r * 0.5, z + r * 0.7), "#8d887d")
    s.lights.append([0, 5, 12, 0.55, 0.65, 0.85, 45])
    s.lights.append([-8, -2, 6, 0.30, 0.40, 0.60, 30])
    return s


def arena():
    """Dodgeball stadium for the Roblox-style battle film: court with red/blue team halves
    (top y=0.17), tiered stands with crowd dots, floodlight pylons, scoreboard.
    Added for the battle film only; other sets unchanged."""
    s = Set()
    b = s.b
    rnd = random.Random(21)
    b.add(box(170, 0.4, 170), T(0, -0.55, 0), "#141824")            # outer ground (top -0.35)
    b.add(box(46, 0.5, 32), T(0, -0.15, 0), "#39415a")              # court base (top 0.1)
    b.add(box(22.5, 0.1, 31), T(-11.4, 0.12, 0), "#6e262c")         # BRO red half (top 0.17)
    b.add(box(22.5, 0.1, 31), T(11.4, 0.12, 0), "#26355e")          # ACE blue half
    b.add(box(0.35, 0.12, 31), T(0, 0.15, 0), "#e8ecf4")            # centre line
    b.add(cyl(3.4, 0.12, 28), T(0, 0.15, 0), "#55607a")             # centre disc
    b.add(cyl(2.6, 0.14, 28), T(0, 0.16, 0), "#39415a")
    tiers = [(20.5, 1.6), (23.5, 3.4), (26.5, 5.4)]                 # (distance, height)
    for (dist, h) in tiers:
        col = "#2a3040" if h < 3 else "#323a4e"
        b.add(box(56, h, 3), T(0, h / 2 - 0.3, -dist), col)
        b.add(box(56, h, 3), T(0, h / 2 - 0.3, dist), col)
        b.add(box(3, h, 44), T(-dist, h / 2 - 0.3, 0), col)
        b.add(box(3, h, 44), T(dist, h / 2 - 0.3, 0), col)
    ccols = ["#c9d2e0", "#e8a0a0", "#a0c8e8", "#e8d88a", "#b8e8b0", "#e8e8e8"]
    for _ in range(150):                                            # crowd dots on the tiers
        side = rnd.randrange(4)
        dist, h = tiers[rnd.randrange(3)]
        along = rnd.uniform(-26, 26)
        u = rnd.uniform(-1.1, 1.1)
        if side == 0:
            x, z = along, -dist + u
        elif side == 1:
            x, z = along, dist + u
        elif side == 2:
            x, z = -dist + u, along * 0.8
        else:
            x, z = dist + u, along * 0.8
        b.add(ball(0.32, 0.45, 0.32, 6, 5), T(x, h - 0.05 + rnd.uniform(0, 0.4), z), rnd.choice(ccols))
    for (px, pz) in ((-25, -18), (25, -18), (-25, 18), (25, 18)):   # floodlight pylons
        b.add(cyl(0.35, 13, 8), T(px, 6.2, pz), "#454e63")
        b.add(box(3.4, 1.5, 0.5), T(px, 13.2, pz), "#2c3345")
        for lx in (-1.1, 0.0, 1.1):
            b.add(ball(0.28, 0.28, 0.28, 6, 5), T(px + lx, 13.2, pz + (0.35 if pz < 0 else -0.35)), "#ffffff", emis=2.6)
    b.add(box(15, 5.5, 0.7), T(0, 11.5, -28), "#1c2233")            # scoreboard
    b.add(box(13.4, 4.2, 0.25), T(0, 11.5, -27.55), "#59d8ff", emis=0.8)
    b.add(box(13.4, 0.5, 0.27), T(0, 9.9, -27.55), "#0d4a66")
    for sx in (-23, 23):
        b.add(cyl(0.4, 9, 8), T(sx, 4.2, -28), "#454e63")
    s.lights.append([-24, 13, -17, 0.9, 0.95, 1.05, 55])
    s.lights.append([24, 13, -17, 0.9, 0.95, 1.05, 55])
    s.lights.append([-24, 13, 17, 0.85, 0.9, 1.0, 45])
    s.lights.append([24, 13, 17, 0.85, 0.9, 1.0, 45])
    return s


def city():
    """Night-city battlefield for the sky-fight film: street grid, seeded towers (h 8-30) with
    lit windows, centre plaza kept clear for the floating fighters. Dusk palette."""
    s = Set()
    b = s.b
    rnd = random.Random(99)
    b.add(box(240, 0.4, 240), T(0, -0.2, 0), "#14161f")          # ground/asphalt (top 0)
    b.add(box(240, 0.06, 7), T(0, 0.03, 0), "#1d2030")           # street EW
    b.add(box(7, 0.06, 240), T(0, 0.03, 0), "#1d2030")           # street NS
    pal = ["#232838", "#2b3044", "#1d2333", "#333a4d", "#252b3d", "#2e2a33"]
    win_cols = ["#ffd76a", "#ffb03c", "#9fd0ff", "#ffe9b0"]
    for gx in range(-4, 5):
        for gz in range(-4, 5):
            if gx == 0 and gz == 0:
                continue
            cx, cz = gx * 26 + rnd.uniform(-3, 3), gz * 26 + rnd.uniform(-3, 3)
            if abs(cx) < 13 and abs(cz) < 13:
                continue
            if cz > 2 and abs(cx) < 36:
                continue   # south camera corridor: no foreground towers blocking the sky fight
            h = rnd.uniform(9, 30) * (1.0 - 0.35 * max(0.0, (abs(gx) + abs(gz) - 3) / 6))
            w = rnd.uniform(10, 16)
            dpt = rnd.uniform(10, 16)
            col = pal[rnd.randrange(len(pal))]
            b.add(box(w, h, dpt), T(cx, h / 2, cz), col)
            if rnd.random() < 0.5:                                # rooftop box/tower
                b.add(box(w * 0.35, rnd.uniform(1.5, 3.5), dpt * 0.35), T(cx + rnd.uniform(-2, 2), h + 1.0, cz), col)
            for _ in range(rnd.randrange(6, 16)):                 # lit windows, street faces
                side = rnd.randrange(4)
                wx = cx + rnd.uniform(-w / 2 + 1, w / 2 - 1)
                wz = cz + rnd.uniform(-dpt / 2 + 1, dpt / 2 - 1)
                wy = rnd.uniform(2.5, h - 1.5)
                wc = win_cols[rnd.randrange(len(win_cols))]
                if side == 0:
                    b.add(box(0.9, 1.2, 0.12), T(wx, wy, cz + dpt / 2 + 0.07), wc, emis=1.1)
                elif side == 1:
                    b.add(box(0.9, 1.2, 0.12), T(wx, wy, cz - dpt / 2 - 0.07), wc, emis=1.1)
                elif side == 2:
                    b.add(box(0.12, 1.2, 0.9), T(cx + w / 2 + 0.07, wy, wz), wc, emis=1.1)
                else:
                    b.add(box(0.12, 1.2, 0.9), T(cx - w / 2 - 0.07, wy, wz), wc, emis=1.1)
    s.lights.append([0, 34, 14, 0.75, 0.65, 0.55, 80])           # dusk key
    s.lights.append([-30, 26, -20, 0.4, 0.5, 0.8, 90])           # cool fill
    s.lights.append([30, 22, -26, 0.9, 0.45, 0.25, 90])          # warm rim (city glow)
    return s


_MAKERS = {"hall": hall, "square": square, "room": room, "fair": fair, "ocean": ocean, "space": space,
           "arena": arena, "city": city}
_SETS = {}


def get_set(name):
    if name not in _SETS:
        _SETS[name] = _MAKERS[name]()
    return _SETS[name]
