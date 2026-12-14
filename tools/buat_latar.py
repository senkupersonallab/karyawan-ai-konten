"""Draws the base pictures for the Kolase background themes ("latar") into motion/public/latar/.
Remotion adds the moving parts on top (clouds, stars, leaves, butterflies, the live globe, page flips).
Run once after changing a theme:  python tools/buat_latar.py [tema ...]  (needs: pip install cairosvg)"""
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
OUT = Path(__file__).resolve().parent.parent / "motion" / "public" / "latar"
FONTS = Path(__file__).resolve().parent.parent / "motion" / "public" / "fonts"
random.seed(7)


def F(s, p=None):
    for c in ([p] if p else []) + [str(FONTS / "Inter-800.ttf"), "DejaVuSans-Bold.ttf"]:
        try:
            return ImageFont.truetype(c, s)
        except OSError:
            continue
    return ImageFont.load_default()


FBI = str(FONTS / "Fredoka-700.ttf")


def fake_photo(seed):
    """Small sepia 'evidence photo' with a landscape silhouette (no real picture needed)."""
    r = random.Random(seed)
    im = grad((225, 205, 170), (150, 120, 90), 400, 320).convert("RGBA")
    d = ImageDraw.Draw(im)
    for k, col in enumerate([(120, 95, 70), (85, 65, 50)]):
        pts = [(0, 320)] + [(x, 200 + k * 50 - r.random() * 90) for x in range(0, 420, 60)] + [(400, 320)]
        d.polygon(pts, fill=col)
    if seed % 2:
        d.rectangle([250, 140, 290, 260], fill=(70, 55, 45)); d.polygon([(240, 140), (300, 140), (270, 100)], fill=(70, 55, 45))
    return grain(im, 14, seed)

def noise(w, h, cells, seed):
    r = np.random.default_rng(seed).random((cells, cells))
    im = Image.fromarray((r * 255).astype("uint8")).resize((w, h), Image.BICUBIC)
    return np.asarray(im).astype(float) / 255

def grad(c1, c2, w=W, h=H, horiz=False):
    t = np.linspace(0, 1, w if horiz else h)
    a = np.array(c1)[None, :] * (1 - t[:, None]) + np.array(c2)[None, :] * t[:, None]
    arr = np.tile(a[None, :, :], (h, 1, 1)) if horiz else np.tile(a[:, None, :], (1, w, 1))
    return Image.fromarray(arr.astype("uint8"))

def grain(im, amt=10, seed=1):
    a = np.asarray(im.convert("RGB")).astype(int)
    n = np.random.default_rng(seed).normal(0, amt, a.shape[:2])[:, :, None]
    return Image.fromarray(np.clip(a + n, 0, 255).astype("uint8"))

def vignette(im, s=0.45):
    y, x = np.mgrid[0:H, 0:W]
    d = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    m = np.clip(1 - s * np.clip(d - 0.5, 0, 1) ** 1.5, 0, 1)
    a = np.asarray(im.convert("RGB")).astype(float) * m[:, :, None]
    return Image.fromarray(a.astype("uint8"))

def shadow_paste(base, layer, xy, off=(10, 16), blur=18, alpha=110):
    a = layer.split()[-1]
    sh = Image.new("RGBA", layer.size, (0, 0, 0, 0))
    sh.putalpha(a.point(lambda v: v * alpha // 255))
    pad = blur * 3
    big = Image.new("RGBA", (layer.width + pad * 2, layer.height + pad * 2), (0, 0, 0, 0))
    big.paste(sh, (pad, pad))
    big = big.filter(ImageFilter.GaussianBlur(blur))
    base.alpha_composite(big, (xy[0] - pad + off[0], xy[1] - pad + off[1]))
    base.alpha_composite(layer, xy)

def rrect(size, r, fill):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], r, fill=fill)
    return im

def text_center(d, cx, y, s, font, fill, stroke=0, sf=None):
    w = d.textlength(s, font=font)
    d.text((cx - w / 2, y), s, font=font, fill=fill, stroke_width=stroke, stroke_fill=sf)


