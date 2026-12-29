"""Shared helpers: config, Telegram, Gemini, small JSON store."""
import json
import os
import re
import time
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"


def env(name, default=None, required=True):
    value = (os.environ.get(name) or default or "").strip().strip('"').strip("'")
    if name == "TELEGRAM_BOT_TOKEN" and value.lower().startswith("bot"):
        value = value[3:]  # people often paste "bot123:ABC"
    if required and not value:
        raise SystemExit(f"Secret/variabel '{name}' belum diisi di GitHub Settings.")
    return value


def load_config():
    return json.loads((ROOT / "config.json").read_text(encoding="utf-8"))


def load_json(path, default):
    path = Path(path)
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return default


def save_json(path, data):
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def request_with_retry(method, url, tries=4, **kwargs):
    kwargs.setdefault("timeout", 120)
    last = None
    for attempt in range(tries):
        try:
            r = requests.request(method, url, **kwargs)
            if r.status_code < 500 and r.status_code != 429:
                return r
            last = RuntimeError(f"{r.status_code}: {r.text[:500]}")
        except requests.RequestException as e:  # network hiccup
            last = e
        time.sleep(5 * (attempt + 1))
    raise RuntimeError(f"Gagal memanggil {url.split('?')[0]}: {last}")


# ---------------------------------------------------------------- Gemini
GEMINI_URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"


def gemini_cadangan(sudah):
    """Backup models from Google's own model list: stable flash versions (e.g. gemini-2.5-flash) not tried yet.
    The *-latest aliases point at the newest generation, which is the one that gets overloaded, so an OLDER
    generation (2.5 or newer, non-lite first) is preferred. Read from the API so no model name is hard-coded."""
    try:
        r = requests.get("https://generativelanguage.googleapis.com/v1beta/models", params={"pageSize": 1000},
                         headers={"x-goog-api-key": env("GEMINI_API_KEY")}, timeout=30)
        r.raise_for_status()
        nama = [m["name"].split("/", 1)[-1] for m in r.json().get("models", [])
                if "generateContent" in m.get("supportedGenerationMethods", [])]
    except Exception as e:  # noqa: BLE001
        print(f"daftar model Gemini gagal dibaca: {e}")
        return []
    stabil = [n for n in nama if re.fullmatch(r"gemini-\d+(\.\d+)?-flash(-lite)?", n) and n not in sudah]
    versi = lambda n: float(re.match(r"gemini-(\d+(?:\.\d+)?)", n).group(1))  # noqa: E731
    return sorted(stabil, key=lambda n: (versi(n) < 2.5, "lite" in n, versi(n)))


def gemini_json(prompt, temperature=1.0, tries=6, timeout=120, cadangan=False):
    model = os.environ.get("GEMINI_MODEL") or "gemini-flash-latest"
    # Gemini is sometimes "overloaded" (503): retry longer, then fall back to the lighter model.
    # Callers with a hard time limit (the idea workflow, 10 minutes) pass fewer tries and a shorter timeout.
    # cadangan=True: when every model is busy, also try ONE backup model from Google's model list (1 try).
    models = list(dict.fromkeys([model, "gemini-flash-latest", "gemini-flash-lite-latest"]))
    r, last, coba_cadangan = None, None, False
    i = 0
    while i < len(models):
        m = models[i]
        i += 1
        try:
            r = request_with_retry(
                "POST",
                GEMINI_URL.format(model=m),
                tries=1 if coba_cadangan else tries,
                timeout=timeout,
                headers={"x-goog-api-key": env("GEMINI_API_KEY")},
                json={
                    "contents": [{"role": "user", "parts": [{"text": prompt}]}],
                    "generationConfig": {"temperature": temperature, "responseMimeType": "application/json"},
                },
            )
            if r.status_code == 404:  # model name no longer exists: try the next one
                last, r = RuntimeError(f"Gemini {m} tidak ada (404)"), None
                print(f"Gemini {m} tidak ada, coba model lain...")
            else:
                break
        except RuntimeError as e:
            last = e
            print(f"Gemini {m} sibuk, coba model lain...")
        if i == len(models) and cadangan and not coba_cadangan:
            coba_cadangan = True
            ekstra = gemini_cadangan(models)[:1]
            if ekstra:
                print(f"semua model sibuk, coba cadangan {ekstra[0]}")
            models += ekstra
    if r is None:
        raise last
    if r.status_code != 200:
        raise RuntimeError(f"Gemini error {r.status_code}: {r.text[:800]}")
    parts = r.json()["candidates"][0]["content"]["parts"]
    text = "".join(p.get("text", "") for p in parts)
    return json.loads(text)


