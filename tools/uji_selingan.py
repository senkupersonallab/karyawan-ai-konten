"""Test of the small reserve objects (pipeline/selingan.py) without voice or Telegram.

Gemini picks objects from the reserve (assets/full-motion/selingan, plus data/selingan.json when the Telegram token
is set) for some pictures kept in the repo, and the scenes are rendered:
  out/uji-selingan/video.mp4      ~5 s per scene with the objects moving
  out/uji-selingan/lembar.jpg     three moments of every scene side by side
  out/uji-selingan/rencana.json   the plan, with the objects and boxes Gemini chose
Used by .github/workflows/uji-selingan.yml (push to branch selingan).
"""
import json
import os
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "out" / "uji-selingan"
PC = ROOT / "assets" / "full-motion" / "gambar" / "pulau-christmas"
FM = ROOT / "assets" / "full-motion"

ADEGAN = [(PC / "adegan3-latar.jpg", "Langit dan laut"), (PC / "adegan8.jpg", "Senja di laut"),
          (FM / "pantai.jpg", "Pantai"), (FM / "kota.jpg", "Kota"), (PC / "adegan4-latar.jpg", "Kota lama"),
          (PC / "adegan1.jpg", "Pulau"), (PC / "adegan5.jpg", "Dalam ruangan")]


def main():
    from fullmotion import render
    from pipeline import selingan

    OUT.mkdir(parents=True, exist_ok=True)
    adegan = []
    for g, judul in ADEGAN:
        n = 5.0
        words = "ini adegan uji untuk objek kecil yang bergerak di latar".split()
        adegan.append({"tipe": "gambar", "narasi": " ".join(words), "durasi": n,
                       "wt": [round(0.3 + j * (n - 0.6) / len(words), 2) for j in range(len(words))],
                       "gambar": str(g), "judul_layar": judul, "label": [], "_gerak": []})
    rencana = {"judul": "Uji objek selingan", "sumber": "uji", "musik_luar": True, "ada_gambar_ai": True,
               "adegan": adegan}
    kol = selingan.koleksi()
    if not os.environ.get("TELEGRAM_BOT_TOKEN"):
        kol = {i: v for i, v in kol.items() if v.get("path")}
    print("objek cadangan:", sorted(kol))
    if os.environ.get("GEMINI_API_KEY"):
        from pipeline.fullmotion import unduh_gambar

        selingan.pasang(rencana, OUT, unduh_gambar, lambda m: print("  ", m), kol=kol)
    for sc in adegan:
        print(sc["judul_layar"], json.dumps([{k: a[k] for k in ("_selingan", "kotak", "ke", "balik")}
                                             for a in sc.get("_aktor") or []]))
    plan = OUT / "rencana.json"
    plan.write_text(json.dumps(rencana, ensure_ascii=False, indent=1))

    from fullmotion.adegan import Video
    v = Video(json.loads(plan.read_text()))
    times = []
    for i in range(v.R.n):
        s0 = v.R.starts[i] + 0.6
        times += [s0, s0 + 1.8, s0 + 3.6]
    paths = render.stills(str(plan), str(OUT / "still"), times)
    ims = [Image.open(p).convert("RGB").resize((270, 480)) for p in paths]
    sheet = Image.new("RGB", (270 * 3, 480 * v.R.n), "white")
    for j, im in enumerate(ims):
        sheet.paste(im, ((j % 3) * 270, (j // 3) * 480))
    sheet.save(OUT / "lembar.jpg", quality=85)
    render.video(str(plan), str(OUT / "video.mp4"))
    print("uji selingan selesai")


if __name__ == "__main__":
    main()
