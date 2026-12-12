"""Check that the saved voice id (config suara_elevenlabs_id) still speaks, with one short word (tiny cost)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import load_config  # noqa: E402
from pipeline.suara import eleven_tts  # noqa: E402

cfg = load_config()
p = Path("/tmp/cek.mp3")
try:
    eleven_tts("Halo.", p, "__tidak_ada__", cfg.get("model_elevenlabs", "elevenlabs-v4-turbo"), voice_id=cfg["suara_elevenlabs_id"])
    print("ID SUARA OK", p.stat().st_size, "byte")
except Exception as e:  # noqa: BLE001
    print("ID SUARA GAGAL:", str(e)[:400])
