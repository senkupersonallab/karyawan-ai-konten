"""SEMENTARA: gambar mana yang dapat label Ilustrasi (Borobudur, bahan run tambal), plus foto adegannya. Tanpa render video."""
import json, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from PIL import Image, ImageDraw, ImageFont
from pipeline import flat, panjang
W, P = panjang.WORK, panjang.PUBLIC
pr = json.loads((W / "props.json").read_text()); gambar = json.loads((W / "gambar.json").read_text())
st = json.loads(panjang.DATA.read_text())
teks = [{"teks": " ".join(w["text"] for w in pr["words"] if s["start"] <= w["start"] < s["end"])} for s in pr["scenes"]]
flat.tandai_tokoh(gambar, teks)
g = W / "gemini"; g.mkdir(exist_ok=True); ada = []
for n, x in enumerate(gambar, 1):
    fid = (st.get("gemini") or {}).get(str(n))
    if fid:
        panjang.unduh_tg(fid, g / f"{n}.jpg"); ada.append({**x, "file": f"{n}.jpg"})
flat.pasang_gambar(teks, pr["scenes"], ada, g, P)
(W / "pr-uji.json").write_text(json.dumps(pr))
idx = [i for i, s in enumerate(pr["scenes"]) if s.get("tokoh")]
print("adegan bertanda:", [(i + 1, pr["scenes"][i].get("judul")) for i in idx])
times = [min(pr["scenes"][i]["end"] - 0.3, pr["scenes"][i]["start"] + 3.5) for i in idx][:9]
out = Path("/tmp/pg"); out.mkdir(exist_ok=True)
subprocess.run(["node", "still-flat-panjang.mjs", str(W / "pr-uji.json"), str(out), *[f"{t:.2f}" for t in times]], cwd=panjang.ROOT / "motion", check=True)
f = ImageFont.truetype(str(panjang.ROOT / "assets/fonts/inter/Inter-Bold.otf"), 24)
rows = (len(times) + 2) // 3
c = Image.new("RGB", (3 * 650 + 10, rows * 410 + 10), (245, 245, 245)); d = ImageDraw.Draw(c)
for k, i in enumerate(idx[:9]):
    s = pr["scenes"][i]
    im = Image.open(out / f"still-{k + 1:02d}.png").convert("RGB").resize((640, 360)); x, y = 10 + (k % 3) * 650, 10 + (k // 3) * 410
    c.paste(im, (x, y)); d.text((x, y + 364), f"{int(s['start'])//60}:{int(s['start'])%60:02d} {s.get('judul','')}", font=f, fill=(20, 20, 20))
c.save(out / "lembar-tokoh.jpg", quality=88)
(out / "tokoh.json").write_text(json.dumps([{"menit": f"{int(pr['scenes'][i]['start'])//60}:{int(pr['scenes'][i]['start'])%60:02d}", "judul": pr["scenes"][i].get("judul")} for i in idx], ensure_ascii=False, indent=1))
