"""Pictures for the full-motion videos: the reusable library (assets/full-motion), Diki, and drawing helpers."""
import math
import os

import numpy as np
import skia
from PIL import Image, ImageFilter

from .mg_core import W, H, WHITE, clamp, poly_path, rgba

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIB = os.path.join(ROOT, "assets", "full-motion")
DIKI_HIDUP = os.path.join(ROOT, "motion", "public", "diki-hidup")
DIKI = os.path.join(ROOT, "motion", "public", "diki")
SAMP = skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear)
NAVY_ = "#0b2a5c"
_cache = {}


def lin(x0, y0, x1, y1, cols, pos=None, alpha=1.0):
    return skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)],
                                          [rgba(cc, alpha) for cc in cols], pos)


def fillp(color=WHITE, alpha=1.0, shader=None):
    p = skia.Paint(AntiAlias=True, Color=rgba(color, alpha))
    if shader is not None:
        p.setShader(shader)
    return p


def _to_skia(im):
    arr = np.ascontiguousarray(np.array(im.convert("RGBA")))
    return skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)


def img(path, blur=0):
    """Any picture by path (library name like "kota.jpg" or a full path), optionally blurred; cached."""
    if not os.path.isabs(path):
        path = os.path.join(LIB, path)
    key = (path, blur)
    if key not in _cache:
        im = Image.open(path).convert("RGB")
        if max(im.size) > 2800:
            im.thumbnail((2800, 2800))
        if blur:
            small = im.resize((max(1, im.width // 3), max(1, im.height // 3)), Image.LANCZOS)
            im = small.filter(ImageFilter.GaussianBlur(blur / 3)).resize(im.size, Image.BICUBIC)
        _cache[key] = _to_skia(im)
    return _cache[key]


def img_alfa(path, blur=0):
    """Like img(), but keeps the picture's transparency (no cropping, so its pixel coordinates stay the same)."""
    if not os.path.isabs(path):
        path = os.path.join(LIB, path)
    key = ("alfa", path, blur)
    if key not in _cache:
        im = Image.open(path).convert("RGBA")
        if blur:
            im = im.filter(ImageFilter.GaussianBlur(blur / 3))
        _cache[key] = _to_skia(im)
    return _cache[key]


def potong(path):
    """A cut-out PNG/WebP cropped to its visible pixels."""
    key = ("potong", path)
    if key not in _cache:
        im = Image.open(path).convert("RGBA")
        box = im.getchannel("A").point(lambda v: 255 if v > 20 else 0).getbbox()
        _cache[key] = _to_skia(im.crop(box) if box else im)
    return _cache[key]


def cover(c, image, zoom=1.0, focus=None, at=None, alpha=1.0, dx=0.0, dy=0.0):
    """Draw an image filling the frame; zoom scales around `focus` (image px), which lands on screen `at`."""
    sw, sh = image.width(), image.height()
    base = max(W / sw, H / sh)
    sc = base * zoom
    if focus is None:
        focus = (sw / 2, sh / 2)
    if at is None:
        at = (focus[0] * base + (W - sw * base) / 2, focus[1] * base + (H - sh * base) / 2)
    x0 = at[0] - focus[0] * sc + dx
    y0 = at[1] - focus[1] * sc + dy
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(alpha))
    c.drawImageRect(image, skia.Rect.MakeXYWH(x0, y0, sw * sc, sh * sc), SAMP, p)
    return x0, y0, sc


def sprite(c, image, x, foot, h, flip=False, alpha=1.0, rot=0.0, sx=1.0, sy=1.0, shadow=0.35):
    """A cut-out drawn with its bottom centre at (x, foot), h px tall."""
    if alpha <= 0.002:
        return
    sc = h / image.height()
    w = image.width() * sc
    if shadow > 0:
        sp = skia.Paint(AntiAlias=True, Color=rgba(NAVY_, shadow * alpha))
        sp.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10))
        c.drawOval(skia.Rect.MakeLTRB(x - w * 0.42, foot - h * 0.03, x + w * 0.42, foot + h * 0.035), sp)
    c.save()
    c.translate(x, foot)
    if rot:
        c.rotate(rot)
    c.scale((-1 if flip else 1) * sx, sy)
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(alpha))
    c.drawImageRect(image, skia.Rect.MakeXYWH(-w / 2, -h, w, h), SAMP, p)
    c.restore()


