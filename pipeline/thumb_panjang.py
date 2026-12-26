"""Thumbnail 1280x720 untuk video panjang mendatar (seri playlist, misalnya Jawa Tengah).

Satu templat tetap per seri supaya semua episode terlihat sekeluarga: gambar Gemini dari video sebagai latar,
teks thumbnail dari naskah ("Teks thumbnail: ..."), pita nama seri + nomor episode, peta kecil Jawa dengan titik kota,
dan Diki. Uji: python -m pipeline.thumb_panjang GAMBAR "TEKS" "judul video" out.jpg [gaya]
"""
import json
import re
from pathlib import Path

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent.parent
FONT_BESAR = ROOT / "assets/fonts/anton/Anton-Regular.ttf"
FONT_TEBAL = ROOT / "assets/fonts/inter/InterDisplay-Black.otf"
FONT_SEDANG = ROOT / "assets/fonts/inter/Inter-ExtraBold.otf"
DIKI = ROOT / "motion/public/diki-ramping"
SERI = ROOT / "data/seri-panjang.json"
W, H = 1280, 720

KUNING = (255, 214, 10)
PUTIH = (255, 255, 255)
HITAM = (12, 12, 14)
MERAH = (200, 30, 36)


THUMB_GAYA = ("One big subject filling the right two-thirds, the left third dark and simple for a title. High contrast, rich "
              "saturated colors, dramatic light. Style: detailed flat vector illustration with soft cel shading, bold clean shapes, "
              "warm rim light, subtle paper grain. No text, no letters, no watermark. Landscape 16:9.")

PROMPT_THUMB = """Kamu desainer thumbnail YouTube. Video: "{judul}". Teks besar di thumbnail: "{teks}".
Awal naskah: {awal}

Tulis SATU deskripsi gambar dalam bahasa Inggris (maks 60 kata) untuk Gemini: satu subjek besar dan dramatis dari dekat
(close-up benda, tokoh umum tanpa nama, atau momen) yang langsung membuat penasaran dan cocok dengan teks besar itu,
plus latar khas tempatnya. Jangan tokoh nyata bernama, jangan teks. Balas JSON {{"gambar": "..."}}"""


def prompt_thumbnail(naskah):
    """English prompt for ojan's Gemini thumbnail picture (subject from Gemini, fixed style suffix = consistent series)."""
    from .common import gemini_json

    teks = naskah.get("thumbnail") or naskah["judul"]
    try:
        d = gemini_json(PROMPT_THUMB.format(judul=naskah["judul"], teks=teks, awal=naskah["blok"][0]["teks"][:600]),
                        temperature=0.7, cadangan=True)
        isi = str(d.get("gambar") or "").strip()
    except Exception as e:  # noqa: BLE001
        print("prompt thumbnail gagal:", e)
        isi = ""
    if not isi:
        isi = f"Dramatic close-up scene about {naskah['judul']}"
    return f"YouTube thumbnail illustration. {isi.rstrip('.')}. {THUMB_GAYA}"


def _f(path, size):
    return ImageFont.truetype(str(path), size)


def cari_episode(judul, teks=""):
    """Episode seri dari judul/naskah: {"seri", "warna", "no", "kota", "lat", "lon"} atau None."""
    if not SERI.exists():
        return None
    d = json.loads(SERI.read_text(encoding="utf-8"))
    for hay in (f" {judul} ".lower(), f" {teks[:600]} ".lower()):  # title first: a script may name other cities
        for s in d.get("seri", []):
            for ep in s.get("episode", []):
                if any(re.search(r"\b" + re.escape(k.lower()) + r"\b", hay) for k in ep["kata"]):
                    return {"seri": s["nama"], "warna": tuple(s.get("warna", MERAH)), **ep}
    return None


def _cover(im, w, h, fokus=(0.5, 0.5)):
    im = im.convert("RGB")
    s = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x = round((im.width - w) * fokus[0])
    y = round((im.height - h) * fokus[1])
    return im.crop((x, y, x + w, y + h))


def _gradasi(w, h, kiri=230, kanan=0, sampai=0.62):
    """Black-to-transparent mask from the left, so the text side stays readable."""
    m = Image.new("L", (w, 1))
    for x in range(w):
        t = min(1.0, x / (w * sampai))
        m.putpixel((x, 0), round(kiri + (kanan - kiri) * (t ** 1.4)))
    return m.resize((w, h))


def _bawah(w, h, mulai=0.55, kuat=210):
    m = Image.new("L", (1, h))
    for y in range(h):
        t = max(0.0, (y / h - mulai) / (1 - mulai))
        m.putpixel((0, y), round(kuat * t ** 1.3))
    return m.resize((w, h))


