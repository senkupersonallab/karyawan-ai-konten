"""3D map style: real terrain (AWS Terrain Tiles, free) + satellite imagery (Sentinel-2 cloudless 2016 by EOX,
CC BY 4.0), rendered by Remotion + three.js. Falls back to a shaded relief texture when imagery can't be fetched."""
import io
import math

import numpy as np
import requests
from PIL import Image

TERRAIN = "https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png"
IMAGERY = "https://tiles.maps.eox.at/wmts/1.0.0/s2cloudless_3857/default/g/{z}/{y}/{x}.jpg"
ATTRIBUTION = "Peta: Sentinel-2 cloudless 2016 © EOX (s2maps.eu), data Copernicus; ketinggian: AWS Terrain Tiles"
GRID = 4  # terrain tiles per side
MESH = 256  # vertices per side of the terrain mesh

PROMPT_PETA = """
Video ini bergaya ANIMASI PETA 3D: kamera terbang di atas lokasi asli di bumi. Karena itu:
- Pilih topik tentang TEMPAT atau KEJADIAN DI LOKASI NYATA (geografi, bencana alam terkenal, sejarah, keajaiban alam),
  sebaiknya di Indonesia atau tempat terkenal dunia. Semua lokasi dalam satu video harus berdekatan (dalam radius 30 km).
- Koordinat harus AKURAT (lintang/bujur desimal). Jangan mengarang koordinat.
Tambahkan di JSON utama:
- "lokasi_utama": {"nama": "...", "lat": -3.7, "lon": 128.1}
- "tanggal": teks tanggal/tahun kejadian jika ada (boleh kosong).
Untuk setiap adegan isi:
- "narasi": seperti biasa.
- "fokus": {"nama": "nama tempat yang dibahas", "lat": ..., "lon": ...}
- "jarak": "jauh" (melihat seluruh wilayah), "sedang", atau "dekat" (melihat detail satu tempat).
- "angka": opsional {"nilai": angka, "satuan": "m / km / jiwa / ...", "keterangan": "2-4 kata"}, atau null.
- "label_kecil": 1-3 kata (misal "LOKASI", "JULI 2012", "DAMPAK").
- "prompt_gambar": string kosong.
Adegan pertama jarak "jauh", lalu makin dekat, adegan terakhir boleh "jauh" lagi.
"""


def _tile_xy(lat, lon, z):
    n = 2 ** z
    x = (lon + 180) / 360 * n
    lat_r = math.radians(lat)
    y = (1 - math.asinh(math.tan(lat_r)) / math.pi) / 2 * n
    return x, y


def _get(url):
    r = requests.get(url, timeout=30, headers={"User-Agent": "karyawan-ai-konten/1.0"})
    r.raise_for_status()
    return Image.open(io.BytesIO(r.content))


def pick_zoom(points):
    lats = [p[0] for p in points]
    lons = [p[1] for p in points]
    lat0 = sum(lats) / len(lats)
    span_km = max((max(lats) - min(lats)) * 111, (max(lons) - min(lons)) * 111 * math.cos(math.radians(lat0)), 3)
    for z in range(13, 8, -1):
        area_km = GRID * 40075 * math.cos(math.radians(lat0)) / 2 ** z
        if area_km >= span_km * 1.8:
            return z
    return 9


