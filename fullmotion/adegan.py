"""Scene templates for the full-motion videos, driven by a plan (rencana.json) instead of hand-written code.

rencana = {"judul": ..., "sumber": "BMKG · ...", "ajakan": "Follow Tau Dikit Aja ...",
           "adegan": [{"tipe": ..., "narasi": ..., "wt": [time of each narasi word, s from voice start],
                       "durasi": voice seconds, "gambar": path or null, ...template fields}]}

Templates (fields in brackets are optional):
  pembuka  teks_besar, [teks_kecil], [latar], [pose]          big kinetic title over a background, Diki surprised
  gambar   judul_layar, [label: [{teks, kata}]]                 the topic picture ojan made in Gemini, Ken Burns + chips
  peta     judul_layar, titik: [{nama, lon, lat}]               real map (Natural Earth) in a glass panel, pulsing pins
  angka    angka, satuan, keterangan, [judul_layar], [latar]    big counting number in a glass card
  langkah  judul_layar, langkah: [{teks, kata}]                 3-4 numbered steps appearing one by one
  banding  judul_layar, kiri: {label, nilai}, kanan: {...}      two cards side by side with VS
  diki     [judul_layar], pesan: [{teks, kata}], [latar], [pose] Diki big on a background with tip chips
  penutup  [judul_layar]                                        closing line, then the follow call (CTA)
latar: kota | gedung | pantai | pantai_surut | lempeng | ruang | peta | gambar (the scene's own picture); a scene with
no picture and no usable latar gets the library background closest to its words (fullmotion/latar.py), never a bare sky. "kata" = the narasi word at which an
item appears; without it items are spread over the scene.
"""
import json
import os
import math
import re

import skia

from . import mg_core, peta_asli
from .mg_core import (AMBER, CORAL, H, ICE, ICE_DEEP, ICE_MID, ICE_LIGHT, NAVY, W, WHITE, clamp, draw_liquid, draw_text,
                      ease_in_out_cubic, ease_in_out_sine, ease_out_back, ease_out_cubic, font, glass,
                      kinetic_chars, kinetic_words, lerp, poly_path, prog, rgba, stroke_paint, text_width)
from . import hidup
from .latar import jenis_latar, teks_adegan
from .seni import (NAVY_, BUMPER2_LAMA, ada_bumper, ada_bumper2, arrow, bumper, bumper2, cover, diki, fillp, hero, img, jalan_kota, kota, lin, peta_px, pin, pin_gaya, tint,
                   vignette)

mg_core.TEXT_SHADOW = 0.45
PRE, POST, TAIL, XF = 0.15, 0.25, 1.3, 0.7
GAYA_TEKS = ["kartu", "stempel", "ketik", "sorot", "lencana", "pop"]
KUNING = "#ffe08a"
GREEN = "#2fd08a"


# ------------------------------------------------------------------ plan + timing
class Rencana:
    @staticmethod
    def tail():
        """Seconds after the last word. The Gemini closing clip gets a little longer to play out; the talking clip
        (bumper 2) plays whole after the narration, with its own lines."""
        if bumper_bicara():
            return BUMPER2_LAMA
        return 2.4 if GAYA_LOGO == "gemini" and ada_bumper() else TAIL

    def bumper_mulai(self):
        """Absolute second the talking closing clip starts (right after the last scene's narration)."""
        return self.starts[-1] + PRE + self.sc[-1]["durasi"] + POST

    def __init__(self, data):
        self.d = data
        self.sc = data["adegan"]
        self.n = len(self.sc)
        self.starts, s = [], 0.0
        for i, a in enumerate(self.sc):
            self.starts.append(s)
            s += PRE + a["durasi"] + POST + (self.tail() if i == self.n - 1 else 0)
        self.durasi = s
        self.words = [a["narasi"].split() for a in self.sc]
        seen = {}
        for a in self.sc:  # resolve every background once; repeated backgrounds get a different framing
            a["_latar"] = jenis_latar(a)
            a["_var"] = seen.get(a["_latar"], 0)
            seen[a["_latar"]] = a["_var"] + 1
            a["_rute"] = a["_latar"] in ("pantai", "pantai_surut") and bool(re.search(
                r"bukit|tempat tinggi|tempat yang lebih tinggi|dataran tinggi|evakuasi|mengungsi",
                teks_adegan(a).lower()))
        self.chunks = [_chunks(w) for w in self.words]
        # ojan (15 Dec): no two scenes of a video move the same way: each picture gets its own camera move and
        # each list of labels its own animation style
        kam = 0
        for a in self.sc:
            if a.get("gambar"):
                a.setdefault("_kamera", hidup.KAMERA[kam % len(hidup.KAMERA)])
                kam += 1
        dipakai = []
        for a in self.sc:
            if a.get("tipe") not in ("gambar", "diki"):
                continue
            items = (a.get("label") if a.get("tipe") == "gambar" else a.get("pesan")) or []
            tl = a.get("_titik_label") or []
            bisa = (["tunjuk"] if a.get("gambar") and items and len(tl) >= len(items[:3])
                    and all(tl[k] for k in range(len(items[:3]))) else []) + GAYA_TEKS
            pilih = a.get("gaya_teks") if a.get("gaya_teks") in GAYA_TEKS + ["tunjuk"] else None
            pilih = pilih or next((g for g in bisa if g not in dipakai), bisa[len(dipakai) % len(bisa)])
            a["_gaya"] = pilih
            dipakai.append(pilih)

    def T(self, i):
        wt = self.sc[i]["wt"]

        def T(k):
            if not wt:
                return PRE
            return PRE + wt[max(0, min(int(k), len(wt) - 1))]
        return T

    def voice_at(self, i):
        return self.starts[i] + PRE


def _norm(w):
    return re.sub(r"[^0-9a-z]", "", w.lower())


def kata_ke(words, kata, mulai=0):
    """Index of the narasi word matching `kata` (first word of it), from `mulai`; None if not found."""
    if not kata:
        return None
    target = [_norm(x) for x in str(kata).split() if _norm(x)]
    if not target:
        return None
    for k in range(mulai, len(words)):
        if _norm(words[k]).startswith(target[0][:max(3, len(target[0]) - 2)]):
            return k
    return None


def waktu_item(R, i, items, mulai_frac=0.15, akhir_frac=0.75):
    """Appearance time (scene-local) for each item: at its "kata", else spread over the scene."""
    T = R.T(i)
    words = R.words[i]
    n = max(1, len(items))
    out, pos = [], 0
    for k, it in enumerate(items):
        idx = kata_ke(words, (it or {}).get("kata") if isinstance(it, dict) else None, pos)
        if idx is not None:
            out.append(T(idx) - 0.25)
            pos = idx
        else:
            frac = mulai_frac + (akhir_frac - mulai_frac) * (k / max(1, n - 1) if n > 1 else 0)
            out.append(T(int(frac * max(0, len(words) - 1))) - 0.2)
    return out


def teks(it):
    return (it.get("teks") if isinstance(it, dict) else str(it or "")).strip()


# ------------------------------------------------------------------ shared drawing
def chip(c, s, cx, y, label, a, color=WHITE, size=40, weight=800, h=84, dark=0.3):
    if a <= 0.002 or not label:
        return
    size = fit(label, size, 940, weight, "Inter")
    w = text_width(label, size, weight, "Inter") + 76
    r = skia.Rect.MakeXYWH(cx - w / 2, y, w, h)
    glass(c, s, r, h / 2, clamp(a), blur=20, scale=0.85 + 0.15 * clamp(a))
    c.drawRRect(skia.RRect.MakeRectXY(r, h / 2, h / 2), fillp(NAVY_, dark * clamp(a)))
    draw_text(c, label, cx, y + h / 2 + size * 0.36, size, weight, color, clamp(a), family="Inter")


def panel(c, s, rect, a, radius=44, dark=0.22):
    if a <= 0.002:
        return
    glass(c, s, rect, radius, a, scale=0.94 + 0.06 * a)
    sc = 0.94 + 0.06 * a
    cx, cy = rect.centerX(), rect.centerY()
    r = skia.Rect.MakeLTRB(cx - rect.width() * sc / 2, cy - rect.height() * sc / 2, cx + rect.width() * sc / 2,
                           cy + rect.height() * sc / 2)
    c.drawRRect(skia.RRect.MakeRectXY(r, radius, radius), fillp(NAVY_, dark * a))


def fit(s, size, maxw, weight=800, family="Inter Display"):
    w = text_width(s, size, weight, family)
    return size if w <= maxw else max(24, size * maxw / w)


def wrap(s, size, maxw, weight=700, family="Inter"):
    f = font(size, weight, family)
    lines, cur = [], ""
    for w in s.split():
        t = (cur + " " + w).strip()
        if f.measureText(t) <= maxw or not cur:
            cur = t
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def judul(c, s, t, T, txt, y=300, start=None, size=72, color=WHITE, out_t=None):
    if not txt:
        return
    start = T(0) - 0.15 if start is None else start
    lines = wrap(txt, size, 940, 800, "Inter Display")
    if len(lines) > 2:
        size = size * 0.8
        lines = wrap(txt, size, 960, 800, "Inter Display")[:3]
    for k, ln in enumerate(lines):
        kinetic_words(c, ln, 540, y + k * size * 1.12, size, t, start + k * 0.15, weight=800, out_t=out_t)


FOKUS = {  # image px of each library picture to frame on; scenes that repeat a background take the next one
    "pantai": [(756, 1650), (1050, 1350), (420, 1900), (800, 2200)],
    "pantai_surut": [(700, 1750), (420, 1950), (1050, 1400)],
    "lempeng": [(784, 1442), (600, 1250), (900, 1700)],
    "ruang": [(756, 1500), (757, 1284), (1000, 1700)],
    "kota": [(756, 1700), (500, 1400), (1000, 2000), (756, 1100)],
    "gedung": [(756, 1500), (600, 1400), (900, 1650)],
}


def _frame(sc, jenis, t, D, zoom=1.0):
    f = FOKUS.get(jenis, [None])
    v = sc.get("_var", 0)
    focus = f[v % len(f)]
    z = (1.10 + 0.16 * (v % 3)) * zoom * (1.0 + 0.07 * ease_in_out_sine(prog(t, 0, max(D, 0.1))))
    drift = 40 * ((-1) ** v) * ease_in_out_sine(prog(t, 0, max(D, 0.1)))
    return focus, z, drift


