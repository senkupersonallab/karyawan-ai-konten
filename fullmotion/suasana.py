"""Small ambient animations drawn by code over a scene's picture: clouds drifting, a flock crossing the sky, glints
and ripples on the sea, fish and bubbles underwater, leaves falling in a forest, butterflies, stars at night.

ojan (17 Des): every scene should have a little life (fish, birds, clouds moving), made once as a stock so new videos
need no extra pictures. Nothing here is generated: it is all drawn, so it costs nothing per video.

Where they play comes from the Gemini check of each picture (pipeline/fullmotion.py lihat_gambar):
  sc["_wilayah"] = [{"jenis": "langit" | "laut" | "bawah_air" | "hutan" | "padang", "kotak": [x0, y0, x1, y1]}]
  (picture fractions), sc["_waktu"] = "siang" | "senja" | "malam", sc["_dari_atas"] = True for aerial views and maps.
Library backgrounds carry their own areas (LATAR_WILAYAH). rencanakan() picks the animations for each scene once per
video, so two scenes with the same kind of area do not move the same way; gambar() draws them every frame.
Everything is kept faint and small: it is background life, never something to look at instead of the text.
"""
import math

import numpy as np
import skia
from PIL import Image

from .mg_core import W, clamp, rgba

# What plays in each kind of area. Scenes take the variants in turn (the first scene with sky gets the first one).
PAKET = {
    "langit": [["awan", "kawanan"], ["awan"], ["awan", "kawanan"]],
    "langit_malam": [["bintang", "bintang_jatuh"], ["bintang"]],
    "laut": [["kilau", "perahu"], ["kilau", "riak"], ["riak", "perahu"]],
    "laut_atas": [["kilau", "riak"], ["riak"]],
    "laut_malam": [["kilau"]],
    "bawah_air": [["ikan", "gelembung", "sinar"], ["ikan_warna", "gelembung"], ["ikan", "ikan_warna", "sinar"]],
    "hutan": [["daun"], ["kupu"], ["daun", "kupu"]],
    "hutan_malam": [["kunang"]],
    "hutan_atas": [],
    "padang": [["kupu", "serbuk"], ["serbuk"], ["kupu"]],
    "padang_malam": [["kunang"]],
}
JENIS = ("langit", "laut", "bawah_air", "hutan", "padang")
MAKS_WILAYAH = 3

# areas of the library pictures (fractions of the picture); the beach already has gulls and glints of its own
LATAR_WILAYAH = {
    "pantai": [{"jenis": "langit", "kotak": [0.0, 0.0, 1.0, 0.3], "paket": ["awan"]}],
    "pantai_surut": [{"jenis": "langit", "kotak": [0.0, 0.0, 1.0, 0.3], "paket": ["awan"]}],
    "lempeng": [{"jenis": "langit", "kotak": [0.0, 0.0, 1.0, 0.22], "paket": ["awan"]}],
}


def _r(k, j):
    """A fixed pseudo-random number in [0, 1) for item k, property j."""
    return (math.sin(k * 12.9898 + j * 78.233) * 43758.5453) % 1.0


def _ada_burung(sc):
    return any(str(o.get("jenis")) == "burung" for o in (sc.get("_gerak") or []) + (sc.get("_aktor") or []))


def _ada_kapal(sc):
    return any(str(o.get("jenis")) == "kapal" for o in (sc.get("_gerak") or []) + (sc.get("_aktor") or []))


def wilayah_sah(w):
    """A Gemini area as {"jenis", "kotak"} if it is big enough to hold anything, else None."""
    try:
        j = str(w.get("jenis") or "").lower().strip()
        x0, y0, x1, y1 = [float(v) for v in w["kotak"]]
    except Exception:  # noqa: BLE001
        return None
    j = {"air": "laut", "sungai": "laut", "danau": "laut", "sawah": "padang", "rumput": "padang",
         "pohon": "hutan", "langit_malam": "langit"}.get(j, j)
    if j not in JENIS or not (0 <= x0 < x1 <= 1 and 0 <= y0 < y1 <= 1):
        return None
    if (x1 - x0) < 0.15 or (y1 - y0) < 0.06 or (x1 - x0) * (y1 - y0) < 0.03:
        return None
    return {"jenis": j, "kotak": [round(x0, 4), round(y0, 4), round(x1, 4), round(y1, 4)]}


