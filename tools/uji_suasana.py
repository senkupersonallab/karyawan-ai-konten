"""Test of the ambient animations (fullmotion/suasana.py) without voice or Telegram.

Takes the Pulau Christmas pictures kept in the repo plus a drawn underwater picture, lets Gemini mark their sky / sea
/ forest areas the way a real render does (hand-set areas when there is no key), and renders:
  out/uji-suasana/video.mp4      ~5 s per scene with the animations
  out/uji-suasana/lembar.jpg     three moments of every scene side by side
  out/uji-suasana/rencana.json   the plan, with the areas Gemini found
Used by .github/workflows/uji-suasana.yml (push to branch animasi-suasana).
"""
import json
import os
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
OUT = ROOT / "out" / "uji-suasana"
PC = ROOT / "assets" / "full-motion" / "gambar" / "pulau-christmas"

ADEGAN = [  # picture, title, areas used when Gemini can't look
    ("adegan3-latar.jpg", "Langit, laut, hutan",
     [{"jenis": "langit", "kotak": [0.0, 0.0, 1.0, 0.27]}, {"jenis": "laut", "kotak": [0.0, 0.3, 0.55, 0.95]},
      {"jenis": "hutan", "kotak": [0.45, 0.3, 1.0, 0.6]}]),
    ("adegan3.jpg", "Ada kapal sendiri", [{"jenis": "langit", "kotak": [0.0, 0.0, 1.0, 0.3]},
                                          {"jenis": "laut", "kotak": [0.0, 0.5, 1.0, 1.0]}]),
    ("adegan8.jpg", "Senja", [{"jenis": "langit", "kotak": [0.0, 0.0, 1.0, 0.33]},
                              {"jenis": "laut", "kotak": [0.45, 0.4, 1.0, 0.7]}]),
    ("adegan2.jpg", "Dilihat dari atas", [{"jenis": "laut", "kotak": [0.0, 0.2, 1.0, 0.8]}]),
    ("bawah_air", "Bawah air", [{"jenis": "bawah_air", "kotak": [0.0, 0.0, 1.0, 0.85]}]),
    ("adegan4-latar.jpg", "Kota lama", [{"jenis": "langit", "kotak": [0.0, 0.0, 1.0, 0.25]}]),
    ("adegan1.jpg", "Pulau dan hutan", [{"jenis": "langit", "kotak": [0.0, 0.0, 1.0, 0.12]},
                                        {"jenis": "laut", "kotak": [0.0, 0.12, 1.0, 0.3]}]),
    ("adegan5.jpg", "Dalam ruangan", []),
]


def bawah_air(path):
    """A plain drawn underwater picture (sea from the surface down to the sand), for the fish and bubbles."""
    w, h = 1125, 2000
    im = Image.new("RGB", (w, h))
    d = ImageDraw.Draw(im)
    for y in range(h):
        u = y / h
        d.line([(0, y), (w, y)], fill=(int(40 - 25 * u), int(170 - 110 * u), int(205 - 105 * u)))
    d.ellipse([-300, 1700, 1500, 2500], fill=(214, 190, 140))
    for k in range(9):
        x = 60 + k * 125
        for j in range(12):
            y = 1820 - j * 38
            d.ellipse([x - 12 + 14 * ((j % 2) * 2 - 1), y - 22, x + 12 + 14 * ((j % 2) * 2 - 1), y + 22],
                      fill=(40, 120 + 5 * k, 70))
    for k in range(6):
        x = 120 + k * 180
        d.ellipse([x - 50, 1760, x + 50, 1830], fill=(240, 120 + 15 * k, 110))
    im.filter(ImageFilter.GaussianBlur(2)).save(path, quality=92)
    return path


def cek_gemini(path):
    """One plain request, to show in the log why Gemini can't look when it can't (status and the start of the reply)."""
    import base64
    import io

    import requests

    from pipeline.common import GEMINI_URL

    im = Image.open(path).convert("RGB")
    im.thumbnail((512, 512))
    buf = io.BytesIO()
    im.save(buf, "JPEG", quality=80)
    t0 = time.time()
    try:
        r = requests.post(GEMINI_URL.format(model="gemini-flash-lite-latest"), timeout=60,
                          headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"].strip()},
                          json={"contents": [{"role": "user", "parts": [
                              {"inline_data": {"mime_type": "image/jpeg",
                                               "data": base64.b64encode(buf.getvalue()).decode()}},
                              {"text": "Answer JSON only: {\"isi\": \"what the picture shows, 5 words\"}"}]}],
                                "generationConfig": {"responseMimeType": "application/json"}})
        print(f"cek Gemini ({time.time() - t0:.1f} s): status {r.status_code}, {r.text[:300]!r}")
    except Exception as e:  # noqa: BLE001
        print(f"cek Gemini gagal: {e}")
    time.sleep(5)


