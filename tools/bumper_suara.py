"""Uji suara Ardi di bumper penutup: tiap kalimat ditaruh tepat di saat mulut Diki bergerak.

Jendela mulut diukur dari bumper ojan (per 1/12 detik). Tiap kalimat dibuat dengan edge-tts (Ardi), dipotong
diamnya memakai batas kata, lalu dipercepat atau diperlambat sedikit (paling banyak 25% / 12%) supaya pas jendelanya.
Hasil: out/bumper-uji/bumper.mp4 dan waktu.json.
"""
import asyncio
import json
import subprocess
from pathlib import Path

from pipeline.generate import _edge_tts

KLIP = "assets/full-motion/penutup_gemini_v2.mp4"
SUARA = "id-ID-ArdiNeural"
KECEPATAN = "+8%"
# (mulai, selesai) gerak mulut, kalimat
BARIS = [
    (0.05, 0.45, "Hai!"),
    (0.55, 1.80, "Follow Tau Dikit Aja!"),
    (2.30, 3.85, "Biar makin tahu banyak hal!"),
    (5.00, 5.85, "Sampai jumpa!"),
]
OUT = Path("out/bumper-uji")


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)


def lama(p):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                capture_output=True, text=True, check=True).stdout)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    potong, catatan = [], []
    for i, (a, b, teks) in enumerate(BARIS):
        mp3 = OUT / f"b{i}.mp3"
        kata = asyncio.run(_edge_tts(teks, SUARA, KECEPATAN, mp3))
        s0, s1 = (kata[0][0], kata[-1][1]) if kata else (0.0, lama(mp3))
        s0 = max(0.0, s0 - 0.03)
        s1 = s1 + 0.05
        d = s1 - s0
        w = b - a
        tempo = 1.0
        if d > w:
            tempo = min(d / w, 1.25)
        elif d < 0.8 * w:
            tempo = max(d / (0.9 * w), 0.88)
        d2 = d / tempo
        mulai = a + max(0.0, (w - d2) / 2) if d2 < w else a
        wav = OUT / f"b{i}.wav"
        ff("-ss", f"{s0:.3f}", "-t", f"{d:.3f}", "-i", str(mp3), "-af",
           f"atempo={tempo:.4f},afade=t=in:d=0.02,afade=t=out:st={max(0, d2 - 0.05):.3f}:d=0.05", "-ar", "48000", "-ac", "2", str(wav))
        potong.append((wav, mulai))
        catatan.append({"kalimat": teks, "mulut": [a, b], "suara_asli_detik": round(d, 2), "tempo": round(tempo, 3),
                        "mulai": round(mulai, 2), "selesai": round(mulai + d2, 2),
                        "kata": [[round(x[0] - s0, 2), round(x[1] - s0, 2), x[2]] for x in kata]})
    ins = []
    for wav, _ in potong:
        ins += ["-i", str(wav)]
    tunda = ";".join(f"[{k + 1}:a]adelay={int(m * 1000)}|{int(m * 1000)}[a{k}]" for k, (_, m) in enumerate(potong))
    campur = "".join(f"[a{k}]" for k in range(len(potong)))
    ff("-i", KLIP, *ins, "-filter_complex",
       f"[0:v]scale=1080:1920:flags=lanczos,format=yuv420p[v];{tunda};{campur}amix=inputs={len(potong)}:normalize=0,apad[a]",
       "-map", "[v]", "-map", "[a]", "-shortest", "-c:v", "libx264", "-crf", "19", "-preset", "medium",
       "-c:a", "aac", "-b:a", "160k", str(OUT / "bumper.mp4"))
    json.dump(catatan, open(OUT / "waktu.json", "w"), ensure_ascii=False, indent=1)
    print(json.dumps(catatan, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