def rencanakan(adegan, nyala=True):
    """Pick each scene's ambient animations once for the whole video: sc["_suasana"] = [{"anim", "kotak", "k"}]."""
    giliran = {}
    for i, sc in enumerate(adegan):
        if not nyala:
            sc["_suasana"] = []
            continue
        if "_suasana" in sc and sc["_suasana"] is not None and sc.get("_suasana_tetap"):
            continue  # set by hand in the plan
        waktu = str(sc.get("_waktu") or "siang").lower()
        atas = bool(sc.get("_dari_atas"))
        out = []
        for w in [x for x in (wilayah_sah(v) for v in (sc.get("_wilayah") or [])) if x][:MAKS_WILAYAH]:
            j = w["jenis"]
            kunci = j + ("_malam" if waktu == "malam" and f"{j}_malam" in PAKET
                         else "_atas" if atas and f"{j}_atas" in PAKET else "")
            pilihan = PAKET.get(kunci) or []
            if not pilihan:
                continue
            n = giliran.get(kunci, 0)
            giliran[kunci] = n + 1
            for a in pilihan[n % len(pilihan)]:
                if a == "kawanan" and _ada_burung(sc):
                    continue  # the picture's own birds already fly
                if a == "perahu" and (_ada_kapal(sc) or w["kotak"][1] > 0.75):
                    continue
                out.append({"anim": a, "kotak": w["kotak"], "jenis": j, "k": i * 7 + len(out)})
        sc["_suasana"] = out


def tebak_langit(path):
    """When Gemini can't look: open sky at the top of the picture, found by colour (rows that are smooth and blue,
    or the warm glow of dusk). [{"jenis": "langit", "kotak": ...}] or []. Careful on purpose: a wall or a ceiling
    is never blue-smooth across the whole width."""
    try:
        im = Image.open(path).convert("RGB")
        im.thumbnail((64, 112))
        a = np.asarray(im, np.float32)
    except Exception:  # noqa: BLE001
        return []
    h = a.shape[0]
    y = 0
    while y < int(0.6 * h):
        row = a[y]
        r, g, b = row.mean(0)
        rata = row.std(0).mean() < 18
        biru = b > r + 25 and b > g + 5 and b > 120
        senja = r > 170 and r > b + 50 and r > g + 25
        if not (rata and (biru or senja)):
            break
        y += 1
    if y < 0.1 * h:
        return []
    return [{"jenis": "langit", "kotak": [0.0, 0.0, 1.0, round(max(0.08, y / h - 0.02), 4)]}]


# ------------------------------------------------------------------ colours of the picture
_warna_cache = {}


def warna(path, kotak):
    """Mean colour (r, g, b 0..255) of an area of the picture, from a small copy."""
    key = (path, tuple(kotak))
    if key not in _warna_cache:
        try:
            im = Image.open(path).convert("RGB")
            im.thumbnail((96, 96))
            a = np.asarray(im, np.float32)
            h, w = a.shape[:2]
            x0, y0, x1, y1 = kotak
            sub = a[int(y0 * h):max(int(y0 * h) + 1, int(y1 * h)), int(x0 * w):max(int(x0 * w) + 1, int(x1 * w))]
            _warna_cache[key] = tuple(float(v) for v in sub.reshape(-1, 3).mean(0))
        except Exception:  # noqa: BLE001
            _warna_cache[key] = (150.0, 180.0, 210.0)
    return _warna_cache[key]


_topeng_cache = {}
TOPENG_H = 360  # mask resolution (picture height in mask pixels)


