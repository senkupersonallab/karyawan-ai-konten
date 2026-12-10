"""Scrapbook / collage style ("kolase"): archival photos from Wikimedia Commons (free licences), cut-out objects
from Pixabay photos (background removed with rembg), at most a couple of AI images (Classai) as a fallback."""
import os
import re
import time

import requests

from . import sumber_foto

PROMPT_KOLASE = """
Video ini bergaya KOLASE / SCRAPBOOK seperti video dokumenter sejarah: foto asli (arsip atau berwarna) ditempel di kertas,
potongan foto objek berwarna yang bergerak, selotip judul, label mesin ketik, coretan tangan merah, peta kertas kecil. TANPA maskot.
Untuk setiap adegan isi:
- "narasi": seperti biasa, gaya bercerita yang mengalir (seperti dokumenter singkat), bukan daftar fakta.
- "babak": 1, 2, atau 3 (bagian cerita: 1 = pembuka/latar, 2 = inti/konflik, 3 = puncak/penutup). Urut naik.
- "foto": kata kunci BAHASA INGGRIS untuk mencari FOTO ASLI di Wikimedia Commons: nama tokoh/tempat/benda/peristiwa
  yang spesifik dan terkenal, misal "Nikola Tesla portrait", "Niagara Falls 1890", "Brooklyn Bridge 1883",
  "Rafflesia arnoldii", "Borobudur temple". Kosongkan "" jika adegan tidak butuh foto. Usahakan 4-6 adegan punya foto.
- "objek": 1-2 kata benda BAHASA INGGRIS untuk potongan foto objek pendukung (benda nyata yang mudah difoto),
  misal "power socket", "magnet", "coins", "dove", "light bulb", "compass". Kosongkan "" jika tidak perlu.
  Setiap adegan WAJIB punya "foto" atau "objek" (atau keduanya).
- "gerak": cara potongan objek bergerak di layar: "melayang", "putar" (jam, roda, koin, bola dunia), "goyang"
  (benda bergetar/berbunyi), "denyut" (jantung, lampu, ledakan), "geser" (kendaraan, kapal, hewan berjalan), "lompat".
- "judul": 1-4 kata untuk selotip judul hitam (misal "Nikola Tesla", "Perang Arus"). Pakai di 3-4 adegan saja, lainnya "".
- "label": label kecil mesin ketik, tahun dan/atau tempat, maksimal 20 huruf (misal "1856 · SMILJAN"), atau "".
- "coretan": 1-2 kata coretan tangan merah yang seru (misal "MENANG!", "JENIUS", "RAHASIA?"). Pakai di 2-3 adegan saja.
- "lingkari": "foto" atau "objek" jika ada hal penting yang dilingkari merah (1-2 adegan saja), selain itu "".
- "angka": teks angka besar singkat jika adegan punya angka penting, misal "±300 paten", "1.000 km", selain itu "".
- "lokasi": jika adegan menyebut tempat nyata: {"nama": "Smiljan, Kroasia", "lat": 44.56, "lon": 15.31}, selain itu null.
  Koordinat harus akurat. Cukup 1-2 adegan.
- "aksen": daftar 1-2 kata PENTING yang ADA di narasi adegan itu, untuk diwarnai merah di subtitle (misal ["jenius"]).
- "prompt_gambar": string kosong.
"""

PEOPLE = {"woman", "women", "girl", "girls", "man", "men", "boy", "model", "models", "sexy", "lingerie", "bikini", "fashion",
          "people", "person", "lady", "female", "male", "beauty", "erotic", "body", "pose", "portrait", "adult", "heels",
          "underwear", "swimsuit", "glamour", "hot", "kiss", "couple"}
UA = {"User-Agent": "TauDikitVideoBot/1.0 (educational short videos; GitHub Actions)"}
OK_LICENSE = re.compile(r"^(public domain|pd|cc0|cc[ -]by(-sa)?( [\d.]+)?)", re.I)
STYLE_AI = ("realistic colour photograph, documentary, vivid natural colours, "
            "single subject centered, plain light background, no text, no watermark")


def _clean(html):
    return re.sub(r"<[^>]+>", "", html or "").strip()


