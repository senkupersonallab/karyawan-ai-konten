"""SEMENTARA (26 Des): ganti paragraf penutup Borobudur (ajakan ke Ambarawa) dengan rekaman baru (ajakan ke Prambanan).
Bahan dari artifact tahap siapkan di out/panjang + motion/public/work. Adegan dan gambar Gemini sebelum paragraf itu tetap."""
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import flat, panjang  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
WORK, PUBLIC = panjang.WORK, panjang.PUBLIC
LAMA = "Video ini bagian pertama"
BARU = ("Video ini episode pertama dari seri sejarah Jawa Tengah. Tapi cerita Borobudur belum benar-benar selesai. Banyak sejarawan "
        "menduga, seorang putri dari keluarga pembangun candi ini menikah dengan pangeran Hindu. Dan sekitar empat puluh kilometer di "
        "tenggara Borobudur, berdiri candi raksasa yang lain: Prambanan. Di video berikutnya kita cari tahu, bagaimana candi Buddha "
        "dan candi Hindu terbesar di Jawa bisa berdiri berdekatan di zaman yang sama. Sampai ketemu di sana.")
clip = ROOT / "uji-panjang/penutup.wav"

pr = json.loads((WORK / "props.json").read_text())
naskah = json.loads((WORK / "naskah.json").read_text())
w = pr["words"]
kunci = [panjang._norm(x) for x in LAMA.split()]
idx = next(i for i in range(len(w) - 4, 0, -1) if [panjang._norm(w[i + k]["text"]) for k in range(4)] == kunci)
potong = w[idx]["start"] - 0.12
print("potong di", potong, "kata", idx, w[idx]["text"])

# audio: old voice up to the cut + 0.35 s pause + new clip (same 24 kHz mono)
suara = PUBLIC / "suara.wav"
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(suara), "-i", str(clip), "-filter_complex",
                f"[0:a]atrim=0:{potong:.3f},asetpts=N/SR/TB,aresample=24000[a];[1:a]aresample=24000,adelay=350|350[b];[a][b]concat=n=2:v=0:a=1,"
                "aformat=sample_rates=24000:channel_layouts=mono[o]", "-map", "[o]", str(WORK / "suara-baru.wav")], check=True)
shutil.move(str(WORK / "suara-baru.wav"), suara)

# timings of the new paragraph
mini = {"judul": naskah["judul"], "blok": [{"no": 11, "nama": "x", "teks": BARU}]}
wb, _, cocok, dur_clip = panjang.selaraskan(mini, str(clip))
geser = potong + 0.35
baru = [{"start": round(x["start"] + geser, 3), "end": round(x["end"] + geser, 3), "text": x["text"]} for x in wb]
pr["words"] = w[:idx] + baru
durasi = geser + dur_clip
print(f"cocok {cocok:.0%}, durasi baru {durasi:.1f}")

# scenes: keep everything before the cut, then 3 new scenes
sc = [s for s in pr["scenes"] if s["start"] < potong - 0.5]
sc[-1]["end"] = round(geser, 3)
def t_kata(teks):
    k = panjang._norm(teks)
    return next(x["start"] for x in baru if panjang._norm(x["text"]) == k)
t_pram = t_kata("Prambanan") - 3.2  # map starts at "empat puluh kilometer"
t_akhir = t_kata("Di")
contoh = dict(sc[-1])
dasar = {k: contoh.get(k) for k in ("blok",)}
sc.append({**dasar, "start": round(geser, 3), "end": round(t_pram, 3), "jenis": "teks", "kustom": "", "judul": "Seri Sejarah Jawa Tengah",
           "sorot": "Jawa Tengah", "label": "Episode 1", "angka": "", "seru": "", "latar": "candi_jauh", "pose": "sapa"})
sc.append({**dasar, "start": round(t_pram, 3), "end": round(t_akhir, 3), "jenis": "peta", "kustom": "", "judul": "Borobudur ke Prambanan",
           "sorot": "", "label": "± 40 km", "angka": "", "seru": "", "latar": "", "pose": "",
           "titik": [{"nama": "Borobudur", "lat": -7.6079, "lon": 110.2038}, {"nama": "Prambanan", "lat": -7.7520, "lon": 110.4915}],
           "panah": True, "peta_img": flat.peta_satelit(PUBLIC)})
sc.append({**dasar, "start": round(t_akhir, 3), "end": round(durasi, 3), "jenis": "teks", "kustom": "", "judul": "Berikutnya: Prambanan",
           "sorot": "Prambanan", "label": "", "angka": "", "seru": "", "latar": "tanya", "pose": "tunjuk"})
pr["scenes"] = sc
pr["bab"][-1]["end"] = round(durasi, 3)
pr["duration"] = round(durasi + 0.8, 3)
(WORK / "props.json").write_text(json.dumps(pr, ensure_ascii=False))

# script copy: new closing paragraph (chapters/description stay the same)
b = naskah["blok"][-1]
b["teks"] = b["teks"][: b["teks"].index(LAMA)].rstrip() + "\n\n" + BARU
(WORK / "naskah.json").write_text(json.dumps(naskah, ensure_ascii=False))
shutil.copy(ROOT / "uji-panjang/thumb-latar.jpg", WORK / "thumb-latar-khusus.jpg")
print("adegan", len(sc), "selesai")