def topeng(path, kotak, jenis):
    """Where in the area the animation may show: the pixels that have the area's own main colours (the sky's blue,
    the sea's), so a loose box from Gemini never puts a cloud on a cliff or a glint on the sand. A white skia image
    with that as its alpha, the size of a small copy of the whole picture (drawn stretched over the picture)."""
    key = (path, tuple(kotak), jenis)
    if key in _topeng_cache:
        return _topeng_cache[key]
    from PIL import ImageFilter

    from .seni import _to_skia

    im = Image.open(path).convert("RGB")
    im = im.resize((max(8, round(TOPENG_H * im.width / im.height)), TOPENG_H), Image.BILINEAR)
    a = np.asarray(im, np.float32)
    h, w = a.shape[:2]
    x0, y0, x1, y1 = int(kotak[0] * w), int(kotak[1] * h), max(int(kotak[0] * w) + 2, int(kotak[2] * w)), \
        max(int(kotak[1] * h) + 2, int(kotak[3] * h))
    sub = a[y0:y1, x0:x1].reshape(-1, 3)
    # a few typical colours of the area (small k-means); the ones that cover much of it are the sky / water / leaves
    k = 5
    pusat = sub[np.linspace(0, len(sub) - 1, k).astype(int)].copy()
    for _ in range(10):
        lbl = ((sub[:, None] - pusat[None]) ** 2).sum(-1).argmin(1)
        for j in range(k):
            if (lbl == j).any():
                pusat[j] = sub[lbl == j].mean(0)
    porsi = np.bincount(lbl, minlength=k) / max(1, len(lbl))
    # only colours that can be this kind of area: water and sky are blue to teal (or the warm glow of dusk), leaves
    # and grass are green; a loose box over an island never turns the trees into "sea"
    r_, g_, b_ = pusat[:, 0], pusat[:, 1], pusat[:, 2]
    if jenis in ("hutan", "padang"):
        cocok = (g_ > r_ - 5) & (g_ > b_ + 5)
    else:
        cocok = ((b_ > r_ - 10) & (b_ > g_ - 45)) | ((r_ > b_ + 40) & (r_ + g_ + b_ > 330))
    porsi = np.where(cocok, porsi, 0)
    if porsi.max() <= 0.05:
        _topeng_cache[key] = None  # nothing of the kind in the box: no animation there
        return None
    # the biggest colour, plus the other big ones close to it (the sky's gradient), never a rock caught in the box
    besar = pusat[int(porsi.argmax())]
    dekat = np.sqrt(((pusat - besar) ** 2).sum(-1)) < (95 if jenis in ("hutan", "padang") else 70)
    utama = pusat[(porsi >= (0.12 if jenis in ("hutan", "padang") else 0.18)) & dekat]
    if not len(utama):
        utama = besar[None]
    jarak = np.sqrt(((a[:, :, None, :] - utama[None, None]) ** 2).sum(-1)).min(-1)
    m = np.clip((44 - jarak) / 20, 0, 1)
    kotak_m = np.zeros_like(m)
    kotak_m[y0:y1, x0:x1] = 1
    m *= kotak_m
    mi = Image.fromarray((m * 255).astype(np.uint8))
    # fill small holes (painted wave lines, a far bird), then keep a little away from other things, soft edge
    mi = mi.filter(ImageFilter.MaxFilter(3)).filter(ImageFilter.MinFilter(5)).filter(ImageFilter.GaussianBlur(1.2))
    rgba = Image.new("RGBA", mi.size, (255, 255, 255, 0))
    rgba.putalpha(mi)
    _topeng_cache[key] = _to_skia(rgba)
    return _topeng_cache[key]


def _hex(rgb):
    return "#%02x%02x%02x" % tuple(int(clamp(v / 255) * 255) for v in rgb)


def _campur(a, b, f):
    return tuple(a[i] + (b[i] - a[i]) * f for i in range(3))


# ------------------------------------------------------------------ the area on screen
class Kotak:
    """An area of the picture on screen: l, t, r, b in screen px; z = screen px per picture px at 1080 wide."""

    def __init__(self, fr, kotak):
        x0, y0, s, iw, ih = fr[:5]
        self.l, self.t = x0 + kotak[0] * iw * s, y0 + kotak[1] * ih * s
        self.r, self.b = x0 + kotak[2] * iw * s, y0 + kotak[3] * ih * s
        self.w, self.h = self.r - self.l, self.b - self.t
        self.z = s * iw / W

    def tepi(self, x, y, m=None):
        """1 inside, fading to 0 at the area's edge (no hard cut where an animation leaves its area)."""
        m = m or 55 * self.z
        d = min(x - self.l, self.r - x, y - self.t, self.b - y)
        return clamp(d / max(1.0, m))


def _paint(col, a, blur=0.0):
    p = skia.Paint(AntiAlias=True, Color=rgba(col, clamp(a)))
    if blur > 0:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


def _garis(col, a, w):
    p = skia.Paint(AntiAlias=True, Color=rgba(col, clamp(a)))
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeWidth(w)
    p.setStrokeCap(skia.Paint.kRound_Cap)
    return p


def _putar(t, laju, panjang, mulai):
    """A position that runs on and wraps: mulai (0..1 of panjang) plus laju * t."""
    return (mulai * panjang + laju * t) % panjang