def commons_photo(query, dest, used, log=print):
    """Search Wikimedia Commons for a freely licensed photo. Returns (file, w, h, credit) or None."""
    params = {
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 12,
        "gsrsearch": f"{query} filetype:bitmap", "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": 900,
    }
    try:
        r = requests.get("https://commons.wikimedia.org/w/api.php", params=params, headers=UA, timeout=40)
        pages = sorted(r.json().get("query", {}).get("pages", {}).values(), key=lambda p: p.get("index", 99))
    except Exception as e:  # noqa: BLE001
        log(f"  commons '{query}' gagal: {e}")
        return None
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        lic = _clean(meta.get("LicenseShortName", {}).get("value"))
        if ii.get("mime") not in ("image/jpeg", "image/png") or not OK_LICENSE.match(lic):
            continue
        if ii.get("width", 0) < 400 or ii.get("height", 0) < 300 or ii.get("thumburl") in used:
            continue
        try:
            img = requests.get(ii["thumburl"], headers=UA, timeout=60)
            img.raise_for_status()
        except Exception:  # noqa: BLE001
            continue
        used.add(ii["thumburl"])
        dest.write_bytes(img.content)
        artist = _clean(meta.get("Artist", {}).get("value"))[:40]
        credit = "" if lic.lower().startswith(("public domain", "pd", "cc0")) else f"{artist or 'Wikimedia'} ({lic})"
        return dest, ii.get("thumbwidth") or ii["width"], ii.get("thumbheight") or ii["height"], credit
    return None


def pixabay_photo(query, dest, key, used, log=print):
    try:
        r = requests.get("https://pixabay.com/api/", params={
            "key": key, "q": query[:90], "image_type": "photo", "per_page": 12, "safesearch": "true", "order": "popular",
        }, timeout=40)
        hits = r.json().get("hits", []) if r.ok else []
    except Exception as e:  # noqa: BLE001
        log(f"  pixabay foto '{query}' gagal: {e}")
        return None
    stem = lambda w: w[:-1] if w.endswith("s") and len(w) > 3 else w  # noqa: E731
    words = {stem(w) for w in re.split(r"\W+", query.lower()) if len(w) > 2}

    def score(h):
        tags = {stem(w) for w in re.split(r"\W+", h.get("tags", "").lower()) if w}
        return len(words & tags)

    people = not (words & PEOPLE)  # object queries must not return photos of people (avoids model/fashion shots)
    need = min(len(words), 2)  # every word of a 1-2 word query must be in the tags ("ship funnel" != "cooling tower")
    hits = [h for h in sorted(hits, key=score, reverse=True) if score(h) >= max(need, 1)
            and not (people and PEOPLE & set(re.split(r"\W+", h.get("tags", "").lower())))]
    for h in hits:
        url = h.get("largeImageURL") or h.get("webformatURL")
        if not url or url in used:
            continue
        try:
            img = requests.get(url, timeout=60)
            img.raise_for_status()
        except Exception:  # noqa: BLE001
            continue
        used.add(url)
        dest.write_bytes(img.content)
        return dest
    return None


_REMBG = None


def cutout_sticker(src, dest, log=print):
    """Remove the background (rembg) and add a white sticker outline. Returns (w, h) or None."""
    global _REMBG
    from PIL import Image, ImageFilter
    import numpy as np

    im = Image.open(src).convert("RGB")
    im.thumbnail((900, 900))
    try:
        from rembg import new_session, remove

        if _REMBG is None:
            _REMBG = new_session(os.environ.get("REMBG_MODEL", "u2net"))
        cut = remove(im, session=_REMBG)
    except ImportError:
        from .cerita import cutout

        tmp = dest.with_suffix(".tmp.png")
        im.save(src)
        if not cutout(src, tmp):
            return None
        cut = Image.open(tmp)
    a = np.array(cut.getchannel("A"))
    a = np.where(a > 128, 255, 0).astype("uint8")
    if (a > 0).mean() < 0.04:
        log("  potongan objek terlalu kecil/kosong")
        return None
    ys, xs = np.nonzero(a)
    pad = 24
    box = (max(xs.min() - pad, 0), max(ys.min() - pad, 0), min(xs.max() + pad, a.shape[1]), min(ys.max() + pad, a.shape[0]))
    cut = cut.crop(box)
    alpha = Image.fromarray(a).crop(box)
    canvas = Image.new("RGBA", (cut.width + 2 * pad, cut.height + 2 * pad), (0, 0, 0, 0))
    outline = alpha.filter(ImageFilter.MaxFilter(19))
    white = Image.new("RGBA", alpha.size, (255, 255, 255, 255))
    canvas.paste(white, (pad, pad), outline)
    obj = cut.copy()
    obj.putalpha(alpha)
    canvas.alpha_composite(obj, (pad, pad))
    canvas.save(dest)
    return canvas.width, canvas.height


