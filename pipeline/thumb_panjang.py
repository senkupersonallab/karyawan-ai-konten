"""Thumbnail 1280x720 untuk video panjang mendatar (seri playlist, misalnya Jawa Tengah).

Satu templat tetap per seri supaya semua episode terlihat sekeluarga: gambar Gemini dari video sebagai latar,
teks thumbnail dari naskah ("Teks thumbnail: ..."), pita nama seri + nomor episode, peta kecil Jawa dengan titik kota,
dan Diki. Uji: python -m pipeline.thumb_panjang GAMBAR "TEKS" "judul video" out.jpg [gaya]
"""
import json
import random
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


def buat(gambar, teks, ep=None, dest="thumb.jpg", gaya="pita", handle="TAU DIKIT", fokus=(0.5, 0.45), baris=None):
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

    elif gaya == "rame":
        rame(kanvas, baris or {"utama": teks.upper()}, f"{seri} #{no}" if seri and no else seri)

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
    if gaya == "rame":  # the red series ribbon is the channel mark here
        kanvas.convert("RGB").save(dest, "JPEG", quality=90, optimize=True)
        return Path(dest)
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


# ---------------------------------------------------------------- gaya "rame" (dipilih ojan 26 Des, meniru contoh MERDEKA 1945)
KRIM = (250, 236, 200); MERAH = (196, 26, 30); GELAP = (60, 8, 8); HITAM3 = (12, 8, 8)

def _fit(d, s, size, maxw):
    f = ImageFont.truetype(str(FONT_BESAR), size)
    while d.textlength(s, font=f) > maxw and size > 30:
        size -= 4; f = ImageFont.truetype(str(FONT_BESAR), size)
    return f

def _grunge(size, seed):
    rnd = random.Random(seed); g = Image.new("L", size, 255); d = ImageDraw.Draw(g)
    for _ in range(int(size[0] * size[1] / 900)):
        x, y = rnd.randrange(size[0]), rnd.randrange(size[1]); r = rnd.choice([1, 1, 2, 3])
        d.ellipse([x, y, x + r, y + r], fill=rnd.randrange(150, 235))
    return g.filter(ImageFilter.GaussianBlur(0.6))

def _teks3d(lay, xy, s, f, isi, dalam=9, stroke=GELAP):
    """isi: RGB tuple or (top, bottom) gradient. 3D extrusion down-right + dark stroke + grunge."""
    d = ImageDraw.Draw(lay); x, y = xy
    for i in range(dalam, 0, -1):
        d.text((x + i, y + i), s, font=f, fill=HITAM3 + (255,), stroke_width=5, stroke_fill=HITAM3 + (255,))
    d.text((x, y), s, font=f, fill=stroke + (255,), stroke_width=6, stroke_fill=stroke + (255,))
    m = Image.new("L", lay.size, 0); ImageDraw.Draw(m).text((x, y), s, font=f, fill=255)
    if isinstance(isi[0], tuple):
        bb = f.getbbox(s); top, bot = y + bb[1], y + bb[3]
        grad = Image.new("RGBA", lay.size)
        gd = ImageDraw.Draw(grad)
        for yy in range(lay.size[1]):
            u = min(1, max(0, (yy - top) / max(1, bot - top)))
            c = tuple(round(isi[0][k] + (isi[1][k] - isi[0][k]) * u) for k in range(3))
            gd.line([(0, yy), (lay.size[0], yy)], fill=c + (255,))
        fill = grad
    else:
        fill = Image.new("RGBA", lay.size, isi + (255,))
    tex = _grunge(lay.size, len(s))
    fill = Image.composite(fill, Image.new("RGBA", lay.size, (120, 60, 30, 255)), tex.point(lambda v: 255 if v > 200 else 140))
    lay.paste(fill, (0, 0), m)

def _pita_kasar(lay, xy, s, f, warna=MERAH, isi=KRIM, pad=(26, 10)):
    d = ImageDraw.Draw(lay); x, y = xy; bb = f.getbbox(s); w = d.textlength(s, font=f); h = bb[3] - bb[1]
    rnd = random.Random(s)
    pts = [(x - pad[0], y - pad[1])]
    for i in range(1, 9): pts.append((x - pad[0] + (w + pad[0] * 2) * i / 8, y - pad[1] + rnd.randint(-4, 3)))
    pts += [(x + w + pad[0] + 10, y + h + pad[1] + 6)]
    for i in range(7, 0, -1): pts.append((x - pad[0] + (w + pad[0] * 2) * i / 8, y + h + pad[1] + 6 + rnd.randint(-3, 4)))
    pts.append((x - pad[0] - 12, y + h + pad[1] + 6))
    d.polygon([(px + 5, py + 6) for px, py in pts], fill=HITAM3 + (200,))
    d.polygon(pts, fill=warna + (255,))
    _teks3d(lay, (x, y - bb[1]), s, f, isi, dalam=4, stroke=GELAP)
    return y + h + pad[1] * 2 + 6