def _pecah(teks, font, lebar, draw):
    """Split into at most 3 lines that fit, balanced."""
    kata = teks.split()
    if len(kata) <= 1:
        return [teks]
    best = None
    for n in (1, 2, 3):
        if n > len(kata):
            break
        # greedy balanced split into n lines
        per = len(" ".join(kata)) / n
        baris, cur = [], []
        for k in kata:
            if cur and len(" ".join(cur + [k])) > per * 1.25 and len(baris) < n - 1:
                baris.append(" ".join(cur))
                cur = [k]
            else:
                cur.append(k)
        baris.append(" ".join(cur))
        if all(draw.textlength(b, font=font) <= lebar for b in baris):
            return baris
        best = baris
    return best


def _teks_besar(draw, teks, kotak, isi=KUNING, garis=HITAM, maks=190, min_=70, tebal_garis=0.075, rata="kiri"):
    """Fit uppercase text into box (x, y, w, h); returns bottom y."""
    x, y, w, h = kotak
    teks = teks.upper()
    for size in range(maks, min_ - 1, -4):
        f = _f(FONT_BESAR, size)
        baris = _pecah(teks, f, w, draw)
        tinggi = size * 1.02 * len(baris)
        if tinggi <= h and all(draw.textlength(b, font=f) <= w for b in baris):
            break
    sw = max(4, round(size * tebal_garis))
    cy = y + (h - tinggi) / 2
    for b in baris:
        bx = x if rata == "kiri" else x + (w - draw.textlength(b, font=f)) / 2
        draw.text((bx + sw * 0.9, cy + sw * 1.1), b, font=f, fill=(0, 0, 0, 170), stroke_width=sw, stroke_fill=(0, 0, 0, 170))
        draw.text((bx, cy), b, font=f, fill=isi, stroke_width=sw, stroke_fill=garis)
        cy += size * 1.02
    return cy


def _diki(pose="tunjuk", tinggi=430, cermin=False):
    p = DIKI / f"{pose}.webp"
    if not p.exists():
        return None
    im = Image.open(p).convert("RGBA")
    im = im.resize((round(im.width * tinggi / im.height), tinggi), Image.LANCZOS)
    if cermin:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    # white outline so Diki pops off any background
    a = im.split()[3].filter(ImageFilter.MaxFilter(9))
    out = Image.new("RGBA", im.size, (255, 255, 255, 0))
    out.putalpha(a)
    putih = Image.new("RGBA", im.size, PUTIH + (255,))
    putih.putalpha(a)
    putih.alpha_composite(im)
    return putih


_JAWA = None