# ------------------------------------------------------------------ the animations
def awan(c, K, t, k, rgb, alpha):
    """Soft clouds drifting slowly across the sky, tinted by the sky (pink at dusk)."""
    col = _hex(_campur((255, 255, 255), rgb, 0.18))
    n = 2 + (1 if K.w * K.h > 0.25 * W * W else 0)
    arah = 1 if _r(k, 9) > 0.5 else -1
    for j in range(n):
        q = k * 5 + j
        cw = min(0.6 * K.w, (170 + 170 * _r(q, 1)) * K.z)
        ch = cw * (0.32 + 0.1 * _r(q, 2))
        laju = (7 + 9 * _r(q, 3)) * K.z
        x = K.l - cw + _putar(t * arah, laju, K.w + 2 * cw, (j + _r(q, 4)) / n)
        y = K.t + (0.12 + 0.6 * _r(q, 5)) * K.h
        y = min(y, K.b - ch * 0.6)
        a = alpha * (0.5 + 0.15 * _r(q, 6)) * K.tepi(x + cw / 2, y, 90 * K.z)
        if a <= 0.01:
            continue
        bounds = skia.Rect.MakeLTRB(x - ch, y - 1.4 * ch, x + cw + ch, y + ch)
        lp = skia.Paint()
        lp.setAlphaf(clamp(a))
        c.saveLayer(bounds, lp)
        p = _paint(col, 1.0, ch * 0.16)
        for m in range(6):  # puffs, the biggest in the middle, all resting on a flat bottom
            u = m / 5
            rr = ch * (0.38 + 0.32 * math.sin(math.pi * u) + 0.1 * _r(q * 11 + m, 7))
            c.drawCircle(x + u * cw, y - rr * 0.55, rr, p)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - ch * 0.2, y - ch * 0.35, x + cw + ch * 0.2,
                                                             y + ch * 0.12), ch * 0.25, ch * 0.25), p)
        c.restore()


def _sayap(c, x, y, s, f, col, a):
    p = _garis(col, a, max(1.4, s * 0.22))
    path = skia.Path()
    path.moveTo(x - s, y - s * 0.4 * f - s * 0.2)
    path.quadTo(x - s * 0.5, y - s * 0.5 * f - s * 0.35, x, y)
    path.quadTo(x + s * 0.5, y - s * 0.5 * f - s * 0.35, x + s, y - s * 0.4 * f - s * 0.2)
    c.drawPath(path, p)


def kawanan(c, K, t, k, rgb, alpha):
    """A small flock in a loose V crossing the sky, wings flapping."""
    col = _hex(_campur(rgb, (20, 35, 60), 0.75))
    n = 3 + int(3 * _r(k, 1))
    arah = 1 if _r(k, 2) > 0.5 else -1
    laju = (60 + 25 * _r(k, 3)) * K.z
    panjang = K.w + 420 * K.z
    maju = _putar(t, laju, panjang, 0.15 + 0.3 * _r(k, 4))
    x0 = K.l - 200 * K.z + maju if arah > 0 else K.r + 200 * K.z - maju
    y0 = K.t + (0.25 + 0.4 * _r(k, 5)) * K.h + 10 * K.z * math.sin(0.7 * t + k)
    for j in range(n):
        sisi = 1 if j % 2 else -1
        baris = (j + 1) // 2
        x = x0 - arah * baris * 34 * K.z + 6 * K.z * math.sin(1.3 * t + j)
        y = y0 + sisi * baris * 20 * K.z + 5 * K.z * math.sin(1.7 * t + j * 2)
        s = (9 + 4 * _r(k * 13 + j, 6)) * K.z
        f = math.sin(t * (8 + 2 * _r(j, 7)) + j * 1.3)
        a = alpha * 0.7 * K.tepi(x, y, 40 * K.z)
        if a > 0.01:
            _sayap(c, x, y, s, f, col, a)


def kilau(c, K, t, k, rgb, alpha, atas=False):
    """Glints twinkling on the water, smaller toward the horizon."""
    n = int(clamp(K.w * K.h / (W * W) * 40, 8, 22))
    for j in range(n):
        q = k * 31 + j
        u, v = _r(q, 1), _r(q, 2)
        x, y = K.l + u * K.w, K.t + v * K.h
        tw = max(0.0, math.sin(t * (2.0 + 2.0 * _r(q, 3)) + 9 * _r(q, 4))) ** 3
        if tw < 0.05:
            continue
        jauh = 1.0 if atas else 0.45 + 0.55 * v
        L = (7 + 12 * _r(q, 5)) * K.z * tw * jauh
        a = alpha * 0.75 * tw * K.tepi(x, y, 30 * K.z)
        p = _garis("#ffffff", a, max(1.5, 2.4 * K.z * jauh))
        c.drawLine(x - L, y, x + L, y, p)
        c.drawLine(x, y - L * 0.55, x, y + L * 0.55, p)


