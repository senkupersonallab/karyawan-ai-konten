"""Real map for the full-motion "peta" scenes (ojan 22 Des: "bisakah ketika ada peta, petanya asli?").

Country shapes and borders: Natural Earth 1:10m Admin 0 (public domain), as TopoJSON from the world-atlas package
(ISC, see assets/peta/LICENSE-world-atlas). Country names in Indonesian and sea labels are shared with the regular
videos' paper map (motion/src/peta/). The map is drawn once per scene with skia, Web Mercator, framed on the pins.
"""
import json
import math
import os

import numpy as np
import skia

from .mg_core import WHITE, draw_text, rgba, stroke_paint, text_width

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "assets", "peta", "negara-10m.json")
NAMA = os.path.join(ROOT, "motion", "src", "peta", "nama-negara.json")
LAUT = os.path.join(ROOT, "motion", "src", "peta", "laut.json")

LAUT_ATAS, LAUT_BAWAH = "#2b6f9e", "#174a78"
DARAT = "#8fb07f"
SOROT = "#b8dc78"
_negara = None


def _muat():
    """[(name, [ring of (lon, lat) arrays], bbox)] decoded from the TopoJSON once."""
    global _negara
    if _negara is not None:
        return _negara
    topo = json.load(open(DATA, encoding="utf-8"))
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    arcs = []
    for a in topo["arcs"]:
        q = np.cumsum(np.array(a, dtype=np.float64), axis=0)
        arcs.append(np.column_stack([q[:, 0] * sx + tx, q[:, 1] * sy + ty]))

    def ring(ids):
        pts = []
        for k in ids:
            seg = arcs[k] if k >= 0 else arcs[~k][::-1]
            pts.append(seg if not pts else seg[1:])
        return np.concatenate(pts)

    out = []
    for g in topo["objects"]["countries"]["geometries"]:
        if g.get("type") == "Polygon":
            polys = [g["arcs"]]
        elif g.get("type") == "MultiPolygon":
            polys = g["arcs"]
        else:
            continue
        rings = []
        for poly in polys:
            for r in poly:
                rr = ring(r)
                # the few broken tiny rings (Maldives) that would wrap the whole Earth are skipped
                if np.ptp(rr[:, 0]) < 300:
                    rings.append(rr)
        rings = [(r, (r[:, 0].min(), r[:, 1].min(), r[:, 0].max(), r[:, 1].max())) for r in rings]
        if not rings:
            continue
        bb = np.array([b for _, b in rings])
        out.append((g["properties"]["name"], rings, (bb[:, 0].min(), bb[:, 1].min(), bb[:, 2].max(), bb[:, 3].max())))
    _negara = out
    return out


def _nama():
    try:
        return json.load(open(NAMA, encoding="utf-8"))
    except OSError:
        return {}


def _di_dalam(ring, x, y):
    xs, ys = ring[:, 0], ring[:, 1]
    x0, y0, x1, y1 = xs, ys, np.roll(xs, -1), np.roll(ys, -1)
    m = (y0 > y) != (y1 > y)
    with np.errstate(divide="ignore", invalid="ignore"):
        xi = x0 + (y - y0) * (x1 - x0) / (y1 - y0)
    return bool(np.count_nonzero(m & (x < xi)) % 2)


def negara_di(lon, lat):
    """Name of the country at a point (or the nearest one within ~3 degrees), else None."""
    data = _muat()
    for rad in (0, 0.1, 0.25, 0.5, 1, 2, 3):
        for k in range(1 if rad == 0 else 24):
            x, y = lon + rad * math.cos(k * math.pi / 12), lat + rad * math.sin(k * math.pi / 12)
            for nama, rings, (a0, b0, a1, b1) in data:
                if a0 <= x <= a1 and b0 <= y <= b1 and sum(
                        _di_dalam(r, x, y) for r, (r0, s0, r1, s1) in rings if r0 <= x <= r1 and s0 <= y <= s1) % 2:
                    return nama
    return None


def _merc_y(lat):
    lat = max(min(lat, 85), -85)
    return math.degrees(math.log(math.tan(math.pi / 4 + math.radians(lat) / 2)))