def _jawa():
    """Polygons (lon, lat) of Java from the bundled world atlas (Indonesia), cached."""
    global _JAWA
    if _JAWA is not None:
        return _JAWA
    t = json.loads((ROOT / "assets/peta/negara-10m.json").read_text())
    sx, sy = t["transform"]["scale"]
    tx, ty = t["transform"]["translate"]
    arcs = []
    for a in t["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in a:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)

    def ring(ids):
        out = []
        for i in ids:
            seg = arcs[i] if i >= 0 else arcs[~i][::-1]
            out.extend(seg if not out else seg[1:])
        return out

    geo = next(g for g in t["objects"]["countries"]["geometries"] if (g.get("properties") or {}).get("name") == "Indonesia")
    polys = geo["arcs"] if geo["type"] == "MultiPolygon" else [geo["arcs"]]
    jawa = []
    for p in polys:
        r = ring(p[0])
        lons = [q[0] for q in r]
        lats = [q[1] for q in r]
        cx, cy = sum(lons) / len(lons), sum(lats) / len(lats)
        if 105 < cx < 115 and -9 < cy < -5.5 and len(r) > 40:
            jawa.append(r)
    _JAWA = jawa
    return jawa


def _peta_kecil(lat, lon, lebar=330, warna=MERAH, gelap=True):
    """Small Java silhouette with a pin on the city; Central Java band tinted."""
    lon0, lon1, lat0, lat1 = 105.1, 114.7, -8.9, -5.8
    tinggi = round(lebar * (lat1 - lat0) / (lon1 - lon0) * 1.05) + 40
    s = 3
    im = Image.new("RGBA", (lebar * s, tinggi * s), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)

    def uv(lo, la):
        return ((lo - lon0) / (lon1 - lon0) * lebar * s, (lat1 - la) / (lat1 - lat0) * (tinggi - 40) * s + 20 * s)

    darat = (255, 255, 255, 235) if gelap else (30, 30, 34, 230)
    for r in _jawa():
        d.polygon([uv(*q) for q in r], fill=darat)
    # Central Java tint (approximate lon band, map is decorative)
    tint = Image.new("RGBA", im.size, (0, 0, 0, 0))
    td = ImageDraw.Draw(tint)
    for r in _jawa():
        td.polygon([uv(*q) for q in r], fill=warna + (255,))
    band = Image.new("L", im.size, 0)
    bd = ImageDraw.Draw(band)
    bd.rectangle([uv(108.75, 0)[0], 0, uv(111.7, 0)[0], im.height], fill=255)
    tint.putalpha(Image.composite(tint.split()[3], Image.new("L", im.size, 0), band).point(lambda v: v * 0.8))
    im.alpha_composite(tint)
    x, y = uv(lon, lat)
    r = 9 * s
    d = ImageDraw.Draw(im)
    d.ellipse([x - r * 2.2, y - r * 2.2, x + r * 2.2, y + r * 2.2], fill=HITAM + (70,))
    d.ellipse([x - r, y - r, x + r, y + r], fill=KUNING + (255,), outline=HITAM + (255,), width=4 * s)
    return im.resize((lebar, tinggi), Image.LANCZOS)


def _pita(draw, xy, teks, warna, font, pad=(22, 10), miring=18):
    x, y = xy
    w = draw.textlength(teks, font=font)
    b = font.getbbox("ÅG")
    h = b[3] - b[1] + pad[1] * 2
    draw.polygon([(x, y), (x + w + pad[0] * 2 + miring, y), (x + w + pad[0] * 2, y + h), (x, y + h)], fill=warna)
    draw.text((x + pad[0], y + pad[1] - b[1]), teks, font=font, fill=PUTIH)
    return x + w + pad[0] * 2 + miring, y + h


def buat(gambar, teks, ep=None, dest="thumb.jpg", gaya="pita", handle="TAU DIKIT", fokus=(0.5, 0.45)):
    """gambar: path of a Gemini picture used in the video. ep: cari_episode() result or None."""
    ep = ep or {}
    warna = tuple(ep.get("warna") or MERAH)
    seri = (ep.get("seri") or "").upper()
    no = ep.get("no")
    latar = _cover(Image.open(gambar), W, H, fokus)
    latar = ImageEnhance.Contrast(ImageEnhance.Color(latar).enhance(1.25)).enhance(1.12)
    kanvas = latar.convert("RGBA")
    draw = ImageDraw.Draw(kanvas, "RGBA")

    if gaya == "pita":
        # dark left side, big yellow text, series ribbon top-left, map bottom-left, Diki right
        hitam = Image.new("RGBA", (W, H), (8, 8, 12, 255))
        hitam.putalpha(_gradasi(W, H, 225, 0, 0.66))
        kanvas.alpha_composite(hitam)
        draw = ImageDraw.Draw(kanvas, "RGBA")
        if seri:
            x2, y2 = _pita(draw, (0, 34), f"SERI {seri}", warna, _f(FONT_TEBAL, 34), pad=(34, 12))
            if no:
                _pita(draw, (x2 - 6, 34), f"#{no}", HITAM, _f(FONT_TEBAL, 34), pad=(16, 12))
        _teks_besar(draw, teks, (48, 112, 700, 380))
        if ep.get("lat"):
            peta = _peta_kecil(ep["lat"], ep["lon"], 300, warna)
            kanvas.alpha_composite(peta, (40, H - peta.height - 22))
            ImageDraw.Draw(kanvas).text((50, H - peta.height - 40), ep.get("kota", "").upper(),
                                        font=_f(FONT_TEBAL, 28), fill=PUTIH, stroke_width=3, stroke_fill=HITAM)
        dk = _diki("tunjuk", 470, cermin=True)
        if dk:
            kanvas.alpha_composite(dk, (W - dk.width - 30, H - dk.height + 40))

    elif gaya == "bingkai":
        # solid series-color panel on the left with episode number, picture framed on the right
        panel = 520
        kanvas = Image.new("RGBA", (W, H), warna + (255,))
        foto = _cover(Image.open(gambar), W - panel + 60, H, fokus)
        foto = ImageEnhance.Contrast(ImageEnhance.Color(foto).enhance(1.25)).enhance(1.1).convert("RGBA")
        m = Image.new("L", foto.size, 255)
        md = ImageDraw.Draw(m)
        md.polygon([(0, 0), (90, 0), (0, H)], fill=0)
        kanvas.paste(foto, (panel - 60, 0), m)
        draw = ImageDraw.Draw(kanvas, "RGBA")
        draw.line([(panel + 30, 0), (panel - 60, H)], fill=KUNING, width=14)
        # batik-like dot pattern on the panel
        for yy in range(0, H, 36):
            for xx in range(0 if (yy // 36) % 2 else 18, panel - 40, 36):
                draw.ellipse([xx - 3, yy - 3, xx + 3, yy + 3], fill=(0, 0, 0, 40))
        if no:
            fn = _f(FONT_BESAR, 120)
            draw.text((40, 30), f"#{int(no):02d}", font=fn, fill=KUNING, stroke_width=6, stroke_fill=HITAM)
        if seri:
            draw.text((44, 26), f"SERI {seri}", font=_f(FONT_TEBAL, 30), fill=PUTIH)
        _teks_besar(draw, teks, (40, 230, panel - 80, 260), isi=PUTIH, garis=HITAM, maks=130)
        if ep.get("lat"):
            peta = _peta_kecil(ep["lat"], ep["lon"], 250, KUNING)
            kanvas.alpha_composite(peta, (36, H - peta.height - 20))
            ImageDraw.Draw(kanvas).text((44, H - peta.height - 34), ep.get("kota", "").upper(), font=_f(FONT_TEBAL, 26), fill=PUTIH)
        dk = _diki("kaget", 330)
        if dk:
            kanvas.alpha_composite(dk, (W - dk.width - 20, H - dk.height + 30))

    elif gaya == "sinema":
        # Gemini thumbnail picture (subject right, dark left third) + fixed frame: big yellow words left,
        # red "JAWA TENGAH #N" tag, thin red strip at the bottom, small Diki. Same frame on every episode.
        hitam = Image.new("RGBA", (W, H), (6, 7, 12, 255))
        hitam.putalpha(_gradasi(W, H, 200, 0, 0.5))
        kanvas.alpha_composite(hitam)
        draw = ImageDraw.Draw(kanvas, "RGBA")
        if seri:
            fs = _f(FONT_TEBAL, 30)
            x2, _ = _pita(draw, (0, 40), seri, warna, fs, pad=(40, 12), miring=0)
            if no:
                _pita(draw, (x2, 40), f"#{no}", KUNING, fs, pad=(16, 12))
                # recolor the number text black on yellow
                b = fs.getbbox("ÅG")
                draw.text((x2 + 16, 40 + 12 - b[1]), f"#{no}", font=fs, fill=HITAM)
        _teks_besar(draw, teks, (52, 130, 560, 430), maks=200, tebal_garis=0.06)
        draw.rectangle([0, H - 12, W, H], fill=warna)
        dk = _diki("tunjuk", 210)
        if dk:
            kanvas.alpha_composite(dk, (8, H - dk.height + 18))

    else:  # "lencana": full picture, centered text at the bottom, round series badge top-right
        bawah = Image.new("RGBA", (W, H), (6, 6, 10, 255))
        bawah.putalpha(_bawah(W, H, 0.38, 235))
        kanvas.alpha_composite(bawah)
        draw = ImageDraw.Draw(kanvas, "RGBA")
        _teks_besar(draw, teks, (230, 420, W - 290, 250), maks=170, rata="tengah")
        cx, cy, r = W - 120, 118, 92
        draw.ellipse([cx - r - 8, cy - r - 8, cx + r + 8, cy + r + 8], fill=KUNING)
        draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=warna)
        if no:
            fn = _f(FONT_BESAR, 78)
            t = str(no)
            draw.text((cx - draw.textlength(t, font=fn) / 2, cy - 82), t, font=fn, fill=PUTIH)
        if seri:
            fs = _f(FONT_TEBAL, 19)
            for i, kata in enumerate(seri.split()[:2]):
                draw.text((cx - draw.textlength(kata, font=fs) / 2, cy + 22 + i * 22), kata, font=fs, fill=KUNING)
        if ep.get("lat"):
            peta = _peta_kecil(ep["lat"], ep["lon"], 230, warna)
            kotak = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(kotak).rounded_rectangle([18, 16, 42 + peta.width, 30 + peta.height], 14, fill=(0, 0, 0, 105))
            kanvas.alpha_composite(kotak)
            kanvas.alpha_composite(peta, (30, 22))
        dk = _diki("pikir", 300)
        if dk:
            kanvas.alpha_composite(dk, (14, H - dk.height + 60))

    draw = ImageDraw.Draw(kanvas, "RGBA")
    fh = _f(FONT_SEDANG, 22)
    tw = draw.textlength(handle, font=fh)
    draw.rounded_rectangle([W - tw - 40, H - 46, W - 14, H - 12], 8, fill=(0, 0, 0, 150))
    draw.text((W - tw - 27, H - 43), handle, font=fh, fill=PUTIH)
    out = kanvas.convert("RGB")
    out.save(dest, "JPEG", quality=90, optimize=True)
    # YouTube limit is 2 MB
    q = 88
    while Path(dest).stat().st_size > 1_900_000 and q > 50:
        q -= 8
        out.save(dest, "JPEG", quality=q, optimize=True)
    return Path(dest)


if __name__ == "__main__":
    import sys

    g, teks, judul, dest = sys.argv[1:5]
    buat(g, teks, cari_episode(judul), dest, sys.argv[5] if len(sys.argv) > 5 else "pita")
    print(dest)
