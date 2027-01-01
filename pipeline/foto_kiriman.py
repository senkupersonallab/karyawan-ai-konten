"""Images ojan sends to the Telegram bot with caption "adegan N" (e.g. made in Gemini), and short video clips with the
same caption (stored with "jenis": "video"; ojan 21 Des). The Cloudflare worker stores their Telegram file_id in
data/foto-adegan.json; a /naskah video uses them for those scenes. A clip becomes a silent loop (kirimanN.mp4) played
inside the photo frame, like a stock clip, with a poster frame (kirimanN.jpg) as the still."""
import datetime as dt
import json
from pathlib import Path

import requests
from PIL import Image

from .common import ROOT, env, tg

FILE = ROOT / "data" / "foto-adegan.json"
TERPAKAI = Path("/tmp/foto-terpakai.json")


def muat(max_jam=48):
    """{scene index (0-based): file_id} for images sent in the last max_jam hours."""
    try:
        d = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return {}
    now = dt.datetime.now(dt.timezone.utc)
    out = {}
    for n, v in (d.get("adegan") or {}).items():
        try:
            t = dt.datetime.fromisoformat(v["waktu"].replace("Z", "+00:00"))
            if (now - t).total_seconds() <= max_jam * 3600:
                out[int(n) - 1] = v["file_id"]
        except (KeyError, ValueError, TypeError):
            continue
    return out


def muat_objek(max_jam=48):
    """{"<scene>.<k>": file_id} for narration-object pictures ojan sent ("🔎 OBJEK k ADEGAN n" replies, caption "objek n.k")."""
    try:
        d = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return {}
    now = dt.datetime.now(dt.timezone.utc)
    out = {}
    for key, v in (d.get("objek") or {}).items():
        try:
            t = dt.datetime.fromisoformat(v["waktu"].replace("Z", "+00:00"))
            if (now - t).total_seconds() <= max_jam * 3600:
                out[str(key)] = v["file_id"]
        except (KeyError, ValueError, TypeError):
            continue
    return out


def unduh_objek(ids, dest, log=print):
    """Download the object pictures: {"n.k": path}. Their file_ids join the used list, so the run clears them after."""
    token = env("TELEGRAM_BOT_TOKEN")
    got = {}
    for key, fid in sorted(ids.items()):
        p = dest / f"kiriman_objek{key.replace('.', '_')}.png"
        try:
            f = tg("getFile", file_id=fid)
            r = requests.get(f"https://api.telegram.org/file/bot{token}/{f['file_path']}", timeout=120)
            r.raise_for_status()
            Image.open(__import__("io").BytesIO(r.content)).convert("RGBA").save(p)
            got[key] = p
        except Exception as e:  # noqa: BLE001
            log(f"  gambar objek {key} gagal diunduh: {e}")
    if ids:
        try:
            lama = json.loads(TERPAKAI.read_text())
        except (OSError, ValueError):
            lama = []
        TERPAKAI.write_text(json.dumps(list(dict.fromkeys(lama + list(ids.values())))))
    return got


def _video_ids():
    """file_ids that ojan sent as a video clip."""
    try:
        d = json.loads(FILE.read_text())
    except (OSError, ValueError):
        return set()
    return {v.get("file_id") for v in (d.get("adegan") or {}).values() if isinstance(v, dict) and v.get("jenis") == "video"}


KLIP_DETIK = 15  # a scene is ~6-8 s; the loop is longer so it never runs out


def siapkan_klip(raw, p, log=print):
    """Sent clip -> silent 720-wide loop p.with_suffix('.mp4') + poster p (jpg). Returns True when it worked."""
    from .sumber_video import potong

    wh = potong(raw, p.with_suffix(".mp4"), p, secs=KLIP_DETIK)
    if not wh:
        raise RuntimeError("video tidak bisa dibaca")
    log(f"  klip kiriman {p.stem}: {wh[0]}x{wh[1]}")
    return True