def riak(c, K, t, k, rgb, alpha, atas=False):
    """Short ripples that swell and fade on the water, drifting a little."""
    col = _hex(_campur((255, 255, 255), rgb, 0.15))
    n = int(clamp(K.w * K.h / (W * W) * 26, 6, 14))
    for j in range(n):
        q = k * 17 + j
        umur = 3.2 + 1.5 * _r(q, 1)
        fase = (t / umur + _r(q, 2)) % 1.0
        siklus = math.floor(t / umur + _r(q, 2))
        u = (_r(q * 3 + siklus, 3) + 0.02 * K.z * t) % 1.0
        v = _r(q * 5 + siklus, 4)
        x, y = K.l + u * K.w, K.t + v * K.h
        jauh = 1.0 if atas else 0.4 + 0.6 * v
        L = (22 + 26 * _r(q, 5)) * K.z * jauh * (0.7 + 0.3 * fase)
        a = alpha * 0.4 * math.sin(math.pi * fase) * K.tepi(x, y, 30 * K.z)
        if a < 0.01:
            continue
        path = skia.Path()
        path.moveTo(x - L, y)
        path.quadTo(x, y - 4 * K.z * jauh, x + L, y)
        c.drawPath(path, _garis(col, a, max(1.5, 2.6 * K.z * jauh)))


def perahu(c, K, t, k, rgb, alpha):
    """A tiny sailboat far out near the horizon, drifting and rocking."""
    s = 24 * K.z
    x = K.l + (0.15 + 0.7 * _r(k, 1)) * K.w + (5 * K.z * t) * (1 if _r(k, 2) > 0.5 else -1)
    y = K.t + max(0.05 * K.h, 14 * K.z) + 1.5 * K.z * math.sin(1.2 * t + k)
    a = alpha * 0.8 * K.tepi(x, y, 40 * K.z)
    if a < 0.01:
        return
    c.save()
    c.translate(x, y)
    c.rotate(2.0 * math.sin(1.0 * t + k))
    gelap = _hex(_campur(rgb, (25, 35, 55), 0.7))
    hull = skia.Path()
    hull.moveTo(-s * 0.7, 0)
    hull.lineTo(s * 0.7, 0)
    hull.lineTo(s * 0.5, s * 0.22)
    hull.lineTo(-s * 0.5, s * 0.22)
    hull.close()
    c.drawPath(hull, _paint(gelap, a))
    layar = skia.Path()
    layar.moveTo(-s * 0.05, -s * 1.05)
    layar.lineTo(-s * 0.05, -s * 0.06)
    layar.lineTo(-s * 0.6, -s * 0.06)
    layar.close()
    layar.moveTo(s * 0.03, -s * 0.85)
    layar.lineTo(s * 0.03, -s * 0.06)
    layar.lineTo(s * 0.45, -s * 0.06)
    layar.close()
    c.drawPath(layar, _paint("#fbf7ee", a * 0.95))
    c.restore()


IKAN_WARNA = ["#ffb347", "#ffd166", "#f4845f", "#7bdff2", "#f9c74f"]


def ikan(c, K, t, k, rgb, alpha, warna_=False):
    """A small school of fish swimming across, tails beating; silhouettes, or bright reef colours."""
    n = 4 + int(4 * _r(k, 1))
    arah = 1 if _r(k, 2) > 0.5 else -1
    gelap = _hex(_campur(rgb, (10, 30, 50), 0.6))
    for j in range(n):
        q = k * 19 + j
        L = (26 + 24 * _r(q, 1)) * K.z
        laju = (38 + 26 * _r(q, 2)) * K.z
        maju = _putar(t, laju, K.w + 4 * L, _r(q, 3))
        x = K.l - 2 * L + maju if arah > 0 else K.r + 2 * L - maju
        y = K.t + (0.15 + 0.7 * _r(q, 4)) * K.h + 10 * K.z * math.sin(0.9 * t + j * 1.7)
        a = alpha * (0.9 if warna_ else 0.5) * K.tepi(x, y, 50 * K.z)
        if a < 0.01:
            continue
        col = IKAN_WARNA[q % len(IKAN_WARNA)] if warna_ else gelap
        c.save()
        c.translate(x, y)
        c.scale(arah, 1)
        c.rotate(4 * math.sin(1.1 * t + j))
        ek = math.sin(t * (9 + 3 * _r(q, 5)) + j) * 0.38  # tail beat (radians)
        badan = skia.Path()
        badan.moveTo(L * 0.5, 0)
        badan.quadTo(L * 0.15, -L * 0.3, -L * 0.3, -L * 0.04)
        badan.lineTo(-L * 0.3, L * 0.04)
        badan.quadTo(L * 0.15, L * 0.3, L * 0.5, 0)
        badan.close()
        c.drawPath(badan, _paint(col, a))
        c.save()
        c.translate(-L * 0.28, 0)
        c.rotate(math.degrees(ek))
        ekor = skia.Path()
        ekor.moveTo(0, 0)
        ekor.lineTo(-L * 0.3, -L * 0.2)
        ekor.lineTo(-L * 0.24, 0)
        ekor.lineTo(-L * 0.3, L * 0.2)
        ekor.close()
        c.drawPath(ekor, _paint(col, a))
        c.restore()
        if warna_:
            c.drawCircle(L * 0.3, -L * 0.04, max(1.2, L * 0.045), _paint("#1d2b3a", a))
        c.restore()


