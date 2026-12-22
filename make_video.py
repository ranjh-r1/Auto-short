import glob
import os
import random
import subprocess
import time

from gtts import gTTS
from PIL import Image, ImageDraw, ImageFont

import pixabay

W, H = 1080, 1920
GRADIENTS = [((25, 25, 80), (120, 40, 140)), ((10, 60, 70), (30, 150, 120)),
             ((70, 20, 30), (200, 90, 60)), ((20, 30, 40), (70, 90, 120))]


def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except OSError:
        return ImageFont.load_default()


def gradient_bg(idx, out):
    a, b = GRADIENTS[idx % len(GRADIENTS)]
    img = Image.new("RGB", (W, H))
    px = img.load()
    for y in range(H):
        t = y / H
        c = tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
        for x in range(W):
            px[x, y] = c
    img.save(out)


def wrap(draw, text, font, maxw):
    lines, cur = [], ""
    for word in text.split():
        trial = (cur + " " + word).strip()
        if draw.textlength(trial, font=font) <= maxw:
            cur = trial
        else:
            if cur:
                lines.append(cur)
            cur = word
    if cur:
        lines.append(cur)
    return lines


def caption_png(text, font, color, out):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    lines = wrap(draw, text.upper(), font, W - 140)
    lh = int(font.size * 1.25) if hasattr(font, "size") else 100
    y = 1080 - (lh * len(lines)) // 2
    for line in lines:
        draw.text((W // 2, y + lh // 2), line, font=font, fill=color, anchor="mm",
                  stroke_width=10, stroke_fill="black")
        y += lh
    img.save(out)


def chunks_with_times(caption, dur, size=3):
    words = caption.split()
    groups = [" ".join(words[i:i + size]) for i in range(0, len(words), size)] or [caption]
    total = sum(len(g) for g in groups)
    t, out = 0.0, []
    for g in groups:
        span = dur * len(g) / total
        out.append((g, t, t + span))
        t += span
    return out


def make_voice(text, lang, path):
    """gTTS (3 koshish), fail ho to edge-tts (agar chale)."""
    last = None
    for attempt in range(1, 4):
        try:
            gTTS(text=text, lang=lang).save(path)
            return
        except Exception as e:
            last = e
            print(f"gTTS attempt {attempt} failed:", str(e)[:120])
            time.sleep(5 * attempt)
    try:
        import asyncio
        import edge_tts
        asyncio.run(edge_tts.Communicate(text, "hi-IN-MadhurNeural").save(path))
        return
    except Exception as e:
        print("edge-tts fallback failed:", str(e)[:120])
    raise last


def _run(cmd):
    r = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True)
    if r.returncode != 0:
        raise RuntimeError("ffmpeg failed: " + r.stderr[-400:])


def duration(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                          "-of", "csv=p=0", path], capture_output=True, text=True, check=True)
    return float(out.stdout.strip())


def build_video(scenes, cfg, workdir="build"):
    os.makedirs(workdir, exist_ok=True)
    font = load_font(cfg["font_path"], 100)
    used, clips = set(), []
    for i, sc in enumerate(scenes):
        aud = f"{workdir}/voice{i}.mp3"
        stock = f"{workdir}/stock{i}.mp4"
        clip = f"{workdir}/clip{i}.mp4"

        make_voice(sc["voice"], cfg.get("voice_lang", "hi"), aud)
        dur = duration(aud) + 0.3

        if pixabay.fetch_clip(sc["keywords"], stock, used):
            bg_in = ["-stream_loop", "-1", "-i", stock]
        else:
            bgp = f"{workdir}/bg{i}.png"
            gradient_bg(i, bgp)
            bg_in = ["-loop", "1", "-i", bgp]

        caps = []
        for j, (txt, a, b) in enumerate(chunks_with_times(sc["caption"], dur)):
            p = f"{workdir}/cap{i}_{j}.png"
            caption_png(txt, font, "white" if j % 2 == 0 else (255, 220, 0), p)
            caps.append((p, a, b))

        inputs = list(bg_in)
        for p, _, _ in caps:
            inputs += ["-loop", "1", "-i", p]
        inputs += ["-i", aud]

        flt = (f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
               "setsar=1,fps=30,eq=brightness=-0.12[v0]")
        last = "v0"
        for k, (_, a, b) in enumerate(caps, start=1):
            flt += f";[{last}][{k}:v]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'[v{k}]"
            last = f"v{k}"
        flt += f";[{last}]format=yuv420p[out]"

        _run(["ffmpeg", "-y", *inputs, "-filter_complex", flt, "-map", "[out]",
              "-map", f"{len(caps) + 1}:a", "-c:v", "libx264", "-preset", "veryfast",
              "-c:a", "aac", "-b:a", "128k", "-ar", "44100", "-ac", "2", "-r", "30",
              "-t", f"{dur:.2f}", clip])
        clips.append(clip)

    listfile = f"{workdir}/list.txt"
    with open(listfile, "w") as f:
        for c in clips:
            f.write(f"file '{os.path.basename(c)}'\n")
    joined = f"{workdir}/joined.mp4"
    _run(["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", listfile, "-c", "copy", joined])

    tracks = glob.glob("assets/music/*.mp3")
    if not tracks:
        return joined
    final = f"{workdir}/final.mp4"
    _run(["ffmpeg", "-y", "-i", joined, "-stream_loop", "-1", "-i", random.choice(tracks),
          "-filter_complex", "[0:a]volume=1.0[v];[1:a]volume=0.12[m];[v][m]amix=inputs=2:duration=first[a]",
          "-map", "0:v", "-map", "[a]", "-c:v", "copy", "-c:a", "aac", "-shortest", final])
    return final
