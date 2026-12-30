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


def model_mati(e):
    """True when Classai has switched the whole engine off (e.g. 16 Dec: 503 "Eleven v4 Turbo is not available
    yet: temporarily paused, please pick another engine"): another voice on the same model will not help."""
    t = str(e).lower()
    return " 503" in t and ("not available" in t or "paused" in t or "another engine" in t)


def eleven_tts(text, path, name, model="elevenlabs-flash", speed=None, voice_id=None, cadangan=(), model_cadangan=(),
               extra=None):
    """Speak text with the first voice that works (see calon_suara). When Classai pauses the model itself,
    try the next model in model_cadangan (config model_elevenlabs_cadangan). Returns (voice name, model used)."""
    err = None
    for m in [model] + [x for x in model_cadangan if x and x != model]:
        try:
            calon = calon_suara(m, name, voice_id, cadangan)
        except Exception as e:  # noqa: BLE001  (voice list failed for this model)
            err = e
            continue
        if not calon:
            err = RuntimeError(f"Tidak ada suara pria ElevenLabs di Classai untuk {m}")
            continue
        for label, vid in calon[:6]:
            try:
                _bicara(text, path, m, vid, speed, extra)
                return label, m
            except RuntimeError as e:
                err = e
                if " 402" in str(e) or " 401" in str(e):  # out of credit / bad key: nothing else will help
                    raise
                if model_mati(e):  # engine paused: go to the next model
                    print(f"Model {m} sedang tidak tersedia di Classai: {str(e)[:120]}")
                    break
    raise err


def _bicara(text, path, model, vid, speed, extra=None):
    """extra: more ElevenLabs fields (voice_settings, previous_text, next_text). If Classai refuses them (400/422),
    the line is made once more without them, so a refused setting never costs the voice."""
    body = {"model": model, "input": text, "voice": vid, "response_format": "mp3"}
    if speed:
        body["speed"] = speed
    if extra:
        body.update(extra)
    for _ in range(3):
        r = requests.post(f"{B}/audio/speech", headers=_h(), json=body, timeout=180)
        if r.ok and r.headers.get("content-type", "").startswith("audio"):
            path.write_bytes(r.content)
            return path
        if extra and r.status_code in (400, 422):
            print(f"Classai menolak pengaturan suara tambahan ({r.status_code}: {r.text[:160]}); dibuat tanpa pengaturan itu.")
            return _bicara(text, path, model, vid, speed)
        if r.status_code in (400, 401, 402, 403) or model_mati(f" {r.status_code} {r.text}"):
            break
    raise RuntimeError(f"ElevenLabs/Classai {r.status_code}: {r.text[:300]}")


def pilih_suara_slot(cfg, naskah=None, sekarang=None):
    """ojan 24 Des: "Klo pagi rey kalo sore pratama". Picks the ElevenLabs voice for one video from config
    suara_per_slot ({"pagi": {"nama", "id"}, "sore": {...}}) and writes it into cfg (suara_elevenlabs,
    suara_elevenlabs_id), so narration and the closing bumper use the same voice.
    - A planned video (data/rencana.json) uses its plan slot: 06.30 = pagi, 17.00 = sore, also when it is made the
      evening before, re-rendered, or posted early with "Posting sekarang".
    - Any other video (/ide, /naskah, /prompt) goes by the WIB time it is voiced: before jam_ganti_suara (12) pagi,
      from then on sore.
    The other slot's voice is the first backup, then suara_elevenlabs_cadangan; Ardi (edge-tts) stays the last
    fallback in generate.make_voice. Returns "pagi", "sore" or None (no suara_per_slot in config)."""
    import datetime as dt

    per = cfg.get("suara_per_slot") or {}
    if not per:
        return None
    import os

    slot = os.environ.get("SUARA_SLOT", "").strip().lower() or None  # one-off override from the workflow input
    if slot not in per:
        slot = None
    if not slot and naskah is not None:
        from . import rencana

        try:
            rv = rencana.cocokkan(naskah)
        except Exception:  # noqa: BLE001
            rv = None
        if rv and rv.get("slot") in per:
            slot = rv["slot"]
    if not slot:
        jam = (sekarang or dt.datetime.now(dt.timezone(dt.timedelta(hours=7)))).hour
        slot = "pagi" if jam < int(cfg.get("jam_ganti_suara", 12)) else "sore"
    pilih = per.get(slot) or {}
    if not pilih.get("nama"):
        return None
    lain = [v.get("nama") for k, v in per.items() if k != slot and v.get("nama")]
    cfg["suara_elevenlabs"] = pilih["nama"]
    cfg["suara_elevenlabs_id"] = pilih.get("id")
    cfg["suara_elevenlabs_cadangan"] = list(dict.fromkeys(lain + list(cfg.get("suara_elevenlabs_cadangan", []))))
    cfg["_slot_suara"] = slot
    print(f"suara {slot}: {pilih['nama']}")
    return slot