def gelembung(c, K, t, k, rgb, alpha):
    """Bubbles rising and wobbling, a little bigger as they go up."""
    for j in range(10):
        q = k * 23 + j
        laju = (45 + 35 * _r(q, 1)) * K.z
        naik = _putar(t, laju, K.h, _r(q, 2))
        y = K.b - naik
        x = K.l + (0.05 + 0.9 * _r(q, 3)) * K.w + 7 * K.z * math.sin(2.2 * t + j)
        r = (3 + 5 * _r(q, 4)) * K.z * (0.8 + 0.4 * naik / max(1.0, K.h))
        a = alpha * 0.55 * K.tepi(x, y, 60 * K.z)
        if a < 0.01:
            continue
        c.drawCircle(x, y, r, _garis("#ffffff", a, max(1.2, 1.6 * K.z)))
        c.drawCircle(x - r * 0.35, y - r * 0.35, r * 0.22, _paint("#ffffff", a))


def sinar(c, K, t, k, rgb, alpha):
    """Light rays from the surface, slowly swaying and breathing."""
    for j in range(4):
        q = k * 29 + j
        cx = K.l + (0.12 + 0.76 * _r(q, 1)) * K.w
        sudut = math.radians(8 + 5 * math.sin(0.25 * t + j * 1.9))
        panjang = K.h * (0.6 + 0.3 * _r(q, 2))
        lebar = (40 + 40 * _r(q, 3)) * K.z
        a = alpha * (0.07 + 0.05 * math.sin(0.6 * t + j * 2.3))
        c.save()
        c.translate(cx, K.t)
        c.rotate(-math.degrees(sudut))
        path = skia.Path()
        path.moveTo(-lebar * 0.3, 0)
        path.lineTo(lebar * 0.3, 0)
        path.lineTo(lebar * 1.4, panjang)
        path.lineTo(-lebar * 1.4, panjang)
        path.close()
        p = skia.Paint(AntiAlias=True)
        p.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, panjang)],
                                                   [rgba("#ffffff", a), rgba("#ffffff", 0)]))
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10 * K.z))
        c.drawPath(path, p)
        c.restore()


DAUN_WARNA = ["#6a994e", "#a7c957", "#dda15e", "#bc6c25", "#8ab17d"]


def daun(c, K, t, k, rgb, alpha):
    """Leaves falling slowly from the trees, swinging and turning."""
    for j in range(6):
        q = k * 37 + j
        laju = (28 + 22 * _r(q, 1)) * K.z
        turun = _putar(t, laju, K.h + 60 * K.z, _r(q, 2))
        y = K.t - 30 * K.z + turun
        x = K.l + (0.08 + 0.84 * _r(q, 3)) * K.w + 32 * K.z * math.sin(1.1 * t + j * 2.1)
        s = (9 + 7 * _r(q, 4)) * K.z
        a = alpha * 0.85 * K.tepi(x, y, 45 * K.z)
        if a < 0.01:
            continue
        c.save()
        c.translate(x, y)
        c.rotate(70 * math.sin(1.3 * t + j * 1.4))
        c.scale(1.0, 0.55 + 0.45 * abs(math.sin(1.7 * t + j)))  # turning over as it falls
        path = skia.Path()
        path.moveTo(-s, 0)
        path.quadTo(0, -s * 0.75, s, 0)
        path.quadTo(0, s * 0.75, -s, 0)
        path.close()
        c.drawPath(path, _paint(DAUN_WARNA[q % len(DAUN_WARNA)], a))
        c.drawLine(-s * 0.9, 0, s * 0.9, 0, _garis("#3d5a2a", a * 0.6, max(1.0, s * 0.1)))
        c.restore()


