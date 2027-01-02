"""Free, licence-safe short video clips for the scrapbook (kolase) style.

Sources: Pixabay Video (PIXABAY_API_KEY, Pixabay licence), NASA Image & Video Library (public domain),
Wikimedia Commons video (PD / CC0 / CC BY / CC BY-SA, credited), Pexels (only if PEXELS_API_KEY).
A clip is accepted only when its title/tags contain the query words and (for non-people queries) no people words.
The clip is cut to a silent 12 s 720p loop + a poster frame (used for covers and as a still fallback).
"""
import os
import re
import subprocess

import requests

from .sumber_foto import UA, cocok

OK_LICENSE = re.compile(r"^(public domain|pd|cc0|cc[ -]by(-sa)?( [\d.]+)?)", re.I)


def _clean(html):
    return re.sub(r"<[^>]+>", "", html or "").strip()


def pixabay(q, log):
    key = (os.environ.get("PIXABAY_API_KEY") or "").strip()
    if not key:
        return
    r = requests.get("https://pixabay.com/api/videos/", timeout=30, params={
        "key": key, "q": q[:90], "per_page": 20, "safesearch": "true", "video_type": "film", "order": "popular"})
    for h in (r.json().get("hits", []) if r.ok else []):
        v = h.get("videos", {})
        url = (v.get("small") or v.get("medium") or v.get("tiny") or {}).get("url")
        if url and h.get("duration", 0) >= 5:  # kunci: Pixabay's download links change, the clip id does not
            yield {"url": url, "text": h.get("tags", ""), "credit": "Pixabay", "kunci": f"pixabay-video:{h.get('id')}"}


def nasa(q, log):
    r = requests.get("https://images-api.nasa.gov/search", params={"q": q, "media_type": "video", "page_size": 15},
                     headers=UA, timeout=30)
    for it in (r.json().get("collection", {}).get("items", []) if r.ok else [])[:10]:
        meta = (it.get("data") or [{}])[0]
        text = f"{meta.get('title')} " + " ".join(meta.get("keywords") or [])
        if not cocok(q, text):
            continue
        try:
            files = requests.get(it["href"], headers=UA, timeout=30).json()
        except Exception:  # noqa: BLE001
            continue
        mp4 = [u for u in files if u.endswith(".mp4")]
        pick = next((u for k in ("~medium", "~preview", "~mobile", "~small") for u in mp4 if k in u), None)
        if pick:
            yield {"url": pick.replace("http://", "https://"), "text": text, "credit": "NASA"}


def commons(q, log):
    r = requests.get("https://commons.wikimedia.org/w/api.php", headers=UA, timeout=30, params={
        "action": "query", "format": "json", "generator": "search", "gsrnamespace": 6, "gsrlimit": 12,
        "gsrsearch": f"{q} filetype:video", "prop": "imageinfo", "iiprop": "url|size|mime|extmetadata"})
    pages = sorted((r.json().get("query", {}).get("pages", {}) if r.ok else {}).values(), key=lambda p: p.get("index", 99))
    for p in pages:
        ii = (p.get("imageinfo") or [{}])[0]
        meta = ii.get("extmetadata") or {}
        lic = _clean(meta.get("LicenseShortName", {}).get("value"))
        if not OK_LICENSE.match(lic) or ii.get("size", 0) > 60e6 or not ii.get("url"):
            continue
        artist = _clean(meta.get("Artist", {}).get("value"))[:40]
        credit = "" if lic.lower().startswith(("public domain", "pd", "cc0")) else f"{artist or 'Wikimedia'} ({lic})"
        yield {"url": ii["url"], "text": f"{p.get('title', '')} {_clean(meta.get('ImageDescription', {}).get('value'))[:200]}",
               "credit": credit}


