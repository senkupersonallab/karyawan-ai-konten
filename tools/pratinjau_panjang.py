"""Layout preview for the long horizontal video: align the voice, plan the visuals, fetch the photos, render a few stills.
python tools/pratinjau_panjang.py NASKAH.txt AUDIO OUTDIR  (needs GEMINI_API_KEY; Remotion in motion/)"""
import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import panjang  # noqa: E402
from pipeline.common import load_config  # noqa: E402

MOTION = Path(__file__).resolve().parents[1] / "motion"


def main(naskah_path, audio, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    work = MOTION / "public" / "work"
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    naskah = panjang.baca_naskah(Path(naskah_path).read_text(encoding="utf-8"))
    words, blok, cocok, durasi = panjang.selaraskan(naskah, audio)
    adegan = panjang.bagi_adegan(naskah, words, durasi)
    rencana = panjang.rencana_visual(naskah, adegan)
    scenes = panjang.bangun_adegan(naskah, words, adegan, rencana, work, pratinjau=True)
    pr = panjang.props(naskah, words, blok, scenes, durasi, load_config(), audio=None)
    (out / "props.json").write_text(json.dumps(pr, ensure_ascii=False, indent=1))
    (out / "rencana.json").write_text(json.dumps(rencana, ensure_ascii=False, indent=1))
    # one still per kind of scene (first one with a picture), plus a chapter card and the opening
    pilih, sudah = [], set()
    for k, s in enumerate(scenes):
        jenis = s["jenis"] + ("-kosong" if s["jenis"] == "gemini" and not s.get("gemini") else "")
        if jenis not in sudah and (s.get("foto") or s["jenis"] in ("waktu", "gemini")):
            sudah.add(jenis)
            pilih.append((min(s["start"] + 5.5, s["end"] - 0.6), f"adegan {k + 1}: {s['jenis']}"))
    if len(blok) > 2:
        pilih.append((blok[2]["start"] + 1.0, f"kartu bab {blok[2]['nama']}"))
    for k, s in enumerate(scenes):  # a couple more photo scenes to show the variety
        if len(pilih) >= 10:
            break
        if s["jenis"] == "foto" and s.get("foto") and (s.get("angka") or s.get("coretan")) and all(abs(t - s["start"] - 5.5) > 3 for t, _ in pilih):
            pilih.append((min(s["start"] + 5.5, s["end"] - 0.6), f"adegan {k + 1}: foto + teks"))
    pilih.sort()
    subprocess.run(["node", "still-panjang.mjs", str(out / "props.json"), str(out / "png"), *[f"{t:.2f}" for t, _ in pilih]], cwd=MOTION, check=True)
    from PIL import Image, ImageDraw

    for i, (t, ket) in enumerate(pilih):
        p = out / "png" / f"still-{i + 1:02d}.png"
        Image.open(p).convert("RGB").save(out / f"pratinjau-{i + 1:02d}.jpg", quality=88)
    # one overview sheet: 2 columns
    kecil = [Image.open(out / f"pratinjau-{i + 1:02d}.jpg").resize((960, 540)) for i in range(len(pilih))]
    rows = (len(kecil) + 1) // 2
    sheet = Image.new("RGB", (1940, rows * 600 + 20), "white")
    d = ImageDraw.Draw(sheet)
    for i, im in enumerate(kecil):
        x, y = 10 + (i % 2) * 970, 10 + (i // 2) * 600
        sheet.paste(im, (x, y))
        d.text((x + 4, y + 546), f"{pilih[i][1]} ({int(pilih[i][0]) // 60}:{int(pilih[i][0]) % 60:02d})", fill="black")
    sheet.save(out / "lembar-pratinjau.jpg", quality=85)
    ringkas = [f"cocok {cocok:.0%}, durasi {durasi:.1f} s, {len(adegan)} adegan", *panjang.chapter_youtube(naskah, blok), "",
               *[f"{t:.1f}s {k}" for t, k in pilih], "",
               *[f"{k + 1}. {s['start']:.1f}-{s['end']:.1f} {s['jenis']} foto={'ya' if s.get('foto') else '-'} | {a['teks'][:70]}"
                 for k, (s, a) in enumerate(zip(scenes, adegan))]]
    (out / "ringkasan.txt").write_text("\n".join(ringkas))
    print("\n".join(ringkas))




def render_uji(out, audio):
    """Full test render (no music, nothing sent anywhere): measures how long 8-10 minutes take on Actions."""
    import time

    out = Path(out)
    work = MOTION / "public" / "work"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(audio), "-ar", "24000", "-ac", "1", str(work / "suara.wav")], check=True)
    pr = json.loads((out / "props.json").read_text())
    for sc in pr["scenes"]:  # as in the real render: a Gemini scene without ojan's picture shows its photo
        if sc["jenis"] == "gemini" and not sc.get("gemini"):
            sc["jenis"] = "foto" if sc.get("foto") else "kosong"
    pr["audio"] = "work/suara.wav"
    (out / "props-render.json").write_text(json.dumps(pr, ensure_ascii=False))
    t = time.time()
    subprocess.run(["npx", "remotion", "render", "src/index.ts", "KolaseMendatar", str(out / "video-uji.mp4"),
                    f"--props={out / 'props-render.json'}", "--codec=h264", "--crf=20", "--concurrency=3"], cwd=MOTION, check=True)
    menit = (time.time() - t) / 60
    with open(out / "ringkasan.txt", "a") as f:
        f.write(f"\nrender uji: {menit:.1f} menit untuk {pr['duration'] / 60:.1f} menit video\n")
    print(f"render uji {menit:.1f} menit")


if __name__ == "__main__":
    main(*sys.argv[1:4])
    if Path("uji-panjang/render").exists():
        render_uji(sys.argv[3], sys.argv[2])
