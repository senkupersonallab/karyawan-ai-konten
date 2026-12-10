"""Motion-graphic video style: brain mascot presenter + animated emoji objects + kinetic text.

Rendered with Remotion (motion/ folder). No image AI needed, so it does not use the Cloudflare quota.
"""
import json
import os
import shutil
import subprocess
import requests

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOTION = ROOT / "motion"
PUBLIC_WORK = MOTION / "public" / "work"
FPS = 30
NOTO = "https://fonts.gstatic.com/s/e/notoemoji/latest/{cp}/{name}"
FALLBACK_EMOJI = "💡"

PROMPT_EXTRA = """
Video ini bergaya MOTION GRAPHIC: maskot otak menjelaskan, dan di tengah layar muncul emoji animasi sebagai objek yang
sedang dijelaskan. Jadi untuk setiap adegan, selain narasi, isi juga:
- "emoji": daftar 1 atau 2 emoji Unicode standar yang paling pas menggambarkan objek adegan itu (misal ["🐙"] atau ["🌊", "🐋"]).
  Pilih emoji yang umum (hewan, benda, alam, makanan, wajah, simbol). Jangan pakai bendera atau gabungan warna kulit.
- "kata_kunci": 1-3 kata singkat paling penting di adegan itu, untuk teks besar di layar (misal "3 JANTUNG", "DARAH BIRU").
Isi "prompt_gambar" dengan string kosong.
Format setiap adegan: {"narasi": "...", "emoji": ["..."], "kata_kunci": "...", "prompt_gambar": ""}
"""


def _ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def _codepoints(e):
    full = "_".join(f"{ord(c):x}" for c in e)
    plain = "_".join(f"{ord(c):x}" for c in e if ord(c) != 0xFE0F)
    return list(dict.fromkeys([full, plain, f"{plain}_fe0f"]))


def emoji_asset(e, dest: Path, offline=False):
    """Download the Noto animated emoji (Lottie) or, if that emoji has no animation, its 512px PNG."""
    for cp in _codepoints(e):
        for name, kind in (("lottie.json", "lottie"), ("512.png", "png")):
            f = dest / f"{cp}.{ 'json' if kind == 'lottie' else 'png'}"
            if not f.exists():
                try:
                    r = requests.get(NOTO.format(cp=cp, name=name), timeout=30)
                except requests.RequestException:
                    continue
                if r.status_code != 200:
                    continue
                f.write_bytes(r.content)
            return {"file": f"work/{f.name}", "type": kind}
    if e != FALLBACK_EMOJI:
        return emoji_asset(FALLBACK_EMOJI, dest, offline)
    return None


def amplitude(audio: Path, frames: int):
    """Loudness per video frame (0..1) to drive the mascot's mouth."""
    rate = 16000
    raw = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(audio), "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
        capture_output=True, check=True,
    ).stdout
    import array

    pcm = array.array("h", raw)
    per = rate // FPS
    vals = []
    for i in range(frames):
        chunk = pcm[i * per:(i + 1) * per]
        vals.append((sum(x * x for x in chunk) / len(chunk)) ** 0.5 if chunk else 0.0)
    peak = sorted(vals)[int(len(vals) * 0.95)] if vals else 1
    peak = peak or 1
    out, prev = [], 0.0
    for v in vals:
        v = min(1.0, v / peak)
        v = 0.0 if v < 0.12 else v
        prev = prev * 0.35 + v * 0.65  # light smoothing so the mouth doesn't flicker
        out.append(round(prev, 3))
    return out


def render(script, scene_audio, cfg, work: Path, duration_fn, offline=False):
    """scene_audio: list of (audio_path, word_timings or None) per scene. Returns path of the final mp4."""
    if PUBLIC_WORK.exists():
        shutil.rmtree(PUBLIC_WORK)
    PUBLIC_WORK.mkdir(parents=True)

    # 1. one voice track with short pauses between scenes; timings for scenes + words
    parts, scenes, words, t = [], [], [], 0.0
    n = len(script["adegan"])
    for i, (sc, (audio, wt)) in enumerate(zip(script["adegan"], scene_audio)):
        d = duration_fn(audio)
        gap = 0.35 if i < n - 1 else 1.2
        padded = work / f"pad{i}.wav"
        _ffmpeg("-i", str(audio), "-af", f"apad=pad_dur={gap}", "-ar", "24000", "-ac", "1", str(padded))
        parts.append(padded)
        if not wt:
            wt = [(s, e, txt) for s, e, txt in _even_words(sc["narasi"], d)]
        for s, e, txt in wt:
            words.append({"start": round(t + s, 3), "end": round(t + e, 3), "text": txt})
        emo = [emoji_asset(e, PUBLIC_WORK, offline) for e in (sc.get("emoji") or [FALLBACK_EMOJI])[:2]]
        scenes.append({"start": round(t, 3), "end": round(t + d + gap, 3),
                       "keyword": sc.get("kata_kunci") or "", "emoji": [x for x in emo if x]})
        t += d + gap
    lst = work / "voices.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    voice = PUBLIC_WORK / "voice.wav"
    _ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(voice))
    total = duration_fn(voice)

    music = ROOT / "assets" / "music.mp3"
    if music.exists():
        shutil.copy(music, PUBLIC_WORK / "music.mp3")

    props = {
        "title": script["judul"],
        "handle": cfg.get("handle", "@taudikit.aja"),
        "audio": "work/voice.wav",
        "music": "work/music.mp3" if music.exists() else None,
        "musicVolume": cfg.get("volume_musik", 0.12),
        "amp": amplitude(voice, int(total * FPS) + 2),
        "scenes": scenes,
        "words": words,
        "duration": round(total, 3),
        "titleSecs": 2.2,
    }
    props_path = work / "props.json"
    props_path.write_text(json.dumps(props, ensure_ascii=False))

    final = work / "video.mp4"
    cmd = ["npx", "remotion", "render", "src/index.ts", "Video", str(final), f"--props={props_path}",
           "--codec=h264", "--crf=20", "--concurrency=" + os.environ.get("REMOTION_CONCURRENCY", "2")]
    chrome = os.environ.get("CHROME_PATH")
    if chrome:
        cmd.append(f"--browser-executable={chrome}")
    subprocess.run(cmd, cwd=MOTION, check=True)
    return final


def _even_words(text, dur):
    tokens = text.split()
    step = dur / max(len(tokens), 1)
    return [(i * step, (i + 1) * step, tok) for i, tok in enumerate(tokens)]
