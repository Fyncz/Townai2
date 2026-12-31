"""Chunky toy chess pieces. The board has SQ-stud squares; M places the foot of the piece."""
import math

from engine import CHAR, S, T, Rx, Ry, Rz, box, rbox, cyl, cone, ball

PI = math.pi
SQ = 2.6
HEIGHT = {"pawn": 2.9, "rook": 3.35, "knight": 3.75, "bishop": 3.9, "queen": 4.6, "king": 5.2}
BLACK = ("#3b3350", "#8a6ad0")   # Rex: deep violet with a lighter trim
WHITE = ("#f7f2e4", "#e0b84a")   # Zorp: ivory with a gold trim


def square_pos(name):
    """'a1' ... 'h8' -> world (x, z). White sits on the camera side (+z)."""
    f, r = ord(name[0]) - 97, int(name[1]) - 1
    return ((f - 3.5) * SQ, (3.5 - r) * SQ)


def draw(add, kind, M, side=WHITE, emis=0.0):
    col, trim = side

    def p(mesh, m, c=col, e=emis):
        add(mesh, m, c, CHAR, -1, e)

    wide = {"pawn": 0.82, "rook": 0.94, "knight": 0.94, "bishop": 0.94, "queen": 1.02, "king": 1.08}[kind]
    p(cyl(wide, 0.32, 22), M @ T(0, 0.16, 0))
    p(cyl(wide * 0.86, 0.14, 22), M @ T(0, 0.38, 0), trim)
    p(cyl(wide * 0.7, 0.2, 22), M @ T(0, 0.54, 0))
    if kind == "pawn":
        p(cyl(0.56, 1.25, 18, r2=0.27), M @ T(0, 1.24, 0))
        p(cyl(0.52, 0.16, 18), M @ T(0, 1.9, 0), trim)
        p(ball(0.52, 0.52, 0.52, 18, 12), M @ T(0, 2.38, 0))
    elif kind == "rook":
        p(cyl(0.68, 1.75, 18, r2=0.56), M @ T(0, 1.5, 0))
        p(cyl(0.72, 0.16, 18), M @ T(0, 2.42, 0), trim)
        p(cyl(0.84, 0.46, 18), M @ T(0, 2.72, 0))
        for i in range(6):
            a = i / 6 * 2 * PI
            p(box(0.42, 0.42, 0.26), M @ T(0.68 * math.sin(a), 3.14, 0.68 * math.cos(a)) @ Ry(a))
    elif kind == "knight":   # a horse head looking toward +z
        p(rbox(0.86, 1.75, 0.96, 0.3), M @ T(0, 1.45, -0.14) @ Rx(0.2))
        p(rbox(0.9, 0.98, 1.2, 0.34), M @ T(0, 2.55, 0.1) @ Rx(0.22))
        p(rbox(0.74, 0.66, 0.95, 0.24), M @ T(0, 2.22, 0.92) @ Rx(0.5))
        for s in (-1, 1):
            p(cone(0.2, 0.68, 8), M @ T(0.28 * s, 3.3, -0.14) @ Rz(-0.18 * s))
            p(ball(0.13), M @ T(0.45 * s, 2.72, 0.44), "#15101f")
            p(ball(0.045), M @ T(0.51 * s, 2.77, 0.5), "#ffffff", 0.7)
            p(ball(0.08), M @ T(0.22 * s, 2.06, 1.36), "#15101f")
        for i, (y, z) in enumerate(((3.04, -0.52), (2.64, -0.66), (2.2, -0.74), (1.76, -0.76), (1.32, -0.74))):
            p(rbox(0.28, 0.46, 0.34, 0.1), M @ T(0, y, z) @ Rx(0.3), trim)
    elif kind == "bishop":
        p(cyl(0.66, 1.95, 18, r2=0.26), M @ T(0, 1.6, 0))
        p(cyl(0.56, 0.18, 18), M @ T(0, 2.56, 0), trim)
        p(ball(0.54, 0.72, 0.54, 18, 12), M @ T(0, 3.22, 0))
        p(box(0.11, 0.72, 0.12), M @ T(0.08, 3.32, 0.5) @ Rz(-0.6), trim)
        p(ball(0.2), M @ T(0, 4.02, 0))
    elif kind == "queen":
        p(cyl(0.72, 2.5, 18, r2=0.3), M @ T(0, 1.88, 0))
        p(cyl(0.62, 0.18, 18), M @ T(0, 3.14, 0), trim)
        p(cyl(0.34, 0.72, 18, r2=0.7), M @ T(0, 3.58, 0))
        for i in range(8):
            a = i / 8 * 2 * PI
            p(ball(0.16), M @ T(0.62 * math.sin(a), 4.06, 0.62 * math.cos(a)), trim)
        p(ball(0.34), M @ T(0, 4.18, 0))
    elif kind == "king":
        p(cyl(0.8, 2.85, 18, r2=0.38), M @ T(0, 2.05, 0))
        p(cyl(0.72, 0.2, 18), M @ T(0, 3.48, 0), trim)
        p(cyl(0.44, 0.76, 18, r2=0.72), M @ T(0, 3.94, 0))
        p(cyl(0.74, 0.14, 18), M @ T(0, 4.38, 0), trim)
        p(box(0.3, 1.06, 0.3), M @ T(0, 4.96, 0), trim)
        p(box(0.82, 0.3, 0.3), M @ T(0, 5.06, 0), trim)


class Toy:
    """A piece as a little actor: hop, tip over, spin."""

    def build(self, b, kind, pos, side=WHITE, yaw=0.0, *, tip=0.0, tip_dir=0.0, spin=0.0, squash=1.0, scale=1.0, emis=0.0):
        foot = {"pawn": 0.8, "rook": 0.92, "knight": 0.92, "bishop": 0.92, "queen": 1.0, "king": 1.06}[kind]
        M = T(*pos) @ Ry(yaw + spin)
        if tip:
            d = tip_dir - yaw - spin
            M = M @ Ry(d) @ T(0, 0, foot * scale) @ Rx(tip) @ T(0, 0, -foot * scale) @ Ry(-d)
        M = M @ S(scale * (2 - squash) ** 0.5, scale * squash, scale * (2 - squash) ** 0.5)
        draw(b.add, kind, M, side, emis)


TOY = Toy()
