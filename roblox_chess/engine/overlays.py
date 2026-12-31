"""2D layer: captions, title, move cards, stamps, the two screams, the live stream (badge and chat) and the end card."""
import json
import math
import os
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw

from art import brilliant_badge, piece_icon
from engine import font, ease_out_back, smooth, clamp
from timeline import VO, TITLE_END, DUR

HERE = os.path.dirname(os.path.abspath(__file__))
TIMES = json.load(open(os.path.join(HERE, "..", "audio", "captions.json")))

INK = (22, 14, 40, 255)
WHITE = (255, 255, 255, 255)
YELLOW = (255, 222, 52, 255)
RED = (255, 62, 62, 255)
ORANGE = (255, 146, 30, 255)
GREEN = (110, 232, 92, 255)
CYAN = (70, 214, 255, 255)
PINK = (255, 122, 190, 255)
PURPLE = (196, 140, 255, 255)

KEY = {"HOLLOWAY": ORANGE, "CLOWN": RED, "SILAS": RED, "RINGMASTER": PURPLE, "MONSTER": GREEN, "FOG": CYAN,
       "PRIZE": YELLOW, "TRAPPED": RED, "FOREVER": PURPLE, "TOMORROW": RED, "SEVENTEENTH": RED, "LANTERNS": YELLOW,
       "SHADOW": PURPLE, "RUN": RED, "LIE": YELLOW, "ROOK": CYAN, "PENNY": PINK, "DASH": ORANGE,
       "LILY": RED, "HANDSHAKE": CYAN, "TAPS": YELLOW, "WREN": YELLOW, "ASTRONAUT": PURPLE,
       "SOS": RED, "DOCTOR": WHITE, "DNTOTHR": RED, "EYUNYEARS": RED, "CHESS": YELLOW, "HAROLD": PURPLE, "GRANDPA": ORANGE, "QUEEN": YELLOW, "KNIGHT": CYAN, "ROOK": RED, "CHECKMATE": RED, "KING": PURPLE, "VALE": PURPLE, "SILVER": CYAN}

SPEAKERS = {"lila": ("LILA", (18, 110, 112, 255)), "harold": ("HAROLD", (74, 58, 128, 255))}
CUTS = None


def shot_cuts():
    global CUTS
    if CUTS is None:
        from film import SHOTS
        CUTS = [s for s, _ in SHOTS]
    return CUTS


def build_captions():
    caps = []
    for (clip, a, b, at, who, chunks), times in zip(VO, TIMES):
        i = 0
        for text in chunks:
            words = text.split()
            tm = times[i:i + len(words)]
            i += len(words)
            caps.append(dict(words=words, times=tm, start=tm[0][0] - 0.05, end=tm[-1][1] + 0.42, who=who))
        assert i == len(times), (clip, a, i, len(times))
    caps.sort(key=lambda c: c["start"])
    for c, n in zip(caps, caps[1:]):
        c["end"] = min(c["end"], n["start"])
    for c in caps:
        for cut in shot_cuts():
            if c["times"][-1][1] <= cut + 0.02 and cut < c["end"]:
                c["end"] = cut
    return caps


CAPTIONS = None


def arr(img):
    a = np.asarray(img.convert("RGBA"), np.float32).copy()
    a[..., :3] *= a[..., 3:4] / 255.0
    return a


def paste(frame, img, cx, cy, k=1.0, alpha=1.0, sc=1.0, rot=0.0):
    """Composite an RGBA image centred at (cx, cy) given in 1080x1920 coordinates."""
    if alpha <= 0.004 or k <= 0.01:
        return
    if rot:
        img = img.rotate(rot, Image.BICUBIC, expand=True)
    z = k * sc
    if abs(z - 1) > 0.004:
        img = img.resize((max(1, int(img.width * z)), max(1, int(img.height * z))), Image.LANCZOS)
    a = arr(img)
    h, w = a.shape[:2]
    H, W = frame.shape[:2]
    x0, y0 = int(round(cx * sc - w / 2)), int(round(cy * sc - h / 2))
    x1, y1 = x0 + w, y0 + h
    ax0, ay0 = max(0, -x0), max(0, -y0)
    x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W, x1), min(H, y1)
    if x1 <= x0 or y1 <= y0:
        return
    src = a[ay0:ay0 + y1 - y0, ax0:ax0 + x1 - x0]
    al = src[..., 3:4] / 255.0 * alpha
    reg = frame[y0:y1, x0:x1].astype(np.float32)
    frame[y0:y1, x0:x1] = np.clip(src[..., :3] * alpha + reg * (1 - al) + 0.5, 0, 255).astype(np.uint8)


