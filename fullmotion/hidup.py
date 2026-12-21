"""Living pictures: birds, people, ships and animals in a scene's own picture move a little.

A scene may carry "_gerak": [{"jenis": "burung" | "orang" | "kapal" | "hewan", "kotak": [x0, y0, x1, y1]}], the box in
picture fractions (0..1). Each object is lifted out of the picture (its spot is filled from the pixels around it) and
drawn again on top with its own motion: birds fly on and flap, people sway, ships rock on the water.
Without "_gerak" the picture is drawn as before.
"""
import math

import numpy as np
import skia
from PIL import Image, ImageFilter

from .mg_core import clamp
from .seni import SAMP, _to_skia, cover, img, klip_latar

_cache = {}
_MAKS = 2800


def _isi(arr, tahu):
    """Fill the unknown pixels of arr (H, W, 3 float) smoothly from the known ones (push-pull)."""
    lv_a, lv_w = [arr * tahu[..., None]], [tahu.astype(np.float32)]
    while min(lv_w[-1].shape) > 1:
        a, w = lv_a[-1], lv_w[-1]
        h2, w2 = a.shape[0] // 2 * 2, a.shape[1] // 2 * 2
        a, w = a[:h2, :w2], w[:h2, :w2]
        sa = a[0::2, 0::2] + a[1::2, 0::2] + a[0::2, 1::2] + a[1::2, 1::2]
        sw = w[0::2, 0::2] + w[1::2, 0::2] + w[0::2, 1::2] + w[1::2, 1::2]
        lv_a.append(sa)
        lv_w.append(sw)
    est = lv_a[-1] / np.maximum(lv_w[-1], 1e-6)[..., None]
    gap = lv_w[-1] <= 0
    if gap.any():  # no known pixel under a coarsest cell: the mean of all known pixels
        est[gap] = (arr[tahu].mean(0) if tahu.any() else 128.0)
    for a, w in zip(reversed(lv_a[:-1]), reversed(lv_w[:-1])):
        up = np.array(Image.fromarray(np.clip(est, 0, 255).astype(np.uint8)).resize((a.shape[1], a.shape[0]),
                                                                                    Image.BILINEAR), np.float32)
        k = np.clip(w, 0, 1)[..., None]
        mean = a / np.maximum(w, 1e-6)[..., None]
        est = mean * k + up * (1 - k)
    out = arr.copy()
    out[~tahu] = est[~tahu]
    return out