def vignette(c, top=0.5, bottom=0.45, top_h=700, bottom_h=560):
    """Navy gradients at the top (titles) and bottom (subtitles) so white text reads on bright pictures."""
    if top > 0:
        p = skia.Paint()
        p.setShader(lin(0, 0, 0, top_h, [NAVY_, NAVY_], alpha=1.0))
        p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, top_h)],
                                                   [rgba(NAVY_, top), rgba(NAVY_, 0)]))
        c.drawRect(skia.Rect.MakeWH(W, top_h), p)
    if bottom > 0:
        p = skia.Paint()
        p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, H - bottom_h), skia.Point(0, H)],
                                                   [rgba(NAVY_, 0), rgba(NAVY_, bottom)]))
        c.drawRect(skia.Rect.MakeLTRB(0, H - bottom_h, W, H), p)


def tint(c, color=NAVY_, a=0.3):
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=rgba(color, a)))


# ------------------------------------------------------------------ Diki
POSE = {"diam", "menjelaskan", "jempol", "ide", "mencari", "menyapa", "sapa_tinggi", "angkat_kanan",
        "angkat_kiri", "terkejut", "kaget", "berpikir"}
_MULUT = ["buka", "setengah", "o", "setengah"]


def _ada(name):
    return os.path.exists(os.path.join(DIKI_HIDUP, name))


def diki(pose="diam", t=0.0, bicara=False):
    """Diki's picture for a pose: the mouth moves while he talks, and he blinks now and then."""
    pose = pose if pose in POSE else "diam"
    if bicara:
        mulut = _MULUT[int(t * 9) % 4]
        cand = [f"{pose}-{mulut}.webp", f"{pose}-buka.webp", f"{pose}-tutup.webp"]
    elif (t % 3.3) < 0.13:
        cand = [f"{pose}-kedip.webp", f"{pose}-tutup.webp"]
    else:
        cand = [f"{pose}-tutup.webp", f"{pose}-buka.webp"]
    for name in cand + ["diam-tutup.webp"]:
        if _ada(name):
            return potong(os.path.join(DIKI_HIDUP, name))
    return potong(os.path.join(DIKI, "depan.png"))


def diki_lari():
    return potong(os.path.join(DIKI, "lari.png"))


def hero(c, image, x, foot, h, flip=False, alpha=1.0, pop=None, t=0.0, bob=0.0):
    """Diki with a small squash-and-stretch pop when a new pose starts, and a gentle idle sway."""
    sxv, syv = 1.0, 1.0
    if pop is not None and t >= pop:
        k = clamp((t - pop) / 0.35)
        w = math.sin(k * math.pi) * (1 - k)
        sxv, syv = 1 + 0.08 * w, 1 - 0.06 * w
    breathe = 1 + 0.012 * math.sin(t * 2.4)
    rot = 5 * math.sin(t * 17) if bob > 0 else 1.2 * math.sin(t * 1.3)
    sprite(c, image, x, foot - bob, h * 0.8, flip=flip, alpha=alpha, sx=sxv, sy=syv * breathe, rot=rot)


# ------------------------------------------------------------------ the city (kota.jpg, 1512x2688) with traffic
# Lanes in kota.jpg pixels, from where a vehicle enters to where it leaves. Every vehicle drives toward the viewer
# (the sprite sheet has front views only): "kiri" sprites go down-left along "/" roads, "kanan" down-right along "\\".
LANES = [
    ("kiri", (1210, 1551), (0, 2176), (-22, 22)),
    ("kanan", (0, 1908), (1512, 2664), (-22, 22)),
    ("kanan", (252, 1168), (1512, 1794), (-20, 20)),
]
KENDARAAN = [("mobil_putih", 1.0, 150), ("motor", 1.0, 175), ("angkot", 1.0, 130), ("ojek", 1.0, 170),
             ("mobil_merah", 1.0, 155), ("bus", 1.0, 115), ("motor", 1.0, 185), ("mobil_putih", 1.0, 145)]
