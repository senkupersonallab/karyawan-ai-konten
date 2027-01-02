"""ojan's own stock clips (ojan 1 Jan 2027: "hampir semua adegan pantai dan ombak di adegan 10 sama semua ... sya lg buat
video buat stock biar tdk pake itu terus, jd bsa ganti2").

ojan sends a short video to the Telegram bot with caption "stok ombak pantai". The Cloudflare worker keeps its Telegram
file_id in data/stok-video.json:
    {"stok": {"ombak-pantai": {"nama": "ombak pantai", "video": [{"file_id": "...", "waktu": "..."}, ...]}}}
Clips ojan sends in the Claude chat instead are committed to assets/stok/<id>/ and listed as {"path": "assets/stok/..."}.
One name holds up to 10 clips. They are never used up: each video takes the clip of that name that rested longest
(stiker_riwayat "dipakai", key "stok:<file_id>"), so the clips take turns.

kolase.build_assets asks pasangkan() which scenes' "video" words (English, e.g. "ocean waves") show the same thing as a
saved stock name, and uses ambil() before searching Pixabay. Matching as for ojan's stickers: plain words first, then one
Gemini question (Indonesian name vs English clip words)."""
import json
import random

from .common import ROOT

FILE = ROOT / "data" / "stok-video.json"

PASANGKAN = """A short video plays a moving stock clip inside the photo frame of some scenes. The creator saved their own clips.
Scene clip words (English): {objek}
Saved clips (names in Indonesian, may be English): {stiker}
For each scene, say which saved clip shows the SAME kind of moving scene, so it can be used instead of a stock clip.
Only a real match: "ocean waves" / "waves on the beach" / "sea waves" = "ombak pantai", but "river" or "rain" is NOT
"ombak pantai". A different subject or a much broader category is not a match. When unsure, answer null.
Answer JSON: {{"<scene number>": "<clip id or null>", ...}}"""


def muat(path=FILE):
    """{id: {"nama", "video": [file_id, ...]}} for every saved name that has a clip."""
    try:
        d = json.loads(path.read_text())
    except (OSError, ValueError):
        return {}
    out = {}
    for k, v in (d.get("stok") or {}).items():
        if not isinstance(v, dict):
            continue
        # a clip sent to the Telegram bot has a file_id; a clip ojan sent in the Claude chat is kept in the repo
        # (assets/stok/...) and listed with "path" (ojan 1 Jan: "sya kirim lewat sini saja biar tdk ribet")
        ids = [x.get("file_id") or f"path:{x['path']}" for x in v.get("video") or []
               if isinstance(x, dict) and (x.get("file_id") or x.get("path"))]
        if ids:
            out[k] = {"nama": v.get("nama") or k.replace("-", " "), "video": ids}
    return out


def pasangkan(kata, stok, log=print, tanya_gemini=None):
    """kata: {scene index: English clip words}. Returns {scene index: stock id}."""
    from . import stiker_milik

    return stiker_milik.pasangkan(kata, stok, log, tanya_gemini, prompt=PASANGKAN, apa="video stok milikmu")


def urutan(ids, dipakai):
    """The clips in the order to try: never or longest ago used first (ties in random order)."""
    ids = list(ids)
    random.shuffle(ids)
    return sorted(ids, key=lambda f: dipakai.get(f"stok:{f}", ""))


def ambil(k, v, dest, name, dipakai, log=print, unduh=None, potong=None, sudah=(), cek=None):
    """Download and prepare the next clip of stock `k` (not one already used in this video, `sudah`).
    Returns {"klip", "poster", "w", "h", "credit", "sumber", "kunci"} or None."""
    from . import stiker_milik, sumber_video

    unduh = unduh or stiker_milik._unduh_tg
    potong = potong or sumber_video.potong
    for fid in [f for f in urutan(v["video"], dipakai) if f"stok:{f}" not in sudah][:3]:
        raw = dest / f"{name}_raw.mp4"
        try:
            raw.write_bytes((ROOT / fid[5:]).read_bytes() if fid.startswith("path:") else unduh(fid))
        except Exception as e:  # noqa: BLE001
            log(f"  video stok '{v['nama']}' tidak bisa diunduh: {str(e)[:120]}")
            continue
        wh = potong(raw, dest / f"{name}.mp4", dest / f"{name}.jpg")
        raw.unlink(missing_ok=True)
        if wh and cek and cek(dest / f"{name}.mp4", dest / f"{name}.jpg") is False:
            continue  # checked by Gemini: this clip does not fit the sentence (the next one of this stock is tried)
        if wh:
            log(f"  klip dari video stok milikmu '{v['nama']}'")
            return {"klip": f"{name}.mp4", "poster": f"{name}.jpg", "w": wh[0], "h": wh[1], "credit": "",
                    "sumber": "stok", "kunci": f"stok:{fid}"}
    return None