def gemini_lihat(prompt, image_path, model="gemini-flash-lite-latest", ukuran=512, utuh=False):
    """Gemini looks at an image and answers JSON. Returns None when it can't (no key, quota, error): callers then go on."""
    import base64
    import io

    from PIL import Image

    key = os.environ.get("GEMINI_API_KEY", "").strip()
    if not key:
        return None
    try:
        im = Image.open(image_path)
        if im.mode in ("RGBA", "LA", "P"):  # cut-out sticker: show it on a light grey card
            im = im.convert("RGBA")
            bg = Image.new("RGBA", im.size, (200, 200, 200, 255))
            bg.alpha_composite(im)
            im = bg
        im = im.convert("RGB")
        im.thumbnail((ukuran, ukuran))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=80)
        time.sleep(4.5)  # free tier: stay under ~15 requests per minute
        r = request_with_retry("POST", GEMINI_URL.format(model=model), tries=3, headers={"x-goog-api-key": key}, json={
            "contents": [{"role": "user", "parts": [
                {"inline_data": {"mime_type": "image/jpeg", "data": base64.b64encode(buf.getvalue()).decode()}},
                {"text": prompt}]}],
            "generationConfig": {"temperature": 0.1, "responseMimeType": "application/json"},
        })
        if r.status_code != 200:
            print(f"gemini_lihat {model}: {r.status_code} {r.text[:200]}")
            return None
        parts = r.json()["candidates"][0]["content"]["parts"]
        d = json.loads("".join(p.get("text", "") for p in parts))
        return d if utuh else (d[0] if isinstance(d, list) and d else d)
    except Exception as e:  # noqa: BLE001
        print(f"gemini_lihat {model}: {type(e).__name__} {str(e)[:200]}")
        return None


# ---------------------------------------------------------------- Telegram
def tg(method, files=None, **params):
    token = env("TELEGRAM_BOT_TOKEN")
    url = f"https://api.telegram.org/bot{token}/{method}"
    if files:
        data = {k: (json.dumps(v) if isinstance(v, (dict, list)) else v) for k, v in params.items()}
        r = request_with_retry("POST", url, data=data, files=files, timeout=600)
    else:
        r = request_with_retry("POST", url, json=params)
    body = r.json()
    if not body.get("ok"):
        raise RuntimeError(f"Telegram {method} gagal: {body}")
    return body["result"]


def teks_prompt(kepala, prompt, kedua=None):
    """ojan 27 Des ("teks prompt... 1 klik langsung tercopas, kaya pas buat bot dpt api key"): the prompt goes in a code
    block, which Telegram copies with one tap; the explanation above it stays plain. Pass as **teks_prompt(...) to tg.
    kedua = (explanation, prompt): a second copyable prompt under the first (the Google Flow motion prompt)."""
    import html

    prompt = prompt.strip()[:(2600 if kedua else 3600)]
    teks = f"{html.escape(kepala.strip())}\n\n<code>{html.escape(prompt)}</code>"
    if kedua:
        teks += f"\n\n{html.escape(kedua[0].strip())}\n\n<code>{html.escape(kedua[1].strip()[:700])}</code>"
    return {"text": teks, "parse_mode": "HTML"}


def tg_say(text):
    if os.environ.get("CONTOH"):  # trial renders (contoh-*.yml): nothing goes to Telegram
        print("[telegram dilewati]", text[:200])
        return
    tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), text=text[:4000])


# ------------------------------------------------------------------ fast opening
HOOK_MAKS_KATA = 9  # ~3-4 s of narration: viewers drop most at seconds 5-10 (stats 21 Dec), so the first picture changes early


def pendekkan_pembuka(adegan, maks=HOOK_MAKS_KATA):
    """Scene 1 keeps only the hook so the second picture comes at about second 3-4. When scene 1 runs longer than
    `maks` words and has more than one sentence, the sentences after the hook move to the start of scene 2 (narration
    and subtitle accents only; pictures stay). One long sentence is left alone. Returns the words moved (0 = no change)."""
    if not isinstance(adegan, list) or len(adegan) < 2:
        return 0
    a, b = adegan[0], adegan[1]
    teks = re.sub(r"\s+", " ", str(a.get("narasi") or "")).strip()
    if len(teks.split()) <= maks:
        return 0
    kal = [k for k in re.split(r"(?<=[.!?…])\s+", teks) if k]
    if len(kal) < 2 or len(kal[0].split()) > maks + 4:
        return 0
    simpan = [kal[0]]
    for k in kal[1:]:
        if len(" ".join(simpan + [k]).split()) > maks:
            break
        simpan.append(k)
    pindah = " ".join(kal[len(simpan):])
    a["narasi"] = " ".join(simpan)
    b["narasi"] = f"{pindah} {str(b.get('narasi') or '').strip()}".strip()
    aksen = a.get("aksen")
    if isinstance(aksen, list):
        tetap = [x for x in aksen if str(x).lower() in a["narasi"].lower()]
        ikut = [x for x in aksen if x not in tetap and str(x).lower() in pindah.lower()]
        a["aksen"] = tetap
        if ikut:
            lama = b.get("aksen") if isinstance(b.get("aksen"), list) else ([b["aksen"]] if b.get("aksen") else [])
            b["aksen"] = (ikut + lama)[:3]
    return len(pindah.split())
