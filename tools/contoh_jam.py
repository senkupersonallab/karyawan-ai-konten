"""Sample props for preview stills: photo + cut-out object side piece (branch jam-pasir-kecil only; not for main).
Usage: python tools/contoh_jam.py motion/public/work props.json frames.txt"""
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
src = Path("assets/full-motion/gambar/pulau-christmas")
shutil.copy("tools/contoh-jam/jam.png", out / "jam.png")
jam = Image.open(out / "jam.png")
obj = {"src": "work/jam.png", "w": jam.width, "h": jam.height}
fotos = []
m = Image.open("tools/contoh-jam/myra.jpg"); m.save(out / "f0.jpg")
fotos.append({"src": "work/f0.jpg", "w": m.width, "h": m.height})
for j, (f, box) in enumerate([("adegan1.jpg", (0, 500, 1125, 1250)), ("adegan5.jpg", (100, 300, 1000, 1500))], 1):
    im = Image.open(src / f).crop(box)
    im.save(out / f"f{j}.jpg")
    fotos.append({"src": f"work/f{j}.jpg", "w": im.width, "h": im.height})
adegan = [
    (dict(foto=fotos[0], objek=obj, label="ABAD KE-11 · MYRA", gerak="putar"),
     "Di abad ke-11 kota Myra jatuh ke tangan penguasa baru dan makamnya terancam"),
    (dict(foto=fotos[1], objek=obj, label="1087 · BARI", angka="1087", gerak="putar"),
     "Tahun 1087 para pelaut membawa tulang sang uskup ke kota Bari di Italia"),
    (dict(foto=fotos[2], objek=obj, label="FOTO TINGGI", gerak="putar"),
     "Kalau fotonya tinggi jam pasirnya tetap kecil dan tidak menutupi tulisan di bawah"),
]
scenes, words, t, frames = [], [], 0.0, []
for i, (sc, teks) in enumerate(adegan):
    d = 6.0
    ws = teks.split()
    for k, w in enumerate(ws):
        s = t + 0.3 + k * (d - 0.6) / len(ws)
        words.append({"start": round(s, 3), "end": round(s + 0.3, 3), "text": w})
    scenes.append({"start": round(t, 3), "end": round(t + d, 3), "keyword": "", "emoji": [], "pose": "", "babak": 1 + i % 3,
                   "aksen": [], **sc})
    start = round(t * 30) + (0 if i == 0 else 6)
    frames += [start + round(d * 30 * 0.35), start + round(d * 30 * 0.8)]  # before and after the camera push-in
    t += d
props = {"title": "Asal-Usul Sinterklas", "handle": "@taudikit.aja", "audio": "work/voice.wav", "music": None,
         "musicVolume": 0.1, "amp": [0.3 if (k // 4) % 2 else 0.0 for k in range(int(t * 30) + 5)], "scenes": scenes,
         "words": words, "duration": round(t, 3), "varian": 7, "titleSecs": 2.2, "tanpaCta": True, "dikiHidup": True, "latar": "sepia"}
Path(sys.argv[2]).write_text(json.dumps(props, ensure_ascii=False))
Path(sys.argv[3]).write_text(" ".join(map(str, frames)))
