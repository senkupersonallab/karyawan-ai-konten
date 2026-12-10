"""ElevenLabs voices through Classai Router (paid, ~Rp2.100/minute with elevenlabs-flash).
config: "suara_mesin": "elevenlabs" | "edge", "suara_elevenlabs": voice name (e.g. "Raka"), "model_elevenlabs"."""
import os

import requests

B = "https://router.classai.id/v1"
_VOICES = {}


def _h():
    return {"Authorization": f"Bearer {os.environ['CLASSAI_API_KEY'].strip()}"}


def voices(model):
    if model not in _VOICES:
        r = requests.get(f"{B}/audio/voices", params={"model": model}, headers=_h(), timeout=60)
        r.raise_for_status()
        _VOICES[model] = {v["name"].lower(): v["id"] for v in r.json()["data"]}
    return _VOICES[model]


def eleven_tts(text, path, name, model="elevenlabs-flash", speed=None):
    vs = voices(model)
    vid = vs.get(name.lower()) or (name if name.startswith("lib:") else None)
    if not vid:
        raise RuntimeError(f"Suara '{name}' tidak ada. Pilihan: {', '.join(sorted(vs))}")
    body = {"model": model, "input": text, "voice": vid, "response_format": "mp3"}
    if speed:
        body["speed"] = speed
    for _ in range(3):
        r = requests.post(f"{B}/audio/speech", headers=_h(), json=body, timeout=180)
        if r.ok and r.headers.get("content-type", "").startswith("audio"):
            path.write_bytes(r.content)
            return path
        if r.status_code in (400, 401, 402, 403):
            break
    raise RuntimeError(f"ElevenLabs/Classai {r.status_code}: {r.text[:300]}")