KUPU_WARNA = ["#ffd166", "#f8961e", "#ffffff", "#90e0ef", "#f28482"]


def kupu(c, K, t, k, rgb, alpha):
    """Two or three butterflies fluttering about."""
    for j in range(2 + int(2 * _r(k, 1))):
        q = k * 41 + j
        x = K.l + K.w * (0.5 + 0.38 * math.sin(0.33 * t * (1 + _r(q, 1)) + q * 2.0))
        y = K.t + K.h * (0.5 + 0.34 * math.sin(0.51 * t * (1 + 0.5 * _r(q, 2)) + q * 3.1))
        s = (10 + 4 * _r(q, 3)) * K.z
        kepak = 0.25 + 0.75 * abs(math.sin(t * (13 + 4 * _r(q, 4)) + j))
        a = alpha * 0.9 * K.tepi(x, y, 40 * K.z)
        if a < 0.01:
            continue
        col = KUPU_WARNA[q % len(KUPU_WARNA)]
        c.save()
        c.translate(x, y)
        c.rotate(15 * math.sin(0.9 * t + j))
        for sisi in (-1, 1):
            c.save()
            c.scale(sisi * kepak, 1)
            c.drawOval(skia.Rect.MakeLTRB(0, -s * 0.95, s * 0.95, s * 0.05), _paint(col, a))
            c.drawOval(skia.Rect.MakeLTRB(0, -s * 0.05, s * 0.7, s * 0.6), _paint(col, a * 0.9))
            c.restore()
        c.drawLine(0, -s * 0.5, 0, s * 0.5, _garis("#2b2d42", a, max(1.2, s * 0.14)))
        c.restore()


def bintang(c, K, t, k, rgb, alpha):
    """Stars twinkling in the night sky."""
    n = int(clamp(K.w * K.h / (W * W) * 60, 18, 40))
    for j in range(n):
        q = k * 43 + j
        x, y = K.l + _r(q, 1) * K.w, K.t + _r(q, 2) * K.h
        tw = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(t * (1.5 + 2.5 * _r(q, 3)) + 7 * _r(q, 4)))
        r = (1.2 + 1.6 * _r(q, 5)) * K.z
        a = alpha * (0.4 + 0.5 * _r(q, 6)) * tw * K.tepi(x, y, 25 * K.z)
        c.drawCircle(x, y, r, _paint("#fffbe6", a, r * 0.4))


def bintang_jatuh(c, K, t, k, rgb, alpha):
    """Now and then a shooting star streaks across the sky."""
    tiap = 7.0
    fase = ((t + 2.0 + 3 * _r(k, 1)) % tiap) / 0.9
    if fase > 1:
        return
    siklus = math.floor((t + 2.0 + 3 * _r(k, 1)) / tiap)
    x0 = K.l + (0.2 + 0.5 * _r(k + siklus, 2)) * K.w
    y0 = K.t + (0.1 + 0.3 * _r(k + siklus, 3)) * K.h
    d = 260 * K.z
    x1, y1 = x0 + d * fase, y0 + 0.4 * d * fase
    ekor = 110 * K.z * math.sin(math.pi * fase)
    a = alpha * 0.85 * math.sin(math.pi * fase) * K.tepi(x1, y1, 30 * K.z)
    p = skia.Paint(AntiAlias=True)
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeWidth(2.4 * K.z)
    p.setStrokeCap(skia.Paint.kRound_Cap)
    p.setShader(skia.GradientShader.MakeLinear([skia.Point(x1 - ekor, y1 - 0.4 * ekor), skia.Point(x1, y1)],
                                               [rgba("#ffffff", 0), rgba("#ffffff", a)]))
    c.drawLine(x1 - ekor, y1 - 0.4 * ekor, x1, y1, p)


def kunang(c, K, t, k, rgb, alpha):
    """Fireflies drifting and glowing on and off."""
    for j in range(10):
        q = k * 47 + j
        x = K.l + K.w * (0.5 + 0.42 * math.sin(0.21 * t * (1 + _r(q, 1)) + q * 2.7))
        y = K.t + K.h * (0.5 + 0.4 * math.sin(0.27 * t * (1 + _r(q, 2)) + q * 1.3))
        nyala = max(0.0, math.sin(t * (1.2 + _r(q, 3)) + 6 * _r(q, 4)))
        a = alpha * 0.9 * nyala * K.tepi(x, y, 30 * K.z)
        if a < 0.02:
            continue
        c.drawCircle(x, y, 9 * K.z, _paint("#d4ff7a", a * 0.35, 7 * K.z))
        c.drawCircle(x, y, 2.4 * K.z, _paint("#f6ffd0", a))


