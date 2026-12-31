"""Python side of the renderer: meshes, transforms, textures, sprites and the C++ binding."""
import ctypes
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
FONTS = os.path.join(HERE, "..", "fonts")

NOSHADOW, UNLIT, WATER, TEXTURED, BRICK, GRID, CHAR, TWOSIDED, GRASS, NOAO, WOOD, NOISE, STUD = [1 << i for i in range(13)]

_lib = ctypes.CDLL(os.path.join(HERE, "librender.so"))


def lin(c):
    """sRGB hex string or 0..1 tuple -> linear RGB."""
    if isinstance(c, str):
        c = c.lstrip("#")
        c = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = np.asarray(c, np.float32)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4).astype(np.float32)


def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def smooth(a, b, x):
    t = clamp((x - a) / (b - a)) if b != a else float(x >= a)
    return t * t * (3 - 2 * t)


def ease_out_back(t, s=1.7):
    t = clamp(t) - 1
    return 1 + (s + 1) * t ** 3 + s * t ** 2


# ------------------------------------------------------------------ transforms
def T(x, y=None, z=None):
    if y is None:
        x, y, z = x
    M = np.eye(4)
    M[:3, 3] = (x, y, z)
    return M


def Rx(a):
    c, s = math.cos(a), math.sin(a)
    M = np.eye(4)
    M[1, 1], M[1, 2], M[2, 1], M[2, 2] = c, -s, s, c
    return M


def Ry(a):
    c, s = math.cos(a), math.sin(a)
    M = np.eye(4)
    M[0, 0], M[0, 2], M[2, 0], M[2, 2] = c, s, -s, c
    return M


def Rz(a):
    c, s = math.cos(a), math.sin(a)
    M = np.eye(4)
    M[0, 0], M[0, 1], M[1, 0], M[1, 1] = c, -s, s, c
    return M


def S(x, y=None, z=None):
    y = x if y is None else y
    z = x if z is None else z
    M = np.eye(4)
    M[0, 0], M[1, 1], M[2, 2] = x, y, z
    return M


def apply(M, p):
    return M[:3, :3] @ np.asarray(p, float) + M[:3, 3]


# ------------------------------------------------------------------ meshes
def _mesh(P, N, UV=None):
    P = np.asarray(P, np.float32).reshape(-1, 3, 3)
    N = np.asarray(N, np.float32).reshape(-1, 3, 3)
    if UV is None:
        UV = np.zeros((len(P), 3, 2), np.float32)
    return P, N, np.asarray(UV, np.float32).reshape(-1, 3, 2)


def _quads(faces):
    P, N, U = [], [], []
    uvq = [(0, 1), (1, 1), (1, 0), (0, 0)]
    for pts, n in faces:
        for tri in ((0, 1, 2), (0, 2, 3)):
            P.append([pts[i] for i in tri])
            N.append([n] * 3)
            U.append([uvq[i] for i in tri])
    return _mesh(P, N, U)


@lru_cache(maxsize=None)
def box(w, h, d):
    x, y, z = w / 2, h / 2, d / 2
    return _quads([
        ([(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)], (0, 0, 1)),
        ([(x, -y, -z), (-x, -y, -z), (-x, y, -z), (x, y, -z)], (0, 0, -1)),
        ([(x, -y, z), (x, -y, -z), (x, y, -z), (x, y, z)], (1, 0, 0)),
        ([(-x, -y, -z), (-x, -y, z), (-x, y, z), (-x, y, -z)], (-1, 0, 0)),
        ([(-x, y, z), (x, y, z), (x, y, -z), (-x, y, -z)], (0, 1, 0)),
        ([(-x, -y, -z), (x, -y, -z), (x, -y, z), (-x, -y, z)], (0, -1, 0)),
    ])


