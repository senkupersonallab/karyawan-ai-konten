"""Scrapbook / collage style ("kolase"): archival photos from Wikimedia Commons (free licences), cut-out objects
from Pixabay photos (background removed with rembg), at most a couple of AI images (Classai) as a fallback."""
import os
import re
import time
import shutil
import subprocess
from pathlib import Path

import requests

from . import sumber_foto, sumber_video

PROMPT_KOLASE = """
Video ini bergaya KOLASE / SCRAPBOOK seperti video dokumenter sejarah: foto asli (arsip atau berwarna) ditempel di kertas,
potongan foto objek berwarna yang bergerak, selotip judul, label mesin ketik, coretan tangan merah, peta kertas kecil. TANPA maskot.
Untuk setiap adegan isi:
- "narasi": seperti biasa, gaya bercerita yang mengalir (seperti dokumenter singkat), bukan daftar fakta.
- "babak": 1, 2, atau 3 (bagian cerita: 1 = pembuka/latar, 2 = inti/konflik, 3 = puncak/penutup). Urut naik.
- "foto": kata kunci BAHASA INGGRIS untuk mencari FOTO ASLI di Wikimedia Commons: nama tempat/benda/peristiwa
  yang spesifik dan terkenal (BUKAN orang), misal "Niagara Falls 1890", "Brooklyn Bridge 1883",
  "Rafflesia arnoldii", "Borobudur temple". Kosongkan "" jika adegan tidak butuh foto. Usahakan 5-7 adegan punya foto.
- "tokoh": WAJIB diisi jika adegan menampilkan ORANG NYATA (tokoh sejarah, pejabat, ilmuwan, dll):
  {"nama": "nama lengkap persis seperti judul artikel Wikipedia", "wikidata": "Q-id Wikidata jika tahu pasti, misal Q9036, atau \"\"",
   "keterangan": "tahun dan peran singkat, maks 40 huruf, misal \"1945-1946 · Jaksa Agung pertama\""}.
  Foto tokoh HANYA diambil dari Wikidata/Wikipedia orang itu sendiri; kalau tidak ada, video menampilkan kartu nama, bukan foto
  orang lain. Jika adegan tidak menampilkan orang nyata, isi null.
- JANGAN isi "foto" dengan nama atau deskripsi orang (misal "first attorney general portrait"); foto untuk tempat, benda, peristiwa.
  Untuk adegan tokoh, "foto" boleh "" dan isi "objek" dengan benda terkait (misal "gavel", "old document").
- "video": kata kunci BAHASA INGGRIS 1-3 kata untuk KLIP VIDEO pendek yang bergerak (alam, tempat, benda, peristiwa umum),
  misal "ocean waves", "volcano eruption", "rice field", "rocket launch", "rain forest". Isi di 2-3 adegan saja (yang paling
  cocok dengan gerakan), lainnya "". JANGAN untuk adegan tokoh dan JANGAN klip orang. Kalau klip ketemu, ia menggantikan "foto".
- "objek": 1-2 kata benda BAHASA INGGRIS untuk potongan foto objek pendukung (SATU benda nyata yang bentuknya jelas dan
  bisa dipotong dari latarnya; BUKAN tekstur/pemandangan seperti tanah, ombak, langit, hutan, laut - itu masuk "foto"),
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
{ATURAN_GEMINI}"""

ATURAN_GEMINI = """- "prompt_gambar": string kosong.
"""
GEMINI_RULE = """- "prompt_gambar": isi HANYA di {n} adegan yang paling cocok jadi GAMBAR ILUSTRASI buatan Gemini (proses, penampang,
  suasana zaman dulu, konsep, atau hal yang sulit dicari fotonya); adegan lain "". JANGAN di adegan "tokoh" orang nyata.
  Bahasa Inggris, rinci: isi gambar, sudut pandang, suasana, komposisi potret 4:5, TANPA tulisan/angka di gambar.
  Adegan yang punya "prompt_gambar" boleh tetap punya "foto"/"objek" sebagai cadangan kalau gambar Gemini tidak dikirim.
"""


def prompt_kolase(cfg):
    """The collage rules, with Gemini picture prompts for cfg "gambar_gemini_biasa" scenes (0 = none)."""
    n = int(cfg.get("gambar_gemini_biasa") or 0)
    teks = PROMPT_KOLASE.replace("{ATURAN_GEMINI}", GEMINI_RULE.replace("{n}", str(n)) if n > 0 else ATURAN_GEMINI)
    if cfg.get("objek_kata", True):
        from .objek_kata import PROMPT_ATURAN

        teks += PROMPT_ATURAN
    return teks