SKALA_KENDARAAN = 0.28  # sprite px -> kota.jpg px (the cut sprites share one scale)


def gedung(n):
    return potong(os.path.join(LIB, "gedung", f"gedung_{n}.png"))


def kendaraan(nama, arah):
    return potong(os.path.join(LIB, "kendaraan", f"{nama}_{arah}.png"))


def orang(nama):
    return potong(os.path.join(LIB, "orang", f"{nama}.png"))


def lalu_lintas(c, frame, t, kepadatan=1.0):
    """Vehicles driving along the roads of kota.jpg; drawn back to front."""
    x0, y0, sc = frame
    antre = []
    k = 0
    for li, (arah, (ax, ay), (bx, by), offs) in enumerate(LANES):
        L = math.hypot(bx - ax, by - ay)
        for oi, off in enumerate(offs):
            for j in range(2 if kepadatan >= 1 else 1):
                nama, _, v = KENDARAAN[k % len(KENDARAAN)]
                k += 1
                total = L + 300
                fase = (li * 0.37 + oi * 0.21 + j * 0.5) * total
                s = (t * v + fase) % total - 150
                if s < -60 or s > L + 60:
                    continue
                f = s / L
                x, y = ax + (bx - ax) * f, ay + (by - ay) * f + off
                a = clamp(min(s + 60, L + 60 - s) / 120)
                antre.append((y, x, nama, arah, a))
    for y, x, nama, arah, a in sorted(antre):
        im = kendaraan(nama, arah)
        w, h = im.width() * SKALA_KENDARAAN * sc, im.height() * SKALA_KENDARAAN * sc
        px, py = x * sc + x0, y * sc + y0
        p = skia.Paint(AntiAlias=True)
        p.setAlphaf(a)
        c.drawImageRect(im, skia.Rect.MakeXYWH(px - w / 2, py - h * 0.72, w, h), SAMP, p)


def kota(c, reveal=1.0, zoom=1.0, dx=0.0, blur=0, t=None):
    """The lively city. reveal < 1 lets it rise into view; with t (seconds) the traffic moves."""
    from .mg_core import ease_out_cubic, prog

    e = ease_out_cubic(prog(reveal, 0, 1)) if reveal < 1 else 1.0
    if e <= 0.002:
        return None
    p_alpha = clamp(e * 1.4)
    frame = cover(c, img("kota.jpg", blur), zoom=1.04 * zoom * (1.12 - 0.12 * e), focus=(756, 1700), dx=dx,
                  alpha=p_alpha)
    if not blur and t is not None and e > 0.6:
        lalu_lintas(c, frame, t)
    return frame


def deret_gedung(c, t, reveal=1.0):
    """Sky with a row of Indonesian buildings popping up on a pavement, and people walking past."""
    from .mg_core import ease_out_back, prog

    # pavement
    c.drawRect(skia.Rect.MakeXYWH(0, 1250, W, H - 1250), fillp(shader=lin(0, 1250, 0, H, ["#d9dfe4", "#a9b3bc"])))
    c.drawRect(skia.Rect.MakeXYWH(0, 1250, W, 5), fillp("#8b97a3", 0.7))
    # back row then front row: (building, centre x, foot y, width)
    plots = [(1, 190, 1330, 300), (2, 470, 1320, 290), (6, 850, 1350, 360),
             (3, 230, 1590, 360), (5, 600, 1610, 360), (4, 920, 1630, 330)]
    for k, (n, x, foot, w) in enumerate(plots):
        e = ease_out_back(prog(reveal * 2.4, 0.1 + k * 0.22, 0.5), 1.4) if reveal < 1 else 1.0
        if e <= 0.002:
            continue
        g = gedung(n)
        sprite(c, g, x, foot, w * g.height() / g.width(), alpha=clamp(e * 1.5), sy=clamp(e, 0, 1.2), shadow=0.0)
    # people walking left to right in front
    for j, (nama, v, y, fase) in enumerate([("ibu", 55, 1700, 0.1), ("pegawai", 70, 1760, 0.55),
                                            ("siswa", 80, 1650, 0.8)]):
        o = orang(nama)
        total = W + 300
        x = (t * v + fase * total) % total - 150
        h = 150 + (y - 1650) * 0.6
        bob = abs(math.sin(t * 7 + j)) * 4
        sprite(c, o, x, y - bob, h, shadow=0.0)


