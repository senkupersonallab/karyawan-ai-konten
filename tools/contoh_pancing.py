"""Sample props for preview stills of the plan teaser (branch judul-layar only; not for main).
Usage: python tools/contoh_subtitle.py motion/public/work props.json"""
import json
import sys
from pathlib import Path

from PIL import Image

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
src = Path("assets/full-motion/gambar/pulau-christmas")
Image.open(src / "adegan1.jpg").crop((0, 500, 1125, 1250)).save(out / "f1.jpg")
Image.open(src / "adegan2.jpg").crop((100, 200, 1025, 1430)).save(out / "f2.jpg")
Image.open(src / "adegan5.jpg").crop((0, 600, 1125, 1350)).save(out / "f3.jpg")
naskah = [
    ("Pulau ini dihuni jutaan kepiting merah setiap tahun!",
     dict(foto={"src": "work/f1.jpg", "w": 1125, "h": 750}, judul="Pulau Christmas", angka="50 juta", aksen=["kepiting merah"], stiker=["kepiting", "pulau"])),
    ("Mereka berjalan dari hutan menuju pantai untuk bertelur bersama-sama.",
     dict(foto={"src": "work/f2.jpg", "w": 925, "h": 1230}, label="Migrasi tahunan", aksen=["pantai"], stiker=["ombak", "kepiting"])),
    ("Jalan raya pun ditutup supaya kepiting bisa menyeberang dengan aman sampai ke laut.",
     dict(foto={"src": "work/f3.jpg", "w": 1125, "h": 750}, lokasi={"nama": "Pulau Christmas", "lat": -10.49, "lon": 105.62}, angka="2 minggu", aksen=["ditutup"], stiker=["mobil", "larangan"])),
]
scenes, words, t = [], [], 0.0
for i, (teks, ex) in enumerate(naskah):
    ws = teks.split()
    d = 0.42 * len(ws) + 1.0
    for k, w in enumerate(ws):
        s = t + 0.3 + k * 0.42
        words.append({"start": round(s, 3), "end": round(s + 0.38, 3), "text": w})
    sc = {"start": round(t, 3), "end": round(t + d, 3), "keyword": "", "emoji": [], "pose": "", "babak": 1 + i % 3, "aksen": []}
    sc.update(ex)
    scenes.append(sc)
    t += d
props = {"title": "Supermoon Terdekat 2026", "pancing": "356 Ribu Km", "handle": "@taudikit.aja", "audio": "work/voice.wav", "music": None,
         "musicVolume": 0.1, "amp": [0.3 if (k // 4) % 2 else 0.0 for k in range(int(t * 30) + 5)], "scenes": scenes,
         "words": words, "duration": round(t, 3), "varian": 7, "titleSecs": 2.2, "tanpaCta": True, "dikiHidup": True,
         "latar": "laut"}
Path(sys.argv[2]).write_text(json.dumps(props, ensure_ascii=False))
