"""Memory of the automatic stickers (cut-out objects) across videos (ojan 22 Des: a badly cropped red hourglass from
Pixabay kept coming back, because the same search always gives the same top picture and the Gemini check was skipped
when Gemini was busy).

data/stiker-riwayat.json = {"ditolak": {key: "YYYY-MM-DD"}, "dipakai": {key: "YYYY-MM-DD"}}
- ditolak: the picture made a bad sticker (Gemini said broken, or the cut-out failed): never try it again.
- dipakai: used as a sticker recently: skipped for DIPAKAI_HARI days so the same sticker doesn't show every video.
A key is stable across runs: "pixabay:<id>" (Pixabay's download links change daily) or the source's image URL.

The run keeps its changes in /tmp/stiker-riwayat.json; the workflow merges that into the latest main
(python -m pipeline.stiker_riwayat) and commits it."""
import datetime as dt
import json
import sys
from pathlib import Path

from .common import ROOT

FILE = ROOT / "data" / "stiker-riwayat.json"
TMP = Path("/tmp/stiker-riwayat.json")
DIPAKAI_HARI = 21
SIMPAN_HARI = {"ditolak": 365, "dipakai": 60}


def _baca(path):
    try:
        d = json.loads(Path(path).read_text())
    except (OSError, ValueError):
        d = {}
    return {k: dict(d.get(k) or {}) for k in ("ditolak", "dipakai")}


def _hari_ini():
    return dt.date.today().isoformat()


_DATA = None


def _data():
    global _DATA
    if _DATA is None:
        _DATA = _baca(FILE)
    return _DATA


def blokir():
    """Keys not to use as a sticker now: bad ones, and the ones used in the last DIPAKAI_HARI days."""
    d = _data()
    batas = (dt.date.today() - dt.timedelta(days=DIPAKAI_HARI)).isoformat()
    return set(d["ditolak"]) | {k for k, t in d["dipakai"].items() if t >= batas}


def catat(keys, jenis):
    """jenis: "ditolak" or "dipakai". Remembered in the data file and in the /tmp copy for the workflow."""
    keys = [k for k in keys if k]
    if not keys:
        return
    d = _data()
    for k in keys:
        d[jenis][k] = _hari_ini()
    try:
        FILE.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
        TMP.write_text(json.dumps(d, indent=1, sort_keys=True) + "\n")
    except OSError:
        pass


def gabung(src, dst):
    """Merge src into dst (newer date wins) and drop old entries."""
    a, b = _baca(src), _baca(dst)
    for jenis, hari in SIMPAN_HARI.items():
        for k, t in a[jenis].items():
            if t > b[jenis].get(k, ""):
                b[jenis][k] = t
        batas = (dt.date.today() - dt.timedelta(days=hari)).isoformat()
        b[jenis] = {k: t for k, t in b[jenis].items() if t >= batas}
    Path(dst).write_text(json.dumps(b, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    gabung(sys.argv[1] if len(sys.argv) > 1 else TMP, sys.argv[2] if len(sys.argv) > 2 else FILE)
