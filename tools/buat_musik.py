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

if __name__ == "__main__" and sys.argv[1:2] != ["pop"]:
    names = sys.argv[1:] or list(TRACKS)
    for n in names:
        ch, bpm, bpc, style = TRACKS[n]
        save(n, track(ch, bpm, bpc, style, repeats=4))


# ---------------------------------------------------------------- "pop" style (2026-12-12, ojan: catchier, positive)
def marimba(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    w = np.sin(2 * np.pi * freq * t) + 0.25 * np.sin(2 * np.pi * freq * 4 * t) * np.exp(-t * 30)
    return w * np.exp(-t * 7) * np.minimum(1, t / 0.002)


def whistle(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    vib = 1 + 0.006 * np.sin(2 * np.pi * 5.5 * t) * np.minimum(1, t / 0.15)
    ph = 2 * np.pi * np.cumsum(freq * vib) / SR
    w = np.sin(ph) + 0.08 * np.sin(2 * ph)
    return w * env(n, a=0.02, d=0.08, s=0.8, r=min(0.08, dur / 3))


def clap(dur=0.18):
    n = int(dur * SR)
    rng = np.random.default_rng(3)
    x = rng.standard_normal(n)
    x = lp_fast(x - lp_fast(x, 900), 5000)
    t = np.arange(n) / SR
    e = np.exp(-t * 25) + 0.6 * np.exp(-np.maximum(t - 0.012, 0) * 40) * (t > 0.012)
    return x * e * 0.5


def shaker(dur=0.05):
    n = int(dur * SR)
    x = np.random.default_rng(5).standard_normal(n)
    x = x - lp_fast(x, 7000)
    t = np.arange(n) / SR
    return x * np.sin(np.pi * t / dur) * 0.12


def pop_track(chords, melody, bpm, repeats=4):
    """chords: 4 chords (1 bar each). melody: list of (beat_offset_in_4_bars, midi, beats) for a 4-bar hook.
    Section A (intro, no melody) then hook, hook with harmony, breakdown-lite, hook."""
    beat = 60 / bpm
    bar = beat * 4
    total = len(chords) * bar * repeats
    L = np.zeros(int(total * SR) + SR)
    R = np.zeros_like(L)
    for rep in range(repeats):
        t0 = rep * len(chords) * bar
        for ci, ch in enumerate(chords):
            t = t0 + ci * bar
            # marimba off-beat chord stabs (the bouncy feel)
            for b in range(8):
                if b % 2 == 1 or b == 0:
                    for k, n in enumerate(ch[1:] if len(ch) > 3 else ch):
                        x = marimba(note(n + 12), beat * 0.6)
                        pan = 0.3 + 0.4 * k / 3
                        place(L, x * 0.05 * (1 - pan) * 2, t + b * beat / 2)
                        place(R, x * 0.05 * pan * 2, t + b * beat / 2)
            # bouncy octave bass: root, root, octave, fifth (8ths with syncopation)
            r0 = ch[0] - 12
            for b, (iv, ln) in enumerate(((0, .45), (0, .2), (12, .2), (0, .45), (7, .2), (12, .2), (0, .45), (7, .2))):
                x = tone(note(r0 + iv), beat / 2 * (ln / .45) * 0.9, "sine", a=0.005, d=0.1, s=0.8, r=0.05)
                place(L, x * 0.2, t + b * beat / 2)
                place(R, x * 0.2, t + b * beat / 2)
            # drums: light four-on-the-floor, clap on 2 & 4, shaker 16ths (from the 2nd repeat)
            for b in range(4):
                place(L, kick() * 0.32, t + b * beat)
                place(R, kick() * 0.32, t + b * beat)
                if b % 2 == 1:
                    place(L, clap() * 0.8, t + b * beat)
                    place(R, clap() * 0.7, t + b * beat)
            if rep > 0:
                for s in range(16):
                    g = 1.0 if s % 2 else 0.55
                    place(L, shaker() * g, t + s * beat / 4)
                    place(R, shaker() * g * 0.8, t + s * beat / 4 + 0.004)
        # hook melody (whistle) on repeats 1..; harmony a third below on repeat 2+
        if rep >= 1:
            for off, n, ln in melody:
                x = whistle(note(n), ln * beat * 0.92)
                place(L, x * 0.075, t0 + off * beat)
                place(R, x * 0.075, t0 + off * beat + 0.012)
                if rep >= 2:
                    y = marimba(note(n), ln * beat)
                    place(L, y * 0.05, t0 + off * beat)
                    place(R, y * 0.05, t0 + off * beat)
    L = lp_fast(reverb(L, 0.18), 11000)
    R = lp_fast(reverb(R, 0.18), 11000)
    st = np.stack([L, R], 1)[: int(total * SR)]
    st /= np.abs(st).max() / 0.8
    return st


POP = {
    # C - G - Am - F, 120 bpm, sing-along hook
    "ceria-pop-1": ([[48, 64, 67, 72], [43, 62, 67, 71], [45, 64, 69, 72], [41, 65, 69, 72]],
                    [(0, 76, 1), (1, 76, .5), (1.5, 74, .5), (2, 72, 1), (3, 74, 1),
                     (4, 74, 1), (5, 74, .5), (5.5, 72, .5), (6, 71, 1), (7, 67, 1),
                     (8, 72, 1), (9, 72, .5), (9.5, 74, .5), (10, 76, 1.5), (11.5, 79, .5),
                     (12, 77, 1), (13, 76, .5), (13.5, 74, .5), (14, 72, 2)], 120),
    # F - C - Dm - Bb, 116 bpm, playful
    "ceria-pop-2": ([[41, 65, 69, 72], [36, 64, 67, 72], [38, 65, 69, 74], [34, 65, 70, 74]],
                    [(0, 72, .5), (.5, 74, .5), (1, 77, 1), (2, 77, .5), (2.5, 79, .5), (3, 81, 1),
                     (4, 79, .5), (4.5, 77, .5), (5, 76, 1), (6, 72, 2),
                     (8, 74, .5), (8.5, 77, .5), (9, 81, 1), (10, 79, .5), (10.5, 77, .5), (11, 74, 1),
                     (12, 74, .5), (12.5, 77, .5), (13, 79, 1), (14, 77, 2)], 116),
    # G - D - Em - C, 106 bpm (ojan: 124 was too fast)
    "ceria-pop-3": ([[43, 62, 67, 71], [38, 62, 66, 69], [40, 64, 67, 71], [36, 64, 67, 72]],
                    [(0, 79, .5), (.5, 79, .5), (1, 78, .5), (1.5, 79, 1), (2.5, 74, 1.5),
                     (4, 78, .5), (4.5, 78, .5), (5, 76, .5), (5.5, 78, 1), (6.5, 74, 1.5),
                     (8, 76, .5), (8.5, 79, .5), (9, 83, 1), (10, 81, .5), (10.5, 79, .5), (11, 76, 1),
                     (12, 76, .5), (12.5, 78, .5), (13, 79, 1), (14, 79, 2)], 106),
}


def buat_pop(names=None):
    for n in names or POP:
        ch, mel, bpm = POP[n]
        save(n, pop_track(ch, mel, bpm, repeats=6))
        mp3 = OUT / f"{n}.mp3"  # +4 dB with a limiter so it is as loud as the older loops
        tmp = mp3.with_suffix(".tmp.mp3")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(mp3), "-af", "volume=4dB,alimiter=limit=0.89",
                        "-b:a", "128k", str(tmp)], check=True)
        tmp.replace(mp3)

if __name__ == "__main__" and sys.argv[1:2] == ["pop"]:
    buat_pop(sys.argv[2:] or None)