def pilih_gemini(script, cfg):
    """Scene numbers (1-based) that get a Gemini picture prompt: a prompt written, no real person, at most N."""
    n = int(cfg.get("gambar_gemini_biasa") or 0)
    milik = script.get("_milik") or {}
    out = []
    for i, sc in enumerate(script.get("adegan") or []):
        tokoh = sc.get("tokoh")
        if (str(sc.get("prompt_gambar") or "").strip() and i not in milik
                and not (isinstance(tokoh, dict) and (tokoh.get("nama") or "").strip())):
            out.append(i + 1)
    return out[:n]


PROMPT_PENGGANTI = """Write ONE English image prompt for Gemini (image generation) for this scene of a short Indonesian
educational video. Narration (Indonesian): "{narasi}". Photo search keyword that found nothing fitting: "{q}".
The picture must show exactly what the narration is about (the named place, object or action), set in Indonesia
when the topic is Indonesian, realistic photo, one clear subject, no text. Answer JSON {{"prompt": "..."}}."""


def tambah_gemini(script, items, gemini, log=print):
    """ojan 2 Jan: a scene whose photo was turned down by the Gemini check or found nothing gets a Gemini prompt too,
    on top of the usual ones (no limit of 5 when real photos are missing). Returns the new full list of scene numbers."""
    from .common import gemini_json

    milik = script.get("_milik") or {}
    ditolak = {int(m.group(1)) for x in script.get("_cek_foto") or [] for m in [re.match(r"adegan (\d+):", x)] if m}
    out = list(gemini)
    for i, sc in enumerate(script.get("adegan") or []):
        n = i + 1
        it = items[i] if i < len(items) else {}
        tokoh = sc.get("tokoh")
        if n in out or i in milik or (isinstance(tokoh, dict) and (tokoh.get("nama") or "").strip()) or it.get("kartu"):
            continue
        if it.get("foto") and n not in ditolak:
            continue
        if not str(sc.get("prompt_gambar") or "").strip():
            d = None
            try:
                d = gemini_json(PROMPT_PENGGANTI.format(narasi=sc.get("narasi", "")[:300],
                                                        q=sc.get("foto") or sc.get("video") or ""), temperature=0.4, tries=2)
            except (Exception, SystemExit) as e:  # noqa: BLE001  (env() exits when the key is missing)
                log(f"  prompt pengganti adegan {n} gagal: {e}")
            p = str((d or {}).get("prompt") or "").strip() if isinstance(d, dict) else ""
            sc["prompt_gambar"] = p or (f"A realistic photo that shows: {sc.get('foto') or sc.get('video') or 'the scene'}, "
                                        "in Indonesia, one clear subject, natural light")
        sc["_pengganti"] = "kosong" if not it.get("foto") else "ditolak"
        out.append(n)
    tambah = [n for n in out if n not in gemini]
    if tambah:
        log(f"prompt Gemini tambahan (foto ditolak/tidak ada): adegan {', '.join(map(str, tambah))}")
    return sorted(out)


PEOPLE = {"woman", "women", "girl", "girls", "man", "men", "boy", "model", "models", "sexy", "lingerie", "bikini", "fashion",
          "people", "person", "lady", "female", "male", "beauty", "erotic", "body", "pose", "portrait", "adult", "heels",
          "underwear", "swimsuit", "glamour", "hot", "kiss", "couple"}
UA = {"User-Agent": "TauDikitVideoBot/1.0 (https://github.com/senkupersonallab/karyawan-ai-konten; educational short videos) python-requests"}
OK_LICENSE = re.compile(r"^(public domain|pd|cc0|cc[ -]by(-sa)?( [\d.]+)?)", re.I)
STYLE_AI = ("realistic colour photograph, documentary, vivid natural colours, "
            "single subject centered, plain light background, no text, no watermark")


def _clean(html):
    return re.sub(r"<[^>]+>", "", html or "").strip()


