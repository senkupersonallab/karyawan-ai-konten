"""ojan's own saved stickers (ojan 22 Des: a neutral hourglass instead of Pixabay's Egyptian one, kept for later videos).

ojan sends a picture to the Telegram bot with caption "stiker jam pasir" (best: one object on a plain white
background). The Cloudflare worker keeps its Telegram file_id in data/stiker-milik.json:
    {"stiker": {"jam-pasir": {"nama": "jam pasir", "gambar": [{"file_id": "...", "waktu": "..."}, ...]}}}
One name can hold several pictures (up to 5; ojan had 3 hourglasses): each video picks one of them at random.
They stay until ojan removes them (/hapusstiker jam pasir); they are never used up.

kolase.build_assets asks pasangkan() which scene objects ("objek", English words such as "hourglass") are the same
thing as a saved sticker, and then uses ambil() before searching Pixabay. Matching: plain words first, then one
Gemini question for the rest (Indonesian name vs English object). When Gemini can't answer, only plain words count."""
import io
import json
import random
import re
import time

import requests

from .common import ROOT, env, gemini_json, tg

FILE = ROOT / "data" / "stiker-milik.json"


def muat(path=FILE):
    """{id: {"nama", "gambar": [file_id, ...]}} for every saved sticker that has a picture."""
    try:
        d = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    out = {}
    for k, v in (d.get("stiker") or {}).items():
        if not isinstance(v, dict):
            continue
        ids = [g.get("file_id") for g in v.get("gambar") or [] if isinstance(g, dict) and g.get("file_id")]
        if v.get("file_id"):
            ids.append(v["file_id"])
        if ids:
            out[k] = {"nama": v.get("nama") or k.replace("-", " "), "gambar": ids}
    return out


def _kata(t):
    return [w for w in re.sub(r"[^a-z0-9 ]", " ", str(t).lower()).split() if w]


def _sama_kata(o, nama):
    """The object's words contain the sticker's name (or the other way round), as whole words."""
    a, b = " ".join(_kata(o)), " ".join(_kata(nama))
    if not a or not b:
        return False
    return f" {b} " in f" {a} " or f" {a} " in f" {b} "


PASANGKAN = """A short video needs a cut-out picture of ONE object in some scenes. The creator saved their own stickers.
Scene objects (English): {objek}
Saved stickers (names in Indonesian, may be English): {stiker}
For each scene object, say which saved sticker shows the SAME kind of object, so it can be used instead of a stock photo.
Only a real match: "hourglass" / "ancient hourglass" / "sand timer" = "jam pasir", but "clock" or "watch" is NOT "jam pasir".
A different object, a different animal or a broader category is not a match. When unsure, answer null.
Answer JSON: {{"<scene number>": "<sticker id or null>", ...}}"""


def pasangkan(objek, stiker, log=print, tanya_gemini=None, prompt=None, apa="stiker milikmu"):
    """objek: {scene index: English object words}. Returns {scene index: sticker id}."""
    if not objek or not stiker:
        return {}
    hasil, sisa = {}, {}
    for i, o in objek.items():
        cocok = [k for k, v in stiker.items() if _sama_kata(o, v.get("nama") or k) or _sama_kata(o, k.replace("-", " "))]
        if cocok:
            hasil[i] = cocok[0]
        else:
            sisa[i] = o
    if sisa:
        tanya = tanya_gemini or (lambda p: gemini_json(p, temperature=0.1, tries=2, timeout=60))
        prompt = (prompt or PASANGKAN).format(
            objek="; ".join(f"{i + 1}: {o}" for i, o in sisa.items()),
            stiker="; ".join(f"{k}: {v.get('nama') or k}" for k, v in stiker.items()))
        try:
            d = tanya(prompt)
        except (Exception, SystemExit) as e:  # noqa: BLE001 (env() exits when the key is missing)
            d = None
            log(f"  {apa}: Gemini tidak bisa mencocokkan ({str(e)[:120]}), hanya nama yang sama persis")
        if isinstance(d, dict):
            for n, k in d.items():
                try:
                    i = int(n) - 1
                except (TypeError, ValueError):
                    continue
                if i in sisa and isinstance(k, str) and k in stiker:
                    hasil[i] = k
    for i, k in sorted(hasil.items()):
        log(f"  adegan {i + 1}: '{objek[i]}' pakai {apa} '{stiker[k].get('nama') or k}'")
    return hasil


_UNDUH = {}  # file_id -> cut-out of this run (a picture is downloaded once even when two scenes use it)


def ambil(k, v, dest, cutout, log=print, unduh=None):
    """One of the saved pictures (random, so two scenes in one video can get different ones; the next one when a
    cut-out fails), cut out with cutout (= kolase.cutout_sticker). Returns (png path, w, h) or None."""
    ids = list(v["gambar"])
    random.shuffle(ids)
    for fid in ids[:3]:
        if fid in _UNDUH and _UNDUH[fid] and _UNDUH[fid][0].exists():
            return _UNDUH[fid]
        if fid in _UNDUH:  # failed earlier in this run
            continue
        _UNDUH[fid] = _satu(k, v, fid, dest / f"milik-{k}-{len(_UNDUH)}", cutout, log, unduh or _unduh_tg)
        if _UNDUH[fid]:
            return _UNDUH[fid]
    return None


def _unduh_tg(fid):
    token = env("TELEGRAM_BOT_TOKEN")
    for coba in range(3):  # Telegram downloads sometimes reset mid-way
        try:
            f = tg("getFile", file_id=fid)
            r = requests.get(f"https://api.telegram.org/file/bot{token}/{f['file_path']}", timeout=120)
            r.raise_for_status()
            return r.content
        except Exception:  # noqa: BLE001
            if coba == 2:
                raise
            time.sleep(3 * (coba + 1))


def _satu(k, v, fid, stem, cutout, log, unduh):
    from PIL import Image

    raw, png = stem.with_suffix(".jpg"), stem.with_suffix(".png")
    try:
        im = Image.open(io.BytesIO(unduh(fid)))
        if im.mode in ("RGBA", "LA", "P"):  # a transparent PNG: put it on white first (else the cut-out sees black)
            im = im.convert("RGBA")
            bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
            bg.alpha_composite(im)
            im = bg
        im.convert("RGB").save(raw, quality=95)
        wh = cutout(raw, png, log)
    except Exception as e:  # noqa: BLE001
        log(f"  stiker milikmu '{v.get('nama') or k}' gagal diambil: {str(e)[:160]}")
        return None
    if not wh:
        log(f"  stiker milikmu '{v.get('nama') or k}': satu gambarnya tidak bisa dipotong rapi")
        return None
    return png, wh[0], wh[1]
