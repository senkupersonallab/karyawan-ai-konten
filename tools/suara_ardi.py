"""One-off: speak each scene of tools/naskah_suara.json with the bot's backup voice (edge-tts Ardi, same rate and
pronunciation fixes as the pipeline). Saves suara-ardi/adegan_N.mp3 plus word timings. Sends nothing anywhere."""
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import load_config  # noqa: E402
from pipeline.generate import _edge_tts  # noqa: E402
from pipeline.lafal import lafal  # noqa: E402

cfg = load_config()
naskah = json.loads((Path(__file__).parent / "naskah_suara.json").read_text(encoding="utf-8"))
out = Path("suara-ardi")
out.mkdir(exist_ok=True)
kata = []
for i, sc in enumerate(naskah["adegan"], 1):
    p = out / f"adegan_{i}.mp3"
    words = asyncio.run(_edge_tts(lafal(sc["narasi"], cfg), cfg["suara"], cfg["kecepatan_suara"], p))
    kata.append(words)
    print(i, cfg["suara"], p.stat().st_size, len(words), flush=True)
(out / "kata.json").write_text(json.dumps(kata, ensure_ascii=False, indent=0))
