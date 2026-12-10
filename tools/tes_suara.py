"""Compare voices: edge-tts (current) vs OmniVoice (open-source, k2-fsa) on the CPU runner.
Sends each sample + timing to Telegram. Does not change the daily pipeline."""
import asyncio
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import env, load_config, tg  # noqa: E402
from pipeline.generate import _edge_tts  # noqa: E402

TEKS = os.environ.get("TEKS") or (
    "Tahukah kamu, bunga terbesar di dunia ternyata tumbuh di hutan Indonesia? "
    "Namanya Rafflesia arnoldii, diameternya bisa lebih dari satu meter. "
    "Bunga ini tidak punya daun, batang, maupun akar sendiri. "
    "Ia hidup sebagai parasit yang menumpang pada tumbuhan merambat. "
    "Saat mekar, baunya seperti bangkai, untuk memancing lalat datang. "
    "Sayangnya, mekarnya hanya bertahan sekitar lima sampai tujuh hari saja. "
    "Follow Tau Dikit Aja biar makin tahu banyak hal!")
out = Path("out/suara"); out.mkdir(parents=True, exist_ok=True)
cfg = load_config()
chat = env("TELEGRAM_CHAT_ID")


def dur(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True).stdout.strip() or 0)


def kirim(path, judul, detik):
    mp3 = path.with_suffix(".mp3")
    if path.suffix != ".mp3":
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), "-b:a", "128k", str(mp3)], check=True)
    cap = f"{judul}\nDurasi audio {dur(mp3):.0f} dtk, waktu buat {detik:.0f} dtk"
    print(cap.replace("\n", " | "))
    with open(mp3, "rb") as f:
        tg("sendAudio", chat_id=chat, caption=cap, title=judul, files={"audio": (mp3.name, f, "audio/mpeg")})


tg("sendMessage", chat_id=chat, text="🔊 Tes perbandingan suara (bukan video harian). Dengarkan lalu bilang mana yang paling enak.")

t = time.time()
ardi = out / "A-edge-ardi.mp3"
asyncio.run(_edge_tts(TEKS, cfg["suara"], cfg["kecepatan_suara"], ardi))
kirim(ardi, "A. Suara sekarang (edge-tts Ardi)", time.time() - t)

# reference clip for cloning: first sentence of Ardi
ref_text = TEKS.split("? ")[0] + "?"
ref = out / "ref.wav"
asyncio.run(_edge_tts(ref_text, cfg["suara"], cfg["kecepatan_suara"], out / "ref.mp3"))
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(out / "ref.mp3"), "-ar", "24000", "-ac", "1", str(ref)], check=True)

import soundfile as sf  # noqa: E402
import torch  # noqa: E402
from omnivoice import OmniVoice  # noqa: E402

torch.set_num_threads(os.cpu_count() or 2)
t = time.time()
model = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32)
print(f"model dimuat {time.time() - t:.0f} dtk, cpu {os.cpu_count()}")

langkah = int(os.environ.get("LANGKAH", "16"))
varian = [
    ("B. OmniVoice: suara pria muda (desain)", {"instruct": "male, young adult, moderate pitch"}),
    ("C. OmniVoice: tiruan suara Ardi (clone)", {"ref_audio": str(ref), "ref_text": ref_text}),
    ("D. OmniVoice: suara wanita (desain)", {"instruct": "female, young adult"}),
]
for judul, kw in varian:
    t = time.time()
    try:
        audio = model.generate(text=TEKS, num_step=langkah, **kw)
        p = out / (judul[0] + ".wav")
        sf.write(p, audio[0], 24000)
        kirim(p, judul, time.time() - t)
    except Exception as e:  # noqa: BLE001
        print(f"{judul} gagal: {e}")
        tg("sendMessage", chat_id=chat, text=f"{judul} gagal: {str(e)[:300]}")