def build_area(points, dest, log=print):
    """points: [(lat, lon)]. Writes height.bin (float32 MESH x MESH, metres) and texture.jpg to dest.
    Returns dict with the area's size in metres and a function to map lat/lon to local (u, v) in 0..1."""
    lat0 = sum(p[0] for p in points) / len(points)
    lon0 = sum(p[1] for p in points) / len(points)
    z = pick_zoom(points)
    cx, cy = _tile_xy(lat0, lon0, z)
    x0 = int(round(cx - GRID / 2))
    y0 = int(round(cy - GRID / 2))

    # --- elevation
    hm = Image.new("RGB", (256 * GRID, 256 * GRID))
    for i in range(GRID):
        for j in range(GRID):
            hm.paste(_get(TERRAIN.format(z=z, x=x0 + i, y=y0 + j)).convert("RGB"), (i * 256, j * 256))
    a = np.asarray(hm).astype(np.float32)
    h = a[..., 0] * 256 + a[..., 1] + a[..., 2] / 256 - 32768
    h = np.maximum(h, -20)
    small = np.asarray(Image.fromarray(h).resize((MESH, MESH), Image.BILINEAR), dtype=np.float32)
    (dest / "height.bin").write_bytes(small.astype("<f4").tobytes())

    # --- imagery (zoom +1, 2x tiles)
    tex = None
    try:
        k = 4  # imagery zoom = terrain zoom + 2 -> 4096 px texture
        zi, gi = z + 2, GRID * k
        tex = Image.new("RGB", (256 * gi, 256 * gi))
        for i in range(gi):
            for j in range(gi):
                tex.paste(_get(IMAGERY.format(z=zi, x=x0 * k + i, y=y0 * k + j)).convert("RGB"), (i * 256, j * 256))
        # satellite colours are a bit flat: add punch
        from PIL import ImageEnhance

        tex = ImageEnhance.Color(ImageEnhance.Contrast(tex).enhance(1.12)).enhance(1.25)
        source = "satelit"
    except Exception as e:  # noqa: BLE001
        log(f"Foto satelit gagal diambil ({e}); pakai peta relief.")
        tex = relief_texture(h)
        source = "relief"
    side = 4096 if source == "satelit" else 2048
    tex.resize((side, side), Image.LANCZOS).save(dest / "texture.jpg", quality=88)

    # metres per side (web mercator tile size at this latitude)
    size_m = GRID * 40075016.7 * math.cos(math.radians(lat0)) / 2 ** z

    def to_uv(lat, lon):
        tx, ty = _tile_xy(lat, lon, z)
        return (tx - x0) / GRID, (ty - y0) / GRID

    return {"size": size_m, "to_uv": to_uv, "zoom": z, "source": source, "maxHeight": float(small.max())}


def relief_texture(h):
    """Hypsometric tint + hillshade, used when satellite imagery is unavailable."""
    gy, gx = np.gradient(h)
    shade = np.clip(0.75 + (-gx * 0.7 + gy * 0.7) / 40, 0.35, 1.25)
    stops = [(-50, (40, 110, 170)), (0.5, (52, 128, 186)), (1, (196, 190, 150)), (60, (70, 140, 70)),
             (400, (60, 115, 55)), (900, (120, 120, 80)), (1800, (150, 130, 110)), (3000, (235, 235, 235))]
    out = np.zeros(h.shape + (3,), np.float32)
    for (h1, c1), (h2, c2) in zip(stops, stops[1:]):
        m = (h >= h1) & (h < h2)
        t = ((h - h1) / (h2 - h1))[m][:, None]
        out[m] = np.array(c1) * (1 - t) + np.array(c2) * t
    out[h >= stops[-1][0]] = stops[-1][1]
    land = h > 0.5
    out[land] *= shade[land][:, None]
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8))


JARAK = {"jauh": 0.62, "sedang": 0.34, "dekat": 0.2}  # camera distance as fraction of area size


def scene_fields(sc, area):
    f = sc.get("fokus") or {}
    try:
        u, v = area["to_uv"](float(f["lat"]), float(f["lon"]))
    except (KeyError, TypeError, ValueError):
        u, v = 0.5, 0.5
    u, v = min(max(u, 0.05), 0.95), min(max(v, 0.05), 0.95)
    out = {
        "fokus": {"nama": str(f.get("nama", ""))[:28], "u": u, "v": v},
        "jarak": JARAK.get(str(sc.get("jarak", "sedang")).lower(), 0.32),
        "kicker": str(sc.get("label_kecil") or "")[:24],
    }
    a = sc.get("angka")
    if isinstance(a, dict) and a.get("nilai") not in (None, ""):
        try:
            n = float(str(a["nilai"]).replace(",", "."))
            out["angka"] = {"nilai": int(n) if n.is_integer() else n, "satuan": str(a.get("satuan", ""))[:12],
                            "keterangan": str(a.get("keterangan", ""))[:40]}
        except ValueError:
            pass
    return out