# ------------------------------------------------------------------ crossroads (jalan.jpg, 1512x2688) with buildings
# Lots in jalan.jpg px: (building, centre x, foot y at the lot's front corner, drawn width). Roads: "/" from upper
# right to lower left and "\\" from upper left to lower right cross at (756, 1380); the vertical road has no traffic
# because the vehicle sprites only face down-left or down-right.
KAVLING = [(1, 345, 1040, 430), (2, 1165, 1040, 430), (6, 190, 1610, 430), (4, 1320, 1610, 380),
           (3, 360, 2130, 440), (5, 1150, 2130, 440)]
JALUR = [("kiri", (1512, 969), (0, 1790), (-38, 34)), ("kanan", (0, 970), (1512, 1790), (-36, 36))]
SKALA_JALAN = 0.40
# People walk only on the pavements and across the zebra crossings, one way, fading in and out at the ends.
# The cut-outs face down-right, so each walks down-right (as drawn) or down-left / left (mirrored): they always
# move the way they face. (name, from, to in jalan.jpg px, speed px/s, phase 0-1)
TROTOAR = [("ibu", (40, 915), (520, 1175), 42, 0.10),          # upper-left pavement, towards the crossing
           ("pegawai", (1500, 932), (990, 1208), 48, 0.45),    # upper-right pavement, by the bus stop
           ("bapak", (470, 1446), (20, 1690), 40, 0.70),       # lower-left pavement
           ("siswa", (1040, 1430), (1500, 1679), 52, 0.30),    # lower-right pavement
           ("siswa", (655, 1252), (855, 1252), 40, 0.60),      # top zebra crossing, left to right
           ("ibu", (855, 1650), (655, 1650), 36, 0.85)]        # bottom zebra crossing, right to left


def jalan_kota(c, t, zoom=1.0, focus=(756, 1500), dx=0.0, blur=0):
    """Crossroads with the six buildings popping up on their lots, vehicles driving and people walking."""
    from .mg_core import ease_out_back, prog

    # The crossroads is a floating diamond with sky around it, which left the top and bottom of the frame empty
    # (ojan, 14 Dec). Behind it goes a blurred close-up of its own streets, and the diamond (sky cut away,
    # jalan_tile.png) is drawn a little larger, so the whole frame is city.
    zoom *= 1.25
    cover(c, img("jalan.jpg", max(blur, 30)), zoom=zoom * 2.0, focus=(756, 1420), dx=dx * 0.5)
    c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=skia.Color4f(0.05, 0.10, 0.20, 0.28)))
    fr = cover(c, img_alfa("jalan_tile.png", blur), zoom=zoom, focus=focus, dx=dx)
    x0, y0, sc = fr
    items = []  # (foot y in image px, kind, data)
    for k, (n, x, foot, w) in enumerate(KAVLING):
        e = ease_out_back(prog(t, 0.15 + k * 0.18, 0.55), 1.4)
        if e > 0.002:
            items.append((foot, "g", (n, x, foot, w, e)))
    k = 0
    for li, (arah, (ax, ay), (bx, by), offs) in enumerate(JALUR):
        L = math.hypot(bx - ax, by - ay)
        for oi, off in enumerate(offs):
            for j in range(2):
                nama, _, v = KENDARAAN[(k + li * 3) % len(KENDARAAN)]
                k += 1
                total = L + 400
                s = (t * v * 1.3 + (li * 0.31 + oi * 0.23 + j * 0.5) * total) % total - 200
                if s < -80 or s > L + 80:
                    continue
                f = s / L
                x, y = ax + (bx - ax) * f, ay + (by - ay) * f + off
                items.append((y, "k", (nama, arah, x, y)))
    for j, (nama, (ax, ay), (bx, by), v, fase) in enumerate(TROTOAR):
        L = math.hypot(bx - ax, by - ay)
        jeda = 60.0  # a short gap (in px of walk) before the walker appears again at the start
        s = (t * v + fase * (L + jeda)) % (L + jeda)
        if s > L:
            continue
        x, y = ax + (bx - ax) * s / L, ay + (by - ay) * s / L
        a = clamp(min(s, L - s) / 45.0)
        items.append((y, "o", (nama, x, y, j, bx < ax, a)))
    for _, kind, d in sorted(items, key=lambda it: it[0]):
        if kind == "g":
            n, x, foot, w, e = d
            g = gedung(n)
            sprite(c, g, x0 + x * sc, y0 + foot * sc, w * sc * g.height() / g.width(), alpha=clamp(e * 1.5),
                   sy=clamp(e, 0, 1.2), shadow=0.0)
        elif kind == "k":
            nama, arah, x, y = d
            im = kendaraan(nama, arah)
            w, h = im.width() * SKALA_JALAN * sc, im.height() * SKALA_JALAN * sc
            c.drawImageRect(im, skia.Rect.MakeXYWH(x0 + x * sc - w / 2, y0 + y * sc - h * 0.72, w, h), SAMP,
                            skia.Paint(AntiAlias=True))
        else:
            nama, x, y, j, balik, a = d
            bob = abs(math.sin(t * 7 + j)) * 4
            sprite(c, orang(nama), x0 + x * sc, y0 + y * sc - bob, 120 * sc, flip=balik, alpha=a, shadow=0.2)
    return fr


