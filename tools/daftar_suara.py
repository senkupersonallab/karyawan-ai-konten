"""List the Classai ElevenLabs voices per model (no speech is made, no cost)."""
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.suara import B, _h  # noqa: E402

for model in ("elevenlabs-v4-turbo", "elevenlabs-v4", "elevenlabs-flash"):
    r = requests.get(f"{B}/audio/voices", params={"model": model}, headers=_h(), timeout=60)
    print("==", model, r.status_code)
    if r.ok:
        j = r.json()
        print("kunci:", {k: (v if k != "data" else "...") for k, v in j.items()})
        data = j.get("data", [])
        print(len(data), "suara")
        print("SEMUA:", ", ".join(sorted(v["name"] for v in data)))
        for v in data:
            if any(k in (v.get("name", "") + str(v.get("id", ""))).lower() for k in ("rey", "reza")) or "reza" in (v.get("name", "") + str(v.get("id", ""))).lower() or v.get("name", "").lower().startswith("re"):
                print("  ", v)
    else:
        print(r.text[:300])
