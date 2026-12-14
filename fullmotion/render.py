"""Render a full-motion video from a plan.

  python -m fullmotion.render stills rencana.json OUTDIR 1.0 5.2 ...   -> PNG stills at those seconds
  python -m fullmotion.render video rencana.json OUT.mp4 [workers]     -> 1080x1920 30 fps MP4 with sound
The plan's scenes carry "suara" (path of the narration audio for that scene); the soundtrack (narration, a soft
generated pad and whooshes on the cuts, no outside music) is built here.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
import wave
from multiprocessing import Pool

import numpy as np
import skia

from .adegan import Video
from .mg_core import FPS, H, W

_V = {}


def _init(path):
    _V["v"] = Video(json.load(open(path, encoding="utf-8")))


def frame_rgba(t):
    surface = skia.Surface(W, H)
    _V["v"].render_frame(surface, t)
    return surface.makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType)


def stills(plan, outdir, times):
    _init(plan)
    os.makedirs(outdir, exist_ok=True)
    out = []
    for t in times:
        surface = skia.Surface(W, H)
        _V["v"].render_frame(surface, t)
        p = os.path.join(outdir, f"t{t:06.2f}.png")
        surface.makeImageSnapshot().save(p, skia.kPNG)
        out.append(p)
    return out


def _chunk(args):
    f0, f1, path = args
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "4500k", "-bufsize", "9000k",
         "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        ff.stdin.write(frame_rgba(f / FPS).tobytes())
    ff.stdin.close()
    ff.wait()
    if ff.returncode:
        raise RuntimeError(f"ffmpeg gagal di potongan {path}")
    return path


def _read_audio(path, sr):
    """Any audio file -> mono float32 at sr (through ffmpeg)."""
    tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False).name
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", str(sr), tmp], check=True)
    with wave.open(tmp) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    os.unlink(tmp)
    return x


def soundtrack(video, out_wav, sr=48000):
    R = video.R
    n = int(R.durasi * sr) + sr
    voice = np.zeros(n, np.float32)
    for i, sc in enumerate(R.sc):
        if not sc.get("suara"):
            continue
        x = _read_audio(sc["suara"], sr)
        a = int(R.voice_at(i) * sr)
        voice[a:a + len(x)] += x[: max(0, n - a)]
    if R.d.get("bumper_suara"):  # the closing clip's own lines, already timed to Diki's mouth
        x = _read_audio(R.d["bumper_suara"], sr)
        a = int(R.bumper_mulai() * sr)
        voice[a:a + len(x)] += x[: max(0, n - a)]
    voice /= max(1e-6, np.abs(voice).max()) / 0.89
    t = np.arange(n) / sr
    rng = np.random.default_rng(5)
    pad = np.zeros(n, np.float32)
    for f, g in [(73.42, 1.0), (110.0, 0.6), (146.83, 0.5), (174.61, 0.35), (220.0, 0.25), (329.63, 0.12)]:
        for det in (-0.6, 0.6):
            pad += g * np.sin(2 * np.pi * (f + det) * t + rng.random() * 6).astype(np.float32)
    pad *= (0.75 + 0.25 * np.sin(2 * np.pi * t / 9.0)).astype(np.float32)
    pad /= np.abs(pad).max()
    noise = rng.standard_normal(n).astype(np.float32)
    noise = np.convolve(noise, np.ones(40, np.float32) / 40, "same")
    noise -= np.convolve(noise, np.ones(400, np.float32) / 400, "same")
    wh = np.zeros(n, np.float32)
    for b in R.starts[1:]:
        c = int(b * sr)
        L = int(0.9 * sr)
        seg = np.arange(-L, L)
        env = np.exp(-((seg / (0.28 * sr)) ** 2)).astype(np.float32)
        lo, hi = max(0, c - L), min(n, c + L)
        wh[lo:hi] += env[lo - (c - L):hi - (c - L)] * noise[lo:hi]
    wh /= max(1e-6, np.abs(wh).max())
    env_v = np.convolve(np.abs(voice), np.ones(sr // 10) / (sr // 10), "same")
    duck = 1 - 0.6 * np.clip(env_v / 0.08, 0, 1)
    pad_vol = 0.0 if R.d.get("musik_luar") else 0.10  # a real song is added later: no hum under it
    mix = voice + (pad_vol * pad) * duck + 0.10 * wh
    fade = np.clip((R.durasi - t) / 0.8, 0, 1) * np.clip(t / 0.5, 0, 1)
    mix = (mix * fade)[: int(R.durasi * sr)]
    mix /= max(1.0, np.abs(mix).max() / 0.95)
    raw = out_wav + ".raw.wav"
    with wave.open(raw, "w") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", "loudnorm=I=-15:TP=-1.5:LRA=9",
                    "-ar", str(sr), "-ac", "2", out_wav], check=True)
    os.unlink(raw)
    return out_wav


def video(plan, out, workers=None, log=print):
    workers = workers or max(1, os.cpu_count() or 2)
    _init(plan)
    v = _V["v"]
    n = int(round(v.durasi * FPS))
    tmp = out + ".parts"
    os.makedirs(tmp, exist_ok=True)
    k = workers * 3
    jobs = [(n * j // k, n * (j + 1) // k, os.path.join(tmp, f"p{j:02d}.mp4")) for j in range(k)]
    t0 = time.time()
    with Pool(workers, initializer=_init, initargs=(plan,)) as pool:
        parts = list(pool.imap(_chunk, jobs))
    log(f"{n} frame dirender dalam {time.time() - t0:.0f} detik ({workers} proses)")
    lst = os.path.join(tmp, "list.txt")
    with open(lst, "w") as fh:
        for p in parts:
            fh.write(f"file '{os.path.abspath(p)}'\n")
    silent = os.path.join(tmp, "bisu.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy",
                    silent], check=True)
    wav = soundtrack(v, os.path.join(tmp, "suara.wav"))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v", "-map", "1:a",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out],
                   check=True)
    subprocess.run(["rm", "-rf", tmp])
    return out


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "stills":
        print("\n".join(stills(sys.argv[2], sys.argv[3], [float(x) for x in sys.argv[4:]])))
    else:
        video(sys.argv[2], sys.argv[3], int(sys.argv[4]) if len(sys.argv) > 4 else None)
