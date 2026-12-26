"""SEMENTARA: stills of Angka (centered) and Daftar (one-by-one motion) from the Borobudur siapkan props."""
import json, subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
pr = json.loads((ROOT / "out/panjang/props.json").read_text())
sc = pr["scenes"]; fps = 30
angka = [s for s in sc if s.get("jenis") == "angka"][:3]
daftar = [s for s in sc if s.get("jenis") == "daftar" and len(s.get("daftar") or []) >= 3][:1] or [s for s in sc if s.get("jenis") == "daftar"][:1]
times, ket = [], []
for s in angka:
    times.append(s["start"] + 2.0); ket.append(f"angka {s.get('angka')}")
for s in daftar:
    a = s["start"]; sebelum = -99
    for i, x in enumerate(s["daftar"]):
        m = max(8, round(x["at"] * fps) - round(a * fps), sebelum + 21); sebelum = m
        for d in (3, 7, 14):
            times.append(a + (m + d) / fps); ket.append(f"daftar item {i + 1} +{d} frame")
out = Path("/tmp/pg"); out.mkdir(exist_ok=True)
(ROOT / "out/panjang/pr-uji.json").write_text(json.dumps(pr))
subprocess.run(["node", "still-flat-panjang.mjs", str(ROOT / "out/panjang/pr-uji.json"), str(out), *[f"{t:.3f}" for t in times]], cwd=ROOT / "motion", check=True)
fnt = ImageFont.truetype(str(ROOT / "assets/fonts/inter/Inter-Bold.otf"), 26)
def lembar(idx, nama, kolom):
    ims = [Image.open(out / f"still-{i + 1:02d}.png").convert("RGB").resize((640, 360)) for i in idx]
    rows = (len(ims) + kolom - 1) // kolom
    c = Image.new("RGB", (kolom * 650 + 10, rows * 410 + 10), (245, 245, 245)); d = ImageDraw.Draw(c)
    for n, (im, i) in enumerate(zip(ims, idx)):
        x, y = 10 + (n % kolom) * 650, 10 + (n // kolom) * 410
        c.paste(im, (x, y)); d.text((x, y + 364), ket[i], font=fnt, fill=(20, 20, 20))
    c.save(out / nama, quality=88)
lembar(list(range(len(angka))), "lembar-angka.jpg", 3)
lembar(list(range(len(angka), len(times))), "lembar-daftar.jpg", 3)
print(ket)
