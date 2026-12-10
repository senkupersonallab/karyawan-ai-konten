"""Probe free photo sources (no AI, no posting)."""
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import sumber_foto  # noqa: E402

UA = sumber_foto.UA
for url, params in [
    ("https://api.openverse.org/v1/images/", {"q": "lighthouse", "license": "cc0,pdm,by,by-sa", "page_size": 5}),
    ("https://collectionapi.metmuseum.org/public/collection/v1/search", {"q": "sword", "hasImages": "true"}),
    ("https://collectionapi.metmuseum.org/public/collection/v1/objects/22270", {}),
    ("https://www.loc.gov/photos/", {"q": "lighthouse", "fo": "json", "c": 5}),
    ("https://images-api.nasa.gov/search", {"q": "volcano", "media_type": "image", "page_size": 3}),
]:
    try:
        r = requests.get(url, params=params, headers=UA, timeout=60)
        print("RAW", url.split("/")[2], r.status_code, r.headers.get("content-type"), r.text[:600].replace("\n", " "))
    except Exception as e:  # noqa: BLE001
        print("RAW", url, "ERR", e)
for name in ("openverse", "met", "nasa"):
    for c in list(sumber_foto.SUMBER[name]("lighthouse", print))[:4]:
        print("CAND", name, sumber_foto.cocok("lighthouse", c["text"]), c["url"][:90], c["text"][:100])