def build_assets(script, dest, make_image=None, max_ai=2, log=print):
    """Fetch photos + objects for every scene. Returns (per-scene dicts, credits list)."""
    key = (os.environ.get("PIXABAY_API_KEY") or "").strip()
    used, credits, out, n_ai = set(), [], [], 0
    for i, sc in enumerate(script["adegan"]):
        item = {"foto": None, "objek": None}
        q = (sc.get("foto") or "").strip()
        if q:
            got = commons_photo(q, dest / f"foto{i}.jpg", used, log)
            if not got:
                f = sumber_foto.cari(q, dest / f"foto{i}.jpg", used, log=log)
                got = (f[0], *_size(f[0]), f[1]) if f else None
            if not got and key:
                p = pixabay_photo(q, dest / f"foto{i}.jpg", key, used, log)
                got = (p, *_size(p), "Pixabay") if p else None
            if got:
                item["foto"] = {"src": f"work/{got[0].name}", "w": got[1], "h": got[2]}
                if got[3]:
                    credits.append(got[3])
        o = (sc.get("objek") or "").strip()
        if o:
            raw = pixabay_photo(o, dest / f"objek{i}_raw.jpg", key, used, log) if key else None
            credit = "Pixabay"
            if not raw:
                f = sumber_foto.cari(o, dest / f"objek{i}_raw.jpg", used,
                                     urutan=("met", "smithsonian", "nasa", "openverse", "pexels"), log=log)
                raw, credit = (f[0], f[1]) if f else (None, "")
            if raw:
                wh = cutout_sticker(raw, dest / f"objek{i}.png", log)
                if wh:
                    item["objek"] = {"src": f"work/objek{i}.png", "w": wh[0], "h": wh[1]}
                    if credit:
                        credits.append(credit)
        if not item["foto"] and not item["objek"] and make_image and n_ai < max_ai:
            subj = o or q or sc.get("kata_kunci") or script["judul"]
            raw = dest / f"ai{i}.jpg"
            n_ai += 1
            try:
                make_image(subj, STYLE_AI, raw)
                wh = cutout_sticker(raw, dest / f"ai{i}.png", log)
                if wh:
                    item["objek"] = {"src": f"work/ai{i}.png", "w": wh[0], "h": wh[1]}
            except Exception as e:  # noqa: BLE001
                log(f"  gambar AI adegan {i + 1} gagal: {e}")
        log(f"  adegan {i + 1}: foto={'ya' if item['foto'] else '-'} objek={'ya' if item['objek'] else '-'}")
        out.append(item)
        time.sleep(0.3)
    return out, list(dict.fromkeys(credits))


def _size(p):
    from PIL import Image

    with Image.open(p) as im:
        return im.size


def scene_fields(sc, asset, idx, n):
    lok = sc.get("lokasi")
    loc = None
    if isinstance(lok, dict):
        try:
            loc = {"nama": str(lok.get("nama", ""))[:30], "lat": float(lok["lat"]), "lon": float(lok["lon"])}
        except (KeyError, TypeError, ValueError):
            loc = None
    try:
        babak = int(sc.get("babak") or 0)
    except (TypeError, ValueError):
        babak = 0
    if babak not in (1, 2, 3):
        babak = 1 + min(2, idx * 3 // max(n, 1))
    aksen = sc.get("aksen") or []
    if isinstance(aksen, str):
        aksen = [aksen]
    ling = str(sc.get("lingkari") or "").lower()
    return {
        "babak": babak,
        "judul": str(sc.get("judul") or "")[:28],
        "label": str(sc.get("label") or "")[:24],
        "coretan": str(sc.get("coretan") or "")[:18],
        "lingkari": ling if ling in ("foto", "objek") else "",
        "gerak": str(sc.get("gerak") or "melayang").lower()[:10],
        "angka": str(sc.get("angka") or "")[:16],
        "lokasi": loc,
        "aksen": [str(a) for a in aksen][:3],
        "foto": asset["foto"],
        "objek": asset["objek"],
    }
