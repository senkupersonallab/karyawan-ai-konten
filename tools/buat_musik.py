"""Generate original, copyright-free background loops (so no platform can claim them).
Run once: python tools/buat_musik.py  -> assets/music/{ceria,misteri,tenang}.mp3
Extra tracks (e.g. downloaded from Pixabay Music) can be dropped into assets/music/<suasana>-*.mp3 too."""
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

SR = 44100
OUT = Path(__file__).resolve().parent.parent / "assets" / "music"


def note(n):  # MIDI -> Hz
    return 440.0 * 2 ** ((n - 69) / 12)


def env(n, a=0.01, d=0.2, s=0.6, r=0.3, length=None):
    length = length or n
    t = np.arange(n) / SR
    e = np.ones(n) * s
    ai, di = int(a * SR), int(d * SR)
    e[:ai] = np.linspace(0, 1, ai, endpoint=False) if ai else e[:ai]
    e[ai:ai + di] = np.linspace(1, s, len(e[ai:ai + di]))
    ri = int(r * SR)
    if ri:
        e[-ri:] *= np.linspace(1, 0, ri)
    return e


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):  # small enough for our short loops
        acc = (1 - a) * x[i] + a * acc
        y[i] = acc
    return y


def lp_fast(x, cutoff):
    # one-pole lowpass via FFT-free vectorised trick: apply twice with scipy-like lfilter if available
    try:
        from scipy.signal import lfilter

        a = np.exp(-2 * np.pi * cutoff / SR)
        return lfilter([1 - a], [1, -a], x)
    except ImportError:
        return lowpass(x, cutoff)


def reverb(x, mix=0.25):
    y = x.copy()
    for delay, g in ((0.029, 0.5), (0.037, 0.45), (0.041, 0.4), (0.053, 0.35), (0.11, 0.25), (0.17, 0.18)):
        d = int(delay * SR)
        buf = np.zeros_like(x)
        buf[d:] = x[:-d] * g
        for _ in range(3):  # a few echoes of each tap
            buf[d:] += buf[:-d] * g * 0.6
        y += buf * mix / 3
    return y


def tone(freq, dur, kind="sine", **e):
    n = int(dur * SR)
    t = np.arange(n) / SR
    if kind == "sine":
        w = np.sin(2 * np.pi * freq * t)
    elif kind == "pluck":
        w = sum(np.sin(2 * np.pi * freq * k * t) / k ** 1.6 for k in range(1, 6))
    elif kind == "pad":
        w = sum(np.sin(2 * np.pi * freq * (1 + det) * t) for det in (-0.004, 0, 0.004)) / 3
        w += 0.3 * np.sin(2 * np.pi * freq * 2 * t)
    elif kind == "keys":
        w = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2 * t) + 0.12 * np.sin(2 * np.pi * freq * 3 * t)
        w *= np.exp(-t * 2.2)
    else:
        w = np.sin(2 * np.pi * freq * t)
    return w * env(n, **e)


def kick(dur=0.35):
    n = int(dur * SR)
    t = np.arange(n) / SR
    f = 50 + 90 * np.exp(-t * 30)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)


def hat(dur=0.06):
    n = int(dur * SR)
    rng = np.random.default_rng(1)
    x = rng.standard_normal(n)
    x = x - lp_fast(x, 6000)
    return x * np.exp(-np.arange(n) / SR * 60) * 0.25


def place(buf, x, at):
    i = int(at * SR)
    j = min(len(buf), i + len(x))
    if i < len(buf):
        buf[i:j] += x[: j - i]


