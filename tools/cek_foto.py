"""Probe free photo sources (no AI, no posting)."""
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import sumber_foto  # noqa: E402

UA = sumber_foto.UA
out = Path("/tmp/cekfoto"); out.mkdir(exist_ok=True)
for q in ():
    for name in sumber_foto.SUMBER:
        r = sumber_foto.cari(q, out / f"{name}_{q.replace(' ', '_')}.jpg", set(), urutan=(name,), log=print)
        print(f"HASIL {q:18} {name:12} {'OK ' + str(r[0].stat().st_size // 1024) + 'KB credit=' + repr(r[1]) if r else '-'}")

from pipeline.kolase import tokoh_photo  # noqa: E402
for t in ({"nama": "Gatot Taroenamihardjo"}, {"nama": "Soekarno"}, {"nama": "Nikola Tesla"}, {"nama": "Mohammad Hatta"},
          {"nama": "Budi"}, {"nama": "Ki Hajar Dewantara"}, {"nama": "Kartini"}, {"nama": "Raden Saleh", "wikidata": "Q1374217"}):
    import time; time.sleep(1)
    r = tokoh_photo(t, out / "tokoh.jpg", set(), log=print)
    print("TOKOH", t, "->", (r[4], r[3]) if r else "kartu nama")