def _bara(im, seed):
    rnd = random.Random(seed); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for _ in range(140):
        x = rnd.random() ** 1.6 * W * 0.7; y = rnd.randrange(H); r = rnd.choice([1.5, 2, 2.5, 3.5])
        d.ellipse([x - r, y - r * 2.2, x + r, y + r * 2.2], fill=(255, rnd.randrange(120, 200), 40, rnd.randrange(150, 255)))
    glow = lay.filter(ImageFilter.GaussianBlur(4)); im.alpha_composite(glow); im.alpha_composite(lay)

def _sinar(im):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for a, w in ((-0.2, 70), (0.1, 40), (0.35, 90), (0.6, 50)):
        x0 = 120 + a * 600
        d.polygon([(x0, -20), (x0 + w, -20), (x0 + w + 420, H), (x0 + 380, H)], fill=(255, 220, 160, 40))
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(18)))



def rame(kanvas, baris, seri_label):
    """baris: {"utama", "kedua", "pukul", "sub": [..]}; empty lines are skipped."""
    g = Image.new("RGBA", (W, H), (8, 4, 4, 255))
    g.putalpha(_gradasi(W, H, 175, 0, 0.5))
    kanvas.alpha_composite(g)
    _sinar(kanvas)
    _bara(kanvas, baris.get("utama", ""))
    lay = Image.new("RGBA", (820, 780), (0, 0, 0, 0))
    d = ImageDraw.Draw(lay)
    x, maxw, y = 40, 600, 40
    if seri_label:
        y = _pita_kasar(lay, (x + 30, y), seri_label, _fit(d, seri_label, 52, 420)) + 10
    if baris.get("utama"):
        f = _fit(d, baris["utama"], 170, maxw)
        bb = f.getbbox(baris["utama"])
        _teks3d(lay, (x, y - bb[1]), baris["utama"], f, KRIM)
        y += bb[3] - bb[1] + 22
    if baris.get("kedua"):
        f = _fit(d, baris["kedua"], 150, maxw * 0.9)
        bb = f.getbbox(baris["kedua"])
        _teks3d(lay, (x + 40, y - bb[1]), baris["kedua"], f, ((255, 226, 60), (220, 40, 20)))
        y += bb[3] - bb[1] + 30
    if baris.get("pukul"):
        y = _pita_kasar(lay, (x + 20, y), baris["pukul"], _fit(d, baris["pukul"], 92, maxw - 40), isi=(255, 236, 170)) + 18
    sub = [b for b in (baris.get("sub") or []) if b][:2]
    if sub:
        fs = _fit(d, max(sub, key=len), 50, 430)
        for ln in sub:
            bb = fs.getbbox(ln)
            _teks3d(lay, (x + 70, y - bb[1]), ln, fs, KRIM, dalam=3)
            y += bb[3] - bb[1] + 10
    lay = lay.crop((0, 0, 820, min(780, y + 40))).rotate(4, resample=Image.BICUBIC, expand=True)
    sc = min(1, (H - 20) / lay.height)
    lay = lay.resize((round(lay.width * sc), round(lay.height * sc)), Image.LANCZOS)
    kanvas.alpha_composite(lay, (0, (H - lay.height) // 2))


PROMPT_BARIS = """Kamu penulis thumbnail YouTube clickbait yang JUJUR (semua isi harus benar menurut naskah).
Video: "{judul}". Teks thumbnail dari penulis: "{teks}".
Naskah (awal): {awal}

Tulis 4 bagian teks thumbnail, HURUF BESAR, bahasa Indonesia, gaya seru seperti contoh ini:
utama "MERDEKA!", kedua "1945", pukul "ATAU MATI!", sub ["PERTEMPURAN", "AMBARAWA"].
- utama: 1-2 kata paling memancing, maks 13 huruf, boleh pakai "!" atau "?"
- kedua: angka/tahun/fakta pendek, maks 12 huruf
- pukul: kalimat pemukul 2-3 kata, maks 16 huruf
- sub: 2 baris pendek (maks 18 huruf per baris) yang menyebut topik/tempat
Jangan berlebihan sampai tidak benar. Balas JSON {{"utama": "", "kedua": "", "pukul": "", "sub": ["", ""]}}"""


def baris_thumbnail(naskah, ep=None):
    from .common import gemini_json

    teks = naskah.get("thumbnail") or naskah["judul"]
    try:
        d = gemini_json(PROMPT_BARIS.format(judul=naskah["judul"], teks=teks, awal=" ".join(b["teks"] for b in naskah["blok"])[:1500]),
                        temperature=0.6, cadangan=True)
    except Exception as e:  # noqa: BLE001
        print("teks thumbnail gagal:", e)
        d = {}
    bersih = lambda v, n: re.sub(r"\s+", " ", str(v or "")).strip().upper()[:n]  # noqa: E731
    out = {"utama": bersih(d.get("utama"), 16) or bersih(teks, 16), "kedua": bersih(d.get("kedua"), 14),
           "pukul": bersih(d.get("pukul"), 18), "sub": [bersih(x, 22) for x in (d.get("sub") or [])][:2]}
    if not out["sub"] and ep:
        out["sub"] = [ep["kota"].upper()]
    return out


if __name__ == "__main__":
    import sys

    g, teks, judul, dest = sys.argv[1:5]
    buat(g, teks, cari_episode(judul), dest, sys.argv[5] if len(sys.argv) > 5 else "pita")
    print(dest)