# ------------------------------------------------------------------ map of Indonesia (peta.jpg, 2688x1512)
def peta_px(lon, lat):
    return 120 + (lon - 95.3) * 54.5, 349 + (5.6 - lat) * 57


def pin(c, x, y, a, color="#ff7a66"):
    from .mg_core import stroke_paint

    if a <= 0.002:
        return
    p = skia.Path()
    p.moveTo(x, y)
    p.cubicTo(x - 34 * a, y - 46 * a, x - 30 * a, y - 92 * a, x, y - 92 * a)
    p.cubicTo(x + 30 * a, y - 92 * a, x + 34 * a, y - 46 * a, x, y)
    c.drawPath(p, fillp(color, a))
    c.drawPath(p, stroke_paint(WHITE, a, 4))
    c.drawCircle(x, y - 62 * a, 12 * a, fillp(WHITE, a))


def arrow(c, x0, y0, x1, y1, color=WHITE, a=1.0, width=8):
    from .mg_core import stroke_paint

    ap = stroke_paint(color, a, width)
    c.drawLine(x0, y0, x1, y1, ap)
    ang = math.atan2(y1 - y0, x1 - x0)
    L = 26
    c.drawPath(poly_path([(x1 - L * math.cos(ang - 0.5), y1 - L * math.sin(ang - 0.5)), (x1, y1),
                          (x1 - L * math.cos(ang + 0.5), y1 - L * math.sin(ang + 0.5))]), ap)


# ------------------------------------------------------------------ closing bumper (Gemini clip by ojan)
BUMPER = os.path.join(LIB, "penutup_gemini.mp4")
BUMPER_MULAI = 2.0   # seconds into the clip: from here Gemini's logo, card and button sit still
BUMPER_FPS = 30
# ojan's second closing clip (14 Dec): Diki says the follow call himself, so it plays from the start with our voice
BUMPER2 = os.path.join(LIB, "penutup_gemini_v2.mp4")
BUMPER2_LAMA = 10.0
_klip = {}


def ada_bumper():
    return os.path.exists(BUMPER)


def ada_bumper2():
    return os.path.exists(BUMPER2)


