"""Send ElevenLabs (via Classai) Indonesian voice samples to Telegram so ojan can pick one."""
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import env, load_config, tg  # noqa: E402
from pipeline.generate import _edge_tts  # noqa: E402
from pipeline.suara import _bicara, voices  # noqa: E402

TEKS = ("Tahukah kamu? Bunga terbesar di dunia ternyata tumbuh di hutan Indonesia. "
        "Namanya Rafflesia arnoldii, dan saat mekar, baunya seperti bangkai!")
MODEL = os.environ.get("MODEL") or "elevenlabs-flash"
NAMA = [n.strip() for n in (os.environ.get("SUARA") or "Raka,Reza,Adi,Fikry,Alqis,Maulana,Hary,Naya,Dhea,Serena").split(",")]
chat = env("TELEGRAM_CHAT_ID")
out = Path("out/eleven"); out.mkdir(parents=True, exist_ok=True)
print("tersedia:", sorted(voices(MODEL)))
tg("sendMessage", chat_id=chat, text=f"🎙️ Contoh suara ElevenLabs ({MODEL}). Pilih nama yang paling enak, lalu bilang ke Claude.")
cfg = load_config()
p = out / "Ardi.mp3"
asyncio.run(_edge_tts(TEKS, cfg["suara"], cfg["kecepatan_suara"], p))
with open(p, "rb") as f:
    tg("sendAudio", chat_id=chat, title="Ardi (suara sekarang, gratis)", files={"audio": ("Ardi.mp3", f, "audio/mpeg")})
for n in NAMA:
    try:
        vid = voices(MODEL).get(n.lower())
        if not vid:
            raise RuntimeError(f"Suara {n} tidak ada")
        p = _bicara(TEKS, out / f"{n}.mp3", MODEL, vid, None)
        with open(p, "rb") as f:
            tg("sendAudio", chat_id=chat, title=f"{n} (ElevenLabs)", files={"audio": (f"{n}.mp3", f, "audio/mpeg")})
        print("ok", n)
    except Exception as e:  # noqa: BLE001
        print("gagal", n, e)
