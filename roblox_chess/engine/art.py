"""Every drawn texture: faces (classic and alien), banners, the ribbon, chess icons and particles."""
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine import TEX, font, radial, sparkle, bubble

K = (16, 16, 20, 255)          # face ink
W_ = (255, 255, 255, 255)
RED = (228, 60, 62, 255)
TEAR = (80, 180, 255, 255)


def canvas(w, h, fill=(0, 0, 0, 0)):
    return Image.new("RGBA", (w, h), fill)


def face(expr, mouth_open=False):
    """512x512 decal, classic oval-eyes style. expr sets eyes, brows and the resting mouth."""
    S = 512
    im = canvas(S, S)
    d = ImageDraw.Draw(im)
    ex, ey = (178, 334), 208

    def line(pts, w=22, col=K):
        d.line(pts, fill=col, width=w, joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=col)

    def arc(cx, cy, rx, ry, a0, a1, w=22, col=K):
        pts = [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a)))
               for a in np.linspace(a0, a1, 24)]
        line(pts, w, col)

    def oval(cx, cy, rx, ry, col=K):
        d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)

    def eyes(rx=25, ry=40, dy=0, hl=True):
        for cx in ex:
            oval(cx, ey + dy, rx, ry)
            if hl:
                oval(cx + 8, ey + dy - ry * 0.42, 9, 12, W_)

    def big_eyes(r=44, p=17):
        for cx in ex:
            oval(cx, ey, r, r + 6)
            oval(cx, ey, r - 10, r - 4, W_)
            oval(cx, ey, p, p + 3)

    def brows(inner, outer, w=22):
        line([(ex[0] - 46, ey - 74 + outer), (ex[0] + 40, ey - 74 + inner)], w)
        line([(ex[1] + 46, ey - 74 + outer), (ex[1] - 40, ey - 74 + inner)], w)

    def open_d(cx=256, cy=330, w=82, h=78, teeth=True, tongue=True):
        d.chord([cx - w, cy - h, cx + w, cy + h], 0, 180, fill=K)
        if teeth:
            d.rectangle([cx - w * 0.72, cy + 3, cx + w * 0.72, cy + h * 0.22], fill=W_)
        if tongue:
            d.chord([cx - w * 0.52, cy + h * 0.46, cx + w * 0.52, cy + h * 1.0], 180, 360, fill=RED)
            d.ellipse([cx - w * 0.52, cy + h * 0.55, cx + w * 0.52, cy + h * 0.95], fill=RED)

    def o_mouth(cy=368, rx=30, ry=40):
        oval(256, cy, rx, ry)
        oval(256, cy + ry * 0.45, rx * 0.6, ry * 0.4, RED)

    def smile(cy=300, rx=96, ry=80):
        arc(256, cy, rx, ry, 38, 142, 24)

    def frown(cy=420, rx=72, ry=62):
        arc(256, cy, rx, ry, 222, 318, 24)

    def soot():
        rnd = random.Random(4)
        sm = canvas(S, S)
        sd = ImageDraw.Draw(sm)
        for _ in range(26):
            x, y = rnd.choice([(rnd.uniform(40, 150), rnd.uniform(240, 420)), (rnd.uniform(360, 470), rnd.uniform(240, 420)),
                               (rnd.uniform(60, 450), rnd.uniform(30, 120))])
            r = rnd.uniform(16, 44)
            sd.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=(40, 36, 34, rnd.randint(70, 150)))
        return sm.filter(ImageFilter.GaussianBlur(9))

    base = expr.split("_")[0]
    mouth = None
    if base == "smile":
        eyes(); mouth = lambda: smile()
    elif base == "grin":
        eyes(); mouth = lambda: open_d()
    elif base == "joy":
        for cx in ex:
            arc(cx, ey + 26, 44, 44, 200, 340, 26)
        mouth = lambda: open_d(256, 318, 100, 104)
    elif base == "stars":
        for cx in ex:
            pts = []
            for i in range(10):
                a = -math.pi / 2 + i * math.pi / 5
                r = 62 if i % 2 == 0 else 27
                pts.append((cx + r * math.cos(a), ey + r * math.sin(a)))
            d.polygon(pts, fill=(255, 200, 20, 255))
            line(pts + pts[:1], 10, K)
        mouth = lambda: open_d(256, 326, 86, 92)
    elif base == "wow":
        big_eyes(); brows(-20, -20); mouth = lambda: o_mouth(372, 36, 50)
    elif base == "surprised":
        eyes(31, 46); brows(-22, -14); mouth = lambda: o_mouth(362, 27, 34)
    elif base == "sad":
        eyes(23, 34, 12); brows(-14, 14); mouth = lambda: frown()
    elif base == "cry":
        for cx in ex:
            arc(cx, ey - 4, 40, 30, 20, 160, 24)
            d.rounded_rectangle([cx - 17, ey + 34, cx + 17, ey + 180], 17, fill=TEAR)
        brows(-16, 16); mouth = lambda: (d.chord([196, 346, 316, 440], 180, 360, fill=K))
    elif base == "teary":
        eyes(27, 40, 8); brows(-14, 14)
        for cx in ex:
            d.polygon([(cx - 8, ey + 60), (cx + 8, ey + 42), (cx + 20, ey + 76)], fill=TEAR)
            oval(cx + 6, ey + 78, 16, 18, TEAR)
        mouth = lambda: frown(424, 62, 52)
    elif base == "worried":
        eyes(23, 34, 6); brows(-16, 8)
        mouth = lambda: line([(188, 376), (222, 356), (256, 376), (290, 356), (324, 376)], 20)
    elif base == "deadpan":
        for cx in ex:
            d.chord([cx - 34, ey - 36, cx + 34, ey + 38], 0, 180, fill=K)
            line([(cx - 40, ey), (cx + 40, ey)], 20)
        mouth = lambda: line([(202, 366), (310, 366)], 24)
    elif base == "determined":
        eyes(25, 36, 6); brows(14, -18, 26); mouth = lambda: arc(262, 318, 72, 54, 40, 130, 24)
    elif base == "smug":
        for cx in ex:
            d.chord([cx - 34, ey - 34, cx + 34, ey + 40], 0, 180, fill=K)
            line([(cx - 40, ey + 2), (cx + 40, ey + 2)], 20)
        line([(130, 136), (222, 156)], 22)
        line([(290, 126), (384, 116)], 22)
        mouth = lambda: arc(280, 300, 86, 68, 34, 112, 24)
    elif base == "stern":
        eyes(23, 32, 8); brows(18, -16, 26); mouth = lambda: line([(208, 372), (304, 366)], 24)
    elif base == "sleep":
        for cx in ex:
            arc(cx, ey - 14, 42, 34, 20, 160, 24)
        mouth = lambda: oval(266, 370, 18, 22)
    elif base == "content":
        for cx in ex:
            arc(cx, ey - 14, 42, 34, 20, 160, 24)
        mouth = lambda: smile(306, 74, 60)
    elif base == "scared":
        big_eyes(40, 11); brows(-22, 6); mouth = lambda: open_scream(d)
    elif base == "squint":
        for cx, sx in ((ex[0], 1), (ex[1], -1)):
            line([(cx - 36 * sx, ey - 30), (cx + 24 * sx, ey), (cx - 36 * sx, ey + 30)], 24)
        mouth = lambda: line([(196, 372), (226, 356), (256, 372), (286, 356), (316, 372)], 20)
    else:
        raise ValueError(expr)

    if mouth_open:
        if base in ("sad", "teary", "worried", "stern", "deadpan"):
            d.chord([214, 344, 298, 424], 180, 360, fill=K)
            d.ellipse([214, 372, 298, 404], fill=K)
        elif base in ("wow", "surprised"):
            o_mouth(372, 34, 48)
        else:
            open_d(256, 326, 66, 66, teeth=False)
    else:
        mouth()
    if expr.endswith("soot"):
        im.alpha_composite(soot())
    return im.resize((256, 256), Image.LANCZOS)