def latar(c, s, t, D, sc, jenis=None, blur=0, reveal=1.0):
    """Background of a scene, with its own ambient motion. Returns the kind drawn ('' when none, the sky shows)."""
    jenis = (jenis or sc.get("_latar") or jenis_latar(sc)).lower()
    if jenis == "gambar" and not sc.get("gambar"):
        jenis = jenis_latar({k: v for k, v in sc.items() if k not in ("gambar", "latar")})
    focus, z, drift = _frame(sc, jenis, t, D)
    if sc.get("_rute") and jenis in ("pantai", "pantai_surut"):  # keep the hill path in view
        focus, z = (1080, 1420), 1.08 + 0.05 * ease_in_out_sine(prog(t, 0, max(D, 0.1)))
    if jenis == "gambar":
        if blur:
            cover(c, img(sc["gambar"], blur), zoom=1.0 + 0.06 * ease_in_out_sine(prog(t, 0, max(D, 0.1))))
        else:
            sc["_fr"] = hidup.gambar(c, sc, t, D)
    elif jenis == "kota":
        kota(c, reveal, z / 1.12, blur=blur, t=t)
    elif jenis == "gedung":
        jalan_kota(c, t, zoom=z / 1.1, focus=focus, dx=drift, blur=blur)
    elif jenis == "peta":
        cover(c, img("peta.jpg", blur or 5), zoom=1.25 + 0.08 * ease_in_out_sine(prog(t, 0, max(D, 0.1))),
              focus=(1400, 800))
        riak(c, t)
    elif jenis in ("pantai", "pantai_surut", "lempeng", "ruang"):
        base = "pantai" if jenis == "pantai_surut" else jenis
        fr = cover(c, img(f"{base}.jpg", blur), zoom=z, focus=focus, dx=drift)
        if jenis == "pantai_surut":
            surut(c, fr, ease_in_out_cubic(prog(t, 0.2 * D, min(2.2, 0.5 * D))), blur)
        if jenis in ("pantai", "pantai_surut"):
            pantai_hidup(c, fr, t, 0.45 if jenis == "pantai_surut" else 1.0)
            if sc.get("_rute"):
                rute_bukit(c, fr, t, prog(t, 0.25 * D, 1.6))
        elif jenis == "lempeng":
            lempeng_hidup(c, fr, t)
    else:
        return ""
    partikel(c, t, jenis, sc.get("_var", 0))
    return jenis


# ------------------------------------------------------------------ ambient motion on library backgrounds
def _P(fr, x, y):
    x0, y0, sc = fr
    return x0 + x * sc, y0 + y * sc


def _acak(n, seed):
    import random
    r = random.Random(seed)
    return [r.random() for _ in range(n)]


def partikel(c, t, jenis, seed=0):
    """Soft light particles drifting up over every background."""
    warm = jenis in ("ruang", "lempeng")
    col = "#fff1c9" if warm else WHITE
    for k in range(16):
        a, b, d, e = _acak(4, k * 7 + seed * 101)
        x = 40 + a * 1000 + 30 * math.sin(t * (0.4 + d * 0.5) + k)
        y = H - ((t * (25 + 45 * b) + e * H) % (H + 200)) + 100
        r = 4 + 14 * d
        al = (0.10 + 0.22 * e) * (0.6 + 0.4 * math.sin(t * 2 + k))
        p = skia.Paint(AntiAlias=True, Color=rgba(col, al))
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, r * 0.6))
        c.drawCircle(x, y, r, p)


def _laut(x, y):
    """Is image point (x, y) of pantai.jpg on open water?"""
    return 1610 < y < 2300 - 0.45 * x and not (x > 600 and y < 1640)


def pantai_hidup(c, fr, t, kuat=1.0):
    """Sea glints and seagulls on the beach picture."""
    n = 0
    for k in range(60):
        a, b, ph = _acak(3, k * 13 + 5)
        x, y = a * 1300, 1610 + b * 700
        if not _laut(x, y):
            continue
        n += 1
        if n > 22:
            break
        X, Y = _P(fr, x, y)
        tw = max(0.0, math.sin(t * (2.2 + ph * 2) + ph * 9)) ** 3
        if tw < 0.05:
            continue
        L = (10 + 18 * ph) * tw
        gp = stroke_paint(WHITE, 0.85 * tw * kuat, 3)
        c.drawLine(X - L, Y, X + L, Y, gp)
        c.drawLine(X, Y - L * 0.6, X, Y + L * 0.6, gp)
    burung(c, t)


def burung(c, t, n=4):
    for k in range(n):
        a, b, d = _acak(3, k * 31 + 2)
        sp = 40 + 50 * a
        x = ((t * sp + b * 1400) % 1400) - 160
        y = 560 + 200 * d + 18 * math.sin(t * 0.8 + k)
        s = 18 + 12 * a
        f = math.sin(t * (7 + 3 * d) + k) * 0.6
        p = stroke_paint("#1d3557", 0.75, 4)
        path = skia.Path()
        path.moveTo(x - s, y - s * 0.4 * f - s * 0.2)
        path.quadTo(x - s * 0.5, y - s * 0.5 * f - s * 0.35, x, y)
        path.quadTo(x + s * 0.5, y - s * 0.5 * f - s * 0.35, x + s, y - s * 0.4 * f - s * 0.2)
        c.drawPath(path, p)


def surut(c, fr, a, blur=0):
    """Sea receding: the low-tide picture fades in below the horizon (both pictures share the hill and sky)."""
    if a <= 0.002:
        return
    x0, y0, sc = fr
    c.saveLayer(None, None)
    im = img("pantai_surut.jpg", blur)
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(clamp(a))
    c.drawImageRect(im, skia.Rect.MakeXYWH(x0, y0, im.width() * sc, im.height() * sc),
                    skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), p)
    m = skia.Paint()
    m.setBlendMode(skia.BlendMode.kDstIn)
    _, ya = _P(fr, 0, 1440)
    _, yb = _P(fr, 0, 1560)
    m.setShader(skia.GradientShader.MakeLinear([skia.Point(0, ya), skia.Point(0, yb)],
                                               [rgba(WHITE, 0), rgba(WHITE, 1)]))
    c.drawRect(skia.Rect.MakeWH(W, H), m)
    c.restore()


BUKIT = [(1250, 1720), (1310, 1540), (1290, 1460), (1180, 1405), (1060, 1365), (975, 1320), (1000, 1285),
         (1065, 1240), (1065, 1185), (1065, 1150), (1110, 1115), (1180, 1075), (1250, 1030), (1330, 990)]  # pantai.jpg px: the footpath from the sand up the hill


def rute_bukit(c, fr, t, a):
    """Green dashed evacuation route revealed up the hill path, with a pulsing safe-point marker on top."""
    if a <= 0.002:
        return
    path = mg_core.smooth_path([_P(fr, x, y) for x, y in BUKIT])
    meas = skia.PathMeasure(path, False)
    L = meas.getLength()
    seg = skia.Path()
    meas.getSegment(0, L * clamp(a), seg, True)
    glow = stroke_paint(GREEN, 0.35, 26)
    glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 8))
    c.drawPath(seg, glow)
    sp = stroke_paint(GREEN, 1.0, 12)
    sp.setPathEffect(skia.DashPathEffect.Make([26, 16], -t * 60))
    c.drawPath(seg, sp)
    if a > 0.97:
        x, y = _P(fr, *BUKIT[-1])
        for j in range(2):
            ph = (t * 0.9 + j / 2) % 1
            c.drawCircle(x, y, 20 + ph * 70, stroke_paint(GREEN, (1 - ph) * 0.8, 4))
        pin(c, x, y, 1.0, GREEN)


def riak(c, t):
    """Rings spreading over the sea from two points, like waves crossing the ocean."""
    for k, (x, y, sp) in enumerate([(250, 1350, 0.55), (820, 980, 0.45)]):
        for j in range(4):
            ph = (t * sp + j / 4 + k * 0.3) % 1
            r = 30 + ph * 420
            c.drawOval(skia.Rect.MakeLTRB(x - r, y - r * 0.55, x + r, y + r * 0.55),
                       stroke_paint(WHITE, (1 - ph) ** 1.5 * 0.55, 5))


def pesawat(c, t, D):
    """A small jet crossing the sky above the card, with a speed trail."""
    u = (t / max(2.2, D * 0.6)) % 1
    x, y = lerp(-160, 1240, ease_in_out_sine(u)), 520 + 16 * math.sin(t * 2)
    tr = skia.Paint(AntiAlias=True)
    tr.setShader(skia.GradientShader.MakeLinear([skia.Point(x - 420, 0), skia.Point(x - 40, 0)],
                                                [rgba(WHITE, 0), rgba(WHITE, 0.8)]))
    for dy in (-14, 0, 14):
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(x - 420, y + dy - 3, x - 40, y + dy + 3), 3, 3), tr)
    c.save()
    c.translate(x, y)
    c.rotate(-6)
    line = stroke_paint("#1b2b55", 1.0, 4)
    body = skia.Path()
    body.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(-80, -16, 80, 16), 16, 16))
    wing = poly_path([(-10, 0), (30, 0), (-25, 62), (-48, 62)], True)
    wing2 = poly_path([(-10, 0), (30, 0), (-20, -48), (-40, -48)], True)
    tail = poly_path([(-80, -6), (-60, -6), (-78, -44), (-92, -44)], True)
    for pth, col in ((wing2, "#cfe7ff"), (tail, CORAL), (body, WHITE), (wing, "#e6f3ff")):
        c.drawPath(pth, fillp(col, 1.0))
        c.drawPath(pth, line)
    for wx in (40, 22, 4, -14):
        c.drawCircle(wx, -3, 5, fillp("#4aa0ec", 1.0))
    c.restore()


def lempeng_hidup(c, fr, t):
    """Plate cross-section: arrows pushing the ocean plate toward the contact, which pulses."""
    for k in range(3):
        u = (t * 0.45 + k / 3) % 1
        x, y = _P(fr, lerp(84, 532, u), lerp(1400, 1540, u))
        al = math.sin(u * math.pi)
        ap = stroke_paint(WHITE, al, 8)
        c.save()
        c.translate(x, y)
        c.rotate(17)
        c.drawLine(-40, 0, 30, 0, ap)
        c.drawPath(poly_path([(12, -18), (34, 0), (12, 18)]), ap)
        c.restore()
    zx, zy = _P(fr, 784, 1442)
    for j in range(3):
        ph = (t * 0.8 + j / 3) % 1
        c.drawCircle(zx, zy, 30 + ph * 120, stroke_paint(KUNING, (1 - ph) * 0.7, 4))
    pulse = 1 + 0.15 * math.sin(t * 6)
    star = []
    for k in range(16):
        rr = (46 if k % 2 == 0 else 20) * pulse
        ang = k / 16 * math.tau
        star.append((zx + rr * math.cos(ang), zy + rr * math.sin(ang)))
    c.drawPath(poly_path(star, True), fillp(CORAL, 0.9))
    c.drawPath(poly_path(star, True), stroke_paint(WHITE, 0.9, 3))


def alur(c, segs, t, starts, color=WHITE):
    """Animated dashed arrows (one per (start point, end point) segment) joining chips into a flow diagram."""
    for k, ((x0, y0), (x1, y1)) in enumerate(segs):
        a = ease_out_cubic(prog(t, starts[k] - 0.35, 0.45))
        if a <= 0.002:
            continue
        mx = (x0 + x1) / 2 + (60 if x1 < x0 else -60)
        path = skia.Path()
        path.moveTo(x0, y0)
        path.quadTo(mx, (y0 + y1) / 2, x1, y1)
        meas = skia.PathMeasure(path, False)
        L = meas.getLength()
        seg = skia.Path()
        meas.getSegment(0, L * a, seg, True)
        sp = stroke_paint(color, 0.9, 7)
        sp.setPathEffect(skia.DashPathEffect.Make([22, 14], -t * 60))
        c.drawPath(seg, sp)
        if a > 0.95:
            pos, tan = meas.getPosTan(L)
            ang = math.atan2(tan.y(), tan.x())
            hd = [(pos.x() - 26 * math.cos(ang - 0.5), pos.y() - 26 * math.sin(ang - 0.5)), (pos.x(), pos.y()),
                  (pos.x() - 26 * math.cos(ang + 0.5), pos.y() - 26 * math.sin(ang + 0.5))]
            c.drawPath(poly_path(hd), stroke_paint(color, 0.9, 7))


