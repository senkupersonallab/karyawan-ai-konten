"""One-off: speak each scene of tools/naskah_suara.json with the bot's ElevenLabs voice (Reyy, same settings and
pronunciation fixes as the pipeline) and save out/adegan_N.mp3. Sends nothing to Telegram or any platform."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import load_config  # noqa: E402
from pipeline.lafal import lafal  # noqa: E402
from pipeline.suara import eleven_tts  # noqa: E402

cfg = load_config()
naskah = json.loads((Path(__file__).parent / "naskah_suara.json").read_text(encoding="utf-8"))
out = Path("out")
out.mkdir(exist_ok=True)
info = []
for i, sc in enumerate(naskah["adegan"], 1):
    p = out / f"adegan_{i}.mp3"
    dipakai = eleven_tts(lafal(sc["narasi"], cfg), p, cfg.get("suara_elevenlabs", "Reyy"),
                         cfg.get("model_elevenlabs", "elevenlabs-v4-turbo"), voice_id=cfg.get("suara_elevenlabs_id"),
                         cadangan=cfg.get("suara_elevenlabs_cadangan", []))
    info.append({"adegan": i, "suara": dipakai, "bytes": p.stat().st_size})
    print(i, dipakai, p.stat().st_size, flush=True)
(out / "info.json").write_text(json.dumps(info, indent=1))