# ---------- 1. meja penjelajah ----------
def bg_meja():
    base = np.zeros((H, W, 3))
    plank = 230
    n = noise(W, H, 40, 3)
    y, x = np.mgrid[0:H, 0:W]
    for i in range(H // plank + 1):
        c = np.array([120, 74, 42]) * (0.85 + 0.3 * random.random())
        m = (y >= i * plank) & (y < (i + 1) * plank)
        g = 0.82 + 0.18 * np.sin(x / 9.0 + 6 * n + i * 3 + np.sin(y / 40.0) * 2)
        base[m] = (c[None, :] * g[m][:, None])
        base[(y == i * plank) | (y == i * plank + 1)] = [55, 32, 18]
    im = Image.fromarray(np.clip(base, 0, 255).astype("uint8"))
    im = grain(im, 8).convert("RGBA")
    # parchment map
    mw, mh = 1000, 1420
    pm = grad((236, 214, 168), (214, 186, 132), mw, mh).convert("RGBA")
    pm = grain(pm, 7, 4).convert("RGBA")
    d = ImageDraw.Draw(pm)
    for gx in range(0, mw, 110): d.line([(gx, 0), (gx, mh)], fill=(150, 120, 80, 90), width=2)
    for gy in range(0, mh, 110): d.line([(0, gy), (mw, gy)], fill=(150, 120, 80, 90), width=2)
    nz = noise(mw, mh, 9, 11)
    land = (nz > 0.6).astype("uint8") * 255
    landim = Image.fromarray(land).filter(ImageFilter.GaussianBlur(2)).point(lambda v: 255 if v > 128 else 0)
    edge = landim.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(5))
    fill = Image.new("RGBA", (mw, mh), (176, 150, 96, 255))
    pm.paste(fill, (0, 0), landim)
    pm.paste(Image.new("RGBA", (mw, mh), (95, 65, 35, 255)), (0, 0), edge)
    d = ImageDraw.Draw(pm)
    pts = [(150, 1250), (260, 1120), (230, 980), (400, 900), (520, 760), (700, 700)]
    for a, b in zip(pts, pts[1:]):
        L = math.dist(a, b); k = int(L / 26)
        for j in range(k):
            if j % 2 == 0:
                t0, t1 = j / k, (j + 1) / k
                d.line([(a[0] + (b[0] - a[0]) * t0, a[1] + (b[1] - a[1]) * t0), (a[0] + (b[0] - a[0]) * t1, a[1] + (b[1] - a[1]) * t1)], fill=(180, 30, 30), width=7)
    cx, cy = 820, 1230
    for ang in range(0, 360, 45):
        r = 120 if ang % 90 == 0 else 70
        a1 = math.radians(ang); a2 = math.radians(ang + 90); a3 = math.radians(ang - 90)
        d.polygon([(cx + r * math.sin(a1), cy - r * math.cos(a1)), (cx + 18 * math.sin(a2), cy - 18 * math.cos(a2)), (cx + 18 * math.sin(a3), cy - 18 * math.cos(a3))], fill=(90, 60, 30) if ang % 90 == 0 else (150, 110, 60))
    d.ellipse([cx - 80, cy - 80, cx + 80, cy + 80], outline=(90, 60, 30), width=3)
    d.text((cx - 14, cy - 170), "U", font=F(40), fill=(90, 60, 30))
    # burnt edges
    a = Image.new("L", (mw, mh), 0)
    ImageDraw.Draw(a).rectangle([30, 30, mw - 30, mh - 30], fill=255)
    a = a.filter(ImageFilter.GaussianBlur(14))
    rough = Image.fromarray((noise(mw, mh, 60, 5) * 255).astype("uint8"))
    border = a.point(lambda v: 255 if v < 250 else 0).filter(ImageFilter.MaxFilter(31))
    holes = ImageChops.multiply(rough.point(lambda v: 0 if v < 70 else 255).convert("L"), border)
    a = ImageChops.subtract(a, ImageChops.multiply(border, rough.point(lambda v: 255 if v < 70 else 0))).filter(ImageFilter.GaussianBlur(1))
    burn = Image.new("RGBA", (mw, mh), (90, 55, 25, 255))
    edgeband = a.point(lambda v: 255 if 0 < v < 200 else 0).filter(ImageFilter.GaussianBlur(6))
    pm = Image.composite(burn, pm, edgeband)
    pm.putalpha(a)
    pm = pm.rotate(-4, resample=Image.BICUBIC, expand=True)
    shadow_paste(im, pm, (W // 2 - pm.width // 2, 300), off=(14, 22), blur=22, alpha=150)
    # brass compass
    cs = 260
    c = Image.new("RGBA", (cs, cs), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.ellipse([0, 0, cs - 1, cs - 1], fill=(184, 140, 60)); d.ellipse([18, 18, cs - 19, cs - 19], fill=(240, 232, 210))
    d.polygon([(cs / 2, 40), (cs / 2 + 16, cs / 2), (cs / 2, cs - 40), (cs / 2 - 16, cs / 2)], fill=(40, 40, 50))
    d.polygon([(cs / 2, 40), (cs / 2 + 16, cs / 2), (cs / 2 - 16, cs / 2)], fill=(200, 40, 40))
    d.ellipse([cs / 2 - 10, cs / 2 - 10, cs / 2 + 10, cs / 2 + 10], fill=(184, 140, 60))
    shadow_paste(im, c.rotate(20, resample=Image.BICUBIC), (870, 1380))
    # pencil
    pc = Image.new("RGBA", (420, 30), (0, 0, 0, 0)); d = ImageDraw.Draw(pc)
    d.rectangle([0, 0, 360, 29], fill=(240, 180, 40)); d.polygon([(360, 0), (419, 15), (360, 29)], fill=(230, 200, 150))
    d.polygon([(400, 10), (419, 15), (400, 20)], fill=(40, 40, 40)); d.rectangle([0, 0, 30, 29], fill=(230, 120, 140))
    shadow_paste(im, pc.rotate(-28, expand=True, resample=Image.BICUBIC), (680, 230), off=(6, 10), blur=6)
    return vignette(im, 0.6)

# ---------- 2. papan detektif ----------
def bg_detektif():
    base = np.zeros((H, W, 3)) + np.array([186, 136, 88])
    r = np.random.default_rng(2)
    spk = r.random((H, W))
    base[spk > 0.93] *= 0.72; base[spk < 0.05] *= 1.12
    n = noise(W, H, 25, 9)[:, :, None]
    base *= 0.9 + 0.2 * n
    im = Image.fromarray(np.clip(base, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.8))
    im = grain(im, 9).convert("RGBA")
    d = ImageDraw.Draw(im)
    fw = 34
    d.rectangle([0, 0, W, fw], fill=(92, 58, 32)); d.rectangle([0, H - fw, W, H], fill=(92, 58, 32))
    d.rectangle([0, 0, fw, H], fill=(110, 70, 38)); d.rectangle([W - fw, 0, W, H], fill=(110, 70, 38))
    # polaroids
    pins = []
    def polaroid(photo, w, rot, xy, cap):
        ph = photo.resize((w, int(w * 0.8)))
        pw = Image.new("RGBA", (w + 30, ph.height + 90), (250, 248, 240, 255))
        pw.paste(ph, (15, 15))
        ImageDraw.Draw(pw).text((25, ph.height + 28), cap, font=F(30, FBI), fill=(40, 40, 60))
        pw = pw.rotate(rot, expand=True, resample=Image.BICUBIC)
        shadow_paste(im, pw, xy, off=(8, 12), blur=10)
        pins.append((xy[0] + pw.width // 2, xy[1] + 22))
    polaroid(fake_photo(1), 300, 7, (60, 330), "BUKTI #1")
    polaroid(fake_photo(2), 280, -6, (700, 360), "lokasi?")
    polaroid(fake_photo(3), 260, -9, (650, 1250), "saksi")
    # sticky notes
    def note(text, xy, rot, color=(255, 234, 110)):
        n = Image.new("RGBA", (250, 230), color + (255,))
        dd = ImageDraw.Draw(n)
        y = 30
        for line in text.split("\n"):
            dd.text((22, y), line, font=F(38, FBI), fill=(50, 40, 80)); y += 52
        n = n.rotate(rot, expand=True, resample=Image.BICUBIC)
        shadow_paste(im, n, xy, off=(6, 10), blur=8)
        pins.append((xy[0] + n.width // 2, xy[1] + 20))
    note("Kenapa?\nSiapa?", (790, 1000), 6)
    note("CEK\nLAGI!", (300, 1290), -4, (160, 230, 255))
    d = ImageDraw.Draw(im)
    order = [0, 1, 3, 2, 4, 0]
    for a, b in zip(order, order[1:]):
        (x1, y1), (x2, y2) = pins[a], pins[b]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + 40
        pts = [((1 - t) ** 2 * x1 + 2 * (1 - t) * t * mx + t * t * x2, (1 - t) ** 2 * y1 + 2 * (1 - t) * t * my + t * t * y2) for t in np.linspace(0, 1, 40)]
        d.line(pts, fill=(80, 10, 10), width=7); d.line(pts, fill=(205, 30, 35), width=4)
    for x, y in pins:
        d.ellipse([x - 16, y - 16, x + 16, y + 16], fill=(120, 10, 15))
        d.ellipse([x - 14, y - 16, x + 12, y + 10], fill=(220, 40, 45))
        d.ellipse([x - 8, y - 11, x - 1, y - 4], fill=(255, 170, 170))
    return vignette(im, 0.5)

# ---------- 3. langit sesuai suasana ----------
def mountains(im, color, seed=3, base=1500, amp=260):
    r = random.Random(seed)
    pts = [(0, H)]
    x = 0
    while x <= W:
        pts.append((x, base - r.random() * amp)); x += r.randint(70, 160)
    pts += [(W, base - 100), (W, H)]
    ImageDraw.Draw(im).polygon(pts, fill=color)

def clouds(im, color, seed=1, n=6, top=300, bottom=1100):
    r = random.Random(seed)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for _ in range(n):
        cx, cy = r.randint(-100, W + 100), r.randint(top, bottom)
        for _ in range(6):
            rx, ry = r.randint(90, 180), r.randint(40, 70)
            ox, oy = r.randint(-160, 160), r.randint(-30, 20)
            d.ellipse([cx + ox - rx, cy + oy - ry, cx + ox + rx, cy + oy + ry], fill=color)
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(14)))

def stars(im, n=220, seed=4, ymax=H):
    r = random.Random(seed); d = ImageDraw.Draw(im)
    for _ in range(n):
        x, y, s = r.randint(0, W), r.randint(0, ymax), r.choice([1, 1, 2, 2, 3])
        a = r.randint(120, 255)
        d.ellipse([x - s, y - s, x + s, y + s], fill=(255, 255, 255, a))

def glow(im, cx, cy, r, color):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    ImageDraw.Draw(lay).ellipse([cx - r, cy - r, cx + r, cy + r], fill=color)
    im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(r * 0.6)))

def bg_langit(mood):
    if mood == "senja":
        im = grad((40, 70, 160), (255, 150, 90)).convert("RGBA")
        glow(im, 540, 1350, 380, (255, 220, 140, 230))
        ImageDraw.Draw(im).ellipse([440, 1250, 640, 1450], fill=(255, 236, 170))
        clouds(im, (255, 190, 170, 150), 1, 7)
        mountains(im, (120, 70, 110), 3, 1520, 300); mountains(im, (70, 40, 80), 8, 1700, 200)
    elif mood == "malam":
        im = grad((15, 10, 45), (95, 50, 150)).convert("RGBA")
        stars(im, 260, 4)
        glow(im, 820, 420, 160, (220, 200, 255, 160))
        d = ImageDraw.Draw(im); d.ellipse([760, 360, 880, 480], fill=(245, 240, 255)); d.ellipse([790, 345, 910, 465], fill=(40, 25, 85, 255))
        clouds(im, (150, 120, 220, 80), 2, 5, 900, 1400)
        mountains(im, (35, 20, 70), 5, 1650, 220)
    elif mood == "sepia":
        im = grad((240, 214, 170), (196, 140, 90)).convert("RGBA")
        im = grain(im, 12, 9).convert("RGBA")
        glow(im, 300, 500, 300, (255, 240, 200, 150))
        clouds(im, (250, 230, 200, 120), 6, 6)
        ray = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(ray)
        for i in range(-12, 8):
            dr.line([(i * 140, 0), (i * 140 + 900, H)], fill=(255, 250, 230, 40), width=36)
        im.alpha_composite(ray.filter(ImageFilter.GaussianBlur(18)))
        mountains(im, (130, 90, 60), 9, 1620, 200)
    else:  # hijau
        im = grad((160, 220, 140), (30, 110, 70)).convert("RGBA")
        glow(im, 540, 300, 380, (240, 255, 200, 170))
        r = random.Random(5); lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        for _ in range(45):
            x, y = r.choice([r.randint(-80, 200), r.randint(880, 1160)]), r.randint(-50, H)
            L = r.randint(120, 260); ang = r.uniform(0, math.pi * 2)
            leaf = Image.new("RGBA", (L, L // 2), (0, 0, 0, 0))
            ImageDraw.Draw(leaf).ellipse([0, 0, L - 1, L // 2 - 1], fill=(20 + r.randint(0, 40), 100 + r.randint(0, 80), 50, 230))
            leaf = leaf.rotate(math.degrees(ang), expand=True)
            lay.alpha_composite(leaf, (max(0, min(W - leaf.width, x)), max(0, min(H - leaf.height, y))))
        im.alpha_composite(lay.filter(ImageFilter.GaussianBlur(3)))
    return im.convert("RGB")

# ---------- 4. jurnal ----------
def bg_jurnal():
    im = grad((60, 38, 26), (35, 22, 15)).convert("RGBA")
    m = 40
    pages = Image.new("RGBA", (W - 2 * m + 40, H - 2 * m), (0, 0, 0, 0))
    pw, ph = pages.size
    pg = grad((246, 236, 212), (234, 220, 188), pw, ph)
    pg = grain(pg, 6, 3).convert("RGBA")
    d = ImageDraw.Draw(pg)
    for y in range(140, ph, 58):
        d.line([(60, y), (pw // 2 - 40, y)], fill=(150, 170, 200, 255), width=2)
        d.line([(pw // 2 + 40, y), (pw - 60, y)], fill=(150, 170, 200, 255), width=2)
    d.line([(110, 0), (110, ph)], fill=(220, 120, 120), width=3)
    d.line([(pw // 2 + 90, 0), (pw // 2 + 90, ph)], fill=(220, 120, 120), width=3)
    # spine shadow
    x = np.arange(pw); s = np.exp(-((x - pw / 2) / 55) ** 2) * 0.45 + np.exp(-((x - pw / 2) / 220) ** 2) * 0.12
    arr = np.asarray(pg).astype(float); arr[:, :, :3] *= (1 - s)[None, :, None]
    pg = Image.fromarray(arr.astype("uint8"))
    # coffee rings
    lay = Image.new("RGBA", pg.size, (0, 0, 0, 0)); dl = ImageDraw.Draw(lay)
    for (cx, cy, r) in [(800, 1500, 130), (190, 470, 90)]:
        dl.ellipse([cx - r, cy - r, cx + r, cy + r], outline=(150, 95, 45, 120), width=14)
        dl.ellipse([cx - r + 10, cy - r + 6, cx + r - 4, cy + r - 2], outline=(150, 95, 45, 60), width=6)
    pg.alpha_composite(lay.filter(ImageFilter.GaussianBlur(2.5)))
    d = ImageDraw.Draw(pg)
    pen = (80, 80, 95)
    # doodles
    d.arc([700, 1300, 900, 1420], 200, 340, fill=pen, width=5)
    d.line([(870, 1340), (905, 1370), (870, 1385)], fill=pen, width=5)
    d.text((120, 1180), "catatan:", font=F(40, FBI), fill=pen)
    for k, wl in enumerate([300, 240, 280]):
        pts = [(130 + x, 1262 + k * 58 + 8 * math.sin(x / 9.0 + k)) for x in range(0, wl, 4)]
        d.line(pts, fill=pen if k < 2 else (190, 60, 60), width=4)
    for k in range(3):
        cx, cy = 860 + k * 50, 440 - k * 20
        d.polygon([(cx, cy - 18), (cx + 6, cy - 4), (cx + 20, cy - 4), (cx + 8, cy + 6), (cx + 12, cy + 20), (cx, cy + 10), (cx - 12, cy + 20), (cx - 8, cy + 6), (cx - 20, cy - 4), (cx - 6, cy - 4)], outline=pen, width=3)
    for t in np.linspace(0, 12, 120):
        pass
    sp = [(560 + (6 + 4 * t) * math.cos(t), 1650 + (6 + 4 * t) * math.sin(t)) for t in np.linspace(0, 14, 200)]
    d.line(sp, fill=pen, width=4)
    # edge pages
    book = Image.new("RGBA", (pw + 24, ph + 18), (0, 0, 0, 0)); db = ImageDraw.Draw(book)
    for k in range(4, 0, -1):
        db.rounded_rectangle([k * 3, k * 3, pw + k * 3, ph + k * 3], 10, fill=(220 - k * 12, 205 - k * 12, 175 - k * 12, 255))
    db.rounded_rectangle([0, 0, pw + 20, ph + 16], 14, outline=(110, 40, 30), width=0)
    book.alpha_composite(pg, (0, 0))
    shadow_paste(im, book, (m - 20, m - 6), off=(10, 18), blur=20, alpha=160)
    # ribbon
    ImageDraw.Draw(im).polygon([(W // 2 + 10, H - 120), (W // 2 + 50, H - 120), (W // 2 + 50, H + 10), (W // 2 + 30, H - 20), (W // 2 + 10, H + 10)], fill=(180, 30, 40))
    return im

# ---------- 5. angkasa (globe is drawn live in Remotion)
def bg_angkasa():
    im = grad((10, 16, 50), (40, 20, 80)).convert("RGBA")
    glow(im, 200, 500, 380, (90, 60, 200, 110))
    glow(im, 900, 900, 300, (40, 120, 200, 90))
    stars(im, 320, 11)
    return im

# ---------- flora & fauna: lush layered jungle
def leaf_sprite(L, wid, color, kind="biasa", seed=0, vein=None):
    """A leaf pointing up, stem at the bottom centre. kind: biasa | monstera | pisang | pakis"""
    r = random.Random(seed)
    S = 3  # supersample
    w, h = int(wid * 2.4) * S, int(L * 1.1) * S
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    cx = w / 2
    bend = r.uniform(-0.25, 0.25) * wid * S
    def mid(t):
        return cx + bend * math.sin(t * math.pi * 0.9), h - 10 * S - t * (L * S)
    vein = vein or tuple(min(255, int(c * 1.35)) for c in color[:3])
    if kind == "pakis":
        pts = [mid(t / 60) for t in range(61)]
        d.line(pts, fill=color, width=5 * S)
        for i in range(4, 58, 3):
            t = i / 60
            x, y = mid(t)
            ln = wid * S * math.sin(math.pi * min(1, t * 1.1)) * 0.9
            for sgn in (-1, 1):
                ex, ey = x + sgn * ln, y - ln * 0.35
                d.polygon([(x, y), (x + sgn * ln * 0.5, y - ln * 0.28 - 7 * S), (ex, ey), (x + sgn * ln * 0.5, y - ln * 0.12 + 7 * S)], fill=color)
        return im.resize((w // S, h // S), Image.LANCZOS)
    left, right = [], []
    for i in range(81):
        t = i / 80
        x, y = mid(t)
        prof = math.sin(math.pi * t) ** (0.6 if kind != "pisang" else 0.25)
        if kind == "pisang":
            prof *= 1 - 0.6 * t ** 3
        ww = wid * S * prof
        left.append((x - ww, y)); right.append((x + ww, y))
    d.polygon(left + right[::-1], fill=color)
    # veins
    d.line([mid(i / 40) for i in range(41)], fill=vein, width=4 * S)
    step = 6 if kind == "pisang" else 9
    for i in range(6, 76, step):
        t = i / 80
        x, y = mid(t)
        ww = wid * S * math.sin(math.pi * t) ** 0.6
        for sgn in (-1, 1):
            d.line([(x, y), (x + sgn * ww * 0.92, y - ww * 0.45)], fill=vein + (150,), width=2 * S)
    if kind == "monstera":  # splits from the edge towards the midrib
        cut = Image.new("L", (w, h), 0); dc = ImageDraw.Draw(cut)
        for i in range(12, 76, 10):
            t = i / 80
            x, y = mid(t)
            ww = wid * S * math.sin(math.pi * t) ** 0.6
            for sgn in (-1, 1):
                dc.line([(x + sgn * ww * 0.35, y - ww * 0.12), (x + sgn * ww * 1.2, y - ww * 0.6)], fill=255, width=int(wid * S * 0.05))
        a = ImageChops.subtract(im.split()[-1], cut)
        im.putalpha(a)
    return im.resize((w // S, h // S), Image.LANCZOS)


def flower(r0, petal, center=(255, 220, 90), n=5, seed=0):
    S = 3
    s = int(r0 * 2.6) * S
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    c = s / 2
    for k in range(n):
        a = 2 * math.pi * k / n + seed
        px, py = c + math.cos(a) * r0 * S * 0.55, c + math.sin(a) * r0 * S * 0.55
        pet = Image.new("RGBA", (s, s), (0, 0, 0, 0))
        ImageDraw.Draw(pet).ellipse([c - r0 * S * 0.62, c - r0 * S * 0.42, c + r0 * S * 0.62, c + r0 * S * 0.42], fill=petal)
        pet = pet.rotate(-math.degrees(a), center=(c, c))
        im.alpha_composite(pet, (int(px - c), int(py - c)))
    d.ellipse([c - r0 * S * 0.22, c - r0 * S * 0.22, c + r0 * S * 0.22, c + r0 * S * 0.22], fill=(180, 30, 60))
    for k in range(7):
        a = k * 0.9
        d.ellipse([c + math.cos(a) * r0 * S * 0.35 - 5 * S, c + math.sin(a) * r0 * S * 0.35 - 5 * S, c + math.cos(a) * r0 * S * 0.35 + 5 * S, c + math.sin(a) * r0 * S * 0.35 + 5 * S], fill=center)
    return im.resize((s // S, s // S), Image.LANCZOS)


def place(base, sprite, x, y, rot, blur=0, shade=0.0, shadow=True):
    sp = sprite.rotate(rot, resample=Image.BICUBIC, expand=True)
    if shade:
        a = np.asarray(sp).astype(float); a[:, :, :3] *= (1 - shade); sp = Image.fromarray(a.astype("uint8"))
    if blur:
        sp = sp.filter(ImageFilter.GaussianBlur(blur))
    xy = (int(x - sp.width / 2), int(y - sp.height / 2))
    if shadow:
        sh = Image.new("RGBA", sp.size, (0, 30, 10, 0)); sh.putalpha(sp.split()[-1].point(lambda v: v * 90 // 255))
        base.alpha_composite(sh.filter(ImageFilter.GaussianBlur(14)), (xy[0] + 12, xy[1] + 18)) if 0 <= xy[0] + 12 else None
    tmp = Image.new("RGBA", base.size, (0, 0, 0, 0))
    tmp.paste(sp, xy, sp)
    base.alpha_composite(tmp)


GREENS = [(28, 110, 60), (40, 140, 70), (60, 160, 80), (22, 90, 55), (90, 175, 70), (18, 120, 90)]


def bg_flora():
    r = random.Random(21)
    im = grad((214, 240, 170), (20, 85, 55)).convert("RGBA")
    glow(im, 560, 120, 520, (255, 255, 210, 200))
    # far jungle silhouettes (blurred, bluish)
    far = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for k in range(55):
        x, y = r.randint(-100, W + 100), r.randint(150, H)
        place(far, leaf_sprite(r.randint(200, 380), r.randint(60, 120), (r.randint(50, 110), r.randint(130, 175), r.randint(80, 120), r.randint(120, 200)), r.choice(["biasa", "pisang", "pakis"]), seed=k),
              x, y, r.uniform(-60, 60), shadow=False)
    im.alpha_composite(far.filter(ImageFilter.GaussianBlur(5)))
    # light rays
    ray = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(ray)
    for i in range(6):
        x0 = 250 + i * 120
        dr.polygon([(x0, -50), (x0 + 60, -50), (x0 - 300 + i * 60, H), (x0 - 420 + i * 60, H)], fill=(255, 255, 220, 45))
    im.alpha_composite(ray.filter(ImageFilter.GaussianBlur(26)))
    # mid layer: big leaves around the edges and bottom, slightly blurred
    mid = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    spots = [(-40, 420, 60), (1120, 380, -60), (-60, 900, 75), (1140, 860, -80), (-30, 1350, 50), (1110, 1350, -55),
             (150, 1900, 15), (540, 2000, 0), (930, 1900, -20), (320, 1780, 30), (760, 1800, -35)]
    for k, (x, y, rot) in enumerate(spots):
        kind = ["monstera", "pisang", "biasa", "pakis"][k % 4]
        place(mid, leaf_sprite(r.randint(420, 620), r.randint(130, 200), GREENS[k % len(GREENS)] + (255,), kind, seed=k + 40),
              x, y, rot + r.uniform(-15, 15), shade=0.1)
    im.alpha_composite(mid.filter(ImageFilter.GaussianBlur(2.2)))
    # hanging vines from the top
    dv = ImageDraw.Draw(im)
    for k, x in enumerate([90, 260, 700, 880, 1010]):
        L = r.randint(380, 760)
        pts = [(x + 18 * math.sin(t / 60 + k), t) for t in range(0, L, 6)]
        dv.line(pts, fill=(40, 95, 45), width=6)
        for t in range(40, L, 55):
            lx = x + 18 * math.sin(t / 60 + k)
            place(im, leaf_sprite(60, 22, (60, 150, 70, 255), seed=t + k), lx + (14 if (t // 55) % 2 else -14), t, 50 if (t // 55) % 2 else -50, shadow=False)
    # front leaves in the corners (sharp)
    for k, (x, y, rot) in enumerate([(-20, 230, 120), (1100, 200, -120), (-40, 1650, 40), (1120, 1620, -45)]):
        place(im, leaf_sprite(520, 190, GREENS[(k + 2) % len(GREENS)] + (255,), ["monstera", "biasa", "pisang", "monstera"][k], seed=k + 90), x, y, rot)
    # flowers
    for k, (x, y, s) in enumerate([(110, 760, 70), (980, 640, 60), (60, 1250, 55), (1020, 1180, 72), (240, 1700, 64), (870, 1720, 58), (520, 1860, 50)]):
        col = [(235, 60, 80), (255, 130, 60), (240, 90, 160), (255, 200, 60)][k % 4]
        place(im, flower(s, col + (255,), seed=k), x, y, r.uniform(0, 70))
    # small yellow blossoms
    dd = ImageDraw.Draw(im)
    for _ in range(40):
        x, y = r.choice([r.randint(0, 220), r.randint(860, W)]), r.randint(300, H)
        dd.ellipse([x - 7, y - 7, x + 7, y + 7], fill=(255, 235, 120, 230))
    return vignette(im, 0.45)



# ---------------------------------------------------------------- v2: busier themes (like the jungle)
PROPS = Path(__file__).resolve().parent / "data" / "latar-props"
STK = Path(__file__).resolve().parent.parent / "motion" / "public" / "stiker"
_cache = {}


def emo(name, size, tint=None, alpha=255):
    """Noto emoji SVG (Apache 2.0) as a picture. name = sticker name or codepoint file in tools/data/latar-props.
    tint: None | "sepia" | (r,g,b) silhouette. Needs cairosvg (pip install cairosvg) - only for this tool."""
    import io
    import cairosvg
    key = (name, size)
    if key not in _cache:
        src = STK / f"{name}.svg"
        if not src.exists():
            src = PROPS / f"{name}.svg"
        png = cairosvg.svg2png(url=str(src), output_width=size, output_height=size, unsafe=True)  # Noto files declare XML entities
        _cache[key] = Image.open(io.BytesIO(png)).convert("RGBA")
    im = _cache[key].copy()
    if tint == "sepia":
        g = im.convert("L")
        a = np.asarray(g).astype(float) / 255
        rgb = np.stack([90 + 150 * a, 60 + 130 * a, 35 + 100 * a], -1)
        out = Image.fromarray(rgb.astype("uint8")).convert("RGBA"); out.putalpha(im.split()[-1]); im = out
    elif tint:
        out = Image.new("RGBA", im.size, tuple(tint) + (255,)); out.putalpha(im.split()[-1]); im = out
    if alpha < 255:
        im.putalpha(im.split()[-1].point(lambda v: v * alpha // 255))
    return im


def put(base, im, x, y, rot=0, shadow=True, blur=0, sh=110):
    sp = im.rotate(rot, resample=Image.BICUBIC, expand=True) if rot else im
    if blur:
        sp = sp.filter(ImageFilter.GaussianBlur(blur))
    xy = (int(x - sp.width / 2), int(y - sp.height / 2))
    if shadow:
        shadow_paste(base, sp, xy, off=(8, 12), blur=10, alpha=sh)
    else:
        base.alpha_composite(sp, xy) if xy[0] >= 0 and xy[1] >= 0 else base.paste(sp, xy, sp)


def dim(im, amt):
    a = np.asarray(im).astype(float); a[:, :, :3] *= (1 - amt)
    return Image.fromarray(a.astype("uint8"))


def tape_strip(w, h, color, rot, pattern=None):
    t = Image.new("RGBA", (w, h), color)
    if pattern:
        d = ImageDraw.Draw(t)
        for x in range(-h, w, 22):
            d.line([(x, h), (x + h, 0)], fill=pattern, width=7)
    return t.rotate(rot, resample=Image.BICUBIC, expand=True)


def clipping(w, h, seed, title=True):
    r = random.Random(seed)
    c = Image.new("RGBA", (w, h), (238, 232, 214, 255))
    d = ImageDraw.Draw(c)
    y = 18
    if title:
        d.rectangle([16, y, w - 16, y + 26], fill=(50, 45, 40)); y += 44
    while y < h - 20:
        col_w = (w - 48) // 2
        for cx in (16, 32 + col_w):
            d.line([(cx, y), (cx + r.randint(col_w // 2, col_w), y)], fill=(120, 112, 100), width=5)
        y += 14
    c = grain(c, 6, seed).convert("RGBA")
    return c


def postage(w, h, seed):
    st = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(st)
    d.rectangle([0, 0, w - 1, h - 1], fill=(240, 228, 200))
    for x in range(0, w, 14):
        d.ellipse([x - 5, -5, x + 5, 5], fill=(0, 0, 0, 0)); d.ellipse([x - 5, h - 5, x + 5, h + 5], fill=(0, 0, 0, 0))
    for y in range(0, h, 14):
        d.ellipse([-5, y - 5, 5, y + 5], fill=(0, 0, 0, 0)); d.ellipse([w - 5, y - 5, w + 5, y + 5], fill=(0, 0, 0, 0))
    col = [(170, 60, 50), (50, 90, 140), (60, 120, 70)][seed % 3]
    d.rectangle([12, 12, w - 13, h - 13], fill=col)
    put(st, emo(["perahu_layar", "1f3db", "candi"][seed % 3], int(w * 0.62), tint=(245, 235, 210)), w // 2, h // 2 - 4, shadow=False)
    return st


def fingerprint(size, color):
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(4, size // 2 - 4, 9):
        d.arc([size / 2 - k * 0.8, size / 2 - k, size / 2 + k * 0.8, size / 2 + k], 200 - k % 40, 520 - k % 60, fill=color, width=4)
    return im


def bg_meja2():
    im = bg_meja().convert("RGBA")
    # pins + more route on the map
    for (x, y) in [(360, 700), (300, 1250)]:
        put(im, emo("1f4cd", 90), x, y - 30, rot=-10)
    # desk props around the map
    put(im, emo("kopi", 230), 120, 330, rot=-15)
    put(im, emo("kaca_pembesar", 260), 940, 560, rot=25)
    put(im, emo("kamera", 250), 1010, 1150, rot=-20)
    put(im, emo("gulungan", 260), 520, 1820, rot=8)
    for k, (x, y) in enumerate([(120, 1600), (180, 1670)]):
        put(im, emo("koin", 110), x, y, rot=k * 30)
    for k, (x, y, rot) in enumerate([(70, 700, -8)]):
        ph = fake_photo(k + 5).resize((200, 160))
        pol = Image.new("RGBA", (230, 230), (250, 248, 240, 255)); pol.paste(ph, (15, 15))
        put(im, pol, x, y, rot=rot)
        put(im, tape_strip(110, 34, (255, 230, 150, 200), 20), x, y - 105, shadow=False)
    return vignette(im, 0.5)


def bg_detektif2():
    base = np.zeros((H, W, 3)) + np.array([186, 136, 88])
    rr = np.random.default_rng(2)
    spk = rr.random((H, W))
    base[spk > 0.93] *= 0.72; base[spk < 0.05] *= 1.12
    base *= 0.9 + 0.2 * noise(W, H, 25, 9)[:, :, None]
    im = grain(Image.fromarray(np.clip(base, 0, 255).astype("uint8")).filter(ImageFilter.GaussianBlur(0.8)), 9).convert("RGBA")
    d = ImageDraw.Draw(im)
    fw = 34
    d.rectangle([0, 0, W, fw], fill=(92, 58, 32)); d.rectangle([0, H - fw, W, H], fill=(92, 58, 32))
    d.rectangle([0, 0, fw, H], fill=(110, 70, 38)); d.rectangle([W - fw, 0, W, H], fill=(110, 70, 38))
    pins = []
    def pin_at(x, y):
        pins.append((x, y))
    # newspaper clippings
    for k, (x, y, w, h, rot) in enumerate([(540, 470, 420, 300, 3), (900, 1330, 300, 340, 5)]):
        put(im, clipping(w, h, k), x, y, rot=rot); pin_at(x, y - h // 2 + 20)
    # polaroids
    def polaroid(seed, w, rot, x, y, cap):
        ph = fake_photo(seed).resize((w, int(w * 0.8)))
        pw = Image.new("RGBA", (w + 30, ph.height + 90), (250, 248, 240, 255))
        pw.paste(ph, (15, 15))
        ImageDraw.Draw(pw).text((25, ph.height + 28), cap, font=F(30, FBI), fill=(40, 40, 60))
        put(im, pw, x, y, rot=rot); pin_at(x, y - pw.height // 2 + 22)
    polaroid(1, 260, 7, 190, 420, "BUKTI #1")
    polaroid(2, 240, -6, 900, 330, "lokasi?")
    polaroid(3, 230, -9, 880, 900, "saksi")
    polaroid(4, 220, 6, 170, 1180, "1923")
    # notes and cards
    def note(text, x, y, rot, color=(255, 234, 110), w=230, h=210):
        n = Image.new("RGBA", (w, h), color + (255,))
        dd = ImageDraw.Draw(n); yy = 26
        for line in text.split("\n"):
            dd.text((20, yy), line, font=F(36, FBI), fill=(50, 40, 80)); yy += 50
        put(im, n, x, y, rot=rot); pin_at(x, y - h // 2 + 18)
    note("Kenapa?\nSiapa?", 420, 820, 6)
    note("CEK\nLAGI!", 640, 1200, -4, (160, 230, 255))
    card = Image.new("RGBA", (300, 190), (255, 255, 250, 255)); dc = ImageDraw.Draw(card)
    for yy in range(50, 190, 28):
        dc.line([(0, yy), (300, yy)], fill=(150, 180, 220), width=2)
    dc.line([(0, 34), (300, 34)], fill=(220, 90, 90), width=3)
    dc.text((14, 2), "RAHASIA", font=F(30), fill=(200, 40, 40))
    put(im, card, 560, 1740, rot=-4); pin_at(560, 1670)
    put(im, emo("kaca_pembesar", 220), 560, 1040, rot=-20)
    d = ImageDraw.Draw(im)
    order = list(range(len(pins))) + [0]
    rng = random.Random(4)
    for a, b in zip(order, order[1:]):
        if rng.random() < 0.2:
            continue
        (x1, y1), (x2, y2) = pins[a], pins[b]
        mx, my = (x1 + x2) / 2, (y1 + y2) / 2 + 40
        pts = [((1 - t) ** 2 * x1 + 2 * (1 - t) * t * mx + t * t * x2, (1 - t) ** 2 * y1 + 2 * (1 - t) * t * my + t * t * y2) for t in np.linspace(0, 1, 40)]
        d.line(pts, fill=(80, 10, 10), width=7); d.line(pts, fill=(205, 30, 35), width=4)
    for k, (x, y) in enumerate(pins):
        put(im, emo("1f4cc", 70), x + 10, y - 14, rot=(k * 17) % 40 - 20, sh=80)
    return vignette(im, 0.5)


def pine(d, x, base, h, color):
    w = h * 0.42
    for k in range(4):
        t = k / 4
        top = base - h + t * h * 0.75
        ww = w * (0.45 + t * 0.55)
        d.polygon([(x, top - h * 0.12), (x - ww / 2, top + h * 0.28), (x + ww / 2, top + h * 0.28)], fill=color)
    d.rectangle([x - h * 0.03, base - h * 0.05, x + h * 0.03, base], fill=color)


def bg_senja2():
    im = grad((52, 72, 168), (255, 160, 96)).convert("RGBA")
    a = np.asarray(im).astype(float)
    y = np.linspace(0, 1, H)[:, None]
    a[:, :, 0] += 40 * np.exp(-((y - 0.62) / 0.12) ** 2)  # pink band above the horizon
    a[:, :, 2] += 30 * np.exp(-((y - 0.5) / 0.15) ** 2)
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8")).convert("RGBA")
    glow(im, 540, 1240, 460, (255, 225, 150, 230))
    sun = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sun)
    for k in range(18):
        ang = k * math.pi / 9
        ds.polygon([(540, 1240), (540 + 1100 * math.cos(ang - 0.04), 1240 + 1100 * math.sin(ang - 0.04)), (540 + 1100 * math.cos(ang + 0.04), 1240 + 1100 * math.sin(ang + 0.04))], fill=(255, 240, 200, 26))
    im.alpha_composite(sun.filter(ImageFilter.GaussianBlur(10)))
    ImageDraw.Draw(im).ellipse([430, 1130, 650, 1350], fill=(255, 238, 180))
    clouds(im, (255, 200, 180, 170), 1, 8, 220, 900)
    clouds(im, (255, 170, 150, 120), 7, 5, 800, 1150)
    for k, (col, base, amp, seed) in enumerate([((205, 120, 140), 1330, 240, 3), ((160, 90, 130), 1430, 250, 5), ((110, 60, 110), 1540, 220, 8), ((70, 38, 80), 1660, 180, 11)]):
        mountains(im, col, seed, base, amp)
    d = ImageDraw.Draw(im)
    r = random.Random(3)
    for k in range(26):
        x = r.choice([r.randint(-20, 330), r.randint(750, 1100)])
        pine(d, x, 1700 + r.randint(0, 60), r.randint(160, 300), (55, 28, 62))
    # lake with reflection
    lake = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dl = ImageDraw.Draw(lake)
    dl.ellipse([180, 1700, 900, 1860], fill=(255, 190, 140, 190))
    for yy in range(1720, 1850, 16):
        dl.line([(320 + (yy % 50), yy), (760 - (yy % 40), yy)], fill=(255, 230, 190, 160), width=3)
    im.alpha_composite(lake.filter(ImageFilter.GaussianBlur(2)))
    # foreground grass + flowers
    d = ImageDraw.Draw(im)
    for k in range(260):
        x = r.randint(-20, W + 20)
        hgt = r.randint(60, 190) * (1.6 if x < 250 or x > 830 else 0.8)
        lean = r.randint(-40, 40)
        d.polygon([(x - 6, H), (x + 6, H), (x + lean, H - hgt)], fill=(40 + r.randint(0, 30), 25, 55 + r.randint(0, 25)))
    for k, (x, y, nm) in enumerate([(70, 1740, "1f33c"), (220, 1800, "1f337"), (980, 1730, "1f338"), (860, 1820, "1f33c"), (1040, 1610, "1f337"), (40, 1590, "1f338")]):
        put(im, dim(emo(nm, 120), 0.35), x, y, rot=r.randint(-20, 20), sh=60)
    # branch with leaves in the top corners
    for (x0, sgn) in [(-20, 1), (1100, -1)]:
        pts = [(x0 + sgn * t * 3.2, 120 + 40 * math.sin(t / 40)) for t in range(0, 60)]
        d.line(pts, fill=(60, 30, 40), width=12)
        for t in range(10, 60, 16):
            put(im, emo(r.choice(["1f342", "1f341", "1f343"]), 110), x0 + sgn * t * 3.2, 150 + 40 * math.sin(t / 40) + (20 if t % 32 else -30), rot=r.randint(-60, 60), sh=60)
    return vignette(im, 0.35)


def bg_malam2():
    im = grad((10, 8, 40), (70, 40, 130)).convert("RGBA")
    # milky way band
    band = np.zeros((H, W, 4))
    yy, xx = np.mgrid[0:H, 0:W]
    dist = np.abs((yy - 300) - (xx * 0.9)) / 260
    n = noise(W, H, 30, 33)
    al = np.clip(np.exp(-dist ** 2) * (0.4 + 0.8 * n) * 150, 0, 160)
    band[:, :, 0] = 190; band[:, :, 1] = 160; band[:, :, 2] = 255; band[:, :, 3] = al
    im.alpha_composite(Image.fromarray(band.astype("uint8")).filter(ImageFilter.GaussianBlur(10)))
    stars(im, 520, 4, 1500)
    r = random.Random(9); d = ImageDraw.Draw(im)
    for _ in range(18):
        x, y = r.randint(0, W), r.randint(0, 1300)
        glow(im, x, y, 14, (255, 255, 255, 180))
        d = ImageDraw.Draw(im); d.line([(x - 18, y), (x + 18, y)], fill=(255, 255, 255, 200), width=2); d.line([(x, y - 18), (x, y + 18)], fill=(255, 255, 255, 200), width=2)
    glow(im, 820, 380, 220, (220, 210, 255, 150))
    put(im, emo("1f315", 230), 820, 380, shadow=False)
    put(im, emo("planet", 170), 900, 760, rot=-15, shadow=False)
    put(im, emo("komet", 150), 140, 470, rot=10, shadow=False)
    clouds(im, (140, 110, 210, 90), 2, 5, 950, 1300)
    mountains(im, (60, 40, 110), 5, 1500, 260)
    mountains(im, (35, 22, 72), 12, 1640, 200)
    d = ImageDraw.Draw(im)
    for k in range(30):
        x = r.choice([r.randint(-20, 300), r.randint(760, 1100)])
        pine(d, x, 1760 + r.randint(0, 80), r.randint(180, 330), (16, 10, 40))
    d.rectangle([0, 1800, W, H], fill=(16, 10, 40))
    glow(im, 860, 1700, 150, (255, 190, 90, 150))
    put(im, emo("tenda", 210), 860, 1700, shadow=False)
    put(im, emo("teleskop", 190), 650, 1740, rot=-5, shadow=False)
    # owl on a branch, top left
    d = ImageDraw.Draw(im)
    d.line([(-10, 760), (240, 720), (330, 735)], fill=(25, 15, 40), width=16)
    put(im, emo("burung_hantu", 150), 160, 660, shadow=False)
    return vignette(im, 0.35)


def bg_sepia2():
    im = grad((242, 220, 178), (196, 146, 96)).convert("RGBA")
    im = grain(im, 12, 9).convert("RGBA")
    glow(im, 300, 500, 320, (255, 245, 210, 150))
    clouds(im, (250, 232, 205, 130), 6, 7, 200, 900)
    ray = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(ray)
    for i in range(-12, 8):
        dr.line([(i * 140, 0), (i * 140 + 900, H)], fill=(255, 250, 230, 40), width=36)
    im.alpha_composite(ray.filter(ImageFilter.GaussianBlur(18)))
    # far: old city / temple silhouettes and sea with sailing ships
    sil = (150, 105, 70)
    put(im, emo("1f3db", 300, tint=sil), 220, 1390, shadow=False)
    put(im, emo("candi", 330, tint=sil), 820, 1380, shadow=False)
    put(im, emo("istana", 260, tint=(165, 120, 80)), 520, 1420, shadow=False)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 1520, W, H], fill=(160, 115, 75))
    for yy in range(1540, 1700, 22):
        d.line([(0, yy), (W, yy)], fill=(185, 140, 95), width=3)
    put(im, emo("perahu_layar", 160, tint="sepia"), 380, 1560, shadow=False)
    put(im, emo("kapal", 190, tint="sepia"), 760, 1580, shadow=False)
    # torn paper + archive props on the edges
    for k, (x, y, w, h, rot) in enumerate([(70, 380, 260, 340, -10), (1010, 300, 240, 300, 12), (1000, 1100, 230, 300, -8), (60, 1030, 220, 280, 9)]):
        pg = Image.new("RGBA", (w, h), (236, 220, 186, 255)); dp = ImageDraw.Draw(pg)
        for yy in range(40, h - 20, 26):
            dp.line([(20, yy), (w - 30 - (yy * 7) % 40, yy)], fill=(140, 110, 80), width=3)
        a = Image.fromarray((noise(w, h, 18, k) * 255).astype("uint8")).point(lambda v: 255 if v > 40 else 0)
        m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rectangle([8, 8, w - 8, h - 8], fill=255)
        pg.putalpha(ImageChops.multiply(m.filter(ImageFilter.GaussianBlur(3)), a.filter(ImageFilter.MaxFilter(3))))
        put(im, pg, x, y, rot=rot)
    for k, (x, y, rot) in enumerate([(870, 560, 10), (190, 1250, -12), (930, 1420, 6)]):
        put(im, postage(150, 180, k), x, y, rot=rot)
    put(im, emo("gulungan", 240, tint="sepia"), 170, 1700, rot=-15)
    put(im, emo("1fab6", 230), 960, 1720, rot=30)
    put(im, emo("jam_pasir", 170, tint="sepia"), 760, 1810, rot=-8)
    put(im, emo("kompas", 170, tint="sepia"), 420, 1810, rot=12)
    d = ImageDraw.Draw(im)
    d.ellipse([560, 1730, 660, 1830], fill=(165, 35, 35)); d.ellipse([578, 1748, 642, 1812], outline=(120, 20, 20), width=5)
    for (x, y, rr) in [(320, 260, 26), (760, 210, 14), (950, 880, 20)]:
        d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(90, 60, 40, 140))
    return vignette(im, 0.45)


def bg_jurnal2():
    im = bg_jurnal().convert("RGBA")
    d = ImageDraw.Draw(im)
    pen = (80, 80, 95)
    # pencil sketches: mountain, sun, little rocket, arrows, stars, swirls
    d.line([(620, 560), (700, 450), (750, 510), (820, 400), (930, 560)], fill=pen, width=4)
    d.line([(700, 450), (690, 480), (715, 470)], fill=pen, width=3)
    d.ellipse([880, 300, 960, 380], outline=pen, width=4)
    for k in range(8):
        a = k * math.pi / 4
        d.line([(920 + 52 * math.cos(a), 340 + 52 * math.sin(a)), (920 + 72 * math.cos(a), 340 + 72 * math.sin(a))], fill=pen, width=4)
    d.polygon([(180, 1500), (200, 1440), (220, 1500)], outline=pen, width=4)
    d.rectangle([186, 1500, 214, 1560], outline=pen, width=4)
    d.line([(180, 1560), (170, 1585)], fill=(220, 120, 60), width=4); d.line([(220, 1560), (230, 1585)], fill=(220, 120, 60), width=4)
    for (x, y) in [(150, 640), (480, 330), (850, 1560)]:
        d.line([(x, y), (x + 120, y - 30)], fill=pen, width=4); d.line([(x + 120, y - 30), (x + 96, y - 44)], fill=pen, width=4); d.line([(x + 120, y - 30), (x + 100, y - 10)], fill=pen, width=4)
    sp = [(870 + (4 + 3 * t) * math.cos(t), 870 + (4 + 3 * t) * math.sin(t)) for t in np.linspace(0, 16, 220)]
    d.line(sp, fill=(70, 110, 190), width=4)
    for k, wl in enumerate([260, 200, 300, 230]):
        pts = [(600 + x, 1230 + k * 58 + 8 * math.sin(x / 9.0 + k)) for x in range(0, wl, 4)]
        d.line(pts, fill=pen if k != 2 else (70, 110, 190), width=4)
    # washi tape, paperclips, pressed flowers, sticky tabs, pencil, ruler
    put(im, tape_strip(260, 64, (255, 160, 170, 190), -35, pattern=(255, 255, 255, 120)), 90, 90, shadow=False)
    put(im, tape_strip(240, 60, (140, 200, 255, 190), 35, pattern=(255, 255, 255, 120)), 990, 80, shadow=False)
    put(im, tape_strip(240, 60, (255, 220, 110, 200), -8), 820, 1880, shadow=False)
    put(im, emo("1f4ce", 140), 70, 560, rot=15)
    put(im, emo("1f4ce", 130), 1000, 980, rot=-70)
    put(im, emo("1f338", 140), 120, 880, rot=20, sh=60)
    put(im, emo("1f33c", 120), 980, 700, rot=-10, sh=60)
    put(im, emo("1f343", 160), 160, 1000, rot=40, sh=60)
    put(im, emo("270f", 260), 420, 1830, rot=-40)
    put(im, emo("1f4cf", 260), 990, 1300, rot=80)
    for k, col in enumerate([(255, 120, 120), (255, 205, 80), (120, 200, 160), (130, 170, 255)]):
        tab = Image.new("RGBA", (70, 110), col + (255,))
        im.alpha_composite(tab, (W - 70, 420 + k * 150))
    # small taped polaroid
    ph = fake_photo(8).resize((190, 150))
    pol = Image.new("RGBA", (220, 220), (250, 248, 240, 255)); pol.paste(ph, (15, 15))
    put(im, pol, 190, 1250, rot=-8)
    put(im, tape_strip(120, 36, (200, 230, 170, 200), 15), 190, 1140, shadow=False)
    put(im, emo("bintang", 80), 300, 470, rot=10, sh=50)
    put(im, emo("hati", 70), 760, 1650, rot=-10, sh=50)
    return im


def bg_angkasa2():
    im = grad((8, 10, 40), (36, 16, 70)).convert("RGBA")
    for (cx, cy, rr, col, sd) in [(250, 450, 520, (130, 60, 200), 41), (900, 300, 420, (40, 140, 200), 42), (700, 900, 480, (220, 70, 140), 43)]:
        lay = np.zeros((H, W, 4))
        yy, xx = np.mgrid[0:H, 0:W]
        dd = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / rr
        n = noise(W, H, 18, sd)
        lay[:, :, 0], lay[:, :, 1], lay[:, :, 2] = col
        lay[:, :, 3] = np.clip(np.exp(-dd ** 2) * (0.3 + 0.9 * n) * 130, 0, 150)
        im.alpha_composite(Image.fromarray(lay.astype("uint8")).filter(ImageFilter.GaussianBlur(14)))
    stars(im, 600, 11)
    r = random.Random(5)
    for _ in range(22):
        x, y = r.randint(0, W), r.randint(0, 1200)
        glow(im, x, y, 12, (255, 255, 255, 200))
        d = ImageDraw.Draw(im); d.line([(x - 16, y), (x + 16, y)], fill=(255, 255, 255, 220), width=2); d.line([(x, y - 16), (x, y + 16)], fill=(255, 255, 255, 220), width=2)
    put(im, emo("planet", 260), 920, 470, rot=-10, shadow=False)
    put(im, emo("bulan", 150), 140, 330, rot=-20, shadow=False)
    put(im, emo("komet", 170), 130, 600, rot=0, shadow=False)
    put(im, emo("roket", 160), 120, 820, rot=35, shadow=False)
    put(im, emo("1f31f", 90), 980, 1000, shadow=False)
    put(im, emo("2728", 80), 480, 560, shadow=False)
    put(im, emo("1f4ab", 90), 980, 820, shadow=False)
    return im


# ---------------------------------------------------------------- v3: kategori baru (kuliner, satwa, tubuh, laut, stadion, teknologi)
def tiles(w, h, size, c1, c2, grout, seed=1):
    """Glazed wall tiles: each tile a slightly different shade, with a soft highlight."""
    r = random.Random(seed)
    im = Image.new("RGBA", (w, h), grout + (255,)); d = ImageDraw.Draw(im)
    for ty in range(0, h, size):
        off = (size // 2) if (ty // size) % 2 else 0
        for tx in range(-off, w, size * 2):
            t = r.random()
            col = tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))
            d.rounded_rectangle([tx + 4, ty + 4, tx + size * 2 - 4, ty + size - 4], 10, fill=col)
            d.line([(tx + 16, ty + 14), (tx + size * 2 - 40, ty + 14)], fill=tuple(min(255, c + 28) for c in col), width=5)
    return im


def ramen_bowl(s):
    """Bowl of noodles (mi) seen from the side, drawn here (no Noto picture for it in the repo)."""
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([s * .08, s * .28, s * .92, s * .52], fill=(240, 190, 90))
    for k in range(9):
        y = s * .33 + k * s * .017
        d.arc([s * .14, y - s * .05, s * .86, y + s * .05], 0, 180, fill=(255, 226, 140), width=max(2, s // 70))
    d.ellipse([s * .55, s * .3, s * .75, s * .42], fill=(255, 250, 240)); d.ellipse([s * .61, s * .33, s * .69, s * .39], fill=(255, 190, 40))
    d.ellipse([s * .22, s * .31, s * .4, s * .4], fill=(90, 170, 70))
    d.pieslice([s * .06, s * .1, s * .94, s * .86], 0, 180, fill=(200, 60, 50))
    d.arc([s * .06, s * .1, s * .94, s * .86], 20, 160, fill=(240, 220, 200), width=max(3, s // 40))
    d.rectangle([s * .36, s * .8, s * .64, s * .86], fill=(160, 40, 35))
    d.line([(s * .62, s * .05), (s * .5, s * .45)], fill=(140, 90, 50), width=max(4, s // 30))
    d.line([(s * .7, s * .06), (s * .55, s * .45)], fill=(160, 105, 60), width=max(4, s // 30))
    return im


def bg_dapur():
    """Dapur: dinding ubin hijau tua, rak bumbu di sisi, meja kayu dengan bahan masakan di bawah (kuliner)."""
    im = tiles(W, H, 120, (34, 92, 84), (48, 116, 102), (22, 60, 56), 3)
    im = grain(im, 6, 3).convert("RGBA")
    glow(im, 540, 700, 520, (255, 220, 160, 70))
    d = ImageDraw.Draw(im)
    # hanging rail with utensils, top left and right
    d.rectangle([40, 470, 300, 486], fill=(170, 130, 70)); d.rectangle([780, 470, 1040, 486], fill=(170, 130, 70))
    for x, ln, kind in [(80, 230, "sendok"), (150, 260, "spatula"), (225, 210, "sendok"), (820, 220, "spatula"), (895, 250, "sendok"), (970, 200, "spatula")]:
        d.line([(x, 478), (x, 478 + 30)], fill=(90, 80, 70), width=4)
        d.rounded_rectangle([x - 7, 505, x + 7, 505 + ln], 6, fill=(120, 80, 45))
        if kind == "sendok":
            d.ellipse([x - 30, 495 + ln, x + 30, 575 + ln], fill=(190, 195, 205)); d.ellipse([x - 20, 505 + ln, x + 20, 560 + ln], fill=(150, 158, 170))
        else:
            d.rounded_rectangle([x - 32, 495 + ln, x + 32, 590 + ln], 10, fill=(60, 60, 66))
            for k in range(3):
                d.line([(x - 18 + k * 18, 510 + ln), (x - 18 + k * 18, 575 + ln)], fill=(30, 30, 34), width=6)
    # spice shelves on both edges
    for sx in (0, W - 190):
        d.rectangle([sx, 960, sx + 190, 980], fill=(150, 105, 60)); d.rectangle([sx, 1200, sx + 190, 1220], fill=(150, 105, 60))
        for k, sy in enumerate((960, 1200)):
            for j in range(3):
                jx = sx + 20 + j * 56
                col = [(200, 60, 40), (230, 170, 40), (120, 70, 40), (90, 140, 60), (220, 120, 50), (240, 220, 180)][(j + k * 3 + sx) % 6]
                d.rounded_rectangle([jx, sy - 110, jx + 46, sy], 8, fill=(225, 235, 235))
                d.rounded_rectangle([jx + 4, sy - 70, jx + 42, sy - 4], 6, fill=col)
                d.rectangle([jx + 2, sy - 124, jx + 44, sy - 108], fill=(160, 40, 40) if j % 2 else (60, 60, 70))
    # wooden counter with a checked cloth along the front
    top = 1500
    wood = np.zeros((H - top, W, 3)); yy, xx = np.mgrid[0:H - top, 0:W]
    n = noise(W, H - top, 30, 8)
    g = 0.82 + 0.18 * np.sin(xx / 14.0 + 7 * n + np.sin(yy / 50.0) * 2)
    wood[:] = np.array([150, 98, 56]) * g[:, :, None]
    im.paste(Image.fromarray(np.clip(wood, 0, 255).astype("uint8")), (0, top))
    d = ImageDraw.Draw(im)
    d.rectangle([0, top - 10, W, top + 14], fill=(110, 68, 36))
    cloth = Image.new("RGBA", (W, 170), (245, 240, 230, 255)); dc = ImageDraw.Draw(cloth)
    for cx in range(0, W, 56):
        for cy in range(0, 170, 56):
            if (cx // 56 + cy // 56) % 2 == 0:
                dc.rectangle([cx, cy, cx + 55, cy + 55], fill=(200, 50, 50, 255))
    im.alpha_composite(cloth, (0, H - 170))
    # cutting board, bowls and ingredients on the counter
    board = Image.new("RGBA", (420, 230), (0, 0, 0, 0))
    ImageDraw.Draw(board).rounded_rectangle([0, 0, 419, 229], 40, fill=(214, 168, 108))
    ImageDraw.Draw(board).ellipse([360, 95, 395, 130], fill=(150, 105, 60))
    put(im, board, 300, 1640, rot=-6)
    put(im, emo("cabai", 130), 230, 1610, rot=-30)
    put(im, emo("cabai", 110), 330, 1660, rot=20)
    put(im, ramen_bowl(300), 760, 1580)
    put(im, emo("nasi", 220), 560, 1700, rot=4)
    put(im, emo("kelapa", 170), 980, 1700, rot=-10)
    put(im, emo("pisang", 170), 110, 1760, rot=25)
    put(im, emo("padi", 150), 990, 1470, rot=8, sh=70)
    put(im, emo("kopi", 140), 70, 1420, rot=-6)
    put(im, emo("1f33f", 150), 960, 860, rot=-15, sh=60)
    put(im, emo("1f33f", 140), 110, 880, rot=15, sh=60)
    return vignette(im, 0.45)


def acacia(d, x, base, s, color):
    d.line([(x, base), (x - s * .05, base - s * .45), (x - s * .25, base - s * .7)], fill=color, width=int(s * .05))
    d.line([(x - s * .04, base - s * .45), (x + s * .2, base - s * .72)], fill=color, width=int(s * .04))
    for (ox, oy, rx, ry) in [(-.32, -.74, .3, .07), (.05, -.8, .38, .08), (.28, -.74, .26, .06), (-.1, -.86, .25, .05)]:
        d.ellipse([x + (ox - rx) * s, base + (oy - ry) * s, x + (ox + rx) * s, base + (oy + ry) * s], fill=color)


def bg_satwa():
    """Sabana sore: langit jingga, pohon akasia, siluet satwa di cakrawala, rumput tinggi di depan (hewan)."""
    im = grad((70, 48, 98), (246, 168, 72)).convert("RGBA")
    a = np.asarray(im).astype(float); y = np.linspace(0, 1, H)[:, None]
    a[:, :, 1] += 30 * np.exp(-((y - 0.68) / 0.1) ** 2)
    im = Image.fromarray(np.clip(a, 0, 255).astype("uint8")).convert("RGBA")
    glow(im, 680, 1260, 420, (255, 220, 140, 220))
    ImageDraw.Draw(im).ellipse([560, 1140, 800, 1380], fill=(255, 236, 170))
    # far plains
    mountains(im, (196, 120, 70), 21, 1420, 70)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 1440, W, H], fill=(178, 108, 52))
    sil = (70, 38, 40)
    # animal silhouettes on the horizon
    for name, x, yb, s in [("jerapah", 220, 1450, 260), ("gajah", 880, 1455, 230), ("badak", 560, 1460, 130), ("kanguru", 370, 1462, 110), ("jerapah", 700, 1458, 170)]:
        put(im, emo(name, s, tint=sil), x, yb - s // 2 + 10, shadow=False)
    acacia(d, 90, 1460, 520, (60, 32, 36))
    acacia(d, 1010, 1470, 420, (60, 32, 36))
    # ground bands + dust
    for k, (col, top) in enumerate([((160, 92, 44), 1530), ((140, 78, 38), 1640), ((118, 64, 32), 1760)]):
        pts = [(0, H), (0, top)] + [(x, top + 18 * math.sin(x / 90 + k * 2)) for x in range(0, W + 40, 40)] + [(W, H)]
        d.polygon(pts, fill=col)
    # tall grass in front (darker at the edges)
    r = random.Random(17)
    for k in range(340):
        x = r.randint(-20, W + 20)
        edge = x < 260 or x > 820
        hgt = r.randint(70, 220) * (1.7 if edge else 0.7)
        lean = r.randint(-50, 50)
        c = (90 + r.randint(0, 40), 50 + r.randint(0, 20), 30)
        d.polygon([(x - 7, H), (x + 7, H), (x + lean, H - hgt)], fill=c)
    # close animals peeking in from the edges, coloured
    put(im, emo("komodo", 300), 170, 1720, rot=4)
    put(im, emo("merak", 230), 940, 1690, rot=-4)
    put(im, emo("elang", 150), 860, 560, rot=-12, shadow=False)
    put(im, emo("burung", 110), 220, 640, rot=10, shadow=False)
    put(im, emo("orangutan", 200), 120, 1150, rot=8)
    return vignette(im, 0.45)


def blood_cell(s, col=(200, 40, 55)):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([0, 0, s - 1, s - 1], fill=col)
    d.ellipse([s * .25, s * .25, s * .75, s * .75], fill=tuple(max(0, c - 45) for c in col))
    d.arc([s * .08, s * .06, s * .7, s * .6], 200, 290, fill=(255, 170, 170), width=max(2, s // 14))
    return im


def helix(im, x0, y0, y1, amp, color1, color2, phase=0.0):
    d = ImageDraw.Draw(im)
    for y in range(y0, y1, 34):
        t = (y - y0) / 70 + phase
        xa, xb = x0 + amp * math.sin(t), x0 - amp * math.sin(t)
        d.line([(xa, y), (xb, y)], fill=(255, 255, 255, 90), width=5)
        for xx, col in ((xa, color1), (xb, color2)):
            d.ellipse([xx - 12, y - 12, xx + 12, y + 12], fill=col)


def bg_tubuh():
    """Tubuh manusia: biru tua seperti layar lab, sel darah, untai DNA di tepi, jaringan saraf samar (tubuh, kesehatan)."""
    im = grad((12, 34, 70), (20, 70, 96)).convert("RGBA")
    for (cx, cy, rr, col, sd) in [(200, 500, 520, (40, 150, 200), 51), (880, 1300, 560, (200, 60, 110), 52)]:
        lay = np.zeros((H, W, 4)); yy, xx = np.mgrid[0:H, 0:W]
        dd = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2) / rr
        lay[:, :, 0], lay[:, :, 1], lay[:, :, 2] = col
        lay[:, :, 3] = np.clip(np.exp(-dd ** 2) * (0.4 + 0.8 * noise(W, H, 16, sd)) * 110, 0, 130)
        im.alpha_composite(Image.fromarray(lay.astype("uint8")).filter(ImageFilter.GaussianBlur(16)))
    # faint hexagon grid (molecules)
    hx = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dh = ImageDraw.Draw(hx)
    R = 60
    for row in range(-1, H // int(R * 1.5) + 2):
        for col in range(-1, W // int(R * 1.73) + 2):
            cx = col * R * 1.732 + (R * .866 if row % 2 else 0); cy = row * R * 1.5
            pts = [(cx + R * math.cos(math.radians(60 * k + 30)), cy + R * math.sin(math.radians(60 * k + 30))) for k in range(7)]
            dh.line(pts, fill=(150, 220, 255, 26), width=2)
    im.alpha_composite(hx)
    # neurons: thin branching lines with glowing ends
    r = random.Random(12)
    nl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dn = ImageDraw.Draw(nl)
    for k in range(9):
        x, y = r.choice([r.randint(0, 260), r.randint(820, W)]), r.randint(450, 1500)
        for _ in range(4):
            ang = r.uniform(0, 2 * math.pi); L = r.randint(80, 200)
            x2, y2 = x + L * math.cos(ang), y + L * math.sin(ang)
            dn.line([(x, y), (x2, y2)], fill=(140, 230, 255, 110), width=3)
            dn.ellipse([x2 - 6, y2 - 6, x2 + 6, y2 + 6], fill=(170, 240, 255, 180))
        dn.ellipse([x - 16, y - 16, x + 16, y + 16], fill=(120, 220, 255, 160))
    im.alpha_composite(nl.filter(ImageFilter.GaussianBlur(1.2)))
    helix(im, 70, 420, 1500, 46, (255, 110, 140), (110, 210, 255))
    helix(im, W - 70, 520, 1580, 46, (255, 210, 90), (140, 255, 190), 1.4)
    # blood cells drifting near the edges, a few out of focus
    for k in range(16):
        s = r.randint(60, 150)
        x = r.choice([r.randint(150, 300), r.randint(780, 930)]); y = r.randint(380, 1800)
        cell = blood_cell(s)
        put(im, cell, x, y, rot=r.randint(0, 180), shadow=False, blur=0 if k % 3 else 4)
    # organs and lab tools around the edges
    put(im, emo("otak", 190), 900, 600, rot=10)
    put(im, emo("jantung", 190), 160, 1330, rot=-8)
    put(im, emo("mata", 150), 180, 700, rot=-6)
    put(im, emo("tulang", 200), 930, 1110, rot=30)
    put(im, emo("mikroskop", 230), 170, 1720, rot=4)
    put(im, emo("dna", 190), 900, 1680, rot=-10)
    put(im, emo("virus", 110), 560, 1820, rot=0, sh=60)
    put(im, emo("obat", 120), 420, 1760, rot=-25, sh=70)
    return vignette(im, 0.4)


def bg_laut():
    """Bawah laut: sinar dari permukaan, gelembung, rumput laut, karang, ikan, kapal karam samar (laut, samudra)."""
    im = grad((28, 132, 170), (6, 24, 64)).convert("RGBA")
    # surface shimmer at the very top
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
    for k in range(26):
        y = 30 + k * 9
        ds.line([(x, y + 6 * math.sin(x / 40 + k)) for x in range(0, W + 20, 20)], fill=(200, 245, 255, 70 - k * 2), width=4)
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(2)))
    # light rays
    ray = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(ray)
    for i in range(7):
        x0 = 120 + i * 140
        dr.polygon([(x0, -20), (x0 + 70, -20), (x0 + 260 - i * 20, H * .8), (x0 + 60 - i * 20, H * .8)], fill=(190, 240, 255, 34))
    im.alpha_composite(ray.filter(ImageFilter.GaussianBlur(24)))
    # far silhouettes: whale, school of fish, sunken ship
    deep = (16, 62, 100)
    put(im, emo("paus", 380, tint=deep), 770, 640, shadow=False, blur=2)
    r = random.Random(31)
    for k in range(22):
        put(im, emo("ikan", 46, tint=(30, 90, 130)), 150 + r.randint(0, 300), 1000 + r.randint(0, 160), rot=r.randint(-8, 8), shadow=False)
    put(im, emo("kapal", 380, tint=(14, 44, 76)), 760, 1430, rot=-18, shadow=False, blur=1.5)
    # sea floor
    d = ImageDraw.Draw(im)
    pts = [(0, H)] + [(x, 1640 + 40 * math.sin(x / 130) + 20 * math.sin(x / 47)) for x in range(0, W + 30, 30)] + [(W, H)]
    d.polygon(pts, fill=(196, 170, 120))
    # seaweed along the edges
    for k, (x, h, col) in enumerate([(40, 900, (40, 130, 80)), (110, 700, (60, 160, 90)), (180, 520, (30, 110, 70)), (900, 640, (40, 140, 80)), (980, 880, (60, 160, 90)), (1050, 560, (30, 110, 70))]):
        pts = [(x + 26 * math.sin(t / 70 + k), H - t) for t in range(0, h, 10)]
        d.line(pts, fill=col, width=22)
        for t in range(60, h, 80):
            lx, ly = x + 26 * math.sin(t / 70 + k), H - t
            d.ellipse([lx - 34, ly - 14, lx + 6, ly + 8], fill=col); d.ellipse([lx - 6, ly - 30, lx + 34, ly - 8], fill=col)
    # coral reef (drawn) on the floor
    for k, (x, col) in enumerate([(300, (255, 110, 120)), (470, (255, 170, 80)), (640, (200, 110, 220)), (800, (255, 120, 150))]):
        base = 1760 + (k % 2) * 30
        for j in range(5):
            ang = -math.pi / 2 + (j - 2) * 0.38
            L = 90 + (j % 3) * 30
            x2, y2 = x + L * math.cos(ang), base + L * math.sin(ang)
            d.line([(x, base), (x2, y2)], fill=col, width=18)
            d.ellipse([x2 - 16, y2 - 16, x2 + 16, y2 + 16], fill=col)
    put(im, emo("kerang", 130), 380, 1860, rot=-10)
    put(im, emo("kepiting", 150), 700, 1850, rot=6)
    put(im, emo("jangkar", 160, tint=(40, 70, 90)), 940, 1800, rot=-30)
    # colourful fish near the edges
    put(im, emo("ikan_tropis", 170), 920, 1180, rot=-6)
    put(im, emo("ikan_tropis", 130), 150, 1340, rot=8)
    put(im, emo("gurita", 190), 170, 1600, rot=-4)
    put(im, emo("lumba", 200), 180, 600, rot=-12, shadow=False)
    put(im, emo("hiu", 190), 920, 960, rot=4, shadow=False, blur=1)
    put(im, emo("udang", 100), 560, 1800, rot=20)
    # bubbles
    dd = ImageDraw.Draw(im)
    for k in range(70):
        x, y, s = r.choice([r.randint(20, 300), r.randint(780, W - 20)]), r.randint(300, 1700), r.randint(6, 26)
        dd.ellipse([x - s, y - s, x + s, y + s], outline=(220, 250, 255, 170), width=3)
        dd.ellipse([x - s * .5, y - s * .6, x - s * .1, y - s * .2], fill=(255, 255, 255, 170))
    return vignette(im, 0.4)


def shuttle(s):
    im = Image.new("RGBA", (s, s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(s * .2, s * .1), (s * .8, s * .1), (s * .6, s * .7), (s * .4, s * .7)], fill=(250, 250, 245))
    for k in range(5):
        x = s * (.24 + k * .13)
        d.line([(x, s * .12), (s * .5 + (x - s * .5) * .3, s * .68)], fill=(200, 200, 205), width=max(2, s // 60))
    d.rectangle([s * .38, s * .64, s * .62, s * .7], fill=(220, 40, 50))
    d.pieslice([s * .38, s * .6, s * .62, s * .9], 0, 180, fill=(250, 245, 230))
    return im


def bg_stadion():
    """Stadion malam: lampu sorot, tribun penonton, lapangan hijau, piala dan medali (olahraga)."""
    im = grad((10, 16, 48), (36, 40, 96)).convert("RGBA")
    stars(im, 120, 61, 600)
    d = ImageDraw.Draw(im)
    # floodlight towers in the top corners with beams
    beams = Image.new("RGBA", (W, H), (0, 0, 0, 0)); db = ImageDraw.Draw(beams)
    for (x, sgn) in [(120, 1), (960, -1)]:
        db.polygon([(x, 330), (x + sgn * 30, 330), (540 + sgn * 380, 1500), (540 - sgn * 120, 1500)], fill=(255, 250, 215, 46))
    im.alpha_composite(beams.filter(ImageFilter.GaussianBlur(30)))
    d = ImageDraw.Draw(im)
    for (x, sgn) in [(120, 1), (960, -1)]:
        d.line([(x, 340), (x - sgn * 30, 1100)], fill=(60, 66, 90), width=18)
        d.rounded_rectangle([x - 90, 230, x + 90, 350], 10, fill=(70, 76, 100))
        for j in range(3):
            for i in range(4):
                cx, cy = x - 66 + i * 44, 254 + j * 34
                glow(im, cx, cy, 22, (255, 250, 210, 160))
                ImageDraw.Draw(im).ellipse([cx - 14, cy - 12, cx + 14, cy + 12], fill=(255, 252, 230))
    d = ImageDraw.Draw(im)
    # stands: tiers of crowd dots
    r = random.Random(41)
    for tier in range(9):
        y = 1050 + tier * 46
        d.rectangle([0, y, W, y + 46], fill=(40 + tier * 4, 44 + tier * 4, 80 + tier * 3))
        for x in range(8, W, 22):
            c = r.choice([(230, 60, 60), (255, 255, 255), (250, 200, 60), (80, 150, 240), (240, 130, 60), (60, 60, 70)])
            d.ellipse([x - 8 + r.randint(-3, 3), y + 6, x + 8, y + 22], fill=c)
            d.rectangle([x - 9, y + 22, x + 9, y + 44], fill=tuple(int(v * .6) for v in c))
    # flags and a banner over the stands
    for x, c in [(160, (220, 40, 50)), (420, (255, 255, 255)), (680, (220, 40, 50)), (930, (255, 255, 255))]:
        d.line([(x, 1050), (x, 960)], fill=(200, 200, 210), width=5)
        d.polygon([(x, 960), (x + 70, 975), (x, 1000)], fill=c)
    d.rectangle([0, 1462, W, 1500], fill=(20, 24, 50))
    for x in range(0, W, 160):
        d.rectangle([x + 10, 1468, x + 150, 1494], fill=[(220, 40, 50), (255, 200, 40), (40, 120, 220)][(x // 160) % 3])
    # pitch with stripes and lines in perspective
    for k in range(8):
        y0, y1 = 1500 + k * 55, 1500 + (k + 1) * 55
        d.rectangle([0, y0, W, y1], fill=(46, 140, 70) if k % 2 else (56, 156, 78))
    d.line([(0, 1580), (W, 1580)], fill=(235, 245, 235), width=6)
    d.arc([300, 1720, 780, 2100], 180, 360, fill=(235, 245, 235), width=6)
    d.line([(540, 1580), (540, H)], fill=(235, 245, 235), width=6)
    # props in the corners
    put(im, emo("piala", 230), 170, 1700, rot=-6)
    put(im, emo("bola", 170), 920, 1760, rot=0)
    put(im, emo("medali", 170), 930, 620, rot=10)
    put(im, shuttle(170), 150, 640, rot=-25)
    put(im, emo("bendera_finish", 150), 560, 1830, rot=-8)
    # confetti
    for k in range(110):
        x, y = r.randint(0, W), r.randint(380, 1000)
        c = r.choice([(255, 80, 90), (255, 210, 60), (90, 200, 255), (130, 240, 140), (255, 255, 255)])
        a = r.uniform(0, math.pi); L = r.randint(8, 18)
        d.line([(x, y), (x + L * math.cos(a), y + L * math.sin(a))], fill=c, width=6)
    return vignette(im, 0.35)


def bg_teknologi():
    """Teknologi: cetak biru dengan jalur sirkuit menyala, chip, gawai dan satelit di tepi (teknologi, penemuan modern)."""
    im = grad((8, 30, 78), (4, 16, 44)).convert("RGBA")
    d = ImageDraw.Draw(im)
    for x in range(0, W, 30):
        d.line([(x, 0), (x, H)], fill=(60, 110, 190, 40 if x % 150 else 90), width=1 if x % 150 else 2)
    for y in range(0, H, 30):
        d.line([(0, y), (W, y)], fill=(60, 110, 190, 40 if y % 150 else 90), width=1 if y % 150 else 2)
    # circuit traces (orthogonal paths with pads), glowing
    r = random.Random(77)
    tr = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dt = ImageDraw.Draw(tr)
    for k in range(34):
        x = r.choice([r.randint(0, 300), r.randint(780, W)]) // 30 * 30
        y = r.randint(300, 1880) // 30 * 30
        pts = [(x, y)]
        for _ in range(r.randint(2, 5)):
            if r.random() < .5:
                x += r.choice([-1, 1]) * r.randint(2, 7) * 30
            else:
                y += r.choice([-1, 1]) * r.randint(2, 7) * 30
            x = max(0, min(W, x)); pts.append((x, y))
        col = r.choice([(80, 220, 255), (120, 255, 200), (255, 200, 90)])
        dt.line(pts, fill=col + (200,), width=5)
        for (px, py) in (pts[0], pts[-1]):
            dt.ellipse([px - 11, py - 11, px + 11, py + 11], outline=col + (255,), width=5)
    glowl = tr.filter(ImageFilter.GaussianBlur(8))
    im.alpha_composite(glowl); im.alpha_composite(glowl); im.alpha_composite(tr)
    # chips
    d = ImageDraw.Draw(im)
    for (cx, cy, s) in [(160, 1010, 150), (930, 1420, 170)]:
        for j in range(6):
            o = -s / 2 + 15 + j * (s - 30) / 5
            for (a, b) in [((cx + o, cy - s / 2 - 24), (cx + o, cy - s / 2)), ((cx + o, cy + s / 2), (cx + o, cy + s / 2 + 24)),
                           ((cx - s / 2 - 24, cy + o), (cx - s / 2, cy + o)), ((cx + s / 2, cy + o), (cx + s / 2 + 24, cy + o))]:
                d.line([a, b], fill=(200, 210, 220), width=6)
        d.rounded_rectangle([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], 14, fill=(30, 36, 48), outline=(90, 200, 255), width=4)
        d.rounded_rectangle([cx - s / 4, cy - s / 4, cx + s / 4, cy + s / 4], 8, outline=(90, 200, 255), width=3)
    # blueprint sketch of a satellite dish, top left
    d.arc([60, 450, 300, 650], 200, 340, fill=(170, 210, 255), width=4)
    d.line([(180, 560), (180, 700)], fill=(170, 210, 255), width=4); d.line([(130, 700), (230, 700)], fill=(170, 210, 255), width=4)
    d.line([(180, 560), (250, 480)], fill=(170, 210, 255), width=3)
    # devices on the edges
    put(im, emo("satelit", 220), 900, 560, rot=-15, shadow=False)
    put(im, emo("komputer", 220), 180, 1720, rot=-4)
    put(im, emo("ponsel", 160), 950, 1740, rot=12)
    put(im, emo("robot", 170), 930, 1060, rot=6)
    put(im, emo("radio", 150), 160, 1330, rot=-8)
    put(im, emo("baterai", 120), 560, 1830, rot=80, sh=70)
    put(im, emo("lampu", 120), 140, 780, rot=-10, sh=60)
    return vignette(im, 0.35)


THEMES = {
    "meja": lambda: bg_meja2(),
    "detektif": lambda: bg_detektif2(),
    "senja": lambda: bg_senja2(),
    "malam": lambda: bg_malam2(),
    "sepia": lambda: bg_sepia2(),
    "hijau": lambda: bg_flora(),
    "jurnal": lambda: bg_jurnal2(),
    "angkasa": lambda: bg_angkasa2(),
    "dapur": lambda: bg_dapur(),
    "satwa": lambda: bg_satwa(),
    "tubuh": lambda: bg_tubuh(),
    "laut": lambda: bg_laut(),
    "stadion": lambda: bg_stadion(),
    "teknologi": lambda: bg_teknologi(),
}

if __name__ == "__main__":
    import sys
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or THEMES:
        THEMES[name]().convert("RGB").save(OUT / f"{name}.jpg", quality=86, optimize=True)
        print("latar", name)
