"""Cek model suara mana yang sedang hidup di Classai: daftar model, lalu kata "Halo." per model (biaya sangat kecil)."""
import json

import requests

from pipeline.common import load_config
from pipeline.suara import B, _h, calon_suara

r = requests.get(f"{B}/audio/voices", headers=_h(), timeout=60)
models = sorted({m.get("model") or m.get("id") for m in r.json().get("data", []) if isinstance(m, dict)} - {None})
print("DAFTAR", r.status_code, json.dumps(models)[:1500])
cfg = load_config()
for m in [x for x in models if "eleven" in str(x).lower()] or ["elevenlabs-v4-turbo", "elevenlabs-v4", "elevenlabs-flash", "elevenlabs-v2"]:
    try:
        calon = calon_suara(m, cfg["suara_elevenlabs"], cfg.get("suara_elevenlabs_id"))
    except Exception as e:  # noqa: BLE001
        print("MODEL", m, "daftar suara gagal", str(e)[:150]); continue
    vid = calon[0] if calon else None
    if not vid:
        print("MODEL", m, "tidak ada suara"); continue
    x = requests.post(f"{B}/audio/speech", headers=_h(), json={"model": m, "input": "Halo.", "voice": vid[1], "response_format": "mp3"}, timeout=120)
    print("MODEL", m, "suara", vid[0], x.status_code, x.headers.get("content-type"), "" if x.ok else x.text[:200])