# ------------------------------------------------------------------ label animations, one style per scene
def _kartu(c, s, t, items, times, y0):
    for k, (it, st) in enumerate(zip(items, times)):
        e = ease_out_cubic(prog(t, st, 0.55))
        if e <= 0.002:
            continue
        arah = -1 if k % 2 == 0 else 1
        x0 = 100 + arah * (1 - e) * 1100
        r = skia.Rect.MakeXYWH(x0, y0 + k * 138, 880, 112)
        panel(c, s, r, clamp(e), 30, 0.38)
        col = KUNING if k == len(items) - 1 else ICE
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x0 + 22, y0 + k * 138 + 24, 12, 64), 6, 6),
                    fillp(col, clamp(e)))
        lab = teks(it)
        draw_text(c, lab, x0 + 62, y0 + k * 138 + 56 + 17, fit(lab, 46, 780, 800), 800, WHITE, clamp(e),
                  align="left", family="Inter")


def _ketik(c, s, t, items, times, y0):
    for k, (it, st) in enumerate(zip(items, times)):
        g = ease_out_cubic(prog(t, st, 0.35))
        if g <= 0.002:
            continue
        lab = teks(it)
        size = fit(lab, 48, 820, 800)
        w = min(940, text_width(lab, size, 800, "Inter") + 110)
        x0, y = 540 - w / 2, y0 + k * 132
        r = skia.Rect.MakeXYWH(x0, y, w * g, 104)
        c.drawRRect(skia.RRect.MakeRectXY(r, 18, 18), fillp(NAVY_, 0.72 * g))
        c.drawRRect(skia.RRect.MakeRectXY(r, 18, 18), stroke_paint(KUNING if k == 0 else ICE, 0.9 * g, 4))
        n = int(len(lab) * clamp((t - st - 0.15) / (0.035 * len(lab) + 0.15)))
        draw_text(c, lab[:n], x0 + 52, y + 52 + size * 0.36, size, 800, WHITE, 1.0, align="left", family="Inter")
        if n < len(lab) or int(t * 2.4) % 2 == 0:
            cx = x0 + 56 + text_width(lab[:n], size, 800, "Inter")
            c.drawRect(skia.Rect.MakeXYWH(cx, y + 28, 6, 50), fillp(KUNING, g))


def _sorot(c, s, t, items, times, y0):
    for k, (it, st) in enumerate(zip(items, times)):
        lab = teks(it)
        size = fit(lab, 64, 880, 900)
        w = text_width(lab, size, 900) + 70
        y = y0 + k * 150
        m = ease_in_out_cubic(prog(t, st, 0.45))
        a = clamp(prog(t, st - 0.05, 0.2))
        if a <= 0.002:
            continue
        c.save()
        c.rotate(-2.5, 540, y + 50)
        r = skia.Rect.MakeXYWH(540 - w / 2, y + 4, w * m, 96)
        c.drawRRect(skia.RRect.MakeRectXY(r, 14, 14), fillp(KUNING if k % 2 == 0 else ICE, 0.95))
        c.restore()
        draw_text(c, lab, 540, y + 50 + size * 0.36 - 12 * (1 - ease_out_cubic(prog(t, st, 0.4))), size, 900,
                  NAVY if m > 0.5 else WHITE, a)


def _lencana(c, s, t, items, times, y0):
    n = len(items)
    xs = {1: [540], 2: [290, 790], 3: [190, 540, 890]}.get(n, [540])
    bw = {1: 620, 2: 450, 3: 310}.get(n, 450)
    for k, (it, st) in enumerate(zip(items, times)):
        e = ease_out_back(prog(t, st, 0.6), 1.8)
        if e <= 0.002:
            continue
        x = xs[k]
        c.save()
        c.translate(x, y0 + 110)
        c.scale(max(0.02, e), 1.0)
        c.rotate(-6 * (1 - clamp(e)))
        r = skia.Rect.MakeXYWH(-bw / 2, -100, bw, 200)
        panel(c, s, r, clamp(e), 46, 0.4)
        col = KUNING if k == n - 1 else ICE
        c.drawCircle(0, -100, 22, fillp(col, clamp(e)))
        c.drawCircle(0, -100, 22, stroke_paint(WHITE, clamp(e), 4))
        lines = wrap(teks(it), 42, bw - 60, 800)[:2]
        for j, ln in enumerate(lines):
            draw_text(c, ln, 0, 14 + j * 52 - (len(lines) - 1) * 26, fit(ln, 42, bw - 60, 800), 800, WHITE,
                      clamp(e), family="Inter")
        c.restore()


def _stempel(c, s, t, items, times, y0):
    for k, (it, st) in enumerate(zip(items[:-1], times[:-1])):
        a = ease_out_back(prog(t, st, 0.5), 1.6)
        chip(c, s, 540, y0 + k * 120, teks(it), clamp(a), WHITE, 44, 800, 92, 0.42)
    if not items:
        return
    lab = teks(items[-1]).upper()
    st = times[-1]
    u = prog(t, st, 0.28)
    if u <= 0:
        return
    sc = lerp(2.6, 1.0, u * u * u)
    goyang = 10 * math.sin((t - st) * 60) * clamp(1 - (t - st - 0.28) / 0.3) if t - st > 0.28 else 0
    size = fit(lab, 66, 760, 900)
    w, h = text_width(lab, size, 900) + 90, 150
    y = y0 + (len(items) - 1) * 120 + 140
    c.save()
    c.translate(540 + goyang, y)
    c.rotate(-8)
    c.scale(sc, sc)
    a = clamp(u * 1.4)
    r = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
    c.drawRRect(skia.RRect.MakeRectXY(r, 22, 22), fillp(WHITE, 0.88 * a))
    c.drawRRect(skia.RRect.MakeRectXY(r, 22, 22), stroke_paint(CORAL, a, 10))
    r2 = skia.Rect.MakeXYWH(-w / 2 + 16, -h / 2 + 16, w - 32, h - 32)
    c.drawRRect(skia.RRect.MakeRectXY(r2, 14, 14), stroke_paint(CORAL, 0.8 * a, 3))
    draw_text(c, lab, 0, size * 0.36, size, 900, CORAL, a)
    c.restore()
    if u >= 1:  # ink specks when it lands
        b = prog(t, st + 0.28, 0.5)
        for j in range(10):
            ang = j * 0.63 + 0.4
            d = 140 + 160 * ease_out_cubic(b)
            c.drawCircle(540 + d * math.cos(ang) * 1.6, y + d * math.sin(ang) * 0.6, 9 * (1 - b), fillp(CORAL, 1 - b))


def _pop(c, s, t, items, times, y0):
    for k, (it, st) in enumerate(zip(items, times)):
        a = ease_out_back(prog(t, st, 0.5), 1.6)
        chip(c, s, 540, y0 + k * 125, teks(it), clamp(a), KUNING if k == 0 else WHITE, 44, 800, 96, 0.42)


def _tunjuk(c, s, t, items, times, fr, titik):
    for k, (it, st) in enumerate(zip(items, times)):
        P = hidup.ke_layar(fr, titik[k])
        px, py = min(max(P[0], 60), 1020), min(max(P[1], 520), 1640)
        a = clamp(prog(t, st, 0.4))
        if a <= 0.002:
            continue
        for j in range(2):
            ph = (t * 0.9 + j / 2) % 1
            c.drawCircle(px, py, 16 + ph * 60, stroke_paint(KUNING, (1 - ph) * 0.9 * a, 4))
        c.drawCircle(px, py, 13 * a, fillp(KUNING, a))
        c.drawCircle(px, py, 13 * a, stroke_paint(WHITE, a, 4))
        cy = py - 230 if py > 900 else py + 140
        cx = min(max(px + (-120 if px > 540 else 120), 240), 840)
        g = ease_out_cubic(prog(t, st + 0.05, 0.35))
        ex, ey = lerp(px, cx, g), lerp(py, cy + 46, g)
        c.drawLine(px, py, ex, ey, stroke_paint(WHITE, 0.9 * a, 5))
        chip(c, s, cx, cy, teks(it), clamp(ease_out_back(prog(t, st + 0.2, 0.45), 1.6)),
             KUNING if k == len(items) - 1 else WHITE, 44, 800, 92, 0.42)


def item_teks(c, s, t, items, times, gaya, y0, fr=None, titik=None):
    """The scene's labels in its own animation style (each scene of a video gets a different one)."""
    if not items:
        return
    if gaya == "tunjuk" and fr and titik and all(titik[k] for k in range(len(items))):
        return _tunjuk(c, s, t, items, times, fr, titik)
    {"kartu": _kartu, "ketik": _ketik, "sorot": _sorot, "lencana": _lencana, "stempel": _stempel}.get(
        gaya, _pop)(c, s, t, items, times, y0)


def bicara(R, i, t):
    """Is the narrator speaking at scene-local time t (between words of a sentence)?"""
    wt = R.sc[i]["wt"]
    lt = t - PRE
    if not wt or lt < 0 or lt > R.sc[i]["durasi"]:
        return False
    for k in range(len(wt) - 1):
        if wt[k] <= lt < wt[k + 1]:
            return (wt[k + 1] - wt[k]) < 0.7 or lt - wt[k] < 0.45
    return lt - wt[-1] < 0.45


def pose_diki(sc, default):
    p = (sc.get("pose") or default or "diam").lower().replace(" ", "_")
    return p