@lru_cache(maxsize=None)
def rbox(w, h, d, r=0.08):
    """Box with rounded edges and smooth normals (toy look)."""
    half = np.array([w / 2, h / 2, d / 2])
    r = min(r, float(half.min()) * 0.98)

    def coords(a):
        return [-a, -a + r * 0.45, -a + r, a - r, a - r * 0.45, a]

    P, N = [], []
    for k in range(3):
        u, v = [i for i in range(3) if i != k]
        for s in (1, -1):
            us, vs = coords(half[u]), coords(half[v])
            grid = np.zeros((6, 6, 3))
            nrm = np.zeros((6, 6, 3))
            for i in range(6):
                for j in range(6):
                    p = np.zeros(3)
                    p[k], p[u], p[v] = s * half[k], us[i], vs[j]
                    inner = np.clip(p, -(half - r), half - r)
                    n = p - inner
                    n /= np.linalg.norm(n)
                    grid[i, j] = inner + n * r
                    nrm[i, j] = n
            for i in range(5):
                for j in range(5):
                    q = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
                    for tri in ((0, 1, 2), (0, 2, 3)):
                        P.append([grid[q[t]] for t in tri])
                        N.append([nrm[q[t]] for t in tri])
    P = np.array(P)
    keep = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-9
    return _mesh(P[keep], np.array(N)[keep])


@lru_cache(maxsize=None)
def cyl(r, h, seg=14, r2=None, caps=True):
    r2 = r if r2 is None else r2
    P, N = [], []
    for i in range(seg):
        a0, a1 = 2 * math.pi * i / seg, 2 * math.pi * (i + 1) / seg
        c0, s0, c1, s1 = math.cos(a0), math.sin(a0), math.cos(a1), math.sin(a1)
        b0, b1 = (r * c0, -h / 2, r * s0), (r * c1, -h / 2, r * s1)
        t0, t1 = (r2 * c0, h / 2, r2 * s0), (r2 * c1, h / 2, r2 * s1)
        ny = (r - r2) / max(h, 1e-6)
        n0 = np.array([c0, ny, s0]); n0 /= np.linalg.norm(n0)
        n1 = np.array([c1, ny, s1]); n1 /= np.linalg.norm(n1)
        P.append([b0, b1, t1]); N.append([n0, n1, n1])
        if r2 > 1e-6:
            P.append([b0, t1, t0]); N.append([n0, n1, n0])
        if caps:
            if r2 > 1e-6:
                P.append([(0, h / 2, 0), t0, t1]); N.append([(0, 1, 0)] * 3)
            P.append([(0, -h / 2, 0), b1, b0]); N.append([(0, -1, 0)] * 3)
    return _mesh(P, N)


def cone(r, h, seg=14):
    return cyl(r, h, seg, r2=0.0)


@lru_cache(maxsize=None)
def ball(rx, ry=None, rz=None, seg=12, rings=8):
    ry = rx if ry is None else ry
    rz = rx if rz is None else rz
    P, N = [], []

    def pt(i, j):
        th = 2 * math.pi * i / seg
        ph = -math.pi / 2 + math.pi * j / rings
        n = np.array([math.cos(ph) * math.cos(th), math.sin(ph), math.cos(ph) * math.sin(th)])
        nn = n / np.array([rx, ry, rz])
        return n * np.array([rx, ry, rz]), nn / np.linalg.norm(nn)

    for i in range(seg):
        for j in range(rings):
            q = [pt(i, j), pt(i + 1, j), pt(i + 1, j + 1), pt(i, j + 1)]
            tris = []
            if j > 0:
                tris.append((0, 1, 2))
            if j < rings - 1:
                tris.append((0, 2, 3))
            for tri in tris:
                P.append([q[t][0] for t in tri])
                N.append([q[t][1] for t in tri])
    return _mesh(P, N)