def main():
    from fullmotion import render
    OUT.mkdir(parents=True, exist_ok=True)
    adegan = []
    for k, (nama, judul, wil) in enumerate(ADEGAN):
        g = bawah_air(str(OUT / "bawah_air.jpg")) if nama == "bawah_air" else str(PC / nama)
        n = 5.0
        words = "ini adegan uji untuk animasi suasana yang kecil di latar".split()
        adegan.append({"tipe": "gambar", "narasi": " ".join(words), "durasi": n,
                       "wt": [round(0.3 + j * (n - 0.6) / len(words), 2) for j in range(len(words))],
                       "gambar": g, "judul_layar": judul, "label": [], "_wilayah_tangan": wil})
    rencana = {"judul": "Uji animasi suasana", "sumber": "uji", "musik_luar": True, "ada_gambar_ai": True,
               "animasi_suasana": True, "adegan": adegan}
    if os.environ.get("GEMINI_API_KEY"):
        cek_gemini(adegan[0]["gambar"])
        from pipeline.fullmotion import lihat_suasana

        for sc in adegan:  # only the ambient look, timed; the light model too, for comparison
            t0 = time.time()
            lihat_suasana(dict(sc), lambda m: print("  lite:", m), model="gemini-flash-lite-latest")
            t1 = time.time()
            lihat_suasana(sc)
            print(f"  lite {t1 - t0:.1f} s, flash {time.time() - t1:.1f} s")
            if sc["judul_layar"] == "Bawah air":  # a rough drawing: always show the fish on it
                sc["_wilayah"] = None
    for sc in adegan:
        sc["_dilihat_gemini"] = sc.get("_wilayah") is not None and bool(os.environ.get("GEMINI_API_KEY"))
        if sc.get("_wilayah") is None and sc["_wilayah_tangan"]:
            sc["_wilayah"] = sc["_wilayah_tangan"]  # no key: the areas set by hand
        if "Senja" in sc["judul_layar"] and not sc.get("_waktu"):
            sc["_waktu"] = "senja"
        if "atas" in sc["judul_layar"] and "_dari_atas" not in sc:
            sc["_dari_atas"] = True
        print(f"{sc['judul_layar']} ({'Gemini' if sc['_dilihat_gemini'] else 'tangan'}): wilayah {sc.get('_wilayah')} waktu {sc.get('_waktu')} "
              f"dari atas {sc.get('_dari_atas')}")
    plan = OUT / "rencana.json"
    plan.write_text(json.dumps(rencana, ensure_ascii=False, indent=1))

    from fullmotion.adegan import Video
    v = Video(json.loads(plan.read_text()))
    for i, sc in enumerate(v.R.sc):
        print(f"adegan {i + 1} {sc['judul_layar']}: {[s['anim'] for s in sc.get('_suasana') or []]}")
    # contact sheet: three moments of each scene
    times = []
    for i in range(v.R.n):
        s0 = v.R.starts[i] + 0.6
        times += [s0, s0 + 1.5, s0 + 3.0]
    paths = render.stills(str(plan), str(OUT / "still"), times)
    ims = [Image.open(p).convert("RGB").resize((270, 480)) for p in paths]
    sheet = Image.new("RGB", (270 * 3, 480 * v.R.n), "white")
    for j, im in enumerate(ims):
        sheet.paste(im, ((j % 3) * 270, (j // 3) * 480))
    sheet.save(OUT / "lembar.jpg", quality=85)
    # crops at full size of two moments of the first scene, to judge the detail
    for j in (0, 2):
        Image.open(paths[j]).convert("RGB").save(OUT / f"detail{j}.jpg", quality=88)
    render.video(str(plan), str(OUT / "video.mp4"))
    print("uji suasana selesai")


if __name__ == "__main__":
    main()