@lru_cache(maxsize=256)
def text_img(text, fname, size, fill, stroke=INK, sw=10, shadow=10):
    f = font(fname, size)
    pad = sw + shadow + 14
    bb = f.getbbox(text, stroke_width=sw)
    w, h = bb[2] - bb[0] + pad * 2, bb[3] - bb[1] + pad * 2
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    o = (pad - bb[0], pad - bb[1])
    if shadow:
        d.text((o[0], o[1] + shadow), text, font=f, fill=(10, 5, 25, 130), stroke_width=sw, stroke_fill=(10, 5, 25, 130))
    d.text(o, text, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke)
    return im


# ------------------------------------------------------------------ captions
def clean(w):
    return "".join(ch for ch in w.upper() if ch.isalpha())


_LAYOUT_CACHE = {}


def layout(idx):
    if idx in _LAYOUT_CACHE:
        return _LAYOUT_CACHE[idx]
    words = CAPTIONS[idx]["words"]
    size = 88
    while True:
        f = font("title", size)
        space = size * 0.46

        def ww(w):
            pop = 1.14 if clean(w) in KEY else 1.08
            return f.getlength(w) * pop + 22  # pop + stroke allowance

        lens = [ww(w) for w in words]

        def lw(a, b):
            return sum(lens[a:b]) + space * (b - a - 1)

        import itertools
        best = None
        for n in (1, 2, 3, 4):
            if len(words) < n:
                continue
            for cuts in itertools.combinations(range(1, len(words)), n - 1):
                bounds = [0] + list(cuts) + [len(words)]
                segs = [(bounds[i], bounds[i + 1]) for i in range(n)]
                mx = max(lw(a, b) for a, b in segs)
                if best is None or mx < best[0]:
                    best = (mx, segs)
            if best is not None and best[0] <= 920:
                break
        lines = best[1]
        if max(lw(*l) for l in lines) <= 920 or size <= 44:
            break
        size -= 4
    lh = int(size * 1.12)
    pos = []
    for li, (a, b) in enumerate(lines):
        x = 540 - lw(a, b) / 2
        for i in range(a, b):
            pos.append((x + lens[i] / 2, (li - (len(lines) - 1) / 2) * lh))
            x += lens[i] + space
    out = (size, tuple(pos), len(lines))
    _LAYOUT_CACHE[idx] = out
    return out


@lru_cache(maxsize=4)
def chip_img(who):
    name, col = SPEAKERS[who]
    f = font("title", 46)
    w = int(f.getlength(name)) + 60
    s = 2
    im = Image.new("RGBA", ((w + 12) * s, 84 * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4 * s, 8 * s, (w + 8) * s, 76 * s], 30 * s, fill=col, outline=WHITE, width=5 * s)
    big = font("title", 46 * s)
    bb = big.getbbox(name)
    d.text((((w + 12) * s - (bb[2] - bb[0])) / 2 - bb[0], (84 * s - (bb[3] - bb[1])) / 2 - bb[1]), name, font=big, fill=WHITE)
    return im.resize((w + 12, 84), Image.LANCZOS)


def draw_captions(frame, t, sc):
    global CAPTIONS
    if CAPTIONS is None:
        CAPTIONS = build_captions()
    for idx, c in enumerate(CAPTIONS):
        if not (c["start"] <= t < c["end"]):
            continue
        size, pos, nl = layout(idx)
        k = 0.84 + 0.16 * ease_out_back((t - c["start"]) / 0.15, 2.2)
        cy = 1420
        for i, (w, (s, e)) in enumerate(zip(c["words"], c["times"])):
            x, dy = pos[i]
            nxt = c["times"][i + 1][0] if i + 1 < len(c["times"]) else c["end"]
            active = s - 0.04 <= t < nxt - 0.04
            key = KEY.get(clean(w))
            if key:
                col = key
                wk = 1.08 + (0.08 * (1 - clamp((t - s) / 0.25)) if t >= s - 0.04 else 0.0)
            else:
                col = YELLOW if active else WHITE
                wk = 1.05 if active else 1.0
            im = text_img(w, "title", size, col, INK, 11, 10)
            paste(frame, im, 540 + (x - 540) * k, cy + dy * k, k * wk, 1.0, sc)
        if c["who"] in SPEAKERS:
            paste(frame, chip_img(c["who"]), 540, cy - (nl - 1) * size * 0.56 - size * 0.55 - 52, k, 1.0, sc)
        break


