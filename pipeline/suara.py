"""ElevenLabs voices through Classai Router (paid, ~Rp2.100/minute with elevenlabs-flash).
config: "suara_mesin": "elevenlabs" | "edge", "suara_elevenlabs": voice name (e.g. "Raka"), "model_elevenlabs"."""
import os

import requests

B = "https://router.classai.id/v1"
_VOICES = {}


def _h():
    return {"Authorization": f"Bearer {os.environ['CLASSAI_API_KEY'].strip()}"}


def voices(model):
    """{lower name: id} of the voices Classai lists for the model."""
    return {k: v["id"] for k, v in daftar(model).items()}


def daftar(model):
    """{lower name: {"id", "name", "gender"}}; cached per model."""
    if model not in _VOICES:
        r = requests.get(f"{B}/audio/voices", params={"model": model}, headers=_h(), timeout=60)
        r.raise_for_status()
        _VOICES[model] = {v["name"].strip().lower(): v for v in r.json()["data"] if v.get("name")}
    return _VOICES[model]


# cartoon / character / odd voices that do not suit a calm male narrator
TIDAK_COCOK = {"ipin", "jarwo", "dakocan", "saos cocol", "bombolong", "ucok", "cageur", "maeng", "sikedewo",
               "happy", "hope", "gus agus", "pak firman", "bangnik"}


def calon_suara(model, name, voice_id=None, cadangan=()):
    """Voices to try, best first: the chosen name, its saved id, ojan's backup names, then any other male voice.
    Classai's shared-library voices come and go (Reza, then Reyy), so a male ElevenLabs voice is always found."""
    vs = daftar(model)
    out, seen = [], set()

    def add(label, vid):
        if vid and vid not in seen:
            seen.add(vid)
            out.append((label, vid))

    if name.lower() in vs:
        add(vs[name.lower()]["name"], vs[name.lower()]["id"])
    elif name.startswith("lib:"):
        add(name, name)
    add(name, voice_id)
    for n in cadangan:
        if n.lower() in vs:
            add(vs[n.lower()]["name"], vs[n.lower()]["id"])
    for k, v in vs.items():
        if v.get("gender") == "pria" and k not in TIDAK_COCOK and k.replace(" ", "").isalpha():
            add(v["name"], v["id"])
    return out


def eleven_tts(text, path, name, model="elevenlabs-flash", speed=None, voice_id=None, cadangan=()):
    """Speak text with the first voice that works (see calon_suara). Returns the name of the voice used."""
    calon = calon_suara(model, name, voice_id, cadangan)
    if not calon:
        raise RuntimeError(f"Tidak ada suara pria ElevenLabs di Classai untuk {model}")
    err = None
    for label, vid in calon[:6]:
        try:
            _bicara(text, path, model, vid, speed)
            return label
        except RuntimeError as e:
            err = e
            if " 402" in str(e) or " 401" in str(e):  # out of credit / bad key: another voice will not help
                break
    raise err


def _bicara(text, path, model, vid, speed):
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