class Peta:
    """A map picture of size (w, h) around the given points. .gambar is the skia image, .px(lon, lat) the pixel."""

    def __init__(self, titik, w, h, zoom_dekat=False):
        self.w, self.h = w, h
        lons = [float(p["lon"]) for p in titik] or [118.0]
        lats = [float(p["lat"]) for p in titik] or [-2.5]
        cx, cy = (min(lons) + max(lons)) / 2, (_merc_y(min(lats)) + _merc_y(max(lats))) / 2
        # degrees across: the pins' spread plus room for labels; close pins (Bali and Lombok) zoom in further
        span = max((max(lons) - min(lons)) * 1.7 + 3.2, (_merc_y(max(lats)) - _merc_y(min(lats))) * 1.7 * w / h + 3.2)
        span = max(span, 3.2 if zoom_dekat else 5.0 if len(lons) > 1 else 9.0)
        span = min(span, 60)
        self.k = w / span  # px per degree of longitude
        self.x0, self.y0 = cx - w / 2 / self.k, cy + h / 2 / self.k
        self.span = span
        self.sorot = {negara_di(lo, la) for lo, la in zip(lons, lats)} - {None}
        self.gambar = self._gambar()

    def px(self, lon, lat):
        return (lon - self.x0) * self.k, (self.y0 - _merc_y(lat)) * self.k

    def _path(self, rings):
        p = skia.Path()
        p.setFillType(skia.PathFillType.kEvenOdd)
        for r in rings:
            xs = (r[:, 0] - self.x0) * self.k
            ys = (self.y0 - np.degrees(np.log(np.tan(np.pi / 4 + np.radians(np.clip(r[:, 1], -85, 85)) / 2)))) * self.k
            p.moveTo(float(xs[0]), float(ys[0]))
            for x, y in zip(xs[1:].tolist(), ys[1:].tolist()):
                p.lineTo(x, y)
            p.close()
        return p

    def _gambar(self):
        w, h = self.w, self.h
        surf = skia.Surface(w, h)
        c = surf.getCanvas()
        sea = skia.Paint(AntiAlias=True)
        sea.setShader(skia.GradientShader.MakeLinear([skia.Point(0, 0), skia.Point(0, h)], [rgba(LAUT_ATAS), rgba(LAUT_BAWAH)]))
        c.drawRect(skia.Rect.MakeWH(w, h), sea)
        # graticule every 5 degrees (10 when zoomed far out)
        step = 10 if self.span > 30 else 5 if self.span > 6 else 1
        gp = stroke_paint(WHITE, 0.10, 2)
        lon0, lon1 = self.x0, self.x0 + w / self.k
        for lo in range(int(math.floor(lon0 / step)) * step, int(lon1) + step, step):
            x = (lo - self.x0) * self.k
            c.drawLine(x, 0, x, h, gp)
        y_top, y_bot = self.y0, self.y0 - h / self.k
        for la in range(-80, 81, step):
            y = (self.y0 - _merc_y(la)) * self.k
            if 0 <= y <= h:
                c.drawLine(0, y, w, y, gp)
        lat_lo = math.degrees(math.atan(math.sinh(math.radians(y_bot)))) - 1
        lat_hi = math.degrees(math.atan(math.sinh(math.radians(y_top)))) + 1
        nama_id = _nama()
        tampak = []
        for nama, rings, (a0, b0, a1, b1) in _muat():
            if a1 < lon0 - 1 or a0 > lon1 + 1 or b1 < lat_lo or b0 > lat_hi:
                continue
            # only the rings that reach the window (New Zealand's Chatham Islands sit across the date line)
            dekat = [r for r, (r0, s0, r1, s1) in rings if not (r1 < lon0 - 1 or r0 > lon1 + 1 or s1 < lat_lo or s0 > lat_hi)]
            if dekat:
                tampak.append((nama, self._path(dekat)))
        # soft glow along the coasts, then the land, then borders
        glow = stroke_paint("#cfe9ff", 0.22, 14)
        glow.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6))
        for nama, path in tampak:
            c.drawPath(path, glow)
        for nama, path in tampak:
            p = skia.Paint(AntiAlias=True, Color=rgba(SOROT if nama in self.sorot else DARAT))
            c.drawPath(path, p)
        for nama, path in tampak:
            c.drawPath(path, stroke_paint("#244a33", 0.55, 1.6))
        for nama, path in tampak:
            if nama in self.sorot:
                c.drawPath(path, stroke_paint(WHITE, 0.9, 3.5))
        # labels (placed in selesai(), once the scene knows where its pins are): the highlighted country, up to two
        # big neighbours, one sea
        kotak = []
        self.kotak = kotak  # pins and their chips are placed by the scene; labels keep clear of the middle of each pin
        luas = []
        for nama, path in tampak:
            b = path.computeTightBounds()
            vis = skia.Rect.MakeLTRB(max(b.left(), 0), max(b.top(), 0), min(b.right(), w), min(b.bottom(), h))
            if vis.width() <= 0 or vis.height() <= 0:
                continue
            luas.append((nama in self.sorot, vis.width() * vis.height(), nama, vis, path))
        luas.sort(key=lambda x: (not x[0], -x[1]))
        n_tetangga = 0
        self._label = []
        for sorot, a, nama, vis, path in luas:
            teks = nama_id.get(nama, nama)
            if not teks:
                continue
            if sorot:
                self._label.append((teks.upper(), vis.centerX(), vis.centerY(), 40, 900, WHITE, 0.95, path, vis))
            elif n_tetangga < 2 and a > w * h * 0.06:
                n_tetangga += 1
                self._label.append((teks, vis.centerX(), vis.centerY(), 30, 700, "#eef6e8", 0.85, path, vis))
        try:
            laut = json.load(open(LAUT, encoding="utf-8"))
        except OSError:
            laut = []
        for s in laut:
            ok = {1: self.span > 14, 2: 4 < self.span < 70, 3: self.span < 14}.get(s["kelas"], False)
            x, y = self.px(s["lon"], s["lat"])
            if ok and 80 < x < w - 80 and 60 < y < h - 60:
                self._label.append((s["nama"], x, y, 30, 600, "#d9efff", 0.9, None, None))
                break
        self._c, self._surf = c, surf
        return None

    def selesai(self, pins):
        """Put the labels where the pins (screen-space boxes inside this map) leave room, then freeze the picture."""
        self.kotak.extend(pins)
        c = self._c
        w, h = self.w, self.h
        for teks, x, y, size, weight, col, a, path, vis in self._label:
            tw = text_width(teks, size, weight, "Inter")
            calon = [(x, y), (x, y + size * 1.4), (x, y - size * 1.4)]
            if path is not None:
                # a country's name goes on its own land: middle of what is visible first, then a grid over it
                calon = [(x, y)] + sorted(
                    ((vis.left() + vis.width() * (i + 0.5) / 7, vis.top() + vis.height() * (j + 0.5) / 7)
                     for i in range(7) for j in range(7)), key=lambda q: math.hypot(q[0] - x, q[1] - y))
            for cx_, cy_ in calon:
                r = (cx_ - tw / 2 - 6, cy_ - size, cx_ + tw / 2 + 6, cy_ + size * 0.3)
                if path is not None and not all(path.contains(px_, py_) for px_ in (r[0] + 4, cx_, r[2] - 4)
                                                for py_ in (r[1] + 4, r[3] - 2)):
                    continue
                if r[0] > 85 and r[1] > 75 and r[2] < w - 85 and r[3] < h - 75 and not any(  # the panel crops ~50 px
                        r[0] < q[2] + 8 and q[0] < r[2] + 8 and r[1] < q[3] + 8 and q[1] < r[3] + 8 for q in self.kotak):
                    self.kotak.append(r)
                    draw_text(c, teks, cx_ + 2, cy_ + 3, size, weight, "#0b2a5c", a * 0.55, family="Inter")
                    draw_text(c, teks, cx_, cy_, size, weight, col, a, family="Inter")
                    break
        self.gambar = self._surf.makeImageSnapshot()
        return self.gambar
