"""Render stills, a contact sheet or the whole film (Part 2: the streamer against the alien).

  python make.py still 2.0 7.5        -> previews/t_002.00.png ...
  python make.py sheet 1 3 6 ...      -> previews/sheet.png
  python make.py video                -> all frames, then final/alien_vs_streamer_part2.mp4
  python make.py encode               -> re-encode from frames on disk
"""
import os
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
PREV = os.path.join(ROOT, "previews")
OUT = os.path.join(ROOT, "out")
sys.path.insert(0, HERE)

_ready = False


def setup():
    global _ready
    if not _ready:
        from art import init_textures
        init_textures()
        _ready = True


def render_frame(t, W=1080, H=1920, ss=1.5):
    setup()
    import film
    import overlays
    from engine import render
    geom, lights, cam, env, sprites, ov = film.frame(t)
    img = render(geom, lights, cam, env, sprites, W, H, ss)
    return overlays.compose(img, ov, t)


def still(times, W=540):
    os.makedirs(PREV, exist_ok=True)
    out = []
    for t in times:
        s = time.time()
        img = render_frame(t, W, W * 16 // 9, 1.5 if W >= 1080 else 1.25)
        p = os.path.join(PREV, f"t_{t:06.2f}.png")
        Image.fromarray(img).save(p)
        out.append(p)
        print(f"t={t} {time.time() - s:.2f}s")
    return out


def sheet(times, cols=4, W=360, name="sheet.png", ss=1.5):
    os.makedirs(PREV, exist_ok=True)
    H = W * 16 // 9
    rows = (len(times) + cols - 1) // cols
    im = Image.new("RGB", (cols * W + (cols - 1) * 6, rows * H + (rows - 1) * 6), (20, 20, 20))
    d = ImageDraw.Draw(im)
    for i, t in enumerate(times):
        x, y = (i % cols) * (W + 6), (i // cols) * (H + 6)
        im.paste(Image.fromarray(render_frame(t, W, H, ss)), (x, y))
        d.rectangle([x, y, x + 62, y + 20], fill=(0, 0, 0))
        d.text((x + 5, y + 4), f"{t:.2f}s", fill=(255, 255, 0))
    im.save(os.path.join(PREV, name))


def ffmpeg():
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


FRAMES = os.path.join(OUT, "frames")
TOTAL = int(round(120.0 * 30))
FINAL = os.path.join(ROOT, "final", "the_last_checkmate.mp4")


def frame_path(f):
    return os.path.join(FRAMES, f"f_{f:05d}.jpg")


def render_range(f0, f1):
    """Render frames f0..f1-1 to JPEG, skipping the ones already on disk."""
    os.makedirs(FRAMES, exist_ok=True)
    for f in range(f0, f1):
        p = frame_path(f)
        if os.path.exists(p):
            continue
        Image.fromarray(render_frame(f / 30.0, 1080, 1920, 1.5)).save(p + ".tmp", "JPEG", quality=95, subsampling=0)
        os.replace(p + ".tmp", p)


def render_all(workers=2, chunk=90):
    """One short-lived process per chunk, so a crashed one is simply run again."""
    s = time.time()
    for attempt in range(4):
        todo = [(a, min(TOTAL, a + chunk)) for a in range(0, TOTAL, chunk)
                if not all(os.path.exists(frame_path(f)) for f in range(a, min(TOTAL, a + chunk)))]
        if not todo:
            break
        running = []
        while todo or running:
            while todo and len(running) < workers:
                a, b = todo.pop(0)
                running.append((subprocess.Popen([sys.executable, os.path.abspath(__file__), "range", str(a), str(b)]), a, b))
            time.sleep(0.5)
            for item in list(running):
                p, a, b = item
                if p.poll() is not None:
                    running.remove(item)
                    done = sum(os.path.exists(frame_path(f)) for f in range(TOTAL))
                    print(f"chunk {a}-{b} exit {p.returncode}; {done}/{TOTAL} frames after {time.time() - s:.0f}s", flush=True)
    missing = [f for f in range(TOTAL) if not os.path.exists(frame_path(f))]
    if missing:
        raise SystemExit(f"missing {len(missing)} frames")
    print(f"all frames rendered in {time.time() - s:.0f}s", flush=True)


def encode(v_kbps=2500):
    """Two-pass 1080x1920 (96 s at 2.5 Mbps is about 30 MB)."""
    os.makedirs(os.path.dirname(FINAL), exist_ok=True)
    video = [ffmpeg(), "-y", "-loglevel", "error", "-framerate", "30", "-i", os.path.join(FRAMES, "f_%05d.jpg")]
    opts = ["-vf", "scale=1080:1920:flags=lanczos+accurate_rnd+full_chroma_int:out_color_matrix=bt709:out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-preset", "slower", "-tune", "animation", "-b:v", "%dk" % v_kbps, "-profile:v", "high", "-g", "90",
            "-x264-params", "threads=2", "-passlogfile", os.path.join(OUT, "x264"),
            "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
            "-bsf:v", "h264_metadata=colour_primaries=1:transfer_characteristics=1:matrix_coefficients=1"]
    length = ["-t", "%.3f" % (TOTAL / 30)]
    s = time.time()
    subprocess.check_call(video + opts + length + ["-pass", "1", "-an", "-f", "null", os.devnull])
    print(f"pass 1 done in {time.time() - s:.0f}s", flush=True)
    subprocess.check_call(video + ["-i", os.path.join(ROOT, "audio", "mix.wav")] + opts +
                          ["-pass", "2", "-c:a", "aac", "-b:a", "128k", "-ar", "48000"] + length + ["-movflags", "+faststart", FINAL])
    print(f"encoded {FINAL} in {time.time() - s:.0f}s ({os.path.getsize(FINAL) / 1e6:.2f} MB)", flush=True)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "still":
        still([float(a) for a in sys.argv[2:]])
    elif mode == "sheet":
        sheet([float(a) for a in sys.argv[2:]])
    elif mode == "dense":
        a, b, n = float(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
        sheet([a + (b - a) * i / (n - 1) for i in range(n)], 8, 216, sys.argv[5], 1.25)
    elif mode == "range":
        render_range(int(sys.argv[2]), int(sys.argv[3]))
    elif mode == "frames":
        render_all()
    elif mode == "video":
        render_all()
        encode()
    elif mode == "encode":
        encode()