def _frame(path, mulai, tt):
    """Frame of a clip at tt seconds after `mulai`, as a 1080x1920 skia image (holds the last frame)."""
    if path not in _klip:
        import subprocess, tempfile, glob
        d = tempfile.mkdtemp(prefix="bumper_")
        subprocess.run(["ffmpeg", "-v", "error", "-ss", str(mulai), "-i", path, "-vf",
                        f"fps={BUMPER_FPS},scale=1080:1920:flags=lanczos", "-q:v", "3",
                        os.path.join(d, "%04d.jpg")], check=True)
        fs = sorted(glob.glob(os.path.join(d, "*.jpg")))
        _klip[path] = {"f": [open(f, "rb").read() for f in fs], "last": (None, None)}
        subprocess.run(["rm", "-rf", d])
    b = _klip[path]
    k = int(min(max(tt, 0.0) * BUMPER_FPS, len(b["f"]) - 1))
    if b["last"][0] != k:
        b["last"] = (k, skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(b["f"][k])))
    return b["last"][1]


KLIP_FPS = 30
_latar = {}


def klip_latar(path, tt):
    """Frame of a scene's own moving background (a 1080x1920 clip ojan made in Gemini, ojan 21 Des) at tt seconds,
    looped, as a skia image. The frames are kept as JPEG bytes and decoded one at a time."""
    if path not in _latar:
        import subprocess, tempfile, glob
        d = tempfile.mkdtemp(prefix="latar_")
        subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-vf", f"fps={KLIP_FPS}", "-q:v", "4",
                        os.path.join(d, "%04d.jpg")], check=True)
        fs = sorted(glob.glob(os.path.join(d, "*.jpg")))
        _latar[path] = {"f": [open(f, "rb").read() for f in fs], "last": (None, None)}
        subprocess.run(["rm", "-rf", d])
    b = _latar[path]
    if not b["f"]:
        return None
    k = int(max(tt, 0.0) * KLIP_FPS) % len(b["f"])
    if b["last"][0] != k:
        b["last"] = (k, skia.Image.MakeFromEncoded(skia.Data.MakeWithCopy(b["f"][k])))
    return b["last"][1]


def bumper(tt):
    return _frame(BUMPER, BUMPER_MULAI, tt)


def bumper2(tt):
    return _frame(BUMPER2, 0.0, tt)


# ------------------------------------------------------------------ map pins, new looks (ojan 22 Des: "pilih icon yg bagus")
def _rg(cx, cy, r, cols, pos=None):
    return skia.GradientShader.MakeRadial(skia.Point(cx, cy), r, [rgba(cc) for cc in cols], pos)


def _bayang(c, x, y, w, a):
    p = skia.Paint(AntiAlias=True, Color=rgba("#000000", 0.35 * a))
    p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
    c.drawOval(skia.Rect.MakeLTRB(x - w, y - w * 0.3, x + w, y + w * 0.3), p)