def track(chords, bpm, bars_per_chord, style, repeats=4):
    beat = 60 / bpm
    bar = beat * 4
    total = len(chords) * bars_per_chord * bar * repeats
    L = np.zeros(int(total * SR) + SR)
    R = np.zeros_like(L)
    t = 0.0
    rng = np.random.default_rng(7)
    for rep in range(repeats):
        for ch in chords:
            dur = bar * bars_per_chord
            # pad / keys chord
            kind = "pad" if style != "ceria" else "keys"
            for k, n in enumerate(ch):
                x = tone(note(n), dur + 0.4, kind, a=0.4 if kind == "pad" else 0.005, d=0.5, s=0.7 if kind == "pad" else 0.5, r=0.5)
                pan = 0.35 + 0.3 * (k / max(len(ch) - 1, 1))
                place(L, x * 0.10 * (1 - pan), t)
                place(R, x * 0.10 * pan, t)
            # bass
            bn = ch[0] - 12
            for b in range(bars_per_chord * (2 if style == "ceria" else 1)):
                step = bar / (2 if style == "ceria" else 1)
                x = tone(note(bn), step * 0.9, "sine", a=0.01, d=0.2, s=0.8, r=0.1)
                place(L, x * 0.16, t + b * step)
                place(R, x * 0.16, t + b * step)
            # arpeggio
            if style in ("ceria", "misteri", "tenang"):
                div = {"ceria": 8, "misteri": 4, "tenang": 4}[style]
                step = beat * 4 / div
                pattern = ch + [ch[1] + 12, ch[2] + 12] if len(ch) >= 3 else ch
                for b in range(bars_per_chord * div):
                    if style == "tenang" and rng.random() < 0.35:
                        continue
                    n = pattern[(b * (2 if style == "misteri" else 1)) % len(pattern)] + 12
                    x = tone(note(n), step * 1.8, "pluck", a=0.003, d=0.15, s=0.25, r=0.2)
                    pan = 0.5 + 0.35 * np.sin(b * 1.7)
                    vol = 0.07 if style != "ceria" else 0.06
                    place(L, x * vol * (1 - pan) * 2, t + b * step)
                    place(R, x * vol * pan * 2, t + b * step)
            # drums
            if style == "ceria":
                for b in range(bars_per_chord * 4):
                    if b % 2 == 0:
                        place(L, kick() * 0.35, t + b * beat)
                        place(R, kick() * 0.35, t + b * beat)
                    place(L, hat() * 0.6, t + b * beat + beat / 2)
                    place(R, hat() * 0.8, t + b * beat + beat / 2)
            elif style == "misteri" and rep > 0:
                for b in range(bars_per_chord):
                    place(L, kick(0.6) * 0.3, t + b * bar)
                    place(R, kick(0.6) * 0.3, t + b * bar)
            t += dur
    L = lp_fast(reverb(L, 0.35 if style != "ceria" else 0.2), 9000)
    R = lp_fast(reverb(R, 0.35 if style != "ceria" else 0.2), 9000)
    st = np.stack([L, R], 1)[: int(total * SR)]
    st /= np.abs(st).max() / 0.8
    return st


def save(name, st):
    OUT.mkdir(parents=True, exist_ok=True)
    wav = OUT / f"{name}.wav"
    with wave.open(str(wav), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((st * 32767).astype("<i2").tobytes())
    mp3 = OUT / f"{name}.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(wav), "-b:a", "128k", str(mp3)], check=True)
    wav.unlink()
    print(mp3, round(len(st) / SR, 1), "detik")


TRACKS = {
    # C - G - Am - F, bright plucks + light beat
    "ceria": ([[60, 64, 67, 72], [55, 59, 62, 67], [57, 60, 64, 69], [53, 57, 60, 65]], 104, 1, "ceria"),
    # Am - F - C - E (dark, curious)
    "misteri": ([[57, 60, 64], [53, 57, 60], [48, 52, 55], [52, 56, 59]], 84, 1, "misteri"),
    # Fmaj7 - Em7 - Dm7 - Cmaj7 (calm)
    "tenang": ([[53, 57, 60, 64], [52, 55, 59, 62], [50, 53, 57, 60], [48, 52, 55, 59]], 72, 1, "tenang"),
}

# extra variants so videos don't all share one loop (picked at random per mood: assets/music/<mood>*.mp3)
TRACKS.update({
    # D - A - Bm - G, faster and brighter
    "ceria-2": ([[62, 66, 69, 74], [57, 61, 64, 69], [59, 62, 66, 71], [55, 59, 62, 67]], 112, 1, "ceria"),
    # F - C - Dm - Bb, relaxed groove
    "ceria-3": ([[53, 57, 60, 65], [48, 52, 55, 60], [50, 53, 57, 62], [46, 50, 53, 58]], 96, 1, "ceria"),
    # G - Em - C - D, classic upbeat
    "ceria-4": ([[55, 59, 62, 67], [52, 55, 59, 64], [48, 52, 55, 60], [50, 54, 57, 62]], 108, 1, "ceria"),
    # Dm - Bb - Gm - A (curious)
    "misteri-2": ([[50, 53, 57], [46, 50, 53], [43, 46, 50], [45, 49, 52]], 88, 1, "misteri"),
    # Am - G - F - G (calm, reflective)
    "tenang-2": ([[57, 60, 64, 67], [55, 59, 62, 66], [53, 57, 60, 64], [55, 59, 62, 65]], 68, 1, "tenang"),
})

if __name__ == "__main__":
    names = sys.argv[1:] or list(TRACKS)
    for n in names:
        ch, bpm, bpc, style = TRACKS[n]
        save(n, track(ch, bpm, bpc, style, repeats=4))
