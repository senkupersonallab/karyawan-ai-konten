"""Send short Reza samples with different spellings of acronyms (PBB etc.) to Telegram so ojan can pick the right one."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import env, load_config, tg  # noqa: E402
from pipeline.lafal import lafal  # noqa: E402
from pipeline.suara import eleven_tts  # noqa: E402

KAL = "Majelis Umum {p} di Paris mengesahkannya. Lembaga seperti {k}, {d}, dan {t} juga ikut memperingatinya."
VARIAN = [
    ("1. Lama (tanpa perbaikan)", dict(p="PBB", k="KPK", d="DPR", t="TNI")),
    ("2. Perbaikan baru (é)", None),
    ("3. Pe-Be-Be", dict(p="Pe-Be-Be", k="Ka-Pe-Ka", d="De-Pe-Er", t="Te-En-I")),
    ("4. Peh Beh Beh", dict(p="Peh Beh Beh", k="Kah Peh Kah", d="Deh Peh Er", t="Teh En I")),
]
cfg = load_config()
chat = env("TELEGRAM_CHAT_ID")
out = Path("out/lafal"); out.mkdir(parents=True, exist_ok=True)
tg("sendMessage", chat_id=chat, text="🗣️ Tes cara baca singkatan (PBB, KPK, DPR, TNI) oleh Reza. Dengarkan 4 contoh, lalu bilang ke Claude nomor yang paling benar.")
for judul, v in VARIAN:
    teks = lafal(KAL.format(p="PBB", k="KPK", d="DPR", t="TNI"), cfg) if v is None else KAL.format(**v)
    print(judul, "->", teks)
    p = out / f"{judul[0]}.mp3"
    eleven_tts(teks, p, cfg.get("suara_elevenlabs", "Reza"), cfg.get("model_elevenlabs", "elevenlabs-v4-turbo"))
    with open(p, "rb") as f:
        tg("sendAudio", chat_id=chat, title=judul, files={"audio": (f"lafal-{judul[0]}.mp3", f, "audio/mpeg")})
