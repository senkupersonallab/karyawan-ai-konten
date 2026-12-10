"""Probe Classai Router: list models (audio/tts/image) and try a TTS request. Prints results only (no secrets)."""
import json
import os
import sys

import requests

KEY = os.environ["CLASSAI_API_KEY"].strip()
B = "https://router.classai.id/v1"
H = {"Authorization": f"Bearer {KEY}"}
r = requests.get(f"{B}/models", headers=H, timeout=60)
print("models", r.status_code)
models = r.json().get("data", []) if r.ok else []
tts = []
for m in models:
    mid = str(m.get("id"))
    blob = json.dumps(m).lower()
    if any(k in blob for k in ("eleven", "tts", "speech", "audio", "voice")):
        tts.append(mid)
        print("AUDIO?", json.dumps(m)[:600])
print("all ids:", [m.get("id") for m in models][:400])
for path in ("/audio/voices", "/voices", "/audio/models"):
    x = requests.get(B + path, headers=H, timeout=60)
    print(path, x.status_code, x.text[:1500])
cands = [m for m in tts if "eleven" in m.lower()] or tts
text = "Halo, ini tes suara untuk Tau Dikit. Tahukah kamu, bunga terbesar di dunia tumbuh di Indonesia?"
for model in cands[:6]:
    for voice in (None, "alloy", "Rachel", "21m00Tcm4TlvDq8ikWAM"):
        body = {"model": model, "input": text}
        if voice:
            body["voice"] = voice
        x = requests.post(f"{B}/audio/speech", headers=H, json=body, timeout=120)
        ct = x.headers.get("content-type", "")
        print("speech", model, voice, x.status_code, ct, len(x.content), "" if ct.startswith("audio") else x.text[:400])
        if x.ok and ct.startswith("audio"):
            open(f"/tmp/{model.replace('/', '_')}_{voice}.mp3", "wb").write(x.content)
            break
sys.exit(0)