def commons_photo(query, dest, used, log=print, lebar=900):
    """Search Wikimedia Commons for a freely licensed photo. Returns (file, w, h, credit) or None."""
    params = {
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 12,
        "gsrsearch": f"{query} filetype:bitmap", "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata",
        "iiurlwidth": lebar,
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


STYLE_ILUSTRASI = ("hand-drawn pencil sketch illustration with soft watercolour wash, clearly a drawing not a photograph, "
                   "simple bust portrait, plain paper background, no text")


def _norm(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(t or "")).encode("ascii", "ignore").decode().lower()
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", t).split())


def _wd(params, log):
    for n in range(4):
        try:
            r = requests.get("https://www.wikidata.org/w/api.php", params={"format": "json", **params}, headers=UA, timeout=40)
            if r.ok:
                return r.json()
            log(f"  wikidata HTTP {r.status_code}, coba lagi")
            wait = r.headers.get("Retry-After", "")
        except Exception as e:  # noqa: BLE001
            log(f"  wikidata gagal: {e}")
            wait = ""
        time.sleep(min(int(wait), 30) if wait.isdigit() else 5 + 8 * n)
    return {}


def tokoh_photo(tokoh, dest, used, log=print):
    """Photo of a real person ONLY from that person's own Wikidata item (P18), with an exact name match.
    Returns (file, w, h, credit, qid) or None. Never falls back to free-text search."""
    nama = str(tokoh.get("nama") or "").strip()
    qid = str(tokoh.get("wikidata") or "").strip().upper()
    ids = [qid] if re.fullmatch(r"Q\d+", qid) else []
    if not ids and nama:
        for lang in ("id", "en"):
            d = _wd({"action": "wbsearchentities", "search": nama, "language": lang, "uselang": lang, "type": "item", "limit": 7}, log)
            ids += [x["id"] for x in d.get("search", []) if x["id"] not in ids]
    if not ids:
        log(f"  tokoh '{nama}': tidak ditemukan di Wikidata -> kartu nama")
        return None
    ents = _wd({"action": "wbgetentities", "ids": "|".join(ids[:14]), "props": "claims|labels|aliases|sitelinks"}, log).get("entities", {})
    want = _norm(nama)
    hits = []
    for i in ids:
        e = ents.get(i) or {}
        cl = e.get("claims", {})
        human = any(c.get("mainsnak", {}).get("datavalue", {}).get("value", {}).get("id") == "Q5" for c in cl.get("P31", []))
        names = {_norm(v.get("value")) for v in (e.get("labels") or {}).values()}
        names |= {_norm(a.get("value")) for al in (e.get("aliases") or {}).values() for a in al}
        names |= {_norm(s.get("title")) for s in (e.get("sitelinks") or {}).values()}
        exact = (i == qid) or (want and want in names)
        if human and exact:
            wiki = {k: _norm(v.get("title")) for k, v in (e.get("sitelinks") or {}).items()}
            hits.append((i, cl.get("P18", []), want in (wiki.get("idwiki"), wiki.get("enwiki")), len(wiki)))
    if qid and hits and hits[0][0] == qid:
        hits = hits[:1]
    if len(hits) > 1:  # namesakes: keep the one whose Wikipedia article has exactly this title
        hits = [h for h in hits if h[2]] or hits
    if len(hits) > 1:  # still several: only accept a famous one when the others are obscure (<3 wikis)
        hits.sort(key=lambda h: -h[3])
        if hits[1][3] < 3 and hits[0][3] >= 10:
            hits = hits[:1]
    if len(hits) != 1:
        log(f"  tokoh '{nama}': {'tidak ada di Wikidata' if not hits else 'nama ambigu (' + ', '.join(h[0] for h in hits) + ')'} -> kartu nama")
        return None
    i, p18 = hits[0][0], hits[0][1]
    if not p18:
        log(f"  tokoh '{nama}' ({i}): tidak punya foto di Wikidata -> kartu nama")
        return None
    fname = p18[0]["mainsnak"]["datavalue"]["value"]
    try:
        r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=40, params={
            "action": "query", "format": "json", "titles": f"File:{fname}", "prop": "imageinfo",
            "iiprop": "url|size|extmetadata", "iiurlwidth": 900})
        ii = next(iter(r.json()["query"]["pages"].values()))["imageinfo"][0]
        meta = ii.get("extmetadata") or {}
        lic = _clean(meta.get("LicenseShortName", {}).get("value"))
        if not OK_LICENSE.match(lic):
            log(f"  tokoh '{nama}': lisensi foto '{lic}' tidak aman -> kartu nama")
            return None
        for n in range(4):
            img = requests.get(ii["thumburl"], headers=UA, timeout=60)
            if img.status_code != 429:
                break
            time.sleep(5 + 8 * n)
        img.raise_for_status()
    except Exception as e:  # noqa: BLE001
        log(f"  tokoh '{nama}': foto gagal diambil ({e}) -> kartu nama")
        return None
    used.add(ii["thumburl"])
    dest.write_bytes(img.content)
    artist = _clean(meta.get("Artist", {}).get("value"))[:40]
    credit = "" if lic.lower().startswith(("public domain", "pd", "cc0")) else f"{artist or 'Wikimedia'} ({lic})"
    log(f"  tokoh '{nama}' -> foto terverifikasi {i}")
    return dest, ii.get("thumbwidth") or ii["width"], ii.get("thumbheight") or ii["height"], credit, i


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
        kunci = f"pixabay:{h.get('id')}"  # download links change daily: the id is what stays the same
        if not url or url in used or kunci in used:
            continue
        try:
            img = requests.get(url, timeout=60)
            img.raise_for_status()
        except Exception:  # noqa: BLE001
            continue
        used.update((url, kunci))
        dest.write_bytes(img.content)
        return dest
    return None


_REMBG = None


