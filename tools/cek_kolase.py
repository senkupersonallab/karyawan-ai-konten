"""Probe: fetch the photos + stickers of a kolase script (no voice, no AI images, no render) and make a contact sheet.
Usage: python tools/cek_kolase.py tools/data/naskah-papua.json out/cek-kolase.jpg"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import kolase  # noqa: E402

script = json.loads(Path(sys.argv[1]).read_text())
dest = Path("out/cek-kolase"); dest.mkdir(parents=True, exist_ok=True)
items, credits = kolase.build_assets(script, dest, make_image=None)
W = 360
sheet = Image.new("RGB", (W * 2 + 20, (W + 50) * len(items)), (40, 50, 90))
d = ImageDraw.Draw(sheet)
for i, (sc, it) in enumerate(zip(script["adegan"], items)):
    y = i * (W + 50)
    d.text((10, y + 5), f"{i + 1}. foto='{sc.get('foto') or sc.get('video') or ''}'  objek='{sc.get('objek') or ''}'", fill="white")
    for k, key in enumerate(("foto", "objek")):
        if it.get(key):
            im = Image.open(dest / Path(it[key]["src"]).name).convert("RGBA")
            im.thumbnail((W, W))
            bg = Image.new("RGBA", im.size, (200, 200, 200, 255)); bg.alpha_composite(im)
            sheet.paste(bg.convert("RGB"), (10 + k * (W + 10), y + 30))
Path(sys.argv[2]).parent.mkdir(parents=True, exist_ok=True)
sheet.save(sys.argv[2], quality=85)
print("kredit:", credits)
