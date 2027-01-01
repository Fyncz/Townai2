"""Shared prompt parsing + caption/encode helpers for TownAI adapters.

The prompt is mapped (keyword-based, honest and deterministic) to scene
parameters: caption words, an action, a mood face, a colour palette and
day/night. Each adapter then calls its version's REAL engine to render.
"""
import hashlib
import os
import re
import subprocess

from PIL import ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
def _find_engine_file(rel):
    for _root in ("/home/user", "/app", os.path.normpath(os.path.join(HERE, "..", ".."))):
        _p = os.path.join(_root, rel)
        if os.path.exists(_p):
            return _p
    return os.path.join("/home/user", rel)

FONT_LUCKIEST = _find_engine_file("roblox_chess/fonts/LuckiestGuy.ttf")
FONT_FREDOKA = _find_engine_file("Version1_Engine/fonts/Fredoka-Bold.ttf")

PALETTES = [  # skin, shirt, pants, shoes, hair
    ("#d6a07d", "#e8643c", "#2e3a52", "#f4f4f6", "#3a2418"),
    ("#f2c49b", "#2fa39a", "#31456e", "#ffffff", "#6b3f1f"),
    ("#f0c297", "#7a4ae0", "#17151f", "#ffd738", "#e8b13a"),
    ("#c98a5e", "#e8b13a", "#33526b", "#3a2c20", "#2a1c12"),
    ("#f6cfb0", "#ef6aa5", "#4a4e69", "#ffffff", "#8a4a2a"),
    ("#b07a52", "#3b82c4", "#374151", "#e5e7eb", "#1f2430"),
]
ACCENTS = ["#ffd23f", "#ef4444", "#22c55e", "#3b82f6", "#a855f7", "#06b6d4"]


def hex2rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


def parse_prompt(prompt):
    words = re.findall(r"[A-Za-z0-9']+", prompt or "")
    low = (prompt or "").lower()

    def has(*ks):
        return any(k in low for k in ks)

    night = has("night", "dark", "moon", "midnight", "spooky", "stars at night")
    if has("dance", "dancing"):
        action = "dance"
    elif has("wave", "waving", "hello"):
        action = "wave"
    elif has("point", "points", "showing"):
        action = "point"
    elif has("sleep", "sleeping", "nap"):
        action = "sleep"
    elif has("run", "running", "race", "racing", "chase"):
        action = "run"
    else:
        action = "walk"

    if has("wow", "amazing", "giant", "huge", "surpris"):
        mood = "wow"
    elif has("scary", "scared", "afraid", "spooky", "ghost"):
        mood = "scared"
    elif has("sad", "cry", "lonely", "miss"):
        mood = "sad"
    elif has("angry", "mad", "furious"):
        mood = "angry"
    elif has("sleepy", "tired", "yawn"):
        mood = "sleepy"
    elif has("funny", "laugh", "giggle", "silly", "joke"):
        mood = "funny"
    elif has("happy", "joy", "love", "birthday", "celebrat", "win", "cheer"):
        mood = "happy"
    elif has("excited", "party", "fast"):
        mood = "excited"
    else:
        mood = "happy"

    idx = int(hashlib.md5((prompt or "townai").encode()).hexdigest()[:2], 16) % len(PALETTES)
    skin, shirt, pants, shoes, hair = PALETTES[idx]
    return dict(words=words, caption_words=words[:10], night=night, action=action, mood=mood,
                palette=dict(skin=skin, shirt=shirt, pants=pants, shoes=shoes, hair=hair),
                accent=ACCENTS[idx % len(ACCENTS)], palette_idx=idx)


_FONT_CACHE = {}


def _font(path, size):
    key = (path, size)
    if key not in _FONT_CACHE:
        _FONT_CACHE[key] = ImageFont.truetype(path, size)
    return _FONT_CACHE[key]


def draw_word_caption(img, words, t, dur, font_path=None, y_frac=0.84):
    """One prompt word at a time, pop-in scale, white with black outline."""
    if not words:
        return img
    font_path = font_path or FONT_LUCKIEST
    W, H = img.size
    seg = dur / max(1, len(words))
    i = min(len(words) - 1, int(t / seg))
    lt = t - i * seg
    pop = min(1.0, lt / 0.18)
    if lt > seg - 0.12:
        pop = min(pop, max(0.25, (seg - lt) / 0.12))
    size = max(10, int(H * 0.072 * (0.85 + 0.15 * pop)))
    font = _font(font_path, size)
    word = words[i].upper()
    tmp = img.copy()
    d = ImageDraw.Draw(tmp)
    d.text((W / 2, H * y_frac), word, font=font, fill=(255, 255, 255, 255), anchor="mm",
           stroke_width=max(2, int(size * 0.16)), stroke_fill=(12, 10, 10, 255))
    return tmp


def encode_frames(frames_dir, out_mp4, fps=24):
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    subprocess.check_call([ff, "-y", "-loglevel", "error", "-f", "image2",
                           "-framerate", str(fps), "-i", os.path.join(frames_dir, "f_%05d.jpg"),
                           "-vf", "format=yuv420p", "-c:v", "libx264", "-crf", "23",
                           "-preset", "medium", "-movflags", "+faststart", out_mp4])


def filt_kwargs(fn, kw):
    """Keep only kwargs the function actually accepts (fork-proofing)."""
    import inspect
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return kw
    if any(p.kind == inspect.Parameter.VAR_KEYWORD for p in params.values()):
        return kw
    return {k: v for k, v in kw.items() if k in params}