def _palet(px, k=8, iters=8):
    """A few typical colours of px (N, 3): a small k-means."""
    if len(px) > 3000:
        px = px[np.linspace(0, len(px) - 1, 3000).astype(int)]
    k = min(k, len(px))
    pusat = px[np.linspace(0, len(px) - 1, k).astype(int)].copy()
    for _ in range(iters):
        lbl = ((px[:, None] - pusat[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            if (lbl == j).any():
                pusat[j] = px[lbl == j].mean(0)
    return pusat


def _siapkan(path, gerak):
    key = (path, repr(gerak))
    if key in _cache:
        return _cache[key]
    im = Image.open(path).convert("RGB")
    if max(im.size) > _MAKS:
        im.thumbnail((_MAKS, _MAKS))
    W0, H0 = im.size
    src = np.array(im, np.float32)
    bersih = src.copy()
    sprites = []
    for k, ob in enumerate(gerak):
        try:
            x0, y0, x1, y1 = [float(v) for v in ob["kotak"]]
        except Exception:  # noqa: BLE001
            continue
        bx0, by0, bx1, by1 = int(x0 * W0), int(y0 * H0), int(math.ceil(x1 * W0)), int(math.ceil(y1 * H0))
        bw, bh = bx1 - bx0, by1 - by0
        if bw < 4 or bh < 4 or bw * bh > 0.35 * W0 * H0:
            continue
        pad = int(0.08 * max(bw, bh)) + 3
        bx0, by0, bx1, by1 = max(0, bx0 - pad), max(0, by0 - pad), min(W0, bx1 + pad), min(H0, by1 + pad)
        m = int(0.7 * max(bw, bh)) + 8  # surroundings to fill from
        rx0, ry0, rx1, ry1 = max(0, bx0 - m), max(0, by0 - m), min(W0, bx1 + m), min(H0, by1 + m)
        reg = bersih[ry0:ry1, rx0:rx1]
        tahu = np.ones(reg.shape[:2], bool)
        tahu[by0 - ry0:by1 - ry0, bx0 - rx0:bx1 - rx0] = False
        isi = _isi(reg, tahu)
        bersih[ry0:ry1, rx0:rx1] = isi
        asli = src[by0:by1, bx0:bx1]
        latar_ = isi[by0 - ry0:by1 - ry0, bx0 - rx0:bx1 - rx0]
        # how far each pixel is from the colours around the box (sky, sea, street): the object is what stands out
        cincin = np.concatenate([asli[:3].reshape(-1, 3), asli[-3:].reshape(-1, 3),
                                 asli[:, :3].reshape(-1, 3), asli[:, -3:].reshape(-1, 3)])
        pal = _palet(cincin, 8)
        jarak = np.sqrt(((asli[:, :, None, :] - pal[None, None]) ** 2).sum(-1)).min(-1)
        beda = np.minimum(jarak, np.sqrt(((asli - latar_) ** 2).sum(-1)))
        alfa = np.clip((beda - 22) / 30, 0, 1)
        # fade to nothing at the box edge, so a loose box never shows a seam
        yy, xx = np.mgrid[0:alfa.shape[0], 0:alfa.shape[1]]
        tepi = np.minimum.reduce([xx, yy, alfa.shape[1] - 1 - xx, alfa.shape[0] - 1 - yy]).astype(np.float32)
        alfa *= np.clip(tepi / max(2.0, pad * 0.8), 0, 1)
        a_im = Image.fromarray((alfa * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(3)).filter(
            ImageFilter.GaussianBlur(1.0))
        if ob.get("hapus"):  # only taken out of the picture: drawn again as an actor from its own picture
            continue
        rgba = Image.fromarray(np.clip(asli, 0, 255).astype(np.uint8)).convert("RGBA")
        rgba.putalpha(a_im)
        sprites.append({"jenis": str(ob.get("jenis") or "orang").lower(), "img": _to_skia(rgba),
                        "x": bx0, "y": by0, "w": bx1 - bx0, "h": by1 - by0, "k": k})
    base = Image.fromarray(np.clip(bersih, 0, 255).astype(np.uint8))
    _cache[key] = (_to_skia(base), sprites)
    return _cache[key]


def _acak(k, j):
    return (math.sin(k * 12.9898 + j * 78.233) * 43758.5453) % 1.0


def _gerak_sprite(c, sp, fr, t, alpha):
    x0, y0, sc = fr
    j, k = sp["jenis"], sp["k"]
    w, h = sp["w"] * sc, sp["h"] * sc
    X, Y = x0 + sp["x"] * sc, y0 + sp["y"] * sc
    a, b = _acak(k, 1), _acak(k, 2)
    c.save()
    if j == "burung":
        arah = 1 if b > 0.5 else -1
        laju = (22 + 26 * a) * (0.6 + 0.4 * min(1.0, w / 120))
        cx = X + w / 2 + arah * laju * t
        cy = Y + h / 2 + 10 * math.sin(1.3 * t + k) - 4 * t
        kepak = math.sin(t * (7.5 + 3 * a) + k * 1.7)
        c.translate(cx, cy)
        c.rotate(4 * math.sin(1.1 * t + k))
        c.scale(1.0 + 0.04 * kepak, 1.0 + 0.24 * kepak)
        c.translate(-w / 2, -h / 2)
    elif j == "kapal":
        fx, fy = X + w / 2, Y + h
        c.translate(fx, fy + 6 * math.sin(1.4 * t + k))
        c.rotate(1.4 * math.sin(1.05 * t + k))
        c.translate(-w / 2 - 0.0, -h)
        c.translate(8 * math.sin(0.5 * t), 0)
    else:  # people and animals: a small step in place and a sway from the feet
        fx, fy = X + w / 2, Y + h
        langkah = abs(math.sin(math.pi * (1.1 + 0.5 * a) * t + k))
        c.translate(fx + 1.5 * math.sin(0.9 * t + k), fy - (3 + 2 * b) * langkah * min(1.5, h / 160))
        c.rotate(1.6 * math.sin(2 * math.pi * (0.45 + 0.2 * a) * t + k))
        c.translate(-w / 2, -h)
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(alpha))
    c.drawImageRect(sp["img"], skia.Rect.MakeWH(w, h), SAMP, p)
    c.restore()


KAMERA = ["maju", "geser_kanan", "naik", "mundur", "geser_kiri", "turun", "serong", "maju_atas"]


def kamera(nama, u):
    """Camera move on a picture, u = 0..1 over the scene: (zoom, dx, dy). Each scene of a video gets its own."""
    from .mg_core import ease_in_out_sine

    e = ease_in_out_sine(clamp(u))
    if nama == "mundur":
        return 1.16 - 0.13 * e, 0.0, 0.0
    if nama == "geser_kanan":
        return 1.13, -55 + 110 * e, 0.0
    if nama == "geser_kiri":
        return 1.13, 55 - 110 * e, 0.0
    if nama == "naik":
        return 1.12, 0.0, 95 - 190 * e
    if nama == "turun":
        return 1.12, 0.0, -95 + 190 * e
    if nama == "serong":
        return 1.15, -45 + 90 * e, 70 - 140 * e
    if nama == "maju_atas":
        return 1.0 + 0.17 * e, 0.0, 150 * e
    return 1.02 + 0.12 * e, 0.0, -20 * e  # maju


def gambar(c, sc, t, D=None, kam=None, alpha=1.0):
    """Draw the scene's picture filling the frame with its own camera move and its objects moving.
    Returns (x0, y0, scale, picture width, picture height) for ke_layar()."""
    D = max(0.1, D or sc.get("durasi") or 6)
    zoom, dx, dy = kamera(kam or sc.get("_kamera") or "maju", t / D)
    gerak = sc.get("_gerak") or []
    base, sprites = None, []
    if sc.get("video"):  # ojan's own moving background (video or GIF from Gemini): it moves by itself
        try:
            base = klip_latar(sc["video"], t)
        except Exception:  # noqa: BLE001 - a clip that can't be read falls back to its still poster
            base = None
        gerak = []
    if gerak:
        try:
            base, sprites = _siapkan(sc["gambar"], gerak)
        except Exception:  # noqa: BLE001 - a picture that can't be lifted apart is drawn still
            base, sprites = None, []
    if base is None:
        base = img(sc["gambar"])
    fr = cover(c, base, zoom=zoom, dx=dx, dy=dy, alpha=alpha)
    for sp in sprites:
        _gerak_sprite(c, sp, fr, t, alpha)
    full = fr + (base.width(), base.height())
    pos = {}
    for k, ak in enumerate(sc.get("_aktor") or []):
        try:
            pos[k] = _gambar_aktor(c, dict(ak, _k=k), full, t, D, alpha)
        except Exception:  # noqa: BLE001 - a broken actor picture leaves the scene as it is
            pass
    return full + (pos,)


def ke_layar(fr, p):
    """A point in picture fractions [x, y] -> screen px, for the frame returned by gambar()."""
    x0, y0, s, iw, ih = fr[:5]
    if isinstance(p, dict):  # {"aktor": k, "di": [x, y]}: a point on a moving actor (its middle)
        pos = fr[5] if len(fr) > 5 else {}
        if pos.get(int(p.get("aktor", -1))):
            return pos[int(p["aktor"])]
        p = p.get("di") or [0.5, 0.5]
    return x0 + float(p[0]) * iw * s, y0 + float(p[1]) * ih * s


# ------------------------------------------------------------------ actors from their own pictures
# A scene may also carry "_aktor": objects made as their own Gemini picture on a plain magenta background (ojan,
# 15 Dec: cut-outs from the scene picture looked untidy). Each is keyed out cleanly and drawn on the scene picture
# (made without that object) with its own motion:
#   {"jenis": "burung" | "kapal" | "kereta" | "jalan" | "salaman", "gambar": path, "kotak": [x0, y0, x1, y1],
#    "ke": [dx, dy]}  kotak = where it stands at the scene's start (picture fractions; width sets the size, the
#    bottom is its feet or waterline), ke = how far it travels over the scene (fractions, optional),
#    "pose": 0/1 for a picture holding several poses side by side (birds: wings up, wings down; all poses are used).

_aktor_cache = {}


def _kunci(path, pisah=False):
    """The picture's object keyed out of its plain background, as one RGBA skia image in a list; with pisah, each
    separate figure (bird poses) on its own, left to right; with a number, a sprite sheet of that many poses in one
    row, cut at the empty columns between them."""
    if (path, pisah) in _aktor_cache:
        return _aktor_cache[(path, pisah)]
    from scipy import ndimage

    im = Image.open(path).convert("RGB")
    if max(im.size) > 1600:
        im.thumbnail((1600, 1600))
    a = np.array(im, np.float32)
    tepi = np.concatenate([a[:4].reshape(-1, 3), a[-4:].reshape(-1, 3), a[:, :4].reshape(-1, 3),
                           a[:, -4:].reshape(-1, 3)])
    kunci = np.median(tepi, 0)  # Gemini's "magenta" is rarely exact: the border says what it is
    jarak = np.sqrt(((a - kunci) ** 2).sum(-1))
    alfa = np.clip((jarak - 45) / 55, 0, 1)
    # take the background's tint out of the soft edge, so no pink rim shows on the sea or the street
    sisa = (1 - alfa)[..., None]
    a = np.clip((a - kunci * sisa) / np.maximum(alfa, 0.15)[..., None], 0, 255)
    # thin lines (ship rigging) are half background: strip the magenta that is left in them
    lebih = np.clip(np.minimum(a[..., 0], a[..., 2]) - a[..., 1], 0, None)
    a[..., 0] -= lebih
    a[..., 2] -= lebih
    padat = alfa > 0.5
    out = []
    if not isinstance(pisah, bool) and int(pisah) >= 2:
        out = [_to_skia(Image.fromarray(x, "RGBA")) for x in _potong_lembar(a, alfa, int(pisah))]
        _aktor_cache[(path, pisah)] = out
        return out
    lbl, n = ndimage.label(ndimage.binary_closing(padat, iterations=4))
    if not pisah and padat.any():
        ys, xs = np.nonzero(alfa > 0.05)
        sy, sx = slice(ys.min(), ys.max() + 1), slice(xs.min(), xs.max() + 1)
        rgba = np.dstack([a[sy, sx].astype(np.uint8), (alfa[sy, sx] * 255).astype(np.uint8)])
        out.append(_to_skia(Image.fromarray(rgba, "RGBA")))
        n = 0
    if n:
        sizes = ndimage.sum(padat, lbl, range(1, n + 1))
        besar = [j + 1 for j in range(n) if sizes[j] > 0.08 * sizes.max()]
        kotak = sorted((ndimage.find_objects(lbl)[j - 1], j) for j in besar)
        kotak.sort(key=lambda kj: kj[0][1].start)
        for (sy, sx), j in kotak:
            m = (ndimage.binary_dilation(lbl == j, iterations=6))[sy, sx]
            al = (alfa[sy, sx] * m * 255).astype(np.uint8)
            rgba = np.dstack([a[sy, sx].astype(np.uint8), al])
            out.append(_to_skia(Image.fromarray(rgba, "RGBA")))
    _aktor_cache[(path, pisah)] = out
    return out


def _potong_lembar(a, alfa, n):
    """A row of n poses cut into n RGBA arrays: at the widest empty column gaps, or in equal parts if the poses touch."""
    w = alfa.shape[1]
    isi = (alfa > 0.3).sum(0) > max(2, 0.004 * alfa.shape[0])
    run, x = [], 0
    while x < w:
        if isi[x]:
            x1 = x
            while x1 < w and isi[x1]:
                x1 += 1
            run.append([x, x1])
            x = x1
        else:
            x += 1
    run = [r for r in run if r[1] - r[0] > 0.015 * w]  # specks are not poses
    while len(run) > n:  # join across the narrowest gap (a ship's flag apart from its hull)
        g = min(range(len(run) - 1), key=lambda i: run[i + 1][0] - run[i][1])
        run[g:g + 2] = [[run[g][0], run[g + 1][1]]]
    if len(run) < n:
        if run:
            x0, x1 = run[0][0], run[-1][1]
        else:
            x0, x1 = 0, w
        step = (x1 - x0) / n
        run = [[int(x0 + i * step), int(x0 + (i + 1) * step)] for i in range(n)]
    out = []
    for x0, x1 in run:
        al = alfa[:, x0:x1]
        ys, xs = np.nonzero(al > 0.05)
        if not len(ys):
            continue
        sy, sx = slice(ys.min(), ys.max() + 1), slice(x0 + xs.min(), x0 + xs.max() + 1)
        out.append(np.dstack([a[sy, sx].astype(np.uint8), (alfa[sy, sx] * 255).astype(np.uint8)]))
    return out


def _gambar_aktor(c, ak, fr, t, D, alpha):
    x0, y0, sc, iw, ih = fr
    j = str(ak.get("jenis") or "jalan").lower()
    j = {"kendaraan": "kereta", "mobil": "kereta", "hewan": "jalan"}.get(j, j)
    lembar = int(ak.get("pose_lembar") or 0)
    poses = _kunci(ak["gambar"], lembar if lembar >= 2 else j == "burung")
    if not poses:
        return None
    k = int(ak.get("_k", 0))
    bx0, by0, bx1, by1 = [float(v) for v in ak["kotak"]]
    u = clamp(t / max(0.1, D))
    ke = ak.get("ke") or [0, 0]
    gx = (bx0 + bx1) / 2 + float(ke[0]) * u
    gy = by1 + float(ke[1]) * u
    if ak.get("varian") is not None:  # a sheet of different shapes (clouds, planes): one of them, still
        pic = poses[int(ak["varian"]) % len(poses)]
    elif lembar >= 2 and len(poses) > 1:
        # a sheet of poses: walk, fly, swim and drive loop round; people and ships go back and forth
        hz = {"burung": 2.6, "jalan": 1.1, "kereta": 2.0, "kapal": 0.45, "orang": 0.7, "salaman": 0.8,
              "ikan": 2.2, "kupu": 6.0}.get(j, 0.8)
        fase = (t * hz * (0.9 + 0.2 * _acak(k, 3)) + _acak(k, 4)) % 1.0
        m = len(poses)
        urut = (list(range(m)) if j in ("burung", "jalan", "kereta", "ikan", "kupu")
                else list(range(m)) + list(range(m - 2, 0, -1)))
        pic = poses[urut[int(fase * len(urut)) % len(urut)]]
    elif j == "burung" and len(poses) > 1:
        fase = (t * (2.6 + 0.4 * _acak(k, 3)) + _acak(k, 4)) % 1.0
        pic = poses[0] if fase < 0.5 else poses[1]
    else:
        pic = poses[min(int(ak.get("pose", 0)), len(poses) - 1)] if j != "burung" else poses[0]
    # every pose of a sheet at the first pose's scale, so the figure keeps its size while it moves
    skala = (bx1 - bx0) * iw * sc / (pic if ak.get("varian") is not None else poses[0]).width()
    w = pic.width() * skala if lembar >= 2 else (bx1 - bx0) * iw * sc
    h = w * pic.height() / pic.width()
    X, Y = x0 + gx * iw * sc, y0 + gy * ih * sc
    M0 = c.getTotalMatrix()
    c.save()
    c.translate(X, Y)
    if ak.get("balik"):  # a reserve object is drawn facing right; mirrored when it moves left
        c.scale(-1, 1)
    if j == "burung":
        c.translate(0, 8 * math.sin(1.2 * t + k) - h / 2)
        c.rotate(3 * math.sin(0.9 * t + k))
        c.translate(0, h / 2)
    elif j == "kapal":
        c.translate(0, 5 * math.sin(1.3 * t + k))
        c.rotate(1.2 * math.sin(0.95 * t + k))
        _buih(c, w, t, alpha)
    elif j == "kereta":
        c.translate(0, -1.5 * abs(math.sin(math.pi * 3.0 * t + k)))
    elif j == "jalan" and lembar >= 2:  # the poses do the walking; only a small step bounce on top
        c.translate(0, -0.012 * h * abs(math.sin(math.pi * 2.2 * t + k)))
    elif j == "jalan":
        c.translate(0, -0.035 * h * abs(math.sin(math.pi * 1.9 * t + k)))
        c.rotate(0.8 * math.sin(math.pi * 1.9 * t + k))
    elif j == "orang":  # talking in place: a slow breath
        c.translate(0, -0.006 * h * (1 + math.sin(math.pi * 1.2 * t + k)))
    elif j == "ikan":  # swims with a small wave up and down
        c.translate(0, 0.08 * h * math.sin(1.7 * t + k))
        c.rotate(3 * math.sin(1.7 * t + k + 1.2))
    elif j == "kupu":  # flutters about on a wandering path
        c.translate(0.25 * w * math.sin(1.1 * t + k), 0.5 * h * math.sin(1.7 * t + 2 * k) - 0.2 * h)
    elif j == "pesawat":
        c.translate(0, 2 * math.sin(0.8 * t + k))
    elif j == "salaman":  # the joined hands go up and down, the pair leans in a little
        c.translate(0, -2.5 * abs(math.sin(math.pi * 2.2 * t)))
        c.skew(0.012 * math.sin(math.pi * 2.2 * t), 0)
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(alpha))
    c.drawImageRect(pic, skia.Rect.MakeLTRB(-w / 2, -h, w / 2, 0), SAMP, p)
    m = c.getTotalMatrix().mapXY(0, -h * float(ak.get("titik_y", 0.5)))
    c.restore()
    inv = skia.Matrix()
    if M0.invert(inv):
        m = inv.mapXY(m.x(), m.y())
    return (m.x(), m.y())


def _buih(c, w, t, alpha):
    """Foam at the ship's waterline and a small wake behind it."""
    p = skia.Paint(AntiAlias=True, Color=skia.ColorWHITE)
    for n in range(14):
        f = (n * 0.137 + t * 0.35) % 1.0
        x = -w * 0.42 - f * w * 0.35
        y = -w * 0.015 + 6 * math.sin(n * 2.1 + t * 2)
        p.setAlphaf(clamp(alpha) * 0.55 * (1 - f))
        c.drawOval(skia.Rect.MakeXYWH(x, y, w * 0.05 * (1 + f), 5 + 4 * f), p)
    for n in range(8):
        x = (n / 7 - 0.5) * w * 0.7
        p.setAlphaf(clamp(alpha) * (0.35 + 0.25 * math.sin(t * 3 + n)))
        c.drawOval(skia.Rect.MakeXYWH(x - 18, -w * 0.02 + 2 * math.sin(t * 2 + n), 36, 7), p)
