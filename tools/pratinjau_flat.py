"""Flat long video test: voice timings, scene plan, one still per scene (contact sheets), and with uji-panjang/render-flat
also the full render with voice, music and sound effects (nothing is sent anywhere).
python tools/pratinjau_flat.py NASKAH.txt AUDIO OUTDIR"""
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import flat, panjang  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MOTION = ROOT / "motion"


def main(naskah_path, audio, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    work = MOTION / "public" / "work"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    naskah = panjang.baca_naskah(Path(naskah_path).read_text(encoding="utf-8"))
    words, blok, cocok, durasi = panjang.selaraskan(naskah, audio)
    adegan = panjang.bagi_adegan(naskah, words, durasi)
    tetap = Path(naskah_path).parent / "rencana-tetap.json"  # a fixed plan keeps the test the same from run to run
    ren = json.loads(tetap.read_text()) if tetap.exists() else flat.rencana(naskah, adegan)
    scenes = flat.bangun(naskah, words, adegan, ren, work)
    try:  # what the bot would ask ojan to make in Gemini for this script (saved only, nothing is sent)
        (out / "rencana-gambar.json").write_text(json.dumps(flat.rencana_gambar(naskah, adegan, scenes), ensure_ascii=False, indent=1))
    except Exception as e:  # noqa: BLE001
        print("rencana gambar gagal:", e)
    gdir = Path(naskah_path).parent / "gemini"
    if (gdir / "daftar.json").exists():
        flat.pasang_gambar(adegan, scenes, json.loads((gdir / "daftar.json").read_text()), gdir, work)
    pr = {"words": [{"start": w["start"], "end": w["end"], "text": w["text"]} for w in words], "scenes": scenes,
          "bab": [{"no": b["no"], "nama": b["nama"], "start": b["start"], "end": b["end"]} for b in blok], "duration": round(durasi + 0.8, 3)}
    (out / "props.json").write_text(json.dumps(pr, ensure_ascii=False))
    (out / "rencana.json").write_text(json.dumps(ren, ensure_ascii=False, indent=1))
    from PIL import Image, ImageDraw, ImageFont

    times = [flat.waktu_foto(s) for s in scenes]
    subprocess.run(["node", "still-flat-panjang.mjs", str(out / "props.json"), str(out / "png"), *[f"{t:.2f}" for t in times]], cwd=MOTION, check=True)
    bab_t = [b["start"] + 1.8 for b in blok[1:4]]  # chapter cards, 1.8 s in, when the name has risen
    if bab_t:
        subprocess.run(["node", "still-flat-panjang.mjs", str(out / "props.json"), str(out / "png-bab"), *[f"{t:.2f}" for t in bab_t]], cwd=MOTION, check=True)
        for i in range(len(bab_t)):
            Image.open(out / "png-bab" / f"still-{i + 1:02d}.png").convert("RGB").save(out / f"bab-{i + 2:02d}.jpg", quality=86)
        shutil.rmtree(out / "png-bab")

    font = ImageFont.truetype(str(MOTION / "public" / "fonts" / "Poppins-700.ttf"), 24)
    for a in range(0, len(scenes), 12):
        idx = list(range(a, min(a + 12, len(scenes))))
        sheet = Image.new("RGB", (3 * 652 + 12, ((len(idx) + 2) // 3) * 410 + 12), "white")
        d = ImageDraw.Draw(sheet)
        for n, i in enumerate(idx):
            x, y = 12 + (n % 3) * 652, 12 + (n // 3) * 410
            sheet.paste(Image.open(out / "png" / f"still-{i + 1:02d}.png").convert("RGB").resize((640, 360)), (x, y))
            s = scenes[i]
            d.text((x + 4, y + 364), f"{i + 1} · {int(s['start']) // 60}:{int(s['start']) % 60:02d} · {s['jenis']} {s.get('kustom') or ''}", fill="black", font=font)
        sheet.save(out / f"lembar-{a // 12 + 1}.jpg", quality=82)
    for i, s in enumerate(scenes):  # full-size copies of the hand-drawn scenes and one of each template
        Image.open(out / "png" / f"still-{i + 1:02d}.png").convert("RGB").save(out / f"adegan-{i + 1:02d}.jpg", quality=86)
    shutil.rmtree(out / "png")
    ringkas = [f"cocok {cocok:.0%}, durasi {durasi:.1f} s, {len(scenes)} adegan", *panjang.chapter_youtube(naskah, blok), "",
               *[f"{i + 1}. {s['start']:.1f}-{s['end']:.1f} {s['jenis']} {s.get('kustom') or ''} | {s.get('judul', '')} | {a['teks'][:60]}"
                 for i, (s, a) in enumerate(zip(scenes, adegan))]]
    (out / "ringkasan.txt").write_text("\n".join(ringkas))
    print("\n".join(ringkas))


def render(audio, out):
    out = Path(out)
    work = MOTION / "public" / "work"
    pr = json.loads((out / "props.json").read_text())
    scenes, durasi = pr["scenes"], pr["duration"] - 0.8
    t = time.time()
    bisu = out / "bisu.mp4"
    subprocess.run(["npx", "remotion", "render", "src/index.ts", "FlatPanjang", str(bisu), f"--props={out / 'props.json'}",
                    "--codec=h264", "--crf=20", "--concurrency=3", "--muted"], cwd=MOTION, check=True)
    menit = (time.time() - t) / 60
    suara = work / "suara.wav"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(audio), "-ar", "48000", "-ac", "2", str(suara)], check=True)
    fx = flat.jalur_efek(scenes, pr["bab"], durasi, out / "efek.wav")
    flat.campur(bisu, suara, fx, ROOT / "assets" / "music" / "tenang-lightless-dawn.mp3", out / "video-flat.mp4")
    kecil = out / "video-flat-480p.mp4"
    dur = durasi + 0.8
    kbps = int(40 * 8 * 1024 / dur) - 64
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(out / "video-flat.mp4"), "-vf", "scale=854:-2", "-c:v", "libx264",
                    "-preset", "veryfast", "-b:v", f"{kbps}k", "-maxrate", f"{int(kbps * 1.3)}k", "-bufsize", f"{kbps * 2}k",
                    "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(kecil)], check=True)
    bisu.unlink()
    with open(out / "ringkasan.txt", "a") as f:
        f.write(f"\nrender flat: {menit:.1f} menit untuk {dur / 60:.1f} menit video\n")
    print(f"render flat {menit:.1f} menit")


if __name__ == "__main__":
    if sys.argv[1] == "render":
        render(*sys.argv[2:4])
    else:
        main(*sys.argv[1:4])