# ------------------------------------------------------------------ templates
def t_pembuka(R, i, c, s, t, T, D):
    sc = R.sc[i]
    words = R.words[i]
    latar(c, s, t, D, sc, reveal=prog(t, 0.0, 1.8))
    vignette(c, 0.6, 0.45)
    besar = (sc.get("teks_besar") or "").upper().split("\n")
    besar = [b.strip() for b in besar if b.strip()]
    if len(besar) == 1 and text_width(besar[0], 150, 900) > 960 and " " in besar[0]:
        ws = besar[0].split()
        h = math.ceil(len(ws) / 2)
        besar = [" ".join(ws[:h]), " ".join(ws[h:])]
    y = 340
    for k, b in enumerate(besar[:2]):
        size = fit(b, 160 if k == 0 else 140, 980, 900)
        kinetic_chars(c, b, 540, y, size, t, T(k) - 0.15, weight=900, stagger=min(0.05, 0.5 / max(1, len(b))),
                      color=WHITE if k == 0 else AMBER)
        y += size * 1.0 + 10
    if sc.get("teks_kecil"):
        kk = kata_ke(words, sc["teks_kecil"].split()[0], 2) or min(len(words) - 1, 4)
        lines = wrap(sc["teks_kecil"], 60, 960, 800, "Inter Display")
        for k, ln in enumerate(lines[:2]):
            kinetic_words(c, ln, 540, y + 40 + k * 70, 60, t, T(kk) - 0.2 + k * 0.12, weight=800,
                          highlight=[w for w in ln.split() if w.endswith("?")], hl_color=KUNING)
    kejut = kata_ke(words, sc.get("kata_kejut"), 0)
    tk = T(kejut if kejut is not None else max(1, len(words) // 3)) - 0.05
    kaget = t >= tk
    p = pose_diki(sc, "terkejut") if kaget else "diam"
    hero(c, diki(p, t, bicara(R, i, t) and not kaget), 840, 1715, 500, alpha=prog(t, 0.4, 0.4),
         pop=tk if kaget else None, t=t)


def t_gambar(R, i, c, s, t, T, D):
    sc = R.sc[i]
    fr = None
    if sc.get("gambar"):
        fr = hidup.gambar(c, sc, t, D)
        partikel(c, t, "gambar", i)
    else:  # no picture sent: the closest library background, sharp and moving, never a blank
        latar(c, s, t, D, sc)
        tint(c, NAVY_, 0.10)
    vignette(c, 0.65, 0.5)
    judul(c, s, t, T, sc.get("judul_layar"), 300)
    items = (sc.get("label") or [])[:3]
    times = waktu_item(R, i, items, 0.25, 0.8)
    item_teks(c, s, t, items, times, sc.get("_gaya") or "kartu", 980, fr, sc.get("_titik_label"))
    hero(c, diki(pose_diki(sc, "menjelaskan"), t, bicara(R, i, t)), 850, 1715, 380, alpha=prog(t, 0.3, 0.4),
         pop=(times[0] + 0.2) if times else None, t=t)


# map pin look, see seni.pin_gaya (kilap | lencana | suar). ojan 22 Des picked lencana and suar: each video uses one
# of the two, chosen from its title so a re-render keeps the same pin. FM_PIN overrides it for preview stills.
PIN_PILIHAN = ("lencana", "suar")


def gaya_pin(R):
    import zlib
    return os.environ.get("FM_PIN") or PIN_PILIHAN[zlib.crc32(str(R.d.get("judul", "")).encode()) % len(PIN_PILIHAN)]


def t_peta(R, i, c, s, t, T, D):
    sc = R.sc[i]
    cover(c, img("peta.jpg", 18), zoom=1.0, focus=(1400, 800))
    tint(c, NAVY_, 0.35)
    vignette(c, 0.45, 0.4)
    judul(c, s, t, T, sc.get("judul_layar"), 300)
    titik = [p for p in (sc.get("titik") or []) if isinstance(p, dict) and _num(p.get("lon")) and _num(p.get("lat"))][:4]
    a = ease_out_cubic(prog(t, 0.0, 0.6))
    rect = skia.Rect.MakeLTRB(50, 470, 1030, 1340)
    panel(c, s, rect, a, 44, 0.05)
    if a <= 0:
        return
    # the real map (Natural Earth, fullmotion/peta_asli.py; ojan 22 Des), drawn once per scene a little larger than the
    # panel so it can push in slowly
    MW, MH = 1078, 957
    if "_peta" not in sc:
        lonlat = [(float(p["lon"]), float(p["lat"])) for p in titik]
        dekat = min((math.hypot(a[0] - b[0], a[1] - b[1]) for k, a in enumerate(lonlat) for b in lonlat[k + 1:]), default=99)
        pm = peta_asli.Peta(titik, MW, MH, zoom_dekat=dekat < 2.5)
        kotak = []
        for lo, la in lonlat:
            x, y = pm.px(lo, la)
            kotak += [(x - 60, y - 150, x + 60, y + 20), (x - 170, y + 15, x + 170, y + 110)]
        pm.selesai(kotak)
        sc["_peta"] = pm
    pm = sc["_peta"]
    scl = 1.0 + 0.07 * ease_in_out_sine(prog(t, 0, D))

    def S(mx, my):
        return 540 + (mx - MW / 2) * scl, 905 + (my - MH / 2) * scl
    c.save()
    rr = skia.RRect.MakeRectXY(rect, 44, 44)
    c.clipRRect(rr, True)
    im = pm.gambar
    p = skia.Paint(AntiAlias=True)
    p.setAlphaf(a)
    x0, y0 = S(0, 0)
    c.drawImageRect(im, skia.Rect.MakeXYWH(x0, y0, MW * scl, MH * scl),
                    skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), p)
    c.drawRRect(rr, fillp(NAVY_, 0.06 * a))
    c.restore()
    times = waktu_item(R, i, titik, 0.15, 0.7)
    xy = [S(*pm.px(float(q["lon"]), float(q["lat"]))) for q in titik]
    xy = [(min(max(x, 90), 990), min(max(y, 560), 1300)) for x, y in xy]
    tempat = letak_label(xy, [str(pt.get("nama", ""))[:28] for pt in titik])
    for pt, st, (x, y), (lx, ly) in zip(titik, times, xy, tempat):
        ha = ease_out_back(prog(t, st, 0.5), 2)
        if ha <= 0:
            continue
        if abs(lx - x) > 60:  # a label moved aside points back at its pin
            c.drawLine(x, y - 46, lx + (-1 if lx > x else 1) * 40, ly + 32, stroke_paint(WHITE, 0.7 * clamp(ha), 3))
        pin_gaya(c, x, y, clamp(ha), t, gaya_pin(R))
        chip(c, s, lx, ly, str(pt.get("nama", ""))[:28], clamp(ha), WHITE, 32, 800, 64, 0.5)
    hero(c, diki("menjelaskan", t, bicara(R, i, t)), 190, 1700, 330, alpha=prog(t, 0.3, 0.4), t=t)


def letak_label(xy, nama, h=64):
    """Where each map label goes (centre x, top y): under its pin if there is room, else above it, else beside it,
    never over another pin or label (ojan 17 Des: the Bali and Lombok labels were stacked on each other)."""
    pins = [(x - 46, y - 140, x + 46, y + 8) for x, y in xy]
    dipakai, out = [], []

    def kena(r):
        return any(r[0] < q[2] + 10 and q[0] < r[2] + 10 and r[1] < q[3] + 8 and q[1] < r[3] + 8 for q in dipakai)
    for k, ((x, y), n) in enumerate(zip(xy, nama)):
        w = text_width(n, fit(n, 32, 940, 800, "Inter"), 800, "Inter") + 76
        calon = [(x, y + 26), (x, y - 160 - h), (x - w / 2 - 50, y - 46 - h / 2), (x + w / 2 + 50, y - 46 - h / 2),
                 (x, y + 26 + h + 16), (x, y - 132 - 2 * h)]
        if y >= 1200:  # near the panel's foot: above first
            calon[0], calon[1] = calon[1], calon[0]
        pilihan = None
        for cx, ly in calon:
            cx = min(max(cx, 60 + w / 2), 1020 - w / 2)
            r = (cx - w / 2, ly, cx + w / 2, ly + h)
            lain = [q for j, q in enumerate(pins) if j != k]
            if 480 <= ly and ly + h <= 1330 and not kena(r) and not any(
                    r[0] < q[2] and q[0] < r[2] and r[1] < q[3] and q[1] < r[3] for q in lain):
                pilihan = (cx, ly, r)
                break
        if pilihan is None:
            cx = min(max(x, 60 + w / 2), 1020 - w / 2)
            pilihan = (cx, calon[0][1], (cx - w / 2, calon[0][1], cx + w / 2, calon[0][1] + h))
        dipakai.append(pilihan[2])
        out.append((pilihan[0], pilihan[1]))
    return out


def _num(v):
    try:
        float(v)
        return True
    except (TypeError, ValueError):
        return False


def _angka(s):
    """'14' -> (14, 0, ''), '1.757' -> (1757, 0), '9,2' -> (9.2, 1), '±30' -> (30, 0, '±'). None if not a number."""
    m = re.fullmatch(r"\s*([^\d]*)([\d.]+(?:,\d+)?)\s*(.*)", str(s or ""))
    if not m:
        return None
    pre, num, post = m.groups()
    dec = 0
    if "," in num:
        a, b = num.split(",")
        dec = len(b)
        val = float(a.replace(".", "") + "." + b)
    else:
        val = float(num.replace(".", ""))
    return val, dec, pre.strip(), post.strip()


def t_angka(R, i, c, s, t, T, D):
    sc = R.sc[i]
    words = R.words[i]
    latar(c, s, t, D, sc)
    tint(c, NAVY_, 0.18)
    vignette(c, 0.5, 0.45)
    judul(c, s, t, T, sc.get("judul_layar"), 300)
    ka = kata_ke(words, sc.get("kata") or re.sub(r"[^\d]", "", str(sc.get("angka", ""))) or sc.get("angka"), 0)
    st = T(ka if ka is not None else 1) - 0.4
    if re.search(r"pesawat|\bjet\b", sc.get("narasi", "").lower()):
        pesawat(c, t, D)
    hero(c, diki(pose_diki(sc, "jempol"), t, bicara(R, i, t)), 860, 1715, 400, alpha=prog(t, 0.3, 0.4),
         pop=st + 1.3, t=t)
    b = ease_out_cubic(prog(t, 0.35, 0.5))  # the card is there from the start; the count lands on the number
    cnt0, cnt_len = 0.6, max(0.9, st + 0.9 - 0.6)
    if b <= 0:
        return
    r = skia.Rect.MakeLTRB(90, 640, 990, 1220)
    panel(c, s, r, b, 48, 0.35)
    ket = wrap(str(sc.get("keterangan") or ""), 44, 780, 600)[:2]
    for k, ln in enumerate(ket):
        draw_text(c, ln, 540, 730 + k * 56, 44, 600, WHITE, b, family="Inter")
    parsed = _angka(sc.get("angka"))
    if parsed:
        val, dec, pre, post = parsed
        e = ease_out_cubic(prog(t, cnt0, cnt_len))
        shown = mg_core.fmt_id(val * e, dec)
        txt = f"{pre}{shown}{post}"
        final = f"{pre}{mg_core.fmt_id(val, dec)}{post}"
    else:
        txt = final = str(sc.get("angka") or "")
    size = fit(final, 230, 820, 900)
    yb = 1000 if len(ket) < 2 else 1030
    eb = ease_out_cubic(prog(t, cnt0, cnt_len))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(200, 1170, 880, 1184), 7, 7), fillp(WHITE, 0.15 * b))
    if eb > 0.01:
        bp = skia.Paint(AntiAlias=True)
        bp.setShader(skia.GradientShader.MakeLinear([skia.Point(200, 0), skia.Point(880, 0)],
                                                    [rgba(KUNING), rgba(AMBER)]))
        bp.setAlphaf(b)
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(200, 1170, 200 + 680 * eb, 1184), 7, 7), bp)
        c.drawCircle(200 + 680 * eb, 1177, 12, fillp(WHITE, b))
    draw_text(c, txt, 540, yb, size, 900, AMBER, b)
    sat = str(sc.get("satuan") or "")
    if sat:
        draw_text(c, sat, 540, yb + 110, fit(sat, 64, 800, 800, "Inter"), 800, WHITE, b * prog(t, st + 0.9, 0.4),
                  family="Inter")