@lru_cache(maxsize=None)
def prism(w, h, d):
    """Gable roof: base at y=0, ridge along z."""
    x, z = w / 2, d / 2
    a, b, c = (-x, 0, z), (x, 0, z), (0, h, z)
    a2, b2, c2 = (-x, 0, -z), (x, 0, -z), (0, h, -z)
    nl = np.array([-h, x, 0]); nl /= np.linalg.norm(nl)
    nr = np.array([h, x, 0]); nr /= np.linalg.norm(nr)
    P = [[a, b, c], [b2, a2, c2], [a, c, c2], [a, c2, a2], [b, b2, c2], [b, c2, c], [a, a2, b2], [a, b2, b]]
    N = [[(0, 0, 1)] * 3, [(0, 0, -1)] * 3, [nl] * 3, [nl] * 3, [nr] * 3, [nr] * 3, [(0, -1, 0)] * 3, [(0, -1, 0)] * 3]
    return _mesh(P, N)


@lru_cache(maxsize=None)
def quad(w, h):
    x, y = w / 2, h / 2
    return _quads([([(-x, -y, 0), (x, -y, 0), (x, y, 0), (-x, y, 0)], (0, 0, 1))])


@lru_cache(maxsize=None)
def star(ro=0.5, ri=0.22, depth=0.12, n=5):
    pts = []
    for i in range(2 * n):
        a = math.pi / 2 + i * math.pi / n
        r = ro if i % 2 == 0 else ri
        pts.append((r * math.cos(a), r * math.sin(a)))
    P, N = [], []
    z = depth / 2
    for i in range(2 * n):
        (x0, y0), (x1, y1) = pts[i], pts[(i + 1) % (2 * n)]
        P.append([(0, 0, z * 1.6), (x0, y0, z), (x1, y1, z)]); N.append([(0, 0, 1)] * 3)
        P.append([(0, 0, -z * 1.6), (x1, y1, -z), (x0, y0, -z)]); N.append([(0, 0, -1)] * 3)
        e = np.array([y1 - y0, x0 - x1, 0.0]); e /= np.linalg.norm(e)
        P.append([(x0, y0, z), (x0, y0, -z), (x1, y1, -z)]); N.append([e] * 3)
        P.append([(x0, y0, z), (x1, y1, -z), (x1, y1, z)]); N.append([e] * 3)
    return _mesh(P, N)


# ------------------------------------------------------------------ geometry builder
class Builder:
    def __init__(self):
        self.chunks = []

    def add(self, mesh, M=None, color="#ffffff", mat=0, tex=-1, emis=0.0):
        P, N, UV = mesh
        n = len(P)
        if M is not None:
            A = M[:3, :3]
            P = (P.reshape(-1, 3) @ A.T + M[:3, 3]).astype(np.float32)
            Nm = np.linalg.inv(A)
            N = (N.reshape(-1, 3) @ Nm).astype(np.float32)
            N /= np.linalg.norm(N, axis=1, keepdims=True) + 1e-9
        col = lin(color) if isinstance(color, str) else np.asarray(color, np.float32)
        self.chunks.append((P.reshape(n, 9), N.reshape(n, 9), UV.reshape(n, 6),
                            np.tile(col, (n, 1)), np.full(n, mat, np.int32),
                            np.full(n, tex, np.int32), np.full(n, emis, np.float32)))
        return self

    def extend(self, other):
        self.chunks.extend(other.chunks)
        return self

    def arrays(self):
        if not self.chunks:
            z = np.zeros
            return (z((0, 9), np.float32), z((0, 9), np.float32), z((0, 6), np.float32), z((0, 3), np.float32),
                    z(0, np.int32), z(0, np.int32), z(0, np.float32))
        return tuple(np.concatenate([c[i] for c in self.chunks]) for i in range(7))


def concat(*arrs):
    return tuple(np.concatenate([a[i] for a in arrs]) for i in range(7))