def open_scream(d):
    d.ellipse([200, 318, 312, 456], fill=K)
    d.ellipse([222, 402, 290, 448], fill=RED)
FACES = ["smile", "grin", "joy", "stars", "wow", "surprised", "sad", "cry", "teary", "worried", "deadpan", "determined",
         "smug", "stern", "sleep", "content", "scared", "squint"]
TALKERS = ["smile", "sad", "worried", "stern", "determined", "surprised", "wow", "joy", "grin", "teary", "deadpan",
           "content", "smug"]


def text_center(d, box, text, f, fill, stroke=None, sw=0):
    x0, y0, x1, y1 = box
    bb = f.getbbox(text, stroke_width=sw)
    x = x0 + (x1 - x0 - (bb[2] - bb[0])) / 2 - bb[0]
    y = y0 + (y1 - y0 - (bb[3] - bb[1])) / 2 - bb[1]
    d.text((x, y), text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)


def fit_font(name, text, maxw, size):
    while size > 10:
        f = font(name, size)
        if f.getlength(text) <= maxw:
            return f
        size -= 2
    return font(name, size)


def board_text(text, bg, fg=(255, 250, 235), w=1024, h=192, size=130, border=(255, 250, 235), stroke=(50, 24, 20)):
    im = canvas(w, h, bg + (255,))
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=border + (255,), width=12)
    f = fit_font("title", text, w - 70, size)
    text_center(d, (0, 4, w, h - 4), text, f, fg + (255,), stroke + (255,), 6)
    return im