def t_langkah(R, i, c, s, t, T, D):
    sc = R.sc[i]
    latar(c, s, t, D, sc)
    tint(c, NAVY_, 0.16)
    vignette(c, 0.5, 0.45)
    judul(c, s, t, T, sc.get("judul_layar"), 290)
    items = (sc.get("langkah") or [])[:4]
    times = waktu_item(R, i, items, 0.12, 0.75)
    y0 = 470 if len(items) == 4 else 520
    right = 660 if sc.get("_rute") else 1010  # leave the hill route visible on the right
    for k, (it, st) in enumerate(zip(items, times)):
        a = ease_out_cubic(prog(t, st, 0.45))
        if a <= 0:
            continue
        y = y0 + k * 185
        dx = (1 - a) * 80
        r = skia.Rect.MakeLTRB(60 + dx, y, right + dx, y + 150)
        panel(c, s, r, a, 40, 0.32)
        c.drawCircle(140 + dx, y + 75, 46 * a, fillp(KUNING if k == len(items) - 1 else ICE, a))
        draw_text(c, str(k + 1), 140 + dx, y + 75 + 22, 60, 900, NAVY, a)
        lines = wrap(teks(it), 48, right - 250, 800)
        size = 48 if len(lines) == 1 else 40
        lines = wrap(teks(it), size, right - 250, 800)[:2]
        for j, ln in enumerate(lines):
            yy = y + 75 + size * 0.36 + (j - (len(lines) - 1) / 2) * size * 1.15
            draw_text(c, ln, 212 + dx, yy, size, 800, WHITE, a, align="left", family="Inter")
    last = times[-1] if times else T(0)
    hero(c, diki(pose_diki(sc, "menjelaskan"), t, bicara(R, i, t)), 860, 1715, 380, alpha=prog(t, 0.3, 0.4),
         pop=last + 0.4, t=t)


def _nilai_angka(s):
    m = re.search(r"\d[\d.,]*", s or "")
    if not m:
        return None
    raw = m.group(0)
    v = float(raw.replace(".", "").replace(",", ".")) if re.fullmatch(r"\d{1,3}(\.\d{3})+", raw) else (float(raw.replace(",", ".")) if _num(raw.replace(",", ".")) else None)
    return (v, raw, s[:m.start()], s[m.end():]) if v is not None else None


def _hitung(nilai, u):
    """The value text counting up to its full number (1.500 km keeps its thousands dot)."""
    n = _nilai_angka(nilai)
    if not n or u >= 1:
        return nilai
    v, raw, pre, post = n
    x = int(round(v * u))
    txt = f"{x:,}".replace(",", ".") if "." in raw and v >= 1000 else str(x)
    return pre + txt + post


def banding_peta(R, i, c, s, t, T, D, fr, ttk):
    """Comparison on the scene's own map picture: a line grows from the subject to each place, with the distance
    counting up along it (ojan, 15 Dec: scene 2 looked empty)."""
    sc = R.sc[i]
    sisi = [sc.get("kiri") or {}, sc.get("kanan") or {}]
    times = waktu_item(R, i, [{"kata": x.get("kata")} for x in sisi], 0.15, 0.55)
    # a line said near the scene's end still finishes before the next scene comes in (ojan, 15 Dec)
    times = [min(st, D - 1.1 - 0.9) for st in times]
    P = hidup.ke_layar(fr, ttk["pusat"])
    for k, (d, st, key) in enumerate(zip(sisi, times, ("kiri", "kanan"))):
        if not ttk.get(key):
            continue
        Q = hidup.ke_layar(fr, ttk[key])
        u = ease_in_out_cubic(prog(t, st, 1.1))
        if u <= 0:
            continue
        col = AMBER if k == 0 else ICE
        path = skia.Path()
        path.moveTo(*P)
        mx, my = (P[0] + Q[0]) / 2 + (90 if k == 0 else -90), (P[1] + Q[1]) / 2
        path.quadTo(mx, my, *Q)
        meas = skia.PathMeasure(path, False)
        L = meas.getLength()
        seg = skia.Path()
        meas.getSegment(0, L * u, seg, True)
        glow = stroke_paint(col, 0.35, 18)
        c.drawPath(seg, glow)
        sp = stroke_paint(WHITE, 0.95, 7)
        sp.setPathEffect(skia.DashPathEffect.Make([26, 16], -t * 80))
        c.drawPath(seg, sp)
        pos, _ = meas.getPosTan(L * u)
        c.drawCircle(pos.x(), pos.y(), 14, fillp(col, 1.0))
        c.drawCircle(pos.x(), pos.y(), 14, stroke_paint(WHITE, 1.0, 4))
        if u >= 1:
            for j in range(2):
                ph = (t * 0.8 + j / 2) % 1
                c.drawCircle(Q[0], Q[1], 18 + ph * 70, stroke_paint(col, (1 - ph) * 0.8, 4))
        ma, _ = meas.getPosTan(L * 0.5)
        lab = re.sub(r"^(jarak|selisih)\s+", "", str(d.get("label") or ""), flags=re.I)
        a = clamp(prog(t, st + 0.2, 0.4))
        vx = min(max(ma.x() + (150 if k == 0 else -150), 230), 850)  # beside the line, not on it
        vy = min(max(ma.y() - 50, 450), 1450)
        chip(c, s, vx, vy, _hitung(str(d.get("nilai") or ""), prog(t, st, 1.1)), a, col, 56, 900, 100, 0.5)
        if lab:
            chip(c, s, vx, vy + 108, lab, a, WHITE, 34, 800, 66, 0.45)
    hero(c, diki(pose_diki(sc, "berpikir"), t, bicara(R, i, t)), 860, 1715, 360, alpha=prog(t, 0.3, 0.4), t=t)


def t_banding(R, i, c, s, t, T, D):
    sc = R.sc[i]
    latar(c, s, t, D, sc)
    ttk = sc.get("_titik") or {}
    if sc.get("_fr") and sc.get("gambar") and ttk.get("pusat") and (ttk.get("kiri") or ttk.get("kanan")):
        vignette(c, 0.5, 0.35)
        sisi = [sc.get("kiri") or {}, sc.get("kanan") or {}]
        t0 = waktu_item(R, i, [{"kata": x.get("kata")} for x in sisi], 0.15, 0.55)[0]
        judul(c, s, t, T, sc.get("judul_layar"), 290, out_t=t0 - 0.1)  # the map's top is the line's end
        banding_peta(R, i, c, s, t, T, D, sc["_fr"], ttk)
        return
    tint(c, NAVY_, 0.16)
    vignette(c, 0.5, 0.45)
    judul(c, s, t, T, sc.get("judul_layar"), 290)
    sisi = [sc.get("kiri") or {}, sc.get("kanan") or {}]
    times = waktu_item(R, i, [{"kata": x.get("kata")} for x in sisi], 0.15, 0.55)
    for k, (d, st) in enumerate(zip(sisi, times)):
        a = ease_out_back(prog(t, st, 0.55), 1.4)
        if a <= 0:
            continue
        x0 = 70 if k == 0 else 560
        r = skia.Rect.MakeLTRB(x0, 560, x0 + 450, 1180)
        panel(c, s, r, clamp(a), 44, 0.34)
        lab = wrap(str(d.get("label") or ""), 44, 380, 700)[:3]
        for j, ln in enumerate(lab):
            draw_text(c, ln, x0 + 225, 660 + j * 54, 44, 700, WHITE, clamp(a), family="Inter")
        nil = str(d.get("nilai") or "")
        nl = wrap(nil, 84, 400, 900, "Inter Display")[:2]
        for j, ln in enumerate(nl):
            draw_text(c, ln, x0 + 225, 960 + j * 92 - (len(nl) - 1) * 46, fit(ln, 84, 400, 900), 900,
                      AMBER if k == 0 else ICE, clamp(a))
    if len(times) > 1:
        alur(c, [((300, 1215), (780, 1215))], t, [times[1] + 0.4], KUNING)
    va = ease_out_back(prog(t, times[1] - 0.1 if len(times) > 1 else 1, 0.5), 2)
    if va > 0:
        c.drawCircle(540, 870, 58 * va, fillp(CORAL, clamp(va)))
        c.drawCircle(540, 870, 58 * va, stroke_paint(WHITE, clamp(va), 5))
        draw_text(c, "VS", 540, 870 + 20, 54 * clamp(va), 900, WHITE, clamp(va))
    hero(c, diki(pose_diki(sc, "berpikir"), t, bicara(R, i, t)), 540, 1715, 380, alpha=prog(t, 0.3, 0.4), t=t)


def t_diki(R, i, c, s, t, T, D):
    sc = R.sc[i]
    latar(c, s, t, D, sc)
    vignette(c, 0.6, 0.45)
    judul(c, s, t, T, sc.get("judul_layar"), 290)
    items = (sc.get("pesan") or [])[:3]
    times = waktu_item(R, i, items, 0.2, 0.75)
    y0 = 420 if sc.get("judul_layar") else 330
    item_teks(c, s, t, items, times, sc.get("_gaya") or "pop", y0, sc.get("_fr"), sc.get("_titik_label"))
    p = pose_diki(sc, "menjelaskan")
    hero(c, diki(p, t, bicara(R, i, t)), 640, 1700, 720, alpha=prog(t, 0.3, 0.4), pop=0.3, t=t)


def hati(c, x, y, r, a, color=CORAL):
    p = skia.Path()
    p.moveTo(x, y + r * 0.9)
    p.cubicTo(x - r * 1.6, y - r * 0.2, x - r * 0.7, y - r * 1.3, x, y - r * 0.45)
    p.cubicTo(x + r * 0.7, y - r * 1.3, x + r * 1.6, y - r * 0.2, x, y + r * 0.9)
    c.drawPath(p, fillp(color, a))
    c.drawPath(p, stroke_paint(WHITE, a, 3))


def kilau(c, x, y, r, a, color=WHITE):
    pts = []
    for k in range(8):
        rr = r if k % 2 == 0 else r * 0.28
        ang = k / 8 * math.tau - math.pi / 2
        pts.append((x + rr * math.cos(ang), y + rr * math.sin(ang)))
    c.drawPath(poly_path(pts, True), fillp(color, a))


def sinar(c, x, y, t, a):
    """Slowly turning light rays behind the logo."""
    c.save()
    c.translate(x, y)
    c.rotate(t * 12)
    for k in range(12):
        ang = k / 12 * math.tau
        p = skia.Paint(AntiAlias=True)
        p.setShader(skia.GradientShader.MakeRadial(skia.Point(0, 0), 700, [rgba("#fff4c2", 0.35 * a),
                                                                          rgba("#fff4c2", 0.0)]))
        c.drawPath(poly_path([(0, 0), (700 * math.cos(ang - 0.09), 700 * math.sin(ang - 0.09)),
                              (700 * math.cos(ang + 0.09), 700 * math.sin(ang + 0.09))], True), p)
    c.restore()


# Closing logo style: "blob" (liquid bubble), "3d" (extruded wordmark), "lencana" (round badge), "neon".
# "gemini" = ojan's Gemini clip (assets/full-motion/penutup_gemini.mp4) with our own text over its flawed text.
GAYA_LOGO = os.environ.get("FM_LOGO", "gemini" if (ada_bumper() or ada_bumper2()) else "blob")


def bumper_bicara():
    """ojan's talking closing clip is in use: Diki says the follow call in it, so the narration leaves it out."""
    return GAYA_LOGO == "gemini" and ada_bumper2()