# ------------------------------------------------------------------ pieces
def pop_scale(age, dur=0.22, s=2.4):
    return 0.0 if age < 0 else ease_out_back(age / dur, s)


def draw_title(frame, t, sc):
    if not 0.0 <= t < TITLE_END:
        return
    k = 0.86 + 0.14 * ease_out_back(min(1.0, t / 0.24), 2.4)  # already readable on frame 0 (the thumbnail)
    alpha = 1 - smooth(TITLE_END - 0.12, TITLE_END, t)
    r = 1.6 * math.sin(t * 2.6)
    paste(frame, text_img("THE LAST CHECKMATE", "title", fitted("THE LAST CHECKMATE", 150, 990), (238, 230, 214, 255), (60, 10, 14, 255), 16, 12), 540, 230, k, alpha, sc, rot=r)
    paste(frame, pill_img("MATE IN TWO", (150, 32, 44, 255), WHITE, 56), 540, 392, k, alpha, sc)


@lru_cache(maxsize=32)
def pill_img(text, bg, fg, size):
    f = font("title", size)
    bb = f.getbbox(text)
    w, h = bb[2] - bb[0] + int(size * 1.1), bb[3] - bb[1] + int(size * 0.62)
    im = Image.new("RGBA", (w + 14, h + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([5, 11, w + 8, h + 17], (h + 6) // 2, fill=(10, 5, 25, 120))
    d.rounded_rectangle([4, 4, w + 9, h + 9], (h + 6) // 2, fill=bg, outline=WHITE, width=5)
    d.text((7 + (w - (bb[2] - bb[0])) / 2 - bb[0], 7 + (h - (bb[3] - bb[1])) / 2 - bb[1]), text, font=f, fill=fg)
    return im


@lru_cache(maxsize=16)
def stamp_img(text, big):
    size = 150 if not big else 128
    f = font("title", size)
    lines = [text] if not big else text.split()
    if big:
        size = 170
        f = font("title", size)
    w = int(max(f.getlength(t) for t in lines)) + 90
    lh = int(size * 0.98)
    h = lh * len(lines) + 56
    im = Image.new("RGBA", (w + 16, h + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    red = (214, 30, 44, 255)
    d.rounded_rectangle([8, 8, w + 8, h + 8], 30, fill=(255, 250, 240, 238), outline=red, width=16)
    d.rounded_rectangle([30, 30, w - 14, h - 14], 18, outline=red, width=5)
    for i, line in enumerate(lines):
        bb = f.getbbox(line)
        d.text(((w + 16 - (bb[2] - bb[0])) / 2 - bb[0], 36 + i * lh + (lh - (bb[3] - bb[1])) / 2 - bb[1]), line,
               font=f, fill=red)
    return im


def draw_stamp(frame, text, age, y, hold, sc, big=False):
    if not 0 <= age < hold:
        return
    u = clamp(age / 0.14)
    k = 2.1 - 1.1 * u
    k *= 1 - 0.05 * math.sin(math.pi * clamp((age - 0.14) / 0.16))
    alpha = u * (1 - smooth(hold - 0.2, hold, age))
    paste(frame, stamp_img(text, big), 540, y, k * (0.82 if not big else 0.9), alpha, sc, rot=-7 if not big else 8)


def draw_pop(frame, text, x, y, age, color, size, sc):
    k = pop_scale(age, 0.18, 2.6)
    life = 0.75 if size > 150 else 0.6
    if age > 1.0:
        return
    alpha = 1 - smooth(life, life + 0.2, age)
    im = text_img(text, "title", size, tuple(color) + (255,), INK, max(8, size // 14), 10)
    half = im.width * k / 2
    x = clamp(x, min(540, half + 12), max(540, 1080 - half - 12))
    paste(frame, im, x + math.sin(age * 40) * 6 * max(0, 1 - age * 3), y, k, alpha, sc, rot=4 * math.sin(age * 9))


# ------------------------------------------------------------------ move cards
@lru_cache(maxsize=64)
def card_img(text, icon, is_alien):
    """The latest move in chess notation, with the moving piece and whose side it is."""
    f = font("bold", 76)
    parts = text.split("!!")
    badge = brilliant_badge(100) if len(parts) > 1 else None
    widths = [f.getlength(p) for p in parts]
    inner = sum(widths) + (108 if badge else 0)
    W, H = int(inner) + 200, 140
    im = Image.new("RGBA", (W + 16, H + 20), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    rim = (27, 172, 166, 255) if badge else (214, 30, 44, 255) if "#" in text else INK
    d.rounded_rectangle([8, 16, W + 8, H + 16], 34, fill=(10, 5, 25, 110))
    d.rounded_rectangle([8, 6, W + 8, H + 6], 34, fill=(255, 251, 242, 250), outline=rim, width=10 if rim != INK else 7)
    side = (237, 140, 32, 255) if is_alien else (214, 48, 70, 255)   # Mittens (White) orange, Levy (Black) pink
    d.ellipse([28, 22, 136, 130], fill=side)
    ic = piece_icon(icon, 100, (250, 246, 236, 255) if is_alien else (34, 26, 52, 255),
                    (34, 26, 52, 255) if is_alien else (255, 255, 255, 255), 9)
    im.alpha_composite(ic, (32, 24))
    x = 164
    bb = f.getbbox("Ag8#")
    y = 6 + (H - (bb[3] - bb[1])) / 2 - bb[1]
    for i, part in enumerate(parts):
        d.text((x, y), part, font=f, fill=INK)
        x += widths[i]
        if badge and i == 0:
            im.alpha_composite(badge, (int(x + 4), 26))
            x += 108
    return im


def draw_card(frame, text, age, icon, is_alien, sc):
    k = 0.8 + 0.2 * ease_out_back(min(1.0, age / 0.2), 2.6)
    paste(frame, card_img(" ".join(text.split()), icon, is_alien), 540, 190, k, 1.0, sc)


# ------------------------------------------------------------------ the scream
@lru_cache(maxsize=40)
def letter_img(ch, size):
    f = font("title", size)
    sw = 20
    bb = f.getbbox(ch, stroke_width=sw)
    im = Image.new("RGBA", (bb[2] - bb[0] + 24, bb[3] - bb[1] + 40), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    o = (12 - bb[0], 12 - bb[1])
    d.text((o[0], o[1] + 14), ch, font=f, fill=(10, 5, 25, 150), stroke_width=sw, stroke_fill=(10, 5, 25, 150))
    d.text(o, ch, font=f, fill=INK, stroke_width=sw, stroke_fill=INK)
    d.text(o, ch, font=f, fill=(255, 255, 255, 255), stroke_width=9, stroke_fill=(255, 255, 255, 255))
    d.text(o, ch, font=f, fill=(20, 196, 188, 255))
    return im


def draw_brilliant(frame, age, sc):
    """A huge shaking BRILLIANT!!! while the alien screams, letter by letter."""
    if age < 0:
        return
    word = "BRILLIANT!!!"
    f = font("title", 176)
    total = f.getlength(word)
    size = int(176 * min(1.0, 960 / total))
    f = font("title", size)
    x = 540 - f.getlength(word) / 2
    for i, ch in enumerate(word):
        w = f.getlength(ch)
        a = age - 0.028 * i
        if a >= 0:
            k = 2.0 - ease_out_back(min(1.0, a / 0.14), 2.0) if a < 0.14 else 1.0
            jx = math.sin(age * 47 + i * 2.1) * 7
            jy = math.cos(age * 39 + i * 1.3) * 9 + math.sin(age * 9 - i * 0.7) * 14
            paste(frame, letter_img(ch, size), x + w / 2 + jx, 420 + jy, max(0.3, k), min(1.0, a / 0.05), sc,
                  rot=math.sin(age * 23 + i) * 7)
        x += w
    k = pop_scale(age - 0.1, 0.26, 2.6)
    paste(frame, badge_img(), 540, 205, k * (1 + 0.06 * math.sin(age * 30)), 1.0, sc, rot=6 * math.sin(age * 12))


@lru_cache(maxsize=1)
def badge_img():
    return brilliant_badge(210)


def draw_flash(frame, color, alpha):
    if alpha <= 0.004:
        return
    a = clamp(alpha)
    f = frame.astype(np.float32)
    frame[...] = np.clip(f * (1 - a) + np.array(color, np.float32) * a + 0.5, 0, 255).astype(np.uint8)


def draw_endcard(frame, age, sc):
    if age < 0:
        return
    H = frame.shape[0]
    k = smooth(0.0, 0.5, age)
    yy = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
    shade = 1 - 0.62 * k * np.clip(1 - yy / 0.52, 0, 1) - 0.4 * k * np.clip((yy - 0.66) / 0.34, 0, 1)
    frame[...] = np.clip(frame.astype(np.float32) * shade, 0, 255).astype(np.uint8)
    paste(frame, text_img("CHECK", "title", 150, WHITE, INK, 15, 14), 540, 300, pop_scale(age - 0.05, 0.3), 1.0, sc)
    paste(frame, text_img("MATE", "title", 190, YELLOW, INK, 17, 16), 540, 465, pop_scale(age - 0.22, 0.3), 1.0, sc,
          rot=-2)
    paste(frame, text_img("YOUR MOVE", "title", 92, ORANGE, INK, 18, 18), 540, 655, pop_scale(age - 0.42, 0.34), 1.0,
          sc, rot=2 + math.sin(age * 4) * 1.5)


# ------------------------------------------------------------------ the live stream
def count_text(t):
    v = prev = VIEWERS[0][1]
    for a, va in VIEWERS[1:]:
        if t >= a:
            v = prev * (va / prev) ** clamp((t - a) / 1.2)      # jumps fast, then holds
            prev = va
    if v >= 1e6:
        return "%.1fM" % (v / 1e6)
    if v >= 10_000:
        return "%dK" % round(v / 1e3)
    if v >= 1000:
        return "%.1fK" % (v / 1e3)
    return "%d" % v


@lru_cache(maxsize=1024)
def live_img(count):
    f, g = font("title", 46), font("bold", 42)
    w1 = int(f.getlength("LIVE")) + 74
    w2 = int(g.getlength(count)) + 82
    im = Image.new("RGBA", (w1 + w2 + 20, 90), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 8, w1 + 4, 78], 20, fill=(228, 34, 62, 255), outline=WHITE, width=4)
    d.ellipse([20, 32, 40, 52], fill=WHITE)
    d.text((50, 22), "LIVE", font=f, fill=WHITE)
    x = w1 + 14
    d.rounded_rectangle([x, 8, x + w2, 78], 20, fill=(14, 10, 30, 200))
    d.ellipse([x + 20, 24, x + 40, 44], fill=WHITE)                 # a little person
    d.chord([x + 12, 46, x + 48, 82], 180, 360, fill=WHITE)
    d.text((x + 58, 18), count, font=g, fill=WHITE)
    return im


def draw_live(frame, t, sc):
    im = live_img(count_text(t))
    paste(frame, im, 36 + im.width / 2, 92, 1.0, 1.0, sc)


CHAT_COLORS = [(255, 110, 140), (90, 220, 255), (255, 208, 70), (130, 235, 110), (200, 150, 255), (255, 150, 70)]


@lru_cache(maxsize=128)
def chat_img(user, msg):
    f, g = font("bold", 38), font("semi", 40)
    wu, wm = f.getlength(user + "  "), g.getlength(msg)
    w = int(wu + wm) + 44
    im = Image.new("RGBA", (w, 58), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, 57], 18, fill=(14, 10, 30, 165))
    col = CHAT_COLORS[sum(map(ord, user)) % len(CHAT_COLORS)]
    d.text((20, 8), user, font=f, fill=col + (255,))
    d.text((20 + wu, 6), msg, font=g, fill=WHITE)
    return im


LOW_CHAT = ()


def draw_chat(frame, t, sc):
    low = any(a <= t < b for a, b in LOW_CHAT)
    live = [(t0, u, m) for t0, u, m in CHAT if t0 <= t < t0 + 3.0][-(3 if low else 4):]
    y, newer = (1690.0 if low else 1150.0), None
    for t0, user, msg in reversed(live):
        im = chat_img(user, msg)
        if newer is not None:
            y -= 66 * min(1.0, ease_out_back((t - newer) / 0.16, 1.2))     # older lines slide up
        k = min(1.0, (t - t0) / 0.14)
        alpha = k * (1 - smooth(t0 + 2.6, t0 + 3.0, t))
        paste(frame, im, 30 + im.width / 2 - (1 - k) * 90, y, 1.0, alpha, sc)
        newer = t0


# ------------------------------------------------------------------ versus, fast forward, tags
def draw_vs(frame, age, sc):
    if age < 0:
        return
    a = pop_scale(age, 0.24, 2.0)
    paste(frame, pill_img("MITTENS  (WHITE)", (237, 140, 32, 255), WHITE, 56), 540 - (1 - min(1, age / 0.2)) * 700,
          1400, 1.0, 1.0, sc)
    paste(frame, text_img("VS", "title", 300, YELLOW, INK, 26, 22), 540, 430, a, 1.0, sc, rot=-6)
    paste(frame, pill_img("LEVY  (BLACK)", (214, 48, 70, 255), WHITE, 56), 540 + (1 - min(1, age / 0.2)) * 700,
          650, 1.0, 1.0, sc)


@lru_cache(maxsize=1)
def ff_img():
    im = Image.new("RGBA", (150, 80), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 4, 147, 74], 20, fill=(14, 10, 30, 200))
    for x in (34, 74):
        d.polygon([(x, 20), (x + 40, 39), (x, 58)], fill=WHITE)
    return im


def draw_ff(frame, age, sc):
    if age < 0:
        return
    paste(frame, ff_img(), 970, 92, 1.0, 0.65 + 0.35 * math.sin(age * 8), sc)


def draw_tag(frame, text, age, sc):
    if age < 0:
        return
    paste(frame, pill_img(text, (255, 214, 50, 255), INK, 54), 540, 350, pop_scale(age, 0.22, 2.4), 1.0, sc,
          rot=-2)


# ------------------------------------------------------------------ THE QUEEN
@lru_cache(maxsize=64)
def gold_letter(ch, size):
    """(outline layer, gold fill layer) of one letter, same canvas."""
    f = font("title", size)
    sw = 20
    bb = f.getbbox(ch, stroke_width=sw)
    wh = (bb[2] - bb[0] + 24, bb[3] - bb[1] + 40)
    base = Image.new("RGBA", wh, (0, 0, 0, 0))
    d = ImageDraw.Draw(base)
    o = (12 - bb[0], 12 - bb[1])
    d.text((o[0], o[1] + 14), ch, font=f, fill=(10, 5, 25, 150), stroke_width=sw, stroke_fill=(10, 5, 25, 150))
    d.text(o, ch, font=f, fill=INK, stroke_width=sw, stroke_fill=INK)
    d.text(o, ch, font=f, fill=WHITE, stroke_width=9, stroke_fill=WHITE)
    mask = Image.new("L", wh, 0)
    ImageDraw.Draw(mask).text(o, ch, font=f, fill=255)
    u = np.linspace(0, 1, wh[1])[:, None]
    grad = np.zeros((wh[1], wh[0], 4), np.uint8)
    grad[..., 0] = 255
    grad[..., 1] = (232 - 140 * u).astype(np.uint8)
    grad[..., 2] = (44 - 14 * u).astype(np.uint8)
    fill = Image.fromarray(grad, "RGBA")
    fill.putalpha(mask)
    return base, fill


def fitted(text, size, width=990):
    f = font("title", size)
    return size if f.getlength(text) <= width else int(size * width / f.getlength(text))


def draw_queen(frame, age, sc):
    """Follows the flight: "he sacrifices" ... "THE" ... "QUEEEEEEN!". age = time since the bishop lifted."""
    out = 1 - smooth(3.55, 3.85, age)
    if 0.34 <= age < 1.5:
        size = fitted("HE SACRIFICES", 140)
        paste(frame, text_img("HE SACRIFICES", "title", size, WHITE, INK, 15, 14), 540, 340,
              pop_scale(age - 0.34, 0.22, 2.4), 1.0, sc, rot=-2)
    if age >= 1.5:
        k = pop_scale(age - 1.5, 0.2, 3.0)
        paste(frame, text_img("THE", "title", 190, WHITE, INK, 20, 16), 540, 360, k, out, sc,
              rot=-4 + 2 * math.sin(age * 14))
    if age >= 1.8:
        word = "QUEEEEEEN!"
        size = fitted(word, 250, 905)
        f = font("title", size)
        x = 540 - f.getlength(word) / 2
        grow = 1.0 + 0.05 * smooth(1.8, 2.7, age)
        letters = []
        for i, ch in enumerate(word):
            w = f.getlength(ch)
            a = age - 1.8 - 0.075 * i
            if a >= 0:
                k = 2.0 - ease_out_back(min(1.0, a / 0.13), 2.0) if a < 0.13 else 1.0
                shake = 1.0 if age < 2.9 else max(0.25, 1 - (age - 2.9) * 2)
                jx = math.sin(age * 49 + i * 2.1) * 6 * shake
                jy = (math.cos(age * 41 + i * 1.3) * 11 + math.sin(age * 10 - i * 0.7) * 16) * shake
                letters.append((gold_letter(ch, size), 540 + (x + w / 2 - 540) * grow + jx, 560 + jy,
                                max(0.3, k) * grow, min(1.0, a / 0.05) * out, math.sin(age * 23 + i) * 6 * shake))
            x += w
        for layer in (0, 1):
            for imgs, cx, cy, k, alpha, rot in letters:
                paste(frame, imgs[layer], cx, cy, k, alpha, sc, rot=rot)



@lru_cache(maxsize=8)
def phone_img(sender, msg):
    W, H = 790, 320
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 14, W - 4, H - 4], 46, fill=(8, 6, 18, 190))
    d.rounded_rectangle([4, 6, W - 8, H - 12], 46, fill=(18, 22, 38, 252), outline=(235, 240, 255, 255), width=6)
    sub = "Chess Club \u2022 new message" if sender.startswith("H.") else "new message"
    d.ellipse([36, 34, 116, 114], fill=(58, 66, 84, 255))
    d.text((76, 52), sender[0], font=font("title", 54), fill=WHITE, anchor="mm")
    d.text((142, 38), sender, font=font("bold", 52), fill=WHITE)
    d.text((144, 104), sub, font=font("semi", 34), fill=(150, 170, 200, 255))
    d.rounded_rectangle([44, 176, W - 44, 268], 30, fill=(238, 240, 248, 255))
    f = font("title", 54)
    while f.getlength(msg) > W - 150 and f.size > 28:
        f = font("title", int(f.size * 0.92))
    d.text(((W - f.getlength(msg)) / 2, 196), msg, font=f, fill=(22, 14, 40, 255))
    return im


def draw_phone(frame, age, sender, msg, sc):
    if age < 0 or age > 7.4:
        return
    k = 0.88 + 0.12 * ease_out_back(min(1.0, age / 0.22), 2.4)
    alpha = smooth(0, 0.18, age) * (1 - smooth(6.4, 7.4, age))
    paste(frame, phone_img(sender, msg), 540, 360, k, alpha, sc, rot=-1.5 + 0.4 * math.sin(age * 3))


def compose(img, ov, t):
    """Draw every 2D element for time t onto the rendered frame (uint8 HxWx3)."""
    frame = img.copy()
    sc = frame.shape[1] / 1080.0
    for o in ov:
        if o[0] == "flash":
            draw_flash(frame, o[1], o[2])
    for o in ov:
        if o[0] == "endcard":
            draw_endcard(frame, o[1], sc)
    for o in ov:
        kind = o[0]
        if kind == "title":
            draw_title(frame, o[1], sc)
        elif kind == "rules":
            draw_rules(frame, o[1], sc)
        elif kind == "poster":
            draw_poster(frame, o[1], sc)
        elif kind == "ticket":
            draw_ticket(frame, o[1], sc)
        elif kind == "phone":
            draw_phone(frame, o[1], o[2], o[3], sc)
        elif kind == "card":
            draw_card(frame, o[1], o[2], o[3], o[4], sc)
        elif kind == "stamp":
            draw_stamp(frame, o[1], o[2], o[3], o[4], sc)
        elif kind == "bigstamp":
            draw_stamp(frame, o[1], o[2], o[3], o[4], sc, True)
        elif kind == "pop":
            draw_pop(frame, o[1], o[2], o[3], o[4], o[5], o[6], sc)
        elif kind == "brilliant":
            draw_brilliant(frame, o[1], sc)
        elif kind == "queen":
            draw_queen(frame, o[1], sc)
        elif kind == "vs":
            draw_vs(frame, o[1], sc)
        elif kind == "ff":
            draw_ff(frame, o[1], sc)
        elif kind == "tag":
            draw_tag(frame, o[1], o[2], sc)
    draw_captions(frame, t, sc)
    return frame


def _centered(d, cx, y, text, size, fill, fname="title"):
    f = font(fname, size)
    bb = f.getbbox(text)
    d.text((cx - (bb[2] - bb[0]) / 2 - bb[0], y - bb[1]), text, font=f, fill=fill)
    return bb[3] - bb[1]


def draw_rules(frame, age, sc):
    if age < 0 or age > 7.5:
        return
    alpha = smooth(0, 0.35, age) * (1 - smooth(6.6, 7.5, age))
    k = 0.9 + 0.1 * ease_out_back(min(1.0, age / 0.3), 2.0)
    W, H = 980, 470
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, W - 7, H - 7], 18, fill=(34, 24, 16, 242), outline=(150, 118, 66, 255), width=6)
    d.rectangle([26, 26, W - 27, H - 27], outline=(90, 70, 44, 255), width=3)
    gold = (212, 175, 105, 255)
    cream = (238, 230, 214, 255)
    red = (214, 64, 70, 255)
    y = 34
    y += _centered(d, W / 2, y, "— PARK RULES —", 46, gold) + 16
    lines = [("1. NEVER LET THE CLOWN", cream), ("MEASURE YOUR SMILE.", red),
             ("2. THE CAROUSEL GATE", cream), ("ALWAYS MOVES.", red),
             ("3. NOBODY LEAVES", cream), ("WITH A PRIZE.", red)]
    for text, col in lines:
        y += _centered(d, W / 2, y, text, 52, col) + 8
    paste(frame, im, 540, 420, k, alpha, sc, rot=-1.2)


def draw_poster(frame, age, sc):
    if age < 0:
        return
    k = 0.92 + 0.08 * ease_out_back(min(1.0, age / 0.35), 2.0)
    alpha = smooth(0, 0.3, age)
    W, H = 820, 1120
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rectangle([4, 4, W - 5, H - 5], fill=(22, 18, 13, 248), outline=(150, 118, 66, 255), width=5)
    d.rectangle([22, 22, W - 23, H - 23], outline=(96, 76, 44, 255), width=3)
    for (ex, ey, er) in ((120, 180, 130), (700, 420, 90), (180, 880, 110), (640, 980, 80)):
        d.ellipse([ex - er, ey - er // 2, ex + er, ey + er // 2], fill=(46, 34, 20, 90))
    gold = (212, 175, 105, 255)
    cream = (238, 230, 214, 255)
    red = (196, 44, 54, 255)
    muted = (150, 138, 116, 255)
    y = 66
    y += _centered(d, W / 2, y, "THE HOLLOWAY SHOWS", 62, gold) + 14
    y += _centered(d, W / 2, y, "RETURN", 158, red) + 16
    y += _centered(d, W / 2, y, "ONE NIGHT ONLY", 54, cream) + 30
    d.line([(90, y), (W - 90, y)], fill=gold, width=4)
    y += 28
    y += _centered(d, W / 2, y, "STARRING", 42, muted) + 10
    y += _centered(d, W / 2, y, "RINGMASTER", 84, cream) + 6
    y += _centered(d, W / 2, y, "SAM ELLERY", 98, (255, 252, 244, 255)) + 30
    d.line([(90, y), (W - 90, y)], fill=gold, width=4)
    y += 30
    y += _centered(d, W / 2, y, "Strongman · C. Brandt", 44, muted) + 10
    y += _centered(d, W / 2, y, "Horsewoman · Wren", 44, muted) + 26
    _centered(d, W / 2, y, "EST. 1961 · PALE HOLLOW", 36, (110, 96, 74, 255))
    paste(frame, im, 540, 900, k, alpha, sc, rot=-1.6 + 0.3 * math.sin(age * 0.7))


def draw_ticket(frame, age, sc):
    if age < 0:
        return
    k = 0.9 + 0.1 * ease_out_back(min(1.0, age / 0.3), 2.2)
    alpha = smooth(0, 0.25, age)
    W, H = 380, 176
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([4, 4, W - 5, H - 5], 12, fill=(232, 220, 190, 248), outline=(196, 44, 54, 255), width=5)
    for yy in range(14, H - 10, 22):
        d.line([(52, yy), (52, yy + 10)], fill=(120, 100, 70, 255), width=4)
    ink = (52, 40, 28, 255)
    y = 18
    y += _centered(d, 222, y, "ADMISSION", 40, ink) + 6
    y += _centered(d, 222, y, "ONE NIGHT ONLY", 34, ink) + 8
    _centered(d, 222, y, "TOMORROW", 52, (178, 34, 44, 255))
    paste(frame, im, 855, 1600, k, alpha, sc, rot=-8)
