"""Draws the base pictures for the Kolase background themes ("latar") into motion/public/latar/.
Remotion adds the moving parts on top (clouds, stars, leaves, butterflies, the live globe, page flips).
Run once after changing a theme:  python tools/buat_latar.py"""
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


THEMES = {
    "meja": lambda: bg_meja(),
    "detektif": lambda: bg_detektif(),
    "senja": lambda: bg_langit("senja"),
    "malam": lambda: bg_langit("malam"),
    "sepia": lambda: bg_langit("sepia"),
    "hijau": lambda: bg_flora(),
    "jurnal": lambda: bg_jurnal(),
    "angkasa": lambda: bg_angkasa(),
}

if __name__ == "__main__":
    import sys
    OUT.mkdir(parents=True, exist_ok=True)
    for name in sys.argv[1:] or THEMES:
        THEMES[name]().convert("RGB").save(OUT / f"{name}.jpg", quality=86, optimize=True)
        print("latar", name)