def logo_penutup(c, t, tc, lp, a3, gaya=None):
    gaya = gaya or GAYA_LOGO
    if gaya == "blob":
        balls = []
        for k in range(5):
            ang = k / 5 * math.tau + t * 0.9
            balls.append((540 + 150 * math.cos(ang) * lp, 640 + 70 * math.sin(ang) * lp, 95 * clamp(lp)))
        draw_liquid(c, balls, alpha=a3, glow=0.5)
        draw_text(c, "TAU DIKIT", 540, 680, 110 * clamp(lp), 900, NAVY, a3)
        return
    if a3 <= 0.002 or lp <= 0.01:
        return
    c.save()
    c.translate(540, 650)
    c.scale(lp, lp)
    c.translate(-540, -650)
    if gaya == "3d":
        c.rotate(-4, 540, 650)
        lines = [("TAU", 590, 150), ("DIKIT", 770, 200)]
        for s_, y, sz in lines:  # soft drop shadow
            draw_text(c, s_, 560, y + 40, sz, 900, NAVY, 0.55 * a3, blur=18)
        for s_, y, sz in lines:  # extruded depth, dark blue
            for k in range(22, 0, -1):
                draw_text(c, s_, 540 + k * 0.7, y + k, sz, 900, ICE_DEEP if k < 18 else NAVY, a3, stroke=18)
                draw_text(c, s_, 540 + k * 0.7, y + k, sz, 900, ICE_DEEP if k < 18 else NAVY, a3)
        for s_, y, sz in lines:  # outline
            draw_text(c, s_, 540, y, sz, 900, WHITE, a3, stroke=18)
        shine = (t - tc) % 3.0 / 3.0
        for s_, y, sz in lines:
            if s_ == "DIKIT":
                cols = [rgba("#fff6cf"), rgba(KUNING), rgba("#ffb43d")]
            else:
                cols = [rgba(WHITE), rgba(ICE_LIGHT), rgba(ICE)]
            sh = skia.GradientShader.MakeLinear([skia.Point(0, y - sz * 0.75), skia.Point(0, y)],
                                                cols, [0.0, 0.4, 1.0])
            draw_text(c, s_, 540, y, sz, 900, WHITE, a3, shader=sh)
            # a sweep of light running across the letters
            gx = -300 + 1700 * shine
            hl = skia.GradientShader.MakeLinear([skia.Point(gx - 50, 0), skia.Point(gx + 50, 0)],
                                                [rgba(WHITE, 0.0), rgba(WHITE, 0.5), rgba(WHITE, 0.0)])
            ts, mg_core.TEXT_SHADOW = mg_core.TEXT_SHADOW, 0.0  # no second shadow over the face
            draw_text(c, s_, 540, y, sz, 900, WHITE, a3, shader=hl)
            mg_core.TEXT_SHADOW = ts
        ab = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(700, 790, 880, 856), 33, 33)
        c.drawRRect(ab, fillp(CORAL, a3))
        c.drawRRect(ab, stroke_paint(WHITE, a3, 6))
        draw_text(c, "AJA", 790, 841, 48, 900, WHITE, a3)
    elif gaya == "lencana":
        cx, cy, R0 = 540, 610, 235
        c.save()
        c.rotate(t * 20, cx, cy)
        for k in range(24):  # scalloped yellow edge, slowly turning
            ang = k / 24 * math.tau
            c.drawCircle(cx + R0 * math.cos(ang), cy + R0 * math.sin(ang), 38, fillp(KUNING, a3))
        c.restore()
        c.drawCircle(cx, cy, R0, fillp(KUNING, a3))
        rg = skia.Paint(AntiAlias=True)
        rg.setShader(skia.GradientShader.MakeRadial(skia.Point(cx - 60, cy - 80), R0,
                                                    [rgba(ICE_MID), rgba(ICE_DEEP), rgba(NAVY)], [0.0, 0.6, 1.0]))
        c.drawCircle(cx, cy, R0 - 22, rg)
        dash = skia.Paint(AntiAlias=True, Color=rgba(WHITE, 0.7 * a3), Style=skia.Paint.kStroke_Style,
                          StrokeWidth=5)
        dash.setPathEffect(skia.DashPathEffect.Make([18, 14], (t * 40) % 32))
        c.drawCircle(cx, cy, R0 - 44, dash)
        draw_text(c, "TAU", cx, cy - 20, 120, 900, WHITE, a3)
        draw_text(c, "DIKIT", cx, cy + 105, 140, 900, KUNING, a3)
        # ribbon across the bottom
        rb = [(cx - 300, cy + 150), (cx + 300, cy + 150), (cx + 270, cy + 195), (cx + 300, cy + 240),
              (cx - 300, cy + 240), (cx - 270, cy + 195)]
        c.drawPath(poly_path([(x, y + 10) for x, y in rb], True), fillp(NAVY, 0.5 * a3))
        c.drawPath(poly_path(rb, True), fillp(CORAL, a3))
        draw_text(c, "AJA", cx, cy + 215, 64, 900, WHITE, a3, tracking=0.25)
        for k, (dx, dy) in enumerate([(-170, -150), (170, -150)]):
            tw = 0.6 + 0.4 * math.sin(t * 4 + k)
            kilau(c, cx + dx, cy + dy, 22 * tw, a3, KUNING)
    elif gaya == "neon":
        flick = 1.0 if (t - tc) > 0.9 or int((t - tc) * 14) % 3 else 0.35  # tubes flicker on
        pulse = 0.85 + 0.15 * math.sin(t * 5)
        rr = skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(170, 460, 910, 850), 60, 60)
        bg = skia.Paint(AntiAlias=True, Color=rgba(NAVY, 0.55 * a3))
        c.drawRRect(rr, bg)
        for w_, al in [(34, 0.25), (16, 0.45), (5, 1.0)]:
            p = skia.Paint(AntiAlias=True, Color=rgba(CORAL if w_ == 5 else "#ff9a8a", al * a3 * flick * pulse),
                           Style=skia.Paint.kStroke_Style, StrokeWidth=w_)
            if w_ > 5:
                p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, w_ * 0.8))
            c.drawRRect(rr, p)
        for s_, y, sz, col in [("TAU", 620, 150, ICE), ("DIKIT", 800, 170, KUNING)]:
            for bl, al in [(40, 0.55), (18, 0.8), (6, 0.9)]:
                draw_text(c, s_, 540, y, sz, 900, col, al * a3 * flick * pulse, blur=bl)
            draw_text(c, s_, 540, y, sz, 900, col, a3 * flick, stroke=14)
            draw_text(c, s_, 540, y, sz, 900, "#fffdf2", a3 * (0.55 + 0.45 * flick))
    c.restore()


def tombol_follow(c, s, x, y, t, start, a, w0=400, h0=104):
    """A Follow button that gets tapped again and again, with hearts floating up from it."""
    if a <= 0.002:
        return
    per = 1.6
    k = ((t - start) % per) / per if t > start else 0.0
    press = math.sin(min(1.0, k / 0.18) * math.pi) if t > start else 0.0
    sc = 1.0 - 0.08 * press + 0.05 * math.sin(t * 3) * (1 - press)
    w, h = w0 * sc * a, h0 * sc * a
    k0 = h0 / 104.0
    r = skia.Rect.MakeLTRB(x - w / 2, y - h / 2, x + w / 2, y + h / 2)
    glow = fillp(CORAL, 0.45 * a)
    glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 22))
    c.drawRRect(skia.RRect.MakeRectXY(r, h / 2, h / 2), glow)
    bp = skia.Paint(AntiAlias=True)
    bp.setShader(skia.GradientShader.MakeLinear([skia.Point(0, r.top()), skia.Point(0, r.bottom())],
                                                [rgba("#ff9a8a"), rgba(CORAL)]))
    bp.setAlphaf(a)
    c.drawRRect(skia.RRect.MakeRectXY(r, h / 2, h / 2), bp)
    c.drawRRect(skia.RRect.MakeRectXY(r, h / 2, h / 2), stroke_paint(WHITE, a, 4))
    px = x - 108 * sc * k0
    c.drawLine(px - 18 * sc * k0, y, px + 18 * sc * k0, y, stroke_paint(WHITE, a, 8 * k0))
    c.drawLine(px, y - 18 * sc * k0, px, y + 18 * sc * k0, stroke_paint(WHITE, a, 8 * k0))
    draw_text(c, "Follow", x + 26 * sc * k0, y + 19 * sc * k0, 54 * sc * k0, 900, WHITE, a, family="Inter")
    if t > start:  # the tap: a finger-press ripple
        c.drawCircle(x + 120, y + 20, 20 + 90 * k, stroke_paint(WHITE, (1 - k) * 0.9 * a, 5))
        c.drawCircle(x + 120, y + 20, 22 * (1 - 0.3 * press), fillp(WHITE, 0.55 * a * (1 - k)))


def hati_naik(c, x, y, t, start, a):
    """Hearts rising from the Follow button (drawn before the glass card, so they pass behind it)."""
    if a <= 0.002 or t <= start:
        return
    for j in range(7):
        u = ((t - start) * 0.55 + j / 7) % 1
        hx = x - 150 + j * 52 + 26 * math.sin(t * 2 + j)
        hy = y - 70 - u * 560
        hati(c, hx, hy, 18 + 8 * (j % 3), a * math.sin(u * math.pi) * 0.95, CORAL if j % 2 else "#ff5d8f")


def t_penutup(R, i, c, s, t, T, D):
    sc = R.sc[i]
    words = R.words[i]
    if bumper_bicara():
        tc = PRE + sc["durasi"] + POST
        a3 = ease_out_cubic(prog(t, tc - 0.1, 0.35))
    else:
        kf = kata_ke(words, "Follow", 0)
        tc = T(kf) - 0.3 if kf is not None else T(0)
        a3 = ease_out_cubic(prog(t, tc, 0.6))
    if a3 < 1:
        c.saveLayerAlpha(None, int(255 * (1 - a3)))
        latar(c, s, t, D, sc)
        vignette(c, 0.6, 0.45)
        judul(c, s, t, T, sc.get("judul_layar"), 330, out_t=tc - 0.2)
        hero(c, diki(pose_diki(sc, "ide"), t, bicara(R, i, t)), 840, 1715, 480, alpha=prog(t, 0.3, 0.4), t=t)
        c.restore()
    if a3 <= 0.002:
        return
    if bumper_bicara():
        penutup_bicara(R, c, s, t, tc, a3)
        return
    if GAYA_LOGO == "gemini" and ada_bumper():
        penutup_bumper(R, c, s, t, tc, a3)
        return
    # the call to follow, on the lively city (sharp, with traffic) instead of a blurred picture
    c.saveLayerAlpha(None, int(255 * a3))
    kota(c, 1.0, 1.06 + 0.06 * prog(t, tc, max(D - tc, 0.5)), t=t)
    tint(c, NAVY_, 0.28)
    vignette(c, 0.55, 0.6)
    partikel(c, t, "kota", 9)
    c.restore()
    sinar(c, 540, 660, t, a3)
    lp = ease_out_back(prog(t, tc + 0.05, 0.6), 1.8)
    logo_penutup(c, t, tc, lp, a3)
    for k in range(7):  # sparkles around the logo
        ang = k / 7 * math.tau + 0.4
        tw = max(0.0, math.sin(t * 3 + k * 1.7))
        kilau(c, 540 + 330 * math.cos(ang), 650 + 200 * math.sin(ang), 14 + 16 * tw, a3 * tw,
              KUNING if k % 2 else WHITE)
    ba = ease_out_back(prog(t, tc + 0.8, 0.5), 1.8)
    hati_naik(c, 320, 1300, t, tc + 1.1, clamp(ba))
    ga = ease_out_cubic(prog(t, tc + 0.2, 0.6))
    panel(c, s, skia.Rect.MakeLTRB(110, 880, 970, 1180), ga, 46, 0.3)
    aj = R.d.get("ajakan") or "Follow Tau Dikit Aja biar makin tahu banyak hal!"
    m = re.match(r"(Follow Tau Dikit Aja)[,!.]?\s*(.*)", aj)
    l1, l2 = (m.group(1), m.group(2)) if m else (aj, "")
    kinetic_words(c, l1, 540, 995, 64, t, tc + 0.3, weight=900, highlight=["Tau", "Dikit", "Aja"], hl_color=KUNING)
    if l2:
        kinetic_words(c, l2, 540, 1090, fit(l2, 50, 800, 600, "Inter Display"), t, tc + 0.7, weight=600)
    tombol_follow(c, s, 320, 1300, t, tc + 1.1, ba)
    hop = abs(math.sin((t - tc) * 3.2)) * 46 if t > tc + 0.5 else 0
    hero(c, diki("sapa_tinggi", t, bicara(R, i, t)), 800, 1700 - hop, 600, alpha=a3, pop=tc + 0.4, t=t)
    fa = 0.9 * prog(t, tc + 1.0, 0.6)
    if fa > 0.002:
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(56, 1412, 620, 1512), 24, 24), fillp(NAVY_, 0.45 * fa))
    if R.d.get("sumber"):
        src = "Sumber: " + R.d["sumber"]
        draw_text(c, src, 80, 1450, fit(src, 28, 520, 600, "Inter"), 600, WHITE, fa, align="left", family="Inter")
    if R.d.get("ada_gambar_ai"):
        draw_text(c, "Ilustrasi: dibuat dengan AI (Gemini)", 80, 1494, 24, 600, WHITE, 0.85 * fa, align="left",
                  family="Inter")


