"""Free, licence-safe photo sources for the scrapbook (kolase) style.

Each source returns candidates {url, text, credit}. `cari()` tries the sources in order and downloads the first
candidate whose title/tags contain the query words and (for non-people queries) no people/model words.
Only public domain, CC0, CC BY and CC BY-SA images are used. Sources that need a missing key are skipped.
"""
import os
import re

import requests

UA = {"User-Agent": "TauDikitVideoBot/1.0 (https://github.com/senkupersonallab/karyawan-ai-konten; educational short videos) python-requests"}
PEOPLE = {"woman", "women", "girl", "girls", "man", "men", "boy", "model", "models", "sexy", "lingerie", "bikini", "fashion",
          "people", "person", "lady", "female", "male", "beauty", "erotic", "body", "pose", "portrait", "adult", "heels",
          "underwear", "swimsuit", "glamour", "hot", "kiss", "couple", "nude", "naked"}


def _stem(w):
    return w[:-1] if w.endswith("s") and len(w) > 3 else w


def _words(text):
    return {_stem(w) for w in re.split(r"\W+", (text or "").lower()) if w}


def cocok(query, text):
    """All words of a 1-2 word query (at least 2 of longer ones) must appear; no people words unless asked for."""
    want = {w for w in _words(query) if len(w) > 2}
    have = _words(text)
    if want and len(want & have) < min(len(want), 2):
        return False
    return bool(want & PEOPLE) or not (PEOPLE & have)


def _get(url, log, **kw):
    try:
        r = requests.get(url, timeout=25, headers={**UA, **kw.pop("headers", {})}, **kw)
        if not r.ok:
            log(f"  {url.split('/')[2]} HTTP {r.status_code}: {r.text[:150]}")
        return r.json() if r.ok else None
    except Exception as e:  # noqa: BLE001
        log(f"  {url.split('/')[2]} gagal: {e}")
        return None


def openverse(q, log):
    d = _get("https://api.openverse.org/v1/images/", log, params={
        "q": q, "license": "cc0,pdm,by,by-sa", "page_size": 20}) or {}
    for h in d.get("results", []):
        lic = (h.get("license") or "").lower()
        if lic not in ("cc0", "pdm", "by", "by-sa") or (h.get("width") or 900) < 400:
            continue
        credit = "" if lic in ("cc0", "pdm") else \
            f"{(h.get('creator') or 'Openverse')[:40]} (CC {lic.upper()} {h.get('license_version') or ''})".strip()
        yield {"url": h.get("url"), "text": f"{h.get('title')} " + " ".join(t.get("name", "") for t in h.get("tags") or []),
               "credit": credit}


def nasa(q, log):
    d = _get("https://images-api.nasa.gov/search", log, params={"q": q, "media_type": "image", "page_size": 20}) or {}
    for it in d.get("collection", {}).get("items", [])[:20]:
        meta = (it.get("data") or [{}])[0]
        href = ((it.get("links") or [{}])[0]).get("href", "")
        if not href:
            continue
        yield {"url": re.sub(r"~(thumb|small)\.", "~medium.", href), "fallback": href,
               "text": f"{meta.get('title')} " + " ".join(meta.get("keywords") or []), "credit": "NASA"}


def met(q, log):
    d = _get("https://collectionapi.metmuseum.org/public/collection/v1.1/search", log,
             params={"q": q, "hasImages": "true", "isPublicDomain": "true", "limit": 8, "offset": 0}) or {}
    ids = d.get("objectIDs") or [o.get("objectID") if isinstance(o, dict) else o for o in d.get("results") or d.get("objects") or []]
    if not ids:
        log(f"  met: format hasil tidak dikenal {str(d)[:200]}")
    for oid in [i for i in ids if i][:8]:
        o = _get(f"https://collectionapi.metmuseum.org/public/collection/v1/objects/{oid}", log) or {}
        if o.get("isPublicDomain") and o.get("primaryImageSmall"):
            yield {"url": o["primaryImageSmall"], "credit": "",
                   "text": f"{o.get('title')} {o.get('objectName')} " + " ".join(t.get("term", "") for t in o.get("tags") or [])}