def smoke_puff(seed=1, col=(255, 255, 255)):
    S = 128
    rnd = np.random.default_rng(seed)
    yy, xx = np.mgrid[0:S, 0:S].astype(np.float32)
    alpha = np.zeros((S, S), np.float32)
    for _ in range(14):
        cx, cy = 64 + rnd.uniform(-26, 26), 64 + rnd.uniform(-26, 26)
        r = rnd.uniform(16, 34)
        alpha = np.maximum(alpha, np.clip((r - np.hypot(xx - cx, yy - cy)) / 9.0, 0, 1) * rnd.uniform(0.6, 1.0))
    a = np.zeros((S, S, 4), np.uint8)
    a[..., :3] = col
    a[..., 3] = (alpha * 235).astype(np.uint8)
    return Image.fromarray(a).filter(ImageFilter.GaussianBlur(2.2))


def square_sprite():
    im = canvas(32, 32)
    ImageDraw.Draw(im).rectangle([4, 8, 27, 23], fill=W_)
    return im


def drop_sprite():
    im = canvas(64, 96)
    d = ImageDraw.Draw(im)
    d.ellipse([8, 36, 56, 90], fill=(120, 200, 255, 235))
    d.polygon([(10, 58), (32, 4), (54, 58)], fill=(120, 200, 255, 235))
    d.ellipse([18, 52, 30, 68], fill=(235, 250, 255, 255))
    return im


def heart_sprite():
    S = 128
    pts = []
    for i in range(80):
        t = 2 * math.pi * i / 80
        x = 16 * math.sin(t) ** 3
        y = 13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)
        pts.append((64 + x * 3.3, 60 - y * 3.3))
    im = canvas(S, S)
    d = ImageDraw.Draw(im)
    d.polygon(pts, fill=(255, 80, 120, 255))
    d.line(pts + pts[:1], fill=W_, width=7)
    return im