_LILITA = {}


def lilita(size):
    """Lilita One (OFL, assets/fonts/lilita): a chunky rounded display face for the follow call."""
    if "tf" not in _LILITA:
        _LILITA["tf"] = skia.Typeface.MakeFromFile(str(mg_core.__file__).rsplit("/", 2)[0] +
                                                   "/assets/fonts/lilita/LilitaOne-Regular.ttf")
    f = skia.Font(_LILITA["tf"], size)
    f.setSubpixel(True)
    f.setEdging(skia.Font.Edging.kAntiAlias)
    return f


def teks_stiker(c, parts, x, y, size, t, start, stagger=0.09, outline=12, shade=CORAL):
    """Sticker-style lettering: each word pops in with a bounce, thick navy outline, coloured drop and a slight wobble.
    parts = [(word, fill colour or (top, bottom) gradient), ...]"""
    f = lilita(size)
    sp = f.measureText(" ")
    ws = [f.measureText(w) for w, _ in parts]
    cx = x - (sum(ws) + sp * (len(parts) - 1)) / 2
    for i, ((w, col), ww) in enumerate(zip(parts, ws)):
        p = ease_out_back(prog(t, start + i * stagger, 0.45), 2.2)
        a = prog(t, start + i * stagger, 0.2)
        if a > 0.002 and p > 0.01:
            mx = cx + ww / 2
            c.save()
            c.translate(mx, y - size * 0.35)
            c.rotate(2.2 * math.sin(t * 2.4 + i * 1.3))
            c.scale(p, p)
            c.translate(-mx, -(y - size * 0.35))
            sh = skia.Paint(AntiAlias=True, Color=rgba(shade, a))
            c.drawString(w, cx, y + size * 0.09, f, sh)
            st = skia.Paint(AntiAlias=True, Color=rgba(NAVY, a), Style=skia.Paint.kStroke_Style,
                            StrokeWidth=outline, StrokeJoin=skia.Paint.kRound_Join)
            c.drawString(w, cx, y + size * 0.09, f, st)
            c.drawString(w, cx, y, f, st)
            fp = skia.Paint(AntiAlias=True, Color=rgba(WHITE, a))
            if isinstance(col, tuple):
                fp.setShader(skia.GradientShader.MakeLinear([skia.Point(0, y - size * 0.72), skia.Point(0, y)],
                                                            [rgba(col[0]), rgba(col[1])]))
                fp.setAlphaf(clamp(a))
            else:
                fp.setColor(rgba(col, a))
            c.drawString(w, cx, y, f, fp)
            c.restore()
        cx += ww + sp


def tutup(c, s, rect, radius):
    """A frosted card that hides Gemini's card underneath."""
    glass(c, s, rect, radius, 1.0, blur=34, tint=0.10, shadow=False)
    c.drawRRect(skia.RRect.MakeRectXY(rect, radius, radius), fillp(NAVY, 0.62))


# Gemini's Diki talks the whole clip. Once our voice has stopped, his patch is frozen on a frame where he smiles
# with his mouth shut (4.0 s into the clip), so he no longer seems to speak.
BUMPER_DIAM = 4.0


def _diki_diam(c, a):
    """Draw the quiet Diki patch (bottom right) over the live clip, faded in by a, with soft left and top edges."""
    if a <= 0.002:
        return
    from .seni import BUMPER_MULAI
    im = bumper(BUMPER_DIAM - BUMPER_MULAI)
    c.saveLayerAlpha(None, int(255 * a))
    c.drawImageRect(im, skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear))
    for p0, p1 in (((360, 0), (470, 0)), ((0, 880), (0, 990))):
        m = skia.Paint(BlendMode=skia.BlendMode.kDstIn)
        m.setShader(skia.GradientShader.MakeLinear([skia.Point(*p0), skia.Point(*p1)],
                                                   [rgba(WHITE, 0.0), rgba(WHITE, 1.0)]))
        c.drawRect(skia.Rect.MakeWH(W, H), m)
    c.restore()


def baris_sumber(src, size, maxw, maks=3):
    """The sources line broken at its " · " marks (then at spaces) into at most `maks` lines that fit maxw,
    shrinking the text when they still don't: [(line, size), ...]."""
    while True:
        bagian = src.split(" · ")
        lines, cur = [], ""
        for k, b in enumerate(bagian):
            coba = (cur + " · " + b) if cur else b
            if text_width(coba, size, 600, "Inter") <= maxw:
                cur = coba
                continue
            if cur:
                lines.append(cur)
            cur = b
            while text_width(cur, size, 600, "Inter") > maxw and " " in cur:  # one long source: break at spaces
                kata = cur.split(" ")
                j = len(kata) - 1
                while j > 1 and text_width(" ".join(kata[:j]), size, 600, "Inter") > maxw:
                    j -= 1
                lines.append(" ".join(kata[:j]))
                cur = " ".join(kata[j:])
        if cur:
            lines.append(cur)
        if (len(lines) <= maks and all(text_width(x, size, 600, "Inter") <= maxw for x in lines)) or size <= 20:
            return [(x, size) for x in lines[:maks]]
        size -= 1


def penutup_bicara(R, c, s, t, tc, a3):
    """ojan's talking closing clip, whole, from its start: its own words and button are right, so only the sources
    and the AI credit go on top (AI credit bottom centre, sources right above it)."""
    c.saveLayerAlpha(None, int(255 * a3))
    c.drawImageRect(bumper2(t - tc), skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear))
    c.restore()
    kredit = kartu_gemini()  # ojan 20 Des: "dibuat dengan AI Gemini" + "Gemini Plus" (replaces the old Ilustrasi line)
    from pipeline.kredit_ai import BAWAH_KARTU
    # ojan 22 Des: the Gemini card at the bottom centre, the sources straight above it ("sumber juga di atasnya gemini"),
    # centred, no wider than the card, text inside its outline
    lebar_maks = max(kredit.width() if kredit is not None else 0, 520) - 56
    baris = []
    if R.d.get("sumber"):
        baris += [(b, z) for b, z in baris_sumber("Sumber: " + R.d["sumber"], 26, lebar_maks)]
    if not baris and kredit is None:
        return
    ka = a3 * prog(t, tc + 0.4, 0.5)
    if ka <= 0.002:
        return
    atas = BAWAH_KARTU
    if kredit is not None:
        atas = BAWAH_KARTU - kredit.height()
        p = skia.Paint()
        p.setAlphaf(ka)
        c.drawImage(kredit, (W - kredit.width()) // 2, atas, skia.SamplingOptions(skia.FilterMode.kLinear), p)
        atas -= 12
    if baris:
        lebar = max(mg_core.text_width(b, z, 600, "Inter") for b, z in baris) + 56
        if kredit is not None:
            lebar = max(lebar, kredit.width())
        h = 26 + 38 * len(baris)
        kot = skia.Rect.MakeLTRB((W - lebar) / 2, atas - h, (W + lebar) / 2, atas)
        rr = skia.RRect.MakeRectXY(kot, 28, 28)
        c.drawRRect(rr, fillp(NAVY, 0.78 * ka))
        c.drawRRect(rr, stroke_paint(WHITE, 0.43 * ka, 2))
        y = kot.top() + 45
        for b, z in baris:
            draw_text(c, b, W / 2, y, z, 600, WHITE, ka, align="center", family="Inter")
            y += 38


_KREDIT = {}


def kartu_gemini():
    """The "dibuat dengan AI Gemini / Gemini Plus" card (pipeline.kredit_ai, the same picture the normal videos use),
    as a skia image; None when config kredit_gemini.aktif is false."""
    if "im" not in _KREDIT:
        import numpy as np
        from pipeline.common import load_config
        from pipeline.kredit_ai import kartu, pengaturan
        aktif, teks, label = pengaturan(load_config())
        _KREDIT["im"] = (skia.Image.fromarray(np.ascontiguousarray(np.array(kartu(teks, label))),
                                              colorType=skia.kRGBA_8888_ColorType,
                                              alphaType=skia.kUnpremul_AlphaType) if aktif else None)
    return _KREDIT["im"]


def penutup_bumper(R, c, s, t, tc, a3):
    """The follow call on ojan's Gemini clip. Its text is flawed, so ours goes over it.
    Gemini spots (its 720x1280 x1.5): top label 67,60-382,128; counter 900,75-1012,112; card 138,726-966,1020;
    Follow button 120,1262-550,1380; caption 82,1492-698,1612; Diki from about x 560, y 1000 down to the corner."""
    sc = R.sc[-1]
    t_diam = PRE + sc["durasi"] + 0.15  # the voice has finished
    c.saveLayerAlpha(None, int(255 * a3))
    im = bumper(t - tc)
    c.drawImageRect(im, skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear))
    _diki_diam(c, ease_in_out_sine(prog(t, t_diam, 0.3)))
    # Gemini's own label and "08/08" (a video can have 6 to 8 scenes): dark backs for our label and counter
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(48, 50, 394, 152), 51, 51), fillp(NAVY, 1.0))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(886, 62, 1050, 146), 42, 42), fillp(NAVY, 1.0))
    card = skia.Rect.MakeLTRB(118, 706, 986, 1040)
    tutup(c, s, card, 62)
    bp = skia.Paint(AntiAlias=True, Style=skia.Paint.kStroke_Style, StrokeWidth=6)
    bp.setShader(skia.GradientShader.MakeLinear([skia.Point(118, 706), skia.Point(986, 1040)],
                                                [rgba(KUNING), rgba(CORAL), rgba(ICE)]))
    c.drawRRect(skia.RRect.MakeRectXY(card, 62, 62), bp)
    tutup(c, s, skia.Rect.MakeLTRB(66, 1478, 712, 1628), 42)
    # a solid pill over Gemini's button, so nothing of its old label shows when ours squeezes on a tap
    cov = skia.Paint(AntiAlias=True)
    cov.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 1254), skia.Point(0, 1388)],
                                                 [rgba("#ff9a8a"), rgba(CORAL)]))
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(110, 1254, 560, 1388), 67, 67), cov)
    c.restore()
    aj = R.d.get("ajakan") or "Follow Tau Dikit Aja biar makin tahu banyak hal!"
    m = re.match(r"(Follow Tau Dikit Aja)[,!.]?\s*(.*)", aj)
    l2 = m.group(2) if m else ""
    gold = (KUNING, "#ffb43d")
    teks_stiker(c, [("Follow", WHITE), ("Tau", gold), ("Dikit", gold), ("Aja", gold)], 552, 860, 92, t, tc + 0.2)
    if l2:
        size2 = 58
        while lilita(size2).measureText(l2) > 760 and size2 > 36:
            size2 -= 2
        teks_stiker(c, [(w, ICE_LIGHT) for w in l2.split()], 552, 968, size2, t, tc + 0.55, stagger=0.06,
                    outline=9, shade=ICE_DEEP)
    tombol_follow(c, s, 335, 1321, t, tc + 0.9, a3, w0=450, h0=128)
    if R.d.get("sumber"):
        src = "Sumber: " + R.d["sumber"]
        draw_text(c, src, 100, 1540, fit(src, 30, 590, 600, "Inter"), 600, WHITE, a3, align="left", family="Inter")
    if R.d.get("ada_gambar_ai"):
        draw_text(c, "Ilustrasi: dibuat dengan AI (Gemini)", 100, 1588, 26, 600, WHITE, 0.9 * a3, align="left",
                  family="Inter")


