"""Compare Reyy's voice on each ElevenLabs model Classai offers the bot (plus Ardi, free), with the tsunami opening.
Saves mp3s and a short report (seconds, any cost header, any price Classai lists) to out/banding; nothing to Telegram."""
import asyncio
import json
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import load_config  # noqa: E402
from pipeline.generate import _edge_tts, duration  # noqa: E402
from pipeline.suara import B, _h, calon_suara  # noqa: E402

TEKS = ("Kenapa tsunami mematikan bisa muncul mendadak setelah gempa mengguncang bumi? "
        "Rahasianya ternyata tersembunyi jauh di balik patahan batu dasar laut kita.")
MODELS = ["elevenlabs-flash", "elevenlabs-v4-turbo", "elevenlabs-v4"]
out = Path("out/banding")
out.mkdir(parents=True, exist_ok=True)
cfg = load_config()
lap = {"teks": TEKS, "hasil": []}

# prices, if Classai lists them
for path in ("/models", "/pricing"):
    try:
        r = requests.get(B + path, headers=_h(), timeout=60)
        if r.ok:
            j = r.json()
            data = j.get("data", j) if isinstance(j, dict) else j
            rows = [m for m in (data if isinstance(data, list) else []) if "eleven" in json.dumps(m).lower()]
            lap[f"daftar{path}"] = rows[:10]
    except Exception as e:  # noqa: BLE001
        lap[f"daftar{path}"] = f"gagal: {e}"

p = out / "0-ardi-gratis.mp3"
asyncio.run(_edge_tts(TEKS, cfg["suara"], cfg["kecepatan_suara"], p))
lap["hasil"].append({"model": "Ardi (edge-tts, gratis)", "file": p.name, "detik": round(duration(p), 2)})

for k, m in enumerate(MODELS, 1):
    row = {"model": m}
    try:
        calon = calon_suara(m, cfg.get("suara_elevenlabs", "Reyy"), cfg.get("suara_elevenlabs_id"),
                            cfg.get("suara_elevenlabs_cadangan", []))
        label, vid = calon[0]
        r = requests.post(f"{B}/audio/speech", headers=_h(), timeout=180,
                          json={"model": m, "input": TEKS, "voice": vid, "response_format": "mp3"})
        row["status"] = r.status_code
        row["header_biaya"] = {h: r.headers[h] for h in r.headers
                               if any(x in h.lower() for x in ("cost", "credit", "price", "usage", "charge"))}
        if r.ok and r.headers.get("content-type", "").startswith("audio"):
            f = out / f"{k}-{m}-{label.lower().replace(' ', '-')}.mp3"
            f.write_bytes(r.content)
            row.update({"suara": label, "file": f.name, "detik": round(duration(f), 2)})
        else:
            row["galat"] = r.text[:300]
    except Exception as e:  # noqa: BLE001
        row["galat"] = str(e)[:300]
    lap["hasil"].append(row)
    print(json.dumps(row, ensure_ascii=False))

(out / "laporan.json").write_text(json.dumps(lap, ensure_ascii=False, indent=1))