def klip(path):
    """The moving clip that belongs to a downloaded scene picture, or None when it is a plain image."""
    k = Path(path).with_suffix(".mp4")
    return k if k.exists() else None


def unduh(ids, dest, log=print):
    """Download the images (and clips); returns {scene index: path} and remembers which file_ids were used.
    For a clip the path is its poster frame; klip(path) gives the clip itself."""
    token = env("TELEGRAM_BOT_TOKEN")
    video = _video_ids()
    got = {}
    for i, fid in sorted(ids.items()):
        try:
            p = dest / f"kiriman{i}.jpg"
            p.with_suffix(".mp4").unlink(missing_ok=True)
            for coba in range(3):  # Telegram downloads sometimes reset mid-way
                try:
                    f = tg("getFile", file_id=fid)
                    r = requests.get(f"https://api.telegram.org/file/bot{token}/{f['file_path']}", timeout=120)
                    r.raise_for_status()
                    if fid in video:
                        raw = dest / f"kiriman{i}_raw"
                        raw.write_bytes(r.content)
                        try:
                            siapkan_klip(raw, p, log)
                        finally:
                            raw.unlink(missing_ok=True)
                    else:
                        Image.open(__import__("io").BytesIO(r.content)).convert("RGB").save(p, quality=92)
                    break
                except Exception:  # noqa: BLE001
                    if coba == 2:
                        raise
                    __import__("time").sleep(3 * (coba + 1))
            got[i] = p
        except Exception as e:  # noqa: BLE001
            log(f"  gambar kiriman adegan {i + 1} gagal diunduh: {e}")
    TERPAKAI.write_text(json.dumps(list(ids.values())))
    return got


def latar_putih(path):
    """True when the image is an object on a plain white background (then it becomes a cut-out sticker).
    ojan 22 Des: a tall hourglass that touched the top and bottom edges was taken for a photo (only ~70% of the border
    was white) and replaced the scene's papyrus photo. Now two opposite sides that are nearly all white are enough."""
    im = Image.open(path)
    if im.mode in ("RGBA", "LA", "P"):  # transparent PNG: the see-through part counts as white
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        bg.alpha_composite(im)
        im = bg
    im = im.convert("RGB")
    im.thumbnail((200, 200))
    w, h = im.size
    b = max(2, int(min(w, h) * 0.05))
    putih = lambda px: sum(1 for p in px if min(p) > 228) / max(1, len(px))  # noqa: E731
    sisi = {
        "atas": putih([im.getpixel((x, y)) for x in range(w) for y in range(b)]),
        "bawah": putih([im.getpixel((x, y)) for x in range(w) for y in range(h - b, h)]),
        "kiri": putih([im.getpixel((x, y)) for x in range(b) for y in range(h)]),
        "kanan": putih([im.getpixel((x, y)) for x in range(w - b, w) for y in range(h)]),
    }
    semua = sum(sisi.values()) / 4
    if semua > 0.85:
        return True
    tegak = min(sisi["kiri"], sisi["kanan"]) > 0.9 and min(sisi["atas"], sisi["bawah"]) > 0.25  # tall object
    datar = min(sisi["atas"], sisi["bawah"]) > 0.9 and min(sisi["kiri"], sisi["kanan"]) > 0.25  # wide object
    return tegak or datar


def bersihkan(path=FILE):
    """Remove the entries used by this run (newer images sent meanwhile stay)."""
    try:
        used = set(json.loads(TERPAKAI.read_text()))
        d = json.loads(path.read_text())
    except (OSError, ValueError):
        return False
    d["adegan"] = {k: v for k, v in (d.get("adegan") or {}).items() if v.get("file_id") not in used}
    if "objek" in d:
        d["objek"] = {k: v for k, v in (d.get("objek") or {}).items() if v.get("file_id") not in used}
    path.write_text(json.dumps(d, indent=1) + "\n")
    return True


if __name__ == "__main__":
    print("bersih" if bersihkan() else "tidak ada")