# ------------------------------------------------------------------ textures
class Textures:
    def __init__(self):
        self.ids = {}
        self.sizes = {}

    def add(self, name, img):
        if name in self.ids:
            return self.ids[name]
        img = img.convert("RGBA")
        a = np.ascontiguousarray(np.asarray(img, np.uint8))
        tid = len(self.ids) + 1
        _lib.set_texture(ctypes.c_int(tid), ctypes.c_int(img.width), ctypes.c_int(img.height),
                         a.ctypes.data_as(ctypes.c_void_p))
        self.ids[name] = tid
        self.sizes[name] = img.size
        return tid

    def __getitem__(self, name):
        return self.ids[name]

    def __contains__(self, name):
        return name in self.ids


TEX = Textures()


@lru_cache(maxsize=None)
def font(name, size):
    f = {"title": "LuckiestGuy.ttf", "bold": "Fredoka-Bold.ttf", "semi": "Fredoka-SemiBold.ttf"}[name]
    return ImageFont.truetype(os.path.join(FONTS, f), size)


# ------------------------------------------------------------------ camera
class Camera:
    def __init__(self, pos, target, fov=45.0, roll=0.0):
        self.pos = np.asarray(pos, float)
        self.target = np.asarray(target, float)
        self.fov = fov
        self.roll = roll
        f = self.target - self.pos
        f /= np.linalg.norm(f)
        r = np.cross(f, (0, 1, 0)); r /= np.linalg.norm(r)
        u = np.cross(r, f)
        cs, sn = math.cos(roll), math.sin(roll)
        self.f = f
        self.r = r * cs + u * sn
        self.u = u * cs - r * sn
        self.ty = math.tan(math.radians(fov) / 2)

    def array(self):
        return np.array([*self.pos, *self.target, self.fov, self.roll, 0.08], np.float32)

    def project(self, p, W=1080, H=1920):
        q = np.asarray(p, float) - self.pos
        z = float(q @ self.f)
        if z < 0.1:
            return None
        tx = self.ty * W / H
        return (0.5 * W + (q @ self.r) / z * 0.5 * W / tx, 0.5 * H - (q @ self.u) / z * 0.5 * H / self.ty, z)


ENV_KEYS = ["sundir", "suncol", "zenith", "horizon", "ambsky", "ambgnd", "fog"]


def env_array(e):
    a = np.zeros(47, np.float32)
    for i, k in enumerate(ENV_KEYS):
        a[i * 3:i * 3 + 3] = e[k]
    a[21], a[22], a[23], a[24], a[25], a[26] = e["fogd"], e["fogs"], e["exposure"], e["sat"], e["stars"], e["time"]
    a[27], a[28], a[29], a[30] = e["bloom"], e["thresh"], e["vig"], e["sext"]
    a[31:34] = e["scen"]
    a[34], a[35], a[36], a[37], a[38], a[39] = e["sundisc"], e["moon"], e["ao"], e["aor"], e["water"], e["refl"]
    a[40], a[41] = e["focus"], e["dofmax"]
    a[42:45] = e["tint"]
    a[45] = e["shstr"]
    a[46] = e["clouds"]
    return a


def render(geom, lights, cam, env, sprites, W=1080, H=1920, ss=1.5):
    P, N, UV, C, M, Tx, E = (np.ascontiguousarray(a) for a in geom)
    lights = np.ascontiguousarray(np.asarray(lights, np.float32).reshape(-1, 7)) if len(lights) else np.zeros((1, 7), np.float32)
    nl = len(lights) if lights.any() else 0
    spr = np.ascontiguousarray(np.asarray(sprites, np.float32).reshape(-1, 12)) if len(sprites) else np.zeros((1, 12), np.float32)
    ns = len(sprites)
    camv = cam.array()
    ev = env_array(env)
    out = np.empty((H, W, 3), np.uint8)

    def p(a):
        return a.ctypes.data_as(ctypes.c_void_p)

    _lib.render_frame(p(P), p(N), p(UV), p(C), p(M), p(Tx), p(E), ctypes.c_int(len(M)), p(lights), ctypes.c_int(nl),
                      p(camv), p(ev), ctypes.c_int(W), ctypes.c_int(H), ctypes.c_float(ss), p(spr), ctypes.c_int(ns),
                      p(out))
    return out


