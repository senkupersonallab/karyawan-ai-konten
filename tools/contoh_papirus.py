"""Sample props for preview stills: number card, map and scribble vs the subtitles (branch papirus-rapi only; not for main).
Usage: python tools/contoh_papirus.py motion/public/work props.json frames.txt"""
import json
import sys
from pathlib import Path

from PIL import Image

out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
src = Path("assets/full-motion/gambar/pulau-christmas")
foto = []
for j, (f, box) in enumerate([("adegan1.jpg", (0, 400, 1125, 1400)), ("adegan5.jpg", (0, 600, 1125, 1350))]):
    im = Image.open(src / f).crop(box)
    im.save(out / f"f{j}.jpg")
    foto.append({"src": f"work/f{j}.jpg", "w": im.width, "h": im.height})
ob = Image.open("assets/full-motion/gedung/gedung_1.png")
ob.save(out / "o.png")
obj = {"src": "work/o.png", "w": ob.width, "h": ob.height}
mesir = {"nama": "Mesir", "lat": 26.82, "lon": 30.8}
teb = {"nama": "Tebtunis, Mesir", "lat": 29.11, "lon": 30.82}
adegan = [  # like scenes 3, 8 and 9 of the papyrus video
    (dict(foto=foto[0], label="3200 SM · MESIR", angka="±5.000 tahun", lokasi=mesir),
     "Sejak 5000 tahun lalu juru tulis Mesir sudah meracik tinta hitam dan merah untuk mencatat"),
    (dict(objek=obj, judul="Temuan Timbal", label="2020 · TEBTUNIS", angka="2020 · PNAS", lokasi=teb, lingkari="objek", gerak="denyut"),
     "Penelitian 2020 bahkan menemukan jejak timbal yang membantu tinta lebih cepat kering saat ditulis"),
    (dict(foto=foto[1], objek=obj, judul="Iklim Kering", label="MESIR · GURUN", angka="3.000 tahun", coretan="AWET!"),
     "Ditambah iklim gurun yang kering getah pengikatnya tak larut 3000 tahun lebih"),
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
    frames += [start + round(d * 30 * 0.8)]  # after the camera push-in, the tightest framing
    t += d
props = {"title": "Tinta Papirus Mesir Kuno", "handle": "@taudikit.aja", "audio": "work/voice.wav", "music": None,
         "musicVolume": 0.1, "amp": [0.3 if (k // 4) % 2 else 0.0 for k in range(int(t * 30) + 5)], "scenes": scenes,
         "words": words, "duration": round(t, 3), "varian": 7, "titleSecs": 2.2, "tanpaCta": True, "dikiHidup": True, "latar": "sepia"}
Path(sys.argv[2]).write_text(json.dumps(props, ensure_ascii=False))
Path(sys.argv[3]).write_text(" ".join(map(str, frames)))