def pexels(q, log):
    key = (os.environ.get("PEXELS_API_KEY") or "").strip()
    if not key:
        return
    r = requests.get("https://api.pexels.com/videos/search", params={"query": q, "per_page": 10, "size": "medium"},
                     headers={"Authorization": key}, timeout=30)
    for v in (r.json().get("videos", []) if r.ok else []):
        f = sorted([x for x in v.get("video_files", []) if (x.get("width") or 0) <= 1280 and x.get("link")],
                   key=lambda x: -(x.get("width") or 0))
        if f:
            yield {"url": f[0]["link"], "text": v.get("url", "").replace("-", " "), "credit": "Pexels"}


SUMBER = {"pixabay": pixabay, "nasa": nasa, "commons": commons, "pexels": pexels}


def potong(src, dest, poster, secs=12):
    """Silent 720-wide H.264 loop of `secs` seconds + a poster frame. Returns (w, h) or None."""
    try:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-stream_loop", "-1", "-i", str(src), "-t", str(secs), "-an",
                        "-vf", "scale='min(720,iw)':-2,fps=30", "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
                        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(dest)], check=True, timeout=300)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "1", "-i", str(dest), "-frames:v", "1", "-q:v", "3",
                        str(poster)], check=True, timeout=60)
        wh = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height",
                             "-of", "csv=p=0", str(dest)], capture_output=True, text=True).stdout.strip().split(",")
        return int(wh[0]), int(wh[1])
    except Exception as e:  # noqa: BLE001
        print(f"  klip gagal dipotong: {e}")
        return None


def cari(q, dest_dir, name, used, urutan=("pixabay", "nasa", "commons", "pexels"), log=print, blok=(), cek=None):
    """Find + prepare a clip. Returns {"klip", "poster", "w", "h", "credit", "sumber", "kunci"} or None.
    blok: clip keys used in recent videos (stiker_riwayat "dipakai"), skipped so the most popular clip for a word
    doesn't show in every video (ojan 1 Jan: the same beach and waves clip in almost every video).
    cek: optional check(klip_path, poster_path) -> False when the clip does not fit the scene (ojan 2 Jan: a Canadian
    lake clip showed while the narration named Danau Toba); a rejected clip is skipped and the next one tried."""
    lewat, ditolak = [], 0
    for src in urutan:
        try:
            for c in SUMBER[src](q, log) or ():
                if c["url"] in used or not cocok(q, c.get("text")):
                    continue
                if c.get("kunci", c["url"]) in blok:
                    lewat.append(c.get("kunci"))
                    continue
                raw = dest_dir / f"{name}_raw"
                try:
                    with requests.get(c["url"], headers=UA, timeout=120, stream=True) as r:
                        r.raise_for_status()
                        size = 0
                        with open(raw, "wb") as fh:
                            for chunk in r.iter_content(1 << 20):
                                size += len(chunk)
                                if size > 80e6:
                                    raise RuntimeError("klip terlalu besar")
                                fh.write(chunk)
                except Exception as e:  # noqa: BLE001
                    log(f"  unduh klip gagal: {e}")
                    continue
                wh = potong(raw, dest_dir / f"{name}.mp4", dest_dir / f"{name}.jpg")
                raw.unlink(missing_ok=True)
                if wh and cek and cek(dest_dir / f"{name}.mp4", dest_dir / f"{name}.jpg") is False:
                    ditolak += 1
                    used.add(c["url"])
                    (dest_dir / f"{name}.mp4").unlink(missing_ok=True)
                    (dest_dir / f"{name}.jpg").unlink(missing_ok=True)
                    if ditolak >= 3:  # three clips did not fit: the scene takes a photo instead
                        return None
                    continue
                if wh:
                    used.add(c["url"])
                    log(f"  klip '{q}' dari {src}" + (f" ({len(lewat)} klip yang baru dipakai dilewati)" if lewat else ""))
                    return {"klip": f"{name}.mp4", "poster": f"{name}.jpg", "w": wh[0], "h": wh[1],
                            "credit": c.get("credit") or "", "sumber": src, "kunci": c.get("kunci", c["url"])}
        except Exception as e:  # noqa: BLE001
            log(f"  sumber video {src} '{q}' error: {e}")
    return None
