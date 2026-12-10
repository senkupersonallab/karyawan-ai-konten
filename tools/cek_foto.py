"""Probe free photo sources (no AI, no posting)."""
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import sumber_foto  # noqa: E402

UA = sumber_foto.UA
out = Path("/tmp/cekfoto"); out.mkdir(exist_ok=True)
for url, params in [("https://collectionapi.metmuseum.org/public/collection/v1.1/search", {"q": "sword", "hasImages": "true", "limit": 3})]:
    r = requests.get(url, params=params, headers=UA, timeout=60)
    print("RAW", r.status_code, r.text[:500])
r = requests.get("https://www.loc.gov/photos/", params={"q": "lighthouse", "fo": "json", "c": 3}, headers=UA, timeout=60).json()
for it in r.get("results", [])[:3]:
    print("LOC", {k: it.get(k) for k in ("title", "rights_advisory", "rights", "access_restricted", "image_url")})
for q in ("sword", "moon landing", "ancient coin", "lighthouse", "volcano", "steam locomotive"):
    for name in sumber_foto.SUMBER:
        r = sumber_foto.cari(q, out / f"{name}_{q.replace(' ', '_')}.jpg", set(), urutan=(name,), log=print)
        print(f"HASIL {q:18} {name:12} {'OK ' + str(r[0].stat().st_size // 1024) + 'KB credit=' + repr(r[1]) if r else '-'}")