def sprite(pos, w, h, tex, alpha=1.0, flags=1, rot=0.0, tint=(1, 1, 1)):
    """flags: 1 depth-test, 2 additive, 4 size in px@1920, 8 position in screen fraction."""
    return [pos[0], pos[1], pos[2], w, h, TEX[tex], alpha, flags, rot, *tint]


# ------------------------------------------------------------------ drawn textures
def _canvas(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def radial(size=128, power=2.0, color=(255, 255, 255)):
    y, x = np.mgrid[0:size, 0:size]
    r = np.hypot(x - size / 2 + 0.5, y - size / 2 + 0.5) / (size / 2)
    a = np.clip(1 - r, 0, 1) ** power
    img = np.zeros((size, size, 4), np.uint8)
    img[..., :3] = color
    img[..., 3] = (a * 255).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def sparkle(size=128):
    y, x = np.mgrid[0:size, 0:size].astype(float)
    x = (x - size / 2 + 0.5) / (size / 2)
    y = (y - size / 2 + 0.5) / (size / 2)
    a = np.clip(1 - (np.abs(x) ** 0.5 + np.abs(y) ** 0.5), 0, 1) ** 0.8 + np.clip(1 - np.hypot(x, y) * 3, 0, 1)
    img = np.full((size, size, 4), 255, np.uint8)
    img[..., 3] = np.clip(a * 300, 0, 255).astype(np.uint8)
    return Image.fromarray(img, "RGBA")


def pill(text, bg, fg=(30, 24, 40), size=64, pad=(34, 14), border=(255, 255, 255)):
    f = font("bold", size)
    bb = f.getbbox(text)
    w, h = bb[2] - bb[0] + pad[0] * 2, bb[3] - bb[1] + pad[1] * 2
    im = _canvas(w + 12, h + 12)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w + 11, h + 11], radius=(h + 12) // 2, fill=border + (255,))
    d.rounded_rectangle([6, 6, w + 5, h + 5], radius=h // 2, fill=bg + (255,))
    d.text((6 + pad[0] - bb[0], 6 + pad[1] - bb[1]), text, font=f, fill=fg + (255,))
    return im


def bubble(text, size=110, fg=(30, 24, 40), bg=(255, 255, 255), tail=True, fname="title"):
    f = font(fname, size)
    bb = f.getbbox(text)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]
    w, h = max(tw + 70, th + 70), th + 66
    im = _canvas(w + 16, h + 60)
    d = ImageDraw.Draw(im)
    ink = (35, 28, 48, 255)
    d.rounded_rectangle([0, 0, w + 15, h + 15], radius=50, fill=ink)
    if tail:
        d.polygon([(w * 0.36, h), (w * 0.56, h), (w * 0.40, h + 58)], fill=ink)
    d.rounded_rectangle([8, 8, w + 7, h + 7], radius=42, fill=bg + (255,))
    if tail:
        d.polygon([(w * 0.39, h + 4), (w * 0.53, h + 4), (w * 0.415, h + 42)], fill=bg + (255,))
    d.text((8 + (w - tw) / 2 - bb[0], 8 + (h - th) / 2 - bb[1]), text, font=f, fill=fg + (255,))
    return im


def sign_texture(text, bg, fg=(255, 250, 235), w=512, h=128):
    im = Image.new("RGBA", (w, h), bg + (255,))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, w - 11, h - 11], radius=22, outline=fg + (255,), width=7)
    size = 86
    f = font("title", size)
    while f.getbbox(text)[2] > w - 70:
        size -= 4
        f = font("title", size)
    bb = f.getbbox(text)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), text, font=f, fill=fg + (255,))
    return im