# ------------------------------------------------------------------ alien faces
def alien_face(expr, skin, mouth_open=False):
    """Huge glossy eyes and a small mouth. Lids are painted in the skin colour."""
    S = 512
    im = canvas(S, S)
    d = ImageDraw.Draw(im)
    lid = skin + (255,)
    cx_, cy_ = (148, 364), 222

    def eye(cx, tilt, rx=82, ry=104, closed=False):
        if closed:
            d.arc([cx - rx, cy_ - 36, cx + rx, cy_ + 84], 200, 340, fill=K, width=30)
            return
        e = canvas(rx * 2 + 40, ry * 2 + 40)
        ed = ImageDraw.Draw(e)
        ed.ellipse([20, 20, 20 + rx * 2, 20 + ry * 2], fill=(14, 10, 26, 255))
        ed.ellipse([20 + rx * 0.98, 20 + ry * 0.24, 20 + rx * 1.62, 20 + ry * 0.86], fill=W_)
        ed.ellipse([20 + rx * 0.42, 20 + ry * 1.34, 20 + rx * 0.72, 20 + ry * 1.62], fill=(255, 255, 255, 215))
        ed.arc([34, 34, 6 + rx * 2, 6 + ry * 2], 20, 160, fill=(90, 70, 190, 255), width=9)
        e = e.rotate(tilt, Image.BICUBIC)
        im.alpha_composite(e, (int(cx - e.width / 2), int(cy_ - e.height / 2)))

    if expr == "scream":   # eyes squeezed shut, mouth as wide as it goes
        for cx, side in ((cx_[0], 1), (cx_[1], -1)):
            d.line([(cx - 74 * side, cy_ - 62), (cx + 52 * side, cy_), (cx - 74 * side, cy_ + 62)], fill=K, width=36, joint="curve")
        d.ellipse([166, 318, 346, 506], fill=K)
        d.rounded_rectangle([206, 330, 306, 358], 10, fill=W_)
        d.ellipse([204, 424, 308, 494], fill=RED)
        return im.resize((256, 256), Image.LANCZOS)
    closed = expr in ("joy", "content")
    eye(cx_[0], -14, closed=closed)
    eye(cx_[1], 14, closed=closed)
    if expr == "smug":
        for cx, s in ((cx_[0], 1), (cx_[1], -1)):
            d.polygon([(cx - 110, 90), (cx + 110, 90), (cx + 110, cy_ - 34 + 12 * s), (cx - 110, cy_ - 34 - 12 * s)], fill=lid)
            d.line([(cx - 84, cy_ - 34 - 9 * s), (cx + 84, cy_ - 34 + 9 * s)], fill=K, width=20)
    if expr == "determined":
        for cx, s in ((cx_[0], 1), (cx_[1], -1)):
            d.polygon([(cx - 120, 80), (cx + 120, 80), (cx + 120, cy_ - 52 + 34 * s), (cx - 120, cy_ - 52 - 34 * s)], fill=lid)
            d.line([(cx - 92, cy_ - 52 - 26 * s), (cx + 92, cy_ - 52 + 26 * s)], fill=K, width=26)
    if expr in ("wow", "worried"):
        for cx, s in ((cx_[0], 1), (cx_[1], -1)):
            d.line([(cx - 60, 82 + 18 * s), (cx + 60, 82 - 18 * s)], fill=K, width=22)

    if mouth_open:
        d.ellipse([214, 366, 298, 462], fill=K)
        d.ellipse([230, 424, 282, 458], fill=RED)
    elif expr in ("grin", "joy"):
        d.chord([180, 316, 332, 462], 0, 180, fill=K)
        d.rectangle([204, 392, 308, 404], fill=W_)
        d.chord([222, 428, 290, 462], 180, 360, fill=RED)
    elif expr == "smug":
        d.arc([188, 316, 344, 434], 30, 122, fill=K, width=24)
    elif expr == "wow":
        d.ellipse([224, 376, 288, 452], fill=K)
    elif expr == "worried":
        d.line([(206, 420), (232, 404), (256, 420), (282, 404), (308, 420)], fill=K, width=18, joint="curve")
    elif expr == "determined":
        d.line([(212, 412), (300, 408)], fill=K, width=22)
    else:
        d.arc([196, 320, 316, 430], 42, 138, fill=K, width=22)
    return im.resize((256, 256), Image.LANCZOS)


ALIEN_SKINS = {"z": (126, 214, 70), "p": (178, 120, 236), "t": (60, 206, 196)}
ALIEN_FACES = ["smile", "grin", "joy", "smug", "determined", "wow", "worried", "content", "scream"]


def robot_face(mode):
    im = canvas(256, 256)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([14, 26, 242, 228], 34, fill=(18, 24, 36, 255), outline=(150, 165, 190, 255), width=9)
    col = (90, 240, 255, 255) if mode == "on" else (255, 80, 70, 255)
    for x in (80, 176):
        if mode == "on":
            d.rounded_rectangle([x - 28, 72, x + 28, 128], 12, fill=col)
        else:
            d.line([(x - 26, 74), (x + 26, 126)], fill=col, width=15)
            d.line([(x + 26, 74), (x - 26, 126)], fill=col, width=15)
    if mode == "on":
        d.rounded_rectangle([72, 166, 184, 188], 10, fill=col)
    else:
        d.line([(70, 188), (98, 164), (128, 190), (158, 164), (186, 188)], fill=col, width=12, joint="curve")
    return im