def loc(q, log):
    d = _get("https://www.loc.gov/photos/", log, params={"q": q, "fo": "json", "c": 20}) or {}
    for r in d.get("results", []):
        rights = " ".join(r.get("rights_advisory") or []) if isinstance(r.get("rights_advisory"), list) \
            else str(r.get("rights_advisory") or r.get("rights") or "")
        if not re.search(r"no known restrictions|public domain", rights, re.I):
            continue
        imgs = [u for u in r.get("image_url") or [] if u.split("#")[0].lower().endswith((".jpg", ".jpeg"))]
        if imgs:
            yield {"url": imgs[-1].split("#")[0], "credit": "",
                   "text": f"{r.get('title')} " + " ".join(r.get("subject") or [])}


def smithsonian(q, log):
    key = (os.environ.get("SMITHSONIAN_API_KEY") or "").strip()
    if not key:
        return
    d = _get("https://api.si.edu/openaccess/api/v1.0/search", log, params={
        "q": f"{q} AND online_media_type:Images", "api_key": key, "rows": 20}) or {}
    for row in d.get("response", {}).get("rows", []):
        c = row.get("content", {})
        media = c.get("descriptiveNonRepeating", {}).get("online_media", {}).get("media", [])
        topics = " ".join(c.get("indexedStructured", {}).get("topic") or [])
        for m in media:
            if m.get("type") == "Images" and (m.get("usage") or {}).get("access") == "CC0" and m.get("content"):
                url = m["content"]
                if "ids.si.edu" in url and "max=" not in url:
                    url += "&max=1000"
                yield {"url": url, "text": f"{row.get('title')} {topics}", "credit": ""}
                break


def pexels(q, log):
    key = (os.environ.get("PEXELS_API_KEY") or "").strip()
    if not key:
        return
    d = _get("https://api.pexels.com/v1/search", log, params={"query": q, "per_page": 15},
             headers={"Authorization": key}) or {}
    for p in d.get("photos", []):
        yield {"url": p.get("src", {}).get("large"), "text": p.get("alt") or p.get("url", "").replace("-", " "),
               "credit": "Pexels"}


SUMBER = {"openverse": openverse, "nasa": nasa, "met": met, "loc": loc, "smithsonian": smithsonian, "pexels": pexels}


def _simpan_gambar(data, dest):
    """Save the download as a real JPEG (TIFF, WEBP, PNG... converted). False when Pillow cannot read it (SVG,
    HTML error page, broken file), so the caller tries the next candidate instead of crashing later."""
    import io

    from PIL import Image

    try:
        with Image.open(io.BytesIO(data)) as im:
            im.load()
            if im.width < 50 or im.height < 50:
                return False
            im.convert("RGB").save(dest, "JPEG", quality=92)
        return True
    except Exception:  # noqa: BLE001
        dest.unlink(missing_ok=True)
        return False


def cari(q, dest, used, urutan=("openverse", "met", "smithsonian", "nasa", "pexels", "loc"), log=print):
    """Download the first matching image into dest. Returns (dest, credit, source name) or None."""
    for name in urutan:
        try:
            for c in SUMBER[name](q, log) or ():
                if not c.get("url") or c["url"] in used or not cocok(q, c.get("text")):
                    continue
                for url in (c["url"], c.get("fallback")):
                    if not url:
                        continue
                    try:
                        img = requests.get(url, headers=UA, timeout=60)
                        ok = img.ok and img.headers.get("content-type", "").startswith("image/") and len(img.content) > 15000
                    except Exception as e:  # noqa: BLE001
                        ok = False
                        log(f"  unduh {url[:60]} gagal: {e}")
                    if ok and not _simpan_gambar(img.content, dest):
                        # 30 Des: an Openverse "World map" file (likely SVG) passed as image/* and crashed the
                        # Garis Batas Natuna video in _size(); unreadable files are now skipped like a failed download
                        ok = False
                        used.add(c["url"])
                        log(f"  foto {url[:60]} tidak bisa dibaca, dilewati")
                    if ok:
                        used.add(c["url"])
                        log(f"  foto '{q}' dari {name}")
                        return dest, c.get("credit") or "", name
        except Exception as e:  # noqa: BLE001
            log(f"  sumber {name} '{q}' error: {e}")
    return None