def potongan_jelek(a):
    """Reasons a background-removed mask is not a clean sticker (cropped by the photo edge, ragged, scattered). a: 0/255."""
    import numpy as np

    m = a > 0
    h, w = m.shape
    b = max(2, int(min(h, w) * 0.01))
    # pixels of the object lying on the photo edge: the object (or a hand holding it) continues outside the photo
    ring = np.concatenate([m[:b].ravel(), m[-b:].ravel(), m[:, :b].ravel(), m[:, -b:].ravel()])
    edge = max(m[:b].any(axis=0).mean(), m[-b:].any(axis=0).mean(), m[:, :b].any(axis=1).mean(), m[:, -b:].any(axis=1).mean())
    if edge > 0.1 and ring.mean() > 0.02:
        return f"terpotong tepi foto ({edge:.0%})"
    try:
        from scipy import ndimage
        from scipy.spatial import ConvexHull
    except ImportError:
        return ""
    lab, n = ndimage.label(m)
    if n > 1:
        sizes = np.bincount(lab.ravel())[1:]
        if sizes.max() / sizes.sum() < 0.75 and (sizes > sizes.max() * 0.15).sum() > 3:
            return f"berantakan ({n} potongan)"
    ys, xs = np.nonzero(m)
    pts = np.column_stack([xs, ys])[:: max(1, len(xs) // 4000)]
    try:
        solid = m.sum() / ConvexHull(pts).volume
    except Exception:  # noqa: BLE001
        return ""
    if solid < 0.45:
        return f"bentuk tidak rapi (padat {solid:.0%})"
    return ""


CEK_GAMBAR = """You check pictures for a short educational video. Scene narration (Indonesian): "{narasi}"
On-screen label: "{label}". Search keyword: "{q}". The picture will be used as {jenis}.
Answer JSON {{"cocok": true/false, "alasan": "short reason in Indonesian"}}.
cocok=false when the picture shows something else than the keyword/scene, a misleading place, country, era or event
(e.g. a ship patch for a Moon mission, Confederate money for colonial money), {tambahan}
Otherwise cocok=true (a generic but fitting picture is fine)."""


# ojan 2 Jan 2027 ("hrs bener2 di cek antara kalimat dan gambar diadegan"): photos AND clips are checked against the
# sentence; a named place must be that place, a kind of thing must be the kind the sentence means.
CEK_KETAT = """You check the picture shown while one sentence of a short educational video (Indonesian audience) is spoken.
Sentence (Indonesian): "{narasi}"
On-screen label: "{label}". Search keyword used to find the picture: "{q}". {apa}
Answer JSON {{"disebut": "the specific place, landmark, person, vehicle or object the sentence names, or empty",
 "terlihat": "what the picture shows, in Indonesian; name the place/country if it looks recognizable",
 "cocok": true/false, "alasan": "short reason in Indonesian"}}.
Rules:
- The picture only has to show ONE thing the sentence is about: its main subject, or an object or action it mentions
  or clearly implies (e.g. for "the ash was carried all the way to India", volcanic ash or an eruption is fine; for
  "the fan only wastes electricity", an electricity meter is fine; for "turn the fan off when you leave", a switch is
  fine). It never has to show everything mentioned, and the search keyword itself is a fitting subject.
- When the picture shows a place, it must not contradict the place the sentence is about: a different well-known
  place (e.g. Moraine Lake in Canada for Danau Toba), snowy peaks or pine forests for a tropical Indonesian place,
  foreign signs/architecture/flags, or the wrong era: cocok=false. When the sentence is about a specific place,
  landmark or person, the picture must plausibly be THAT one.
- The sentence talks about a kind of thing (a car, a speedometer, a rest area): the picture must show that kind of
  thing as the sentence means it (a car's speedometer, not a motorbike's, when the sentence is about cars).
- A general sentence (a feeling, a warning, a question): a fitting generic picture is fine.
- A recognizable real person who is not the person the sentence is about: cocok=false.
- When it looks like a different famous place than the one named, answer false even if unsure."""

ALASAN = {"teks": ""}  # reason of the last rejection, for the ⚠️ list on the Telegram cards
_CEK = {"mulai": time.time(), "batas": 360, "sibuk": set(), "habis": False}  # time budget of the strict checks per run


CEK_STIKER = """This is a cut-out sticker (background removed, shown on grey) meant to show: "{q}".
Look closely and answer JSON:
{{"utuh": is the WHOLE object visible, with no part chopped off, missing or transparent where it should be solid,
  "satu_benda": is it exactly ONE object (no extra loose items, no hands or body parts),
  "dikenali": would a viewer instantly recognize it as "{q}",
  "bersih": are the edges clean, with no leftover background pieces, and do see-through parts (glass, a lens,
    a bottle, holes, gaps between handles or legs) show NO leftover background, stripes, blur or other scene inside,
  "alasan": "short reason in Indonesian"}}
Be strict: when unsure, answer false."""


_CADANGAN = None


def _model_cadangan():
    """One backup model for the sticker check: a stable non-lite flash (e.g. gemini-2.5-flash), read once per run."""
    global _CADANGAN
    if _CADANGAN is None:
        from .common import gemini_cadangan

        try:
            _CADANGAN = [m for m in gemini_cadangan(["gemini-flash-latest"]) if "lite" not in m][:1]
        except Exception:  # noqa: BLE001
            _CADANGAN = []
    return _CADANGAN


def cocok_gambar(path, sc, q, jenis, log=print):
    """Gemini (free) looks at a found picture: False = does not fit, None = could not check (then it is used)."""
    from .common import gemini_lihat

    if jenis == "stiker":  # structured questions: much stricter than one yes/no
        d = None
        # flash first, then an older full flash model (its own quota). NOT the lite model: on 22 Des it passed a
        # magnifying glass whose lens still showed the old background.
        for model in ["gemini-flash-latest", *_model_cadangan()]:
            d = gemini_lihat(CEK_STIKER.format(q=q), path, model=model)
            if isinstance(d, dict):
                break
        if not isinstance(d, dict):
            d = None
        if isinstance(d, dict) and not (d.get("utuh", True) and d.get("satu_benda", True) and d.get("dikenali", True)
                                        and d.get("bersih", True)):
            log(f"  stiker '{q}' ditolak Gemini: {str(d.get('alasan', ''))[:120]}")
            return False
        return None if d is None else True
    if jenis in ("foto", "klip"):
        apa = ("The picture is a frame of a short video clip shown in the photo frame." if jenis == "klip"
               else "The picture is shown as a framed photo.")
        prompt = CEK_KETAT.format(narasi=sc.get("narasi", "")[:400], label=sc.get("label") or sc.get("judul") or "",
                                  q=q, apa=apa)
        d = None
        if time.time() - _CEK["mulai"] > _CEK["batas"]:  # Gemini very slow today: stop checking, keep the video on time
            if not _CEK["habis"]:
                _CEK["habis"] = True
                log("  cek gambar Gemini dihentikan: sudah lebih dari 6 menit (Gemini sibuk), sisa gambar tidak dicek")
            return None
        for model in ("gemini-flash-latest", *_model_cadangan(), "gemini-flash-lite-latest"):
            if model in _CEK["sibuk"]:
                continue
            d = gemini_lihat(prompt, path, model=model, ukuran=768)
            if isinstance(d, dict):
                break
            _CEK["sibuk"].add(model)  # busy or failing: the rest of this run goes straight to the next model
        if isinstance(d, dict) and d.get("cocok") is False:
            t = str(d.get("terlihat") or d.get("alasan") or "")
            ALASAN["teks"] = t if len(t) <= 140 else t[:140].rsplit(" ", 1)[0] + "…"
            log(f"  {jenis} '{q}' ditolak Gemini: {str(d.get('alasan', ''))[:120]}")
            return False
        return True if isinstance(d, dict) else None
    if jenis == "stiker_lama":
        tambahan = ("or when the cut-out is NOT clean: parts of the object missing or chopped off, broken or odd shape, "
                    "leftover background pieces, hands or body parts, or the object is hard to recognize.")
    else:
        tambahan = ("or when it shows hands, fingers, people or body parts, several cluttered objects, or the object is cut off "
                "by the picture edge (it must become a clean cut-out sticker of ONE object)." if jenis == "objek"
                    else "or when it shows a recognizable real person.")
    prompt = CEK_GAMBAR.format(narasi=sc.get("narasi", "")[:400], label=sc.get("label") or sc.get("judul") or "", q=q,
                               jenis="a finished cut-out sticker (shown on grey)" if jenis == "stiker"
                               else "a cut-out sticker of one object" if jenis == "objek" else "a framed photo",
                               tambahan=tambahan)
    d = gemini_lihat(prompt, path)
    if isinstance(d, dict) and d.get("cocok") is False:
        log(f"  {jenis} '{q}' ditolak Gemini: {str(d.get('alasan', ''))[:120]}")
        return False
    return None if d is None else True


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
    why = potongan_jelek(a)
    if why:
        log(f"  potongan objek ditolak: {why}")
        return None
    try:  # keep only the main piece: loose leftovers (pills next to a thermometer, a sand pile) are dropped
        from scipy import ndimage

        lab, n = ndimage.label(a > 0)
        if n > 1:
            sizes = np.bincount(lab.ravel())[1:]
            a = np.where(lab == sizes.argmax() + 1, 255, 0).astype("uint8")
    except ImportError:
        pass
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


def _bisa_dibuka(path):
    from PIL import Image
    try:
        with Image.open(path) as im:
            im.verify()
        return True
    except Exception:  # noqa: BLE001
        return False


def build_assets(script, dest, make_image=None, max_ai=2, ilustrasi=False, max_klip=3, stiker=True, log=print,
                 objek_kata=None):
    """Fetch photos + objects for every scene. Returns (per-scene dicts, credits list)."""
    key = (os.environ.get("PIXABAY_API_KEY") or "").strip()
    used, credits, out, n_ai, n_klip = set(), [], [], 0, 0
    cek_foto = script["_cek_foto"] = []  # pictures Gemini turned down: listed with ⚠️ on the Telegram cards
    _CEK.update(mulai=time.time(), sibuk=set(), habis=False)
    if objek_kata is None:
        from .common import load_config

        objek_kata = bool(load_config().get("objek_kata", True))
    from . import stiker_riwayat

    blok = stiker_riwayat.blokir()  # stickers that came out broken before, or were used in recent videos
    milik = script.get("_milik") or {}  # images ojan sent to the bot for a scene (e.g. made in Gemini)
    from . import stiker_milik

    simpanan, pas = {}, {}  # ojan's saved stickers ("stiker jam pasir"): used ahead of Pixabay when a scene needs that object
    try:
        simpanan = stiker_milik.muat()
        pas = stiker_milik.pasangkan({i: (sc.get("objek") or "").strip() for i, sc in enumerate(script["adegan"])
                                      if (sc.get("objek") or "").strip()}, simpanan, log)
    except Exception as e:  # noqa: BLE001
        log(f"  stiker milikmu tidak terbaca: {e}")
    from . import stok_video

    stok, pas_stok, stok_dipakai = {}, {}, set()  # ojan's stock clips ("stok ombak pantai"): ahead of Pixabay clips
    try:
        stok = stok_video.muat()
        pas_stok = stok_video.pasangkan({i: (sc.get("video") or "").strip() for i, sc in enumerate(script["adegan"])
                                         if (sc.get("video") or "").strip()}, stok, log)
    except Exception as e:  # noqa: BLE001
        log(f"  video stok milikmu tidak terbaca: {e}")
    for i, sc in enumerate(script["adegan"]):
        item = {"foto": None, "objek": None, "kartu": None, "ilustrasi": False}
        tokoh = sc.get("tokoh") if isinstance(sc.get("tokoh"), dict) and (sc["tokoh"].get("nama") or "").strip() else None
        q = (sc.get("foto") or "").strip()
        o = (sc.get("objek") or "").strip()
        own = milik.get(i)
        if own and tokoh:
            log(f"  gambar kiriman adegan {i + 1} TIDAK dipakai: adegan tokoh nyata hanya memakai foto asli Wikidata")
            script.setdefault("_milik_ditolak", []).append(i + 1)
            own = None
        if own:
            from .foto_kiriman import klip, latar_putih

            k = klip(own)
            own = Path(shutil.copy(own, dest / own.name))
            if k:  # a clip ojan sent: plays inside the photo frame like a stock clip
                k = Path(shutil.copy(k, dest / k.name))
                item["foto"] = {"src": f"work/{own.name}", "w": _size(own)[0], "h": _size(own)[1], "klip": f"work/{k.name}"}
                q = ""
                log(f"  adegan {i + 1}: video kiriman dipakai sebagai klip")
            wh = None if k else cutout_sticker(own, dest / f"kiriman{i}.png", log) if latar_putih(own) else None
            if wh:  # object on white: becomes the moving sticker, the photo slot still uses the normal sources
                item["objek"] = {"src": f"work/kiriman{i}.png", "w": wh[0], "h": wh[1]}
                o = ""
                log(f"  adegan {i + 1}: gambar kiriman dipakai sebagai objek")
            elif not k:
                item["foto"] = {"src": f"work/{own.name}", "w": _size(own)[0], "h": _size(own)[1]}
                q = ""
                log(f"  adegan {i + 1}: gambar kiriman dipakai sebagai foto")
        if tokoh:
            q = ""  # a real person is never searched by free text (that once showed the wrong man)
            got = tokoh_photo(tokoh, dest / f"foto{i}.jpg", used, log)
            if got:
                item["foto"] = {"src": f"work/{got[0].name}", "w": got[1], "h": got[2]}
                if got[3]:
                    credits.append(got[3])
            elif ilustrasi and make_image and n_ai < max_ai:
                n_ai += 1
                try:
                    raw = dest / f"ilustrasi{i}.jpg"
                    make_image(f"{tokoh['nama']}, {tokoh.get('keterangan') or ''}", STYLE_ILUSTRASI, raw)
                    item["foto"] = {"src": f"work/{raw.name}", "w": _size(raw)[0], "h": _size(raw)[1]}
                    item["ilustrasi"] = True
                except Exception as e:  # noqa: BLE001
                    log(f"  ilustrasi tokoh gagal: {e}")
            if not item["foto"]:
                item["kartu"] = {"nama": str(tokoh["nama"])[:40], "ket": str(tokoh.get("keterangan") or "")[:48]}
        v = str(sc.get("video") or "").strip()
        if v and not tokoh and not own and n_klip < max_klip:  # short moving clip inside the photo frame
            k = None
            tolak_klip = []

            def cek_klip(klip, poster, sc=sc, v=v, tolak_klip=tolak_klip):
                """Gemini looks at the clip's poster and a frame from its middle (ojan 2 Jan, Toba/Moraine Lake)."""
                tengah = poster.with_name(poster.stem + "_tengah.jpg")
                try:
                    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "5", "-i", str(klip), "-frames:v", "1",
                                    str(tengah)], check=True, timeout=60)
                except Exception:  # noqa: BLE001
                    tengah = None
                for f in [poster] + ([tengah] if tengah and tengah.exists() else []):
                    if cocok_gambar(f, sc, v, "klip", log) is False:
                        tolak_klip.append(ALASAN["teks"])
                        return False
                return True

            if i in pas_stok:
                try:
                    k = stok_video.ambil(pas_stok[i], stok[pas_stok[i]], dest, f"klip{i}",
                                         stiker_riwayat._data()["dipakai"], log, sudah=stok_dipakai, cek=cek_klip)
                except Exception as e:  # noqa: BLE001
                    log(f"  video stok milikmu gagal: {e}")
            if not k:  # clips used in the last three weeks are skipped: the top clip for a word no longer repeats
                k = sumber_video.cari(v, dest, f"klip{i}", used, log=log, blok=blok, cek=cek_klip)
            if tolak_klip:
                cek_foto.append(f"adegan {i + 1}: {len(tolak_klip)} klip '{v}' ditolak ({tolak_klip[0]})"
                                + ("" if k else ", diganti foto"))
            if k:
                n_klip += 1
                stok_dipakai.add(k.get("kunci"))
                stiker_riwayat.catat([k.get("kunci")], "dipakai")
                item["foto"] = {"src": f"work/{k['poster']}", "w": k["w"], "h": k["h"], "klip": f"work/{k['klip']}"}
                if k["credit"]:
                    credits.append(k["credit"])
        if q and not item["foto"]:
            got, tolak_foto = None, []
            for _ in range(3):  # a found photo must really fit the scene (checked by Gemini), else take the next one
                got = commons_photo(q, dest / f"foto{i}.jpg", used, log)
                if not got:
                    f = sumber_foto.cari(q, dest / f"foto{i}.jpg", used, log=log)
                    got = (f[0], *_size(f[0]), f[1]) if f else None
                if not got and key:
                    p = pixabay_photo(q, dest / f"foto{i}.jpg", key, used, log)
                    got = (p, *_size(p), "Pixabay") if p else None
                if not got or cocok_gambar(got[0], sc, q, "foto", log) is not False:
                    break
                tolak_foto.append(ALASAN["teks"])
                got = None
            if tolak_foto:
                cek_foto.append(f"adegan {i + 1}: {len(tolak_foto)} foto '{q}' ditolak ({tolak_foto[0]})"
                                + ("" if got else ", tidak ada foto yang cocok"))
            if got:
                item["foto"] = {"src": f"work/{got[0].name}", "w": got[1], "h": got[2]}
                if got[3]:
                    credits.append(got[3])
        if o and pas.get(i) and not item["objek"]:  # ojan's own saved sticker for this object
            got = stiker_milik.ambil(pas[i], simpanan[pas[i]], dest, cutout_sticker, log)
            if got:
                item["objek"] = {"src": f"work/{got[0].name}", "w": got[1], "h": got[2]}
                script.setdefault("_stiker_milik", {})[i + 1] = simpanan[pas[i]]["nama"]
                o = ""
        if o and not stiker:  # automatic stickers off: stickers only from ojan's own images; the object becomes a photo
            if not item["foto"]:
                for _ in range(3):
                    f = sumber_foto.cari(o, dest / f"foto{i}.jpg", used, urutan=("met", "smithsonian", "nasa", "openverse"), log=log)
                    got = (f[0], *_size(f[0]), f[1]) if f else None
                    if not got and key:
                        p = pixabay_photo(o, dest / f"foto{i}.jpg", key, used, log)
                        got = (p, *_size(p), "Pixabay") if p else None
                    if not got or cocok_gambar(got[0], sc, o, "foto", log) is not False:
                        break
                    got = None
                if got:
                    item["foto"] = {"src": f"work/{got[0].name}", "w": got[1], "h": got[2]}
                    if got[3]:
                        credits.append(got[3])
            o = ""
        if o:
            cadangan = None  # a fitting photo whose cut-out failed: can still be shown framed
            for _ in range(3):  # try up to 3 candidates: must fit the scene and cut out cleanly
                cari = used | blok  # the search skips old bad/recent stickers; only new finds go back into used
                raw = pixabay_photo(o, dest / f"objek{i}_raw.jpg", key, cari, log) if key else None
                credit = "Pixabay"
                if not raw:
                    f = sumber_foto.cari(o, dest / f"objek{i}_raw.jpg", cari,
                                         urutan=("met", "smithsonian", "nasa", "openverse", "pexels"), log=log)
                    raw, credit = (f[0], f[1]) if f else (None, "")
                baru = cari - used - blok
                used |= baru
                baru = [k for k in baru if "pixabay.com/get/" not in k]  # stable key(s) of this picture, kept across videos
                if not raw:
                    break
                if not _bisa_dibuka(raw):  # download cut off (connection reset): try the next candidate
                    log(f"  objek '{o}': file gambar rusak, coba kandidat lain")
                    continue
                cek_objek = cocok_gambar(raw, sc, o, "objek", log)
                if cek_objek is False:
                    continue
                try:
                    wh = cutout_sticker(raw, dest / f"objek{i}.png", log)
                except Exception as e:  # noqa: BLE001
                    log(f"  objek '{o}': gagal dipotong ({e})")
                    continue
                if not wh:
                    stiker_riwayat.catat(baru, "ditolak")  # the cut-out fails the same way every time
                cek = cocok_gambar(dest / f"objek{i}.png", sc, o, "stiker", log) if wh else None
                if wh and cek is False:
                    stiker_riwayat.catat(baru, "ditolak")  # broken sticker: never try this picture again
                    wh = None  # try the next candidate
                elif wh and cek is None:
                    # Gemini busy or out of quota: an unchecked automatic sticker is not used (a wrongly cut red
                    # hourglass and a VW van for "red rock" slipped through this way on 22 Des). No more tries:
                    # the next candidates could not be checked either.
                    log(f"  stiker '{o}' tidak bisa dicek Gemini (sibuk/kuota habis): adegan {i + 1} tanpa stiker")
                    if cek_objek and not cadangan:
                        cadangan = (Path(shutil.copy(raw, dest / f"objek{i}_bingkai.jpg")), credit)
                    break
                if wh:
                    # kunci: lets stage 2 remember this picture as bad when ojan drops or replaces the sticker
                    item["objek"] = {"src": f"work/objek{i}.png", "w": wh[0], "h": wh[1], "kunci": baru}
                    stiker_riwayat.catat(baru, "dipakai")
                    if credit:
                        credits.append(credit)
                    break
                if not cadangan and cek_objek is not None:  # only a photo Gemini really saw fits the scene
                    cadangan = (Path(shutil.copy(raw, dest / f"objek{i}_bingkai.jpg")), credit)
            if not item["objek"] and not item["foto"] and cadangan:  # textures (soil, waves) can't be cut out: framed photo
                item["foto"] = {"src": f"work/{cadangan[0].name}", "w": _size(cadangan[0])[0], "h": _size(cadangan[0])[1]}
                log("  -> dipakai sebagai foto berbingkai")
                if cadangan[1]:
                    credits.append(cadangan[1])
        if not item["foto"] and not item["objek"] and not item["kartu"] and make_image and n_ai < max_ai:
            subj = o or q or sc.get("kata_kunci") or script["judul"]
            raw = dest / f"ai{i}.jpg"
            n_ai += 1
            try:
                make_image(subj, STYLE_AI, raw)
                wh = cutout_sticker(raw, dest / f"ai{i}.png", log) if stiker else None
                if wh:
                    item["objek"] = {"src": f"work/ai{i}.png", "w": wh[0], "h": wh[1]}
                else:
                    item["foto"] = {"src": f"work/{raw.name}", "w": _size(raw)[0], "h": _size(raw)[1]}
            except Exception as e:  # noqa: BLE001
                log(f"  gambar AI adegan {i + 1} gagal: {e}")
        log(f"  adegan {i + 1}: foto={'ilustrasi' if item['ilustrasi'] else 'ya' if item['foto'] else 'kartu nama' if item['kartu'] else '-'} objek={'ya' if item['objek'] else '-'}")
        out.append(item)
        time.sleep(0.3)
    if objek_kata:  # ojan 1 Jan: objects for the words the narration names, in a row under the photo (Kolase.tsx Rak)
        from . import objek_kata as ok

        try:
            ok.isi(script, log)
            for item, lst in zip(out, ok.ambil(script, dest, log)):
                item["objekKata"] = lst
        except Exception as e:  # noqa: BLE001
            log(f"objek kata dilewati: {e}")
    if _CEK["habis"]:
        cek_foto.append("Gemini sedang sibuk, sebagian gambar tidak sempat dicek: periksa sendiri sebelum ✅")
    return out, list(dict.fromkeys(credits))


def _size(p):
    from PIL import Image

    with Image.open(p) as im:
        return im.size


def scene_fields(sc, asset, idx, n, tunggu=False):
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
        "kartu": asset.get("kartu"),
        "ilustrasi": bool(asset.get("ilustrasi")),
        # grey "waiting for Gemini" tiles only in the layout preview (tunggu), never in a rendered video
        "objekKata": [o for o in asset.get("objekKata") or [] if isinstance(o, dict) and (o.get("gambar") or o.get("emoji"))
                      and (tunggu or not o.get("gemini"))][:3],
    }