TEMPLATE = {"pembuka": t_pembuka, "gambar": t_gambar, "peta": t_peta, "angka": t_angka, "langkah": t_langkah,
            "banding": t_banding, "diki": t_diki, "penutup": t_penutup}


# ------------------------------------------------------------------ subtitles, chrome, transitions, frame
def _chunks(words):
    out, cur = [], []
    for k, w in enumerate(words):
        cur.append(k)
        if w[-1] in ".?!," or len(cur) >= 5:
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return out


# Subtitle baseline. ojan (22 Dec): at 1790 the caption and account name of TikTok, Reels, Shorts and Facebook covered
# them; those cover roughly the bottom 500 px, so the pill (baseline -54 .. +22) now ends about 600 px above the bottom.
SUB_Y = 1290
SUB_LEBAR = 840  # keeps the pill clear of the like/comment buttons down the right edge
SUB_Y_DIKI = 1100  # "diki" scenes: the big Diki's face is at about 1300, so the pill goes above his hat


def subtitles(R, c, s, idx, lt):
    T = R.T(idx)
    words = R.words[idx]
    if not words or lt < PRE - 0.05 or lt > PRE + R.sc[idx]["durasi"] + 0.25:
        return
    cur = None
    for ch in R.chunks[idx]:
        if lt >= T(ch[0]) - 0.05:
            cur = ch
    if cur is None:
        return
    text = [words[k] for k in cur]
    size = 44
    f = font(size, 700, "Inter")
    sp = f.measureText(" ")
    total = sum(f.measureText(w) for w in text) + sp * (len(text) - 1)
    if total > SUB_LEBAR:
        size = 44 * SUB_LEBAR / total
        f = font(size, 700, "Inter")
        sp = f.measureText(" ")
        total = sum(f.measureText(w) for w in text) + sp * (len(text) - 1)
    y = SUB_Y_DIKI if R.sc[idx].get("tipe") == "diki" else SUB_Y
    a = prog(lt, T(cur[0]) - 0.05, 0.12)
    r = skia.Rect.MakeLTRB(540 - total / 2 - 34, y - 54, 540 + total / 2 + 34, y + 22)
    glass(c, s, r, 38, a, blur=18, shadow=False, tint=0.14)
    c.drawRRect(skia.RRect.MakeRectXY(r, 38, 38), fillp(NAVY_, 0.42 * a))
    x = 540 - total / 2
    for k, w in zip(cur, text):
        spoken = lt >= T(k)
        col = KUNING if (spoken and (k + 1 >= len(words) or lt < T(k + 1))) else WHITE
        draw_text(c, w, x, y, size, 700, col, a * (1.0 if spoken else 0.55), align="left", family="Inter")
        x += f.measureText(w) + sp


def draw_band(c, t, phase, seed):
    import numpy as np

    e = ease_in_out_cubic(phase)
    centre = lerp(H + 520, -520, e)
    half = 190
    gx, gy = mg_core._gx, mg_core._gy
    wob1 = 40 * np.sin(gx / 90 + t * 7 + seed) + 22 * np.sin(gx / 37 - t * 5 + seed)
    wob2 = 40 * np.sin(gx / 110 - t * 6 + seed * 2) + 22 * np.sin(gx / 45 + t * 4)
    d = np.minimum(gy - (centre - half + wob1), (centre + half + wob2) - gy)
    f = np.clip(1.0 + d / 30.0, 0, 6).astype(np.float32)
    arr = mg_core._colorize(f, 0.5)
    im = skia.Image.fromarray(arr, colorType=skia.kRGBA_8888_ColorType, alphaType=skia.kUnpremul_AlphaType)
    dst = skia.Rect.MakeWH(W, H)
    samp = skia.SamplingOptions(skia.FilterMode.kLinear)
    gp = skia.Paint()
    gp.setImageFilter(skia.ImageFilters.Blur(22, 22))
    gp.setAlphaf(0.45)
    c.drawImageRect(im, dst, samp, gp)
    c.drawImageRect(im, dst, samp, skia.Paint(AntiAlias=True))


def chrome(R, c, s, t, idx):
    # Pill fits its label: the dot sits 30 px in from the left edge, so the text keeps 30 px on the right too.
    label_w = mg_core.text_width("TAU DIKIT AJA", 30, 800, "Inter")
    pill = skia.Rect.MakeLTRB(56, 70, 124 + label_w + 30, 144)
    glass(c, s, pill, 37, 1.0, blur=20, shadow=False)
    c.drawRRect(skia.RRect.MakeRectXY(pill, 37, 37), fillp(NAVY_, 0.25))
    c.drawCircle(98, 107, 12, skia.Paint(AntiAlias=True, Color=rgba(ICE)))
    c.drawCircle(98, 107, 12 + 6 * (0.5 + 0.5 * math.sin(t * 3)), stroke_paint(ICE, 0.4, 2))
    draw_text(c, "TAU DIKIT AJA", 124, 118, 30, 800, WHITE, 0.95, align="left", family="Inter")
    draw_text(c, f"{idx + 1:02d}/{R.n:02d}", 1024, 118, 30, 700, WHITE, 0.55, align="right", family="Inter",
              tracking=0.08)
    y = 1862
    c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeLTRB(60, y - 4, 1020, y + 4), 4, 4),
                skia.Paint(AntiAlias=True, Color=rgba(WHITE, 0.12)))
    pw = 960 * clamp(t / R.durasi)
    if pw > 1:
        bp = skia.Paint(AntiAlias=True)
        bp.setShader(skia.GradientShader.MakeLinear([skia.Point(60, 0), skia.Point(1020, 0)],
                                                    [rgba(ICE_LIGHT), rgba(ICE_MID)]))
        c.drawRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(60, y - 4, pw, 8), 4, 4), bp)
        c.drawCircle(60 + pw, y, 7, skia.Paint(AntiAlias=True, Color=rgba(WHITE)))


def langit(c, t):
    """Daylight sky behind every scene (shows where a scene has no picture)."""
    p = skia.Paint()
    p.setShader(lin(0, 0, 0, H, ["#7fd0fb", "#4aa0ec", "#2c6ccc"], [0, 0.5, 1]))
    c.drawRect(skia.Rect.MakeWH(W, H), p)
    sx, sy = 880 + 30 * math.sin(t * 0.2), 260
    g = skia.Paint()
    g.setShader(skia.GradientShader.MakeRadial(skia.Point(sx, sy), 700,
                                               [rgba(WHITE, 0.55), rgba("#fff4d6", 0.18), rgba(WHITE, 0.0)],
                                               [0, 0.35, 1]))
    c.drawRect(skia.Rect.MakeWH(W, H), g)
    for k, (bx, by, br, col) in enumerate([(150, 500, 420, "#a8ecff"), (900, 1300, 520, "#7f9bff"),
                                           (200, 1650, 460, "#5fd6ff")]):
        bp = skia.Paint()
        x = bx + 40 * math.sin(t * 0.3 + k)
        y = by + 30 * math.cos(t * 0.25 + k)
        bp.setShader(skia.GradientShader.MakeRadial(skia.Point(x, y), br, [rgba(col, 0.28), rgba(col, 0.0)]))
        c.drawRect(skia.Rect.MakeWH(W, H), bp)


class Video:
    def __init__(self, data):
        self.R = Rencana(data)
        self.durasi = self.R.durasi

    def scene_index(self, t):
        return max(i for i in range(self.R.n) if t >= self.R.starts[i])

    def draw_scene(self, c, s, i, t):
        R = self.R
        lt = t - R.starts[i]
        D = (R.starts[i + 1] if i + 1 < R.n else R.durasi) - R.starts[i]
        fn = TEMPLATE.get(R.sc[i].get("tipe"), t_diki)
        fn(R, i, c, s, lt, R.T(i), D)

    def render_frame(self, surface, t):
        R = self.R
        c = surface.getCanvas()
        langit(c, t)
        idx = self.scene_index(t)
        lt = t - R.starts[idx]
        layers = [(idx, 1.0)]
        if idx > 0 and lt < XF / 2:
            k = ease_in_out_cubic(0.5 + lt / XF)
            layers = [(idx - 1, 1 - k), (idx, k)]
        elif idx < R.n - 1 and (R.starts[idx + 1] - t) < XF / 2:
            k = ease_in_out_cubic(0.5 - (R.starts[idx + 1] - t) / XF)
            layers = [(idx, 1 - k), (idx + 1, k)]
        for j, a in layers:
            if a >= 0.999:
                self.draw_scene(c, surface, j, t)
            elif a > 0.002:
                c.saveLayerAlpha(None, int(255 * a))
                self.draw_scene(c, surface, j, t)
                c.restore()
        subtitles(R, c, surface, idx, lt)
        for bi in range(1, R.n):
            b = R.starts[bi]
            if abs(t - b) < 0.55:
                draw_band(c, t, (t - b + 0.55) / 1.1, bi * 1.3)
        if t < 0.6:
            draw_band(c, t, 0.5 + t / 1.2, 0.0)
        chrome(R, c, surface, t, idx)
        end = prog(t, R.durasi - 0.5, 0.5)
        if end > 0:
            c.drawRect(skia.Rect.MakeWH(W, H), skia.Paint(Color=rgba(NAVY_, end)))


def muat(path):
    return Video(json.load(open(path, encoding="utf-8")))
