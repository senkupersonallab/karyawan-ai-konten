"""Check that the saved voice id (config suara_elevenlabs_id) still speaks, with one short word (tiny cost)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import load_config  # noqa: E402
from pipeline.suara import eleven_tts  # noqa: E402

cfg = load_config()
p = Path("/tmp/cek.mp3")
try:
    m = cfg.get("model_elevenlabs", "elevenlabs-v4-turbo")
    print("SUARA UTAMA:", eleven_tts("Halo.", p, cfg["suara_elevenlabs"], m, voice_id=cfg.get("suara_elevenlabs_id"),
                                     cadangan=cfg.get("suara_elevenlabs_cadangan", [])))
    print("TANPA REYY:", eleven_tts("Halo.", p, "__tidak_ada__", m, cadangan=cfg.get("suara_elevenlabs_cadangan", [])))
except Exception as e:  # noqa: BLE001
    print("SUARA GAGAL:", str(e)[:400])
