"""TEMP (remove before merge): photo preview of a long-video scene with a Google Flow clip vs. a still Gemini picture."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from pipeline import flat, panjang  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PUB = ROOT / "motion" / "public" / "work"
OUT = Path(sys.argv[1])
PUB.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
src = ROOT / "uji-klip"
shutil.copy(src / "diam.jpg", PUB / "g02.jpg")
flat.poster_klip(src / "flow-uji.mp4", PUB / "g01.jpg")
kal = ("Pada tahun 1006 Merapi meletus hebat dan abunya menutup lembah Kedu . "
       "Rakyat kehilangan sawah dan rumah mereka dalam waktu singkat . "
       "Sementara itu di puncak Borobudur arca Buddha tetap duduk tenang di dalam stupa berlubang .").split()
words, t = [], 0.4
for w in kal:
    if w == ".":
        t += 0.5
        continue
    words.append({"start": round(t, 2), "end": round(t + 0.36, 2), "text": w})
    t += 0.42
scenes = [
    {"start": 0, "end": 12.0, "jenis": "gambar", "gambar": "work/g01.jpg", "judul": "Merapi meletus hebat", "efek": "abu", "gerak": "masuk",
     "klip_asal": "flow-uji.mp4"},
    {"start": 12.0, "end": 18.5, "jenis": "gambar", "gambar": "work/g02.jpg", "judul": "Arca tetap tenang", "efek": "debu", "gerak": "kanan"},
]
flat.pasang_klip(scenes, src, PUB)
pr = {"words": words, "scenes": scenes, "bab": [{"no": 1, "nama": "Letusan 1006", "start": 0, "end": 18.5}], "duration": 19.3,
      "candi": "borobudur", "suasana": "lukis", "episode": 4}
(OUT / "props.json").write_text(json.dumps(pr, ensure_ascii=False))
waktu = [0.5, 4.0, 8.0, 11.5, 15.0]
subprocess.run(["node", "still-flat-panjang.mjs", str(OUT / "props.json"), str(OUT / "still"), *map(str, waktu)], cwd=ROOT / "motion", check=True)
stills = [OUT / "still" / f"still-{i + 1:02d}.png" for i in range(len(waktu))]
ket = ["klip 0:00,5 · bergerak", "klip 0:04 · bergerak", "klip 0:08 · diperlambat 0,7x", "klip 0:11,5 · frame terakhir",
       "adegan gambar biasa (pembanding)"]
panjang.lembar(stills, ket, OUT / "pratinjau-klip.jpg", kolom=2)
for i, p in enumerate(stills):
    shutil.copy(p, OUT / f"adegan-{i + 1}.png")
print("ok")