def ribbon(text_a="LAST", text_b="PLACE"):
    """The planted clue: a rosette that pays off at the end."""
    S = 4
    im = canvas(256 * S, 340 * S)
    d = ImageDraw.Draw(im)
    for dx, col in ((-46, (240, 190, 40, 255)), (46, (222, 160, 20, 255))):
        x = (128 + dx) * S
        d.polygon([(x - 34 * S, 150 * S), (x + 34 * S, 150 * S), (x + 34 * S, 332 * S), (x, 296 * S), (x - 34 * S, 332 * S)],
                  fill=col, outline=(150, 96, 0, 255))
    for i in range(20):
        a = i / 20 * 2 * math.pi
        x, y = 128 + 100 * math.cos(a), 128 + 100 * math.sin(a)
        d.ellipse([(x - 26) * S, (y - 26) * S, (x + 26) * S, (y + 26) * S], fill=(255, 202, 46, 255))
    d.ellipse([28 * S, 28 * S, 228 * S, 228 * S], fill=(255, 214, 60, 255))
    d.ellipse([46 * S, 46 * S, 210 * S, 210 * S], fill=(255, 250, 235, 255), outline=(170, 30, 50, 255), width=7 * S)
    for word, y, size in ((text_a, 90, 54), (text_b, 150, 48)):
        f = font("title", size * S)
        bb = f.getbbox(word)
        d.text((128 * S - (bb[2] + bb[0]) / 2, y * S - (bb[3] + bb[1]) / 2), word, font=f, fill=(176, 26, 48, 255))
    return im.resize((256, 340), Image.LANCZOS)


def brilliant_badge(size=256):
    """The teal "!!" mark that online chess puts on a brilliant sacrifice."""
    S = 4 * size
    im = canvas(S, S)
    d = ImageDraw.Draw(im)
    d.ellipse([S * 0.03, S * 0.05, S * 0.97, S * 0.99], fill=(0, 0, 0, 80))
    d.ellipse([S * 0.02, S * 0.02, S * 0.96, S * 0.96], fill=(255, 255, 255, 255))
    d.ellipse([S * 0.07, S * 0.07, S * 0.91, S * 0.91], fill=(27, 172, 166, 255))
    for x in (0.355, 0.625):
        d.polygon([(S * (x - 0.085), S * 0.2), (S * (x + 0.085), S * 0.2), (S * (x + 0.045), S * 0.6),
                   (S * (x - 0.045), S * 0.6)], fill=W_)
        d.ellipse([S * (x - 0.072), S * 0.66, S * (x + 0.072), S * 0.804], fill=W_)
    return im.resize((size, size), Image.LANCZOS)