def serbuk(c, K, t, k, rgb, alpha):
    """Seeds and pollen floating up on the breeze."""
    for j in range(10):
        q = k * 53 + j
        laju = (14 + 12 * _r(q, 1)) * K.z
        naik = _putar(t, laju, K.h + 80 * K.z, _r(q, 2))
        y = K.b + 40 * K.z - naik
        x = K.l + ((_r(q, 3) * K.w + 0.8 * laju * t + 20 * K.z * math.sin(0.8 * t + j)) % K.w)
        s = (4 + 3 * _r(q, 4)) * K.z
        a = alpha * 0.7 * K.tepi(x, y, 40 * K.z)
        if a < 0.01:
            continue
        p = _garis("#ffffff", a * 0.8, max(1.0, 0.9 * K.z))
        for m in range(6):
            ang = m * math.pi / 3 + 0.5 * t
            c.drawLine(x, y, x + s * math.cos(ang), y + s * math.sin(ang), p)
        c.drawCircle(x, y, max(1.2, 1.3 * K.z), _paint("#fff6d5", a))


ANIM = {
    "awan": awan, "kawanan": kawanan, "perahu": perahu, "gelembung": gelembung, "sinar": sinar, "daun": daun,
    "kupu": kupu, "bintang": bintang, "bintang_jatuh": bintang_jatuh, "kunang": kunang, "serbuk": serbuk,
}


def _satu(c, s, K, t, rgb, alpha, atas):
    a, k = s.get("anim"), int(s.get("k", 0))
    if a == "kilau":
        kilau(c, K, t, k, rgb, alpha, atas)
    elif a == "riak":
        riak(c, K, t, k, rgb, alpha, atas)
    elif a in ("ikan", "ikan_warna"):
        ikan(c, K, t, k, rgb, alpha, a == "ikan_warna")
    elif a in ANIM:
        ANIM[a](c, K, t, k, rgb, alpha)


def gambar(c, sc, fr, t, alpha=1.0, path=None):
    """Draw the scene's ambient animations over its picture (frame fr = x0, y0, scale, width, height). The
    animations of one area are drawn on their own layer, then cut to that area's mask (topeng)."""
    daftar = sc.get("_suasana") or []
    if not daftar:
        return
    path = path or sc.get("gambar")
    atas = bool(sc.get("_dari_atas"))
    x0, y0, skala, iw, ih = fr[:5]
    grup = {}
    for s in daftar:
        grup.setdefault((tuple(s["kotak"]), s.get("jenis") or ""), []).append(s)
    for (kotak, jenis), isi in grup.items():
        try:
            K = Kotak(fr, kotak)
            rgb = warna(path, kotak) if path else (150.0, 180.0, 210.0)
            m = topeng(path, kotak, jenis) if path and jenis else None
            if path and jenis and m is None:
                continue
            if m is not None:
                tepi = 80 * K.z
                c.saveLayer(skia.Rect.MakeLTRB(K.l - tepi, K.t - tepi, K.r + tepi, K.b + tepi), None)
            for s in isi:
                try:
                    _satu(c, s, K, t, rgb, alpha, atas)
                except Exception:  # noqa: BLE001 - a broken animation never breaks the video
                    pass
            if m is not None:
                p = skia.Paint(AntiAlias=True)
                p.setBlendMode(skia.BlendMode.kDstIn)
                c.drawImageRect(m, skia.Rect.MakeXYWH(x0, y0, iw * skala, ih * skala),
                                skia.SamplingOptions(skia.FilterMode.kLinear), p)
                c.restore()
        except Exception:  # noqa: BLE001
            continue


def latar(c, jenis, fr_cover, image_size, path, t, k=0, alpha=1.0):
    """Ambient animations on a library background (fr_cover from seni.cover, image_size = (w, h))."""
    daftar = LATAR_WILAYAH.get(jenis)
    if not daftar:
        return
    fr = tuple(fr_cover[:3]) + tuple(image_size)
    sc = {"_suasana": [{"anim": a, "kotak": w["kotak"], "k": k * 7 + n}
                       for n, w in enumerate(daftar) for a in w.get("paket") or []]}
    gambar(c, sc, fr, t, alpha, path)
