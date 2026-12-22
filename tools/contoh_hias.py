"""Sample props for preview stills of the photo decorations (branch hias-foto only; not for main).
Usage: python tools/contoh_hias.py motion/public/work props.json frames.txt"""
import json
import sys
from pathlib import Path

from PIL import Image

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
src = Path("assets/full-motion/gambar/pulau-christmas")
crops = [("adegan1.jpg", (0, 500, 1125, 1250)), ("adegan2.jpg", (100, 300, 1025, 1230)), ("adegan5.jpg", (0, 600, 1125, 1350)),
         ("adegan6.jpg", (0, 550, 1125, 1300)), ("adegan8.jpg", (0, 600, 1125, 1350)), ("adegan3.jpg", (0, 500, 1125, 1250))]
pics = []
for j, (f, box) in enumerate(crops):
    im = Image.open(src / f).crop(box)
    im.save(out / f"f{j}.jpg")
    pics.append({"src": f"work/f{j}.jpg", "w": im.width, "h": im.height})
teks = "Pulau ini dihuni jutaan kepiting merah yang berjalan bersama menuju pantai setiap tahun untuk bertelur di laut lepas"
scenes, words, t, frames = [], [], 0.0, []
for i, pic in enumerate(pics):
    ws = teks.split()[:12]
    d = 5.0
    for k, w in enumerate(ws):
        s = t + 0.3 + k * 0.38
        words.append({"start": round(s, 3), "end": round(s + 0.34, 3), "text": w})
    scenes.append({"start": round(t, 3), "end": round(t + d, 3), "keyword": "", "emoji": [], "pose": "", "babak": 1 + i % 3,
                   "aksen": [], "foto": pic, "label": ["Pulau Christmas", "Migrasi", "Pantai", "Hutan", "Jalan raya", "Laut"][i]})
    start = round(t * 30) + (0 if i == 0 else 6)
    frames += [start + 30 + 26, start + 30 + 48]
    t += d
props = {"title": "Kenapa Pulau Ini Penuh Kepiting Merah?", "handle": "@taudikit.aja", "audio": "work/voice.wav", "music": None,
         "musicVolume": 0.1, "amp": [0.3 if (k // 4) % 2 else 0.0 for k in range(int(t * 30) + 5)], "scenes": scenes,
         "words": words, "duration": round(t, 3), "varian": 7, "titleSecs": 2.2, "tanpaCta": True, "dikiHidup": True, "latar": "laut"}
Path(sys.argv[2]).write_text(json.dumps(props, ensure_ascii=False))
Path(sys.argv[3]).write_text(" ".join(map(str, frames)))