def pin_gaya(c, x, y, a, t, gaya="kilap"):
    """A map pin standing on (x, y). gaya: kilap (glossy 3D drop), lencana (round badge with a tail),
    suar (beacon: glowing ball on a stick with ripples)."""
    from .mg_core import stroke_paint

    if a <= 0.002:
        return
    s = a
    if gaya == "lencana":
        for j in range(2):
            ph = (t * 0.6 + j / 2) % 1
            c.drawOval(skia.Rect.MakeLTRB(x - (20 + ph * 70), y - (6 + ph * 22), x + 20 + ph * 70, y + 6 + ph * 22),
                       stroke_paint("#ffc861", (1 - ph) * 0.9 * a, 4))
        _bayang(c, x, y, 26 * s, a)
        R, cy = 46 * s, y - 92 * s
        tail = skia.Path()
        tail.moveTo(x - 22 * s, cy + 30 * s)
        tail.lineTo(x, y - 4 * s)
        tail.lineTo(x + 22 * s, cy + 30 * s)
        tail.close()
        c.drawPath(tail, fillp(WHITE, a))
        c.drawCircle(x, cy, R + 7 * s, fillp(WHITE, a))
        p = skia.Paint(AntiAlias=True)
        p.setShader(_rg(x - R * 0.3, cy - R * 0.4, R * 1.5, ["#ffd36b", "#ff9a3c", "#e2552b"], [0, 0.55, 1]))
        p.setAlphaf(a)
        c.drawCircle(x, cy, R, p)
        # a small white map-marker glyph inside the badge
        g = skia.Path()
        gx, gy, gr = x, cy - 6 * s, 15 * s
        g.addCircle(gx, gy, gr)
        g2 = skia.Path()
        g2.moveTo(gx - gr * 0.85, gy + gr * 0.5)
        g2.lineTo(gx, gy + gr * 2.1)
        g2.lineTo(gx + gr * 0.85, gy + gr * 0.5)
        g2.close()
        c.drawPath(g, fillp(WHITE, a))
        c.drawPath(g2, fillp(WHITE, a))
        c.drawCircle(gx, gy, gr * 0.42, fillp("#e2552b", a))
        return
    if gaya == "suar":
        for j in range(3):
            ph = (t * 0.7 + j / 3) % 1
            c.drawOval(skia.Rect.MakeLTRB(x - (14 + ph * 90), y - (5 + ph * 28), x + 14 + ph * 90, y + 5 + ph * 28),
                       stroke_paint("#7fe3f5", (1 - ph) * 0.9 * a, 4))
        c.drawOval(skia.Rect.MakeLTRB(x - 14 * s, y - 5 * s, x + 14 * s, y + 5 * s), fillp("#7fe3f5", 0.8 * a))
        top = y - 104 * s
        stick = skia.Paint(AntiAlias=True)
        stick.setShader(lin(x, top, x, y, ["#ffffff", "#7fe3f5"]))
        stick.setAlphaf(a)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - 4 * s, top, x + 4 * s, y), 4, 4), stick)
        glow = skia.Paint(AntiAlias=True, Color=rgba("#ff5a7a", 0.55 * a * (0.75 + 0.25 * math.sin(t * 6))))
        glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 18))
        c.drawCircle(x, top, 40 * s, glow)
        p = skia.Paint(AntiAlias=True)
        p.setShader(_rg(x - 10 * s, top - 12 * s, 40 * s, ["#ffe1e6", "#ff5a7a", "#c81e4a"], [0, 0.45, 1]))
        p.setAlphaf(a)
        c.drawCircle(x, top, 27 * s, p)
        c.drawCircle(x, top, 27 * s, stroke_paint(WHITE, 0.9 * a, 3))
        c.drawCircle(x - 9 * s, top - 10 * s, 7 * s, fillp(WHITE, 0.85 * a))
        return
    # kilap: glossy 3D drop with a white ring and a soft shadow
    for j in range(2):
        ph = (t * 0.7 + j / 2) % 1
        c.drawOval(skia.Rect.MakeLTRB(x - (16 + ph * 80), y - (5 + ph * 25), x + 16 + ph * 80, y + 5 + ph * 25),
                   stroke_paint("#ff7a66", (1 - ph) * 0.85 * a, 4))
    _bayang(c, x, y, 24 * s, a)
    p = skia.Path()
    p.moveTo(x, y)
    p.cubicTo(x - 40 * s, y - 50 * s, x - 38 * s, y - 108 * s, x, y - 108 * s)
    p.cubicTo(x + 38 * s, y - 108 * s, x + 40 * s, y - 50 * s, x, y)
    f = skia.Paint(AntiAlias=True)
    f.setShader(_rg(x - 14 * s, y - 86 * s, 70 * s, ["#ff9b8a", "#f2394f", "#a8132e"], [0, 0.5, 1]))
    f.setAlphaf(a)
    c.drawPath(p, f)
    c.drawPath(p, stroke_paint(WHITE, a, 4))
    c.drawCircle(x, y - 70 * s, 15 * s, fillp(WHITE, a))
    c.drawCircle(x, y - 70 * s, 7 * s, fillp("#a8132e", a))
    sh = skia.Path()
    sh.addOval(skia.Rect.MakeXYWH(x - 26 * s, y - 100 * s, 14 * s, 26 * s))
    c.drawPath(sh, fillp(WHITE, 0.45 * a))
