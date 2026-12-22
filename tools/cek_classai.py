"""Probe Classai Router TTS (ElevenLabs). Prints results only (no secrets); sends samples to Telegram."""
import json
import os

import requests

KEY = os.environ["CLASSAI_API_KEY"].strip()
B = "https://router.classai.id/v1"
H = {"Authorization": f"Bearer {KEY}"}
v = requests.get(f"{B}/audio/voices", headers=H, timeout=60).json()
for m in v.get("data", []):
    print("MODEL", json.dumps({k: m[k] for k in m if k not in ("description",)})[:400])
print("TOPKEYS", [k for k in v if k != "data"], json.dumps({k: v[k] for k in v if k != "data"})[:3000])
for path in ("/audio/voices?model=elevenlabs-flash", "/audio/voices/elevenlabs-flash", "/audio/speech/voices"):
    x = requests.get(B + path, headers=H, timeout=60)
    print("GET", path, x.status_code, x.text[:2500])
text = "Halo, ini tes suara untuk Tau Dikit. Tahukah kamu, bunga terbesar di dunia tumbuh di Indonesia?"
for body in ({"model": "elevenlabs-flash", "input": text},
             {"model": "elevenlabs-flash", "input": text, "voice": "xyz-invalid"},
             {"model": "elevenlabs-flash", "input": text, "voice": "Adam"}):
    x = requests.post(f"{B}/audio/speech", headers=H, json=body, timeout=120)
    ct = x.headers.get("content-type", "")
    print("POST", body.get("voice"), x.status_code, ct, len(x.content), dict((k, x.headers[k]) for k in x.headers if "credit" in k.lower() or "cost" in k.lower()),
          "" if ct.startswith("audio") else x.text[:1500])