# ------------------------------------------------------------------ chess icons (flat silhouettes)
def piece_icon(kind, size=256, fill=(34, 26, 52, 255), line=(255, 255, 255, 255), lw=10):
    S = 512
    mask = Image.new("L", (S, S), 0)
    d = ImageDraw.Draw(mask)
    d.rounded_rectangle([104, 426, 408, 478], 18, fill=255)
    d.rounded_rectangle([136, 388, 376, 434], 16, fill=255)
    if kind == "pawn":
        d.polygon([(178, 394), (224, 232), (288, 232), (334, 394)], fill=255)
        d.rounded_rectangle([182, 214, 330, 246], 14, fill=255)
        d.ellipse([186, 80, 326, 220], fill=255)
    elif kind == "rook":
        d.polygon([(170, 394), (192, 196), (320, 196), (342, 394)], fill=255)
        d.rectangle([146, 130, 366, 204], fill=255)
        for x in (146, 232, 318):
            d.rectangle([x, 84, x + 48, 136], fill=255)
    elif kind == "horse":
        d.polygon([(160, 394), (178, 306), (262, 244), (246, 222), (196, 262), (140, 268), (108, 228), (146, 180), (196, 122),
                   (232, 104), (240, 48), (282, 96), (316, 54), (330, 116), (386, 180), (398, 272), (372, 338), (360, 394)],
                  fill=255)
    elif kind == "bishop":
        d.polygon([(180, 394), (222, 280), (290, 280), (332, 394)], fill=255)
        d.rounded_rectangle([188, 262, 324, 294], 14, fill=255)
        d.ellipse([186, 100, 326, 272], fill=255)
        d.ellipse([232, 52, 280, 100], fill=255)
    elif kind == "queen":
        d.polygon([(160, 394), (104, 144), (190, 256), (196, 104), (256, 236), (316, 104), (322, 256), (408, 144), (352, 394)],
                  fill=255)
        for x, y in ((104, 130), (196, 90), (316, 90), (408, 130)):
            d.ellipse([x - 30, y - 30, x + 30, y + 30], fill=255)
    elif kind == "king":
        d.polygon([(168, 394), (128, 220), (206, 190), (256, 214), (306, 190), (384, 220), (344, 394)], fill=255)
        d.rectangle([236, 48, 276, 200], fill=255)
        d.rectangle([196, 84, 316, 122], fill=255)
    big = mask.filter(ImageFilter.MaxFilter(lw * 2 + 1)) if lw else mask
    out = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    out.paste(Image.new("RGBA", (S, S), line), (0, 0), big)
    out.paste(Image.new("RGBA", (S, S), fill), (0, 0), mask)
    if kind == "horse":
        dd = ImageDraw.Draw(out)
        dd.ellipse([216, 154, 246, 184], fill=line)
        dd.ellipse([130, 222, 146, 238], fill=line)
    if kind == "bishop":
        ImageDraw.Draw(out).line([(236, 150), (290, 204)], fill=line, width=16)
    return out.resize((size, size), Image.LANCZOS)


def live_sign():
    im = canvas(384, 180)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 374, 170], 34, outline=(255, 70, 120, 255), width=13)
    d.ellipse([40, 68, 88, 116], fill=(255, 60, 80, 255))
    f = fit_font("title", "LIVE", 240, 130)
    text_center(d, (96, 16, 360, 168), "LIVE", f, (255, 236, 244, 255), (255, 70, 150, 255), 7)
    return im


def poster():
    im = canvas(256, 320, (40, 26, 76, 255))
    d = ImageDraw.Draw(im)
    d.rectangle([8, 8, 247, 311], outline=(255, 214, 60, 255), width=6)
    im.alpha_composite(piece_icon("rook", 170, (255, 214, 60, 255), (255, 255, 255, 255), 8), (43, 72))
    for word, y in (("TRUST", 20), ("THE ROOK", 244)):
        f = fit_font("title", word, 224, 58)
        text_center(d, (0, y, 256, y + 56), word, f, (255, 250, 235, 255))
    return im


def init_textures():
    for e in FACES:
        TEX.add("face_" + e, face(e))
    for e in TALKERS:
        TEX.add("talk_" + e, face(e, True))
    for k, skin in ALIEN_SKINS.items():
        for e in ALIEN_FACES:
            TEX.add("face_%s_%s" % (k, e), alien_face(e, skin))
            TEX.add("talk_%s_%s" % (k, e), alien_face(e, skin, True))
    TEX.add("face_bot_on", robot_face("on"))
    TEX.add("face_bot_x", robot_face("x"))
    TEX.add("ribbon", ribbon())
    TEX.add("livesign", live_sign())
    TEX.add("poster", poster())
    TEX.add("brilliant", brilliant_badge())
    TEX.add("banner", board_text("WORLD CHESS CHAMPIONSHIP", (88, 40, 140), (255, 222, 90), 1536, 208, 112))
    TEX.add("glow", radial(128, 2.2))
    TEX.add("dot", radial(64, 0.6))
    TEX.add("sparkle", sparkle())
    for i in range(3):
        TEX.add("smoke%d" % i, smoke_puff(i + 1))
    TEX.add("soot", smoke_puff(7, (48, 42, 44)))
    TEX.add("square", square_sprite())
    TEX.add("drop", drop_sprite())
    TEX.add("heart", heart_sprite())
    TEX.add("bang", bubble("!", 120, fg=(214, 20, 60)))
    TEX.add("huh", bubble("?", 120, fg=(30, 90, 200)))
    TEX.add("clap", bubble("CLAP!", 84, fg=(214, 120, 0)))
