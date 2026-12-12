"""Images ojan sends to the Telegram bot with caption "adegan N" (e.g. made in Gemini).
The Cloudflare worker stores their Telegram file_id in data/foto-adegan.json; a /naskah video uses them for those scenes."""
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


def unduh(ids, dest, log=print):
    """Download the images; returns {scene index: path} and remembers which file_ids were used."""
    token = env("TELEGRAM_BOT_TOKEN")
    got = {}
    for i, fid in sorted(ids.items()):
        try:
            p = dest / f"kiriman{i}.jpg"
            for coba in range(3):  # Telegram downloads sometimes reset mid-way
                try:
                    f = tg("getFile", file_id=fid)
                    r = requests.get(f"https://api.telegram.org/file/bot{token}/{f['file_path']}", timeout=120)
                    r.raise_for_status()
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
    """True when the image is an object on a plain white background (then it becomes a cut-out sticker)."""
    im = Image.open(path).convert("RGB")
    im.thumbnail((200, 200))
    w, h = im.size
    b = max(2, int(min(w, h) * 0.05))
    px = [im.getpixel((x, y)) for x in range(w) for y in range(h) if x < b or y < b or x >= w - b or y >= h - b]
    putih = sum(1 for p in px if min(p) > 228)
    return putih / max(1, len(px)) > 0.85


def bersihkan(path=FILE):
    """Remove the entries used by this run (newer images sent meanwhile stay)."""
    try:
        used = set(json.loads(TERPAKAI.read_text()))
        d = json.loads(path.read_text())
    except (OSError, ValueError):
        return False
    d["adegan"] = {k: v for k, v in (d.get("adegan") or {}).items() if v.get("file_id") not in used}
    path.write_text(json.dumps(d, indent=1) + "\n")
    return True


if __name__ == "__main__":
    print("bersih" if bersihkan() else "tidak ada")
