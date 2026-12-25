"""Sekali pakai: bacakan tiap adegan tools/naskah_tambora.json dengan suara Ardi (edge-tts, kecepatan dan
perbaikan lafal sama dengan bot). Simpan suara-tambora/adegan_N.mp3 dan waktu kata. Tidak mengirim ke mana pun."""
import asyncio
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import load_config  # noqa: E402
from pipeline.generate import _edge_tts  # noqa: E402
from pipeline.lafal import lafal  # noqa: E402

cfg = load_config()
naskah = json.loads((Path(__file__).parent / "naskah_tambora.json").read_text(encoding="utf-8"))
out = Path("suara-tambora")
out.mkdir(exist_ok=True)
kata = []
for i, sc in enumerate(naskah["adegan"], 1):
    p = out / f"adegan_{i}.mp3"
    for coba in range(5):
        try:
            words = asyncio.run(_edge_tts(lafal(sc["narasi"], cfg), "id-ID-ArdiNeural", cfg["kecepatan_suara"], p))
            if p.stat().st_size > 1000:
                break
        except Exception as e:  # noqa: BLE001
            print("ulang", i, e, flush=True)
        time.sleep(3)
    kata.append(words)
    print(i, p.stat().st_size, len(words), flush=True)
(out / "kata.json").write_text(json.dumps(kata, ensure_ascii=False, indent=0))
