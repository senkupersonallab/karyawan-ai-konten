"""'Cerita' style: every scene is layered like a motion graphic: AI-drawn flat background (habitat / place),
an AI-drawn subject cut out from its white background and animated in front of it, a mini globe that spins to
the location, plus Diki as presenter. Images come from make_image (Cloudflare FLUX free quota)."""
import numpy as np
from PIL import Image, ImageFilter

PROMPT_CERITA = """
Video ini bergaya MOTION GRAPHIC BERCERITA: tiap adegan punya latar bergambar dan ilustrasi objek yang bergerak.
Untuk setiap adegan isi:
- "narasi": seperti biasa.
- "kata_kunci": 1-3 kata penting untuk teks besar di layar.
- "latar": prompt BAHASA INGGRIS untuk gambar latar/pemandangan tempat adegan (habitat, tempat, suasana),
  TANPA hewan/orang/objek utama di dalamnya, tanpa tulisan. Contoh: "shallow pink salt lake in Africa at sunset, wide landscape".
  Isi string kosong "" jika latarnya sama dengan adegan sebelumnya (hemat gambar). Maksimal 4 latar berbeda per video.
- "subjek": prompt BAHASA INGGRIS untuk SATU objek utama adegan (hewan, benda, orang), seluruh badan terlihat.
  Contoh: "a pink flamingo standing on one leg". Boleh string kosong jika adegan cukup dengan latar saja.
- "video": 1-2 kata BAHASA INGGRIS (kata benda, bukan aksi) untuk mencari video stok asli: subjek utama adegan,
  misal "flamingo", "sea otter", "salt flat", "microscope". Jangan menulis aksi/emosi seperti "holding hands".
- "gerak": cara objek bergerak: "jalan", "terbang", "berenang", "melompat", atau "diam".
- "lokasi": jika adegan menyebut tempat nyata: {"nama": "Danau Natron, Tanzania", "lat": -2.4, "lon": 36.0}, jika tidak null.
  Koordinat harus akurat. Cukup 1-3 adegan yang punya lokasi.
- "angka": opsional, HANYA jika adegan punya angka penting: {"nilai": angka (number), "satuan": "teks pendek", "keterangan": "3-6 kata"}, selain itu null.
- "perbandingan": opsional, jika adegan membandingkan dua hal: [{"emoji": "🐘", "label": "1-2 kata", "nilai": "teks pendek"}, {...}], selain itu null.
  Pakai "angka" atau "perbandingan" di 1-2 adegan saja.
- "pose": pose maskot Diki: "menyapa", "menjelaskan", "berpikir", "terkejut", "mencari", "jempol", atau "lari".
- "prompt_gambar": string kosong.
"""

STYLE_BG = ("flat vector illustration, modern motion graphics style, simple shapes, soft gradients, vibrant harmonious "
            "colors, vertical composition, clean, no text, no letters, no people, no animals")
STYLE_SUBJ = ("flat vector illustration, cute, clean bold shapes, vibrant colors, centered, full body, single subject, "
              "isolated on a plain pure white background, no shadow, no text")


def cutout(src, dest):
    """Remove the white background around the subject (flood fill from the borders). Returns True if usable."""
    from scipy import ndimage

    im = Image.open(src).convert("RGB")
    a = np.asarray(im).astype(np.int16)
    mn, mx = a.min(2), a.max(2)
    whiteish = (mn > 225) & (mx - mn < 30)
    lab, _ = ndimage.label(whiteish)
    edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]]))) - {0}
    bg = np.isin(lab, list(edge))
    fg = ~bg
    fl, n = ndimage.label(fg)
    if n == 0:
        return False
    sizes = ndimage.sum(fg, fl, range(1, n + 1))
    big = sizes.max()
    keep = np.isin(fl, [i + 1 for i, s in enumerate(sizes) if s > big * 0.03])
    cover = keep.mean()
    if cover < 0.03 or cover > 0.85:  # background not white enough to separate
        return False
    keep = ndimage.binary_erosion(keep, iterations=1)
    alpha = Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1))
    rgba = im.convert("RGBA")
    rgba.putalpha(alpha)
    rgba.crop(rgba.getbbox()).save(dest)
    return True


PIXABAY = "https://pixabay.com/api/videos/"


def pixabay_video(query, dest, name, key, used, log=print):
    """Download a free Pixabay stock clip for the query. Returns the public path or None."""
    import requests

    try:
        r = requests.get(PIXABAY, params={"key": key, "q": query[:90], "per_page": 15, "safesearch": "true",
                                          "video_type": "film", "order": "popular"}, timeout=30)
        hits = r.json().get("hits", []) if r.status_code == 200 else []
    except Exception as e:  # noqa: BLE001
        log(f"  pixabay '{query}' gagal: {e}")
        return None
    hits = [h for h in hits if h["id"] not in used and h.get("duration", 0) >= 6]
    # keep only clips whose tags really mention the query words (Pixabay search is loose)
    words = [w for w in query.lower().split() if len(w) > 2]

    def score(h):
        tags = h.get("tags", "").lower()
        return sum(1 for w in words if w in tags or w.rstrip("s") in tags)

    hits = [h for h in hits if score(h) >= max(1, len(words) - 1)]
    if not hits:
        return None
    h = max(hits[:8], key=score)
    v = h["videos"].get("medium") or h["videos"].get("small")
    if not v or not v.get("url"):
        return None
    f = dest / f"{name}.mp4"
    try:
        data = requests.get(v["url"], timeout=120).content
    except Exception as e:  # noqa: BLE001
        log(f"  unduh video gagal: {e}")
        return None
    f.write_bytes(data)
    used.add(h["id"])
    return {"file": f"work/{f.name}", "credit": h.get("user", ""), "page": h.get("pageURL", "")}


def build_video_layers(script, dest, key, log=print):
    """Stock-footage backgrounds (Pixabay). Same query in consecutive scenes reuses the clip."""
    out, used, cache, last = [], set(), {}, None
    for i, sc in enumerate(script["adegan"]):
        q = (sc.get("video") or sc.get("subjek") or "").strip().lower()
        clip = None
        if q:
            clip = cache.get(q) or pixabay_video(q, dest, f"video{i}", key, used, log)
            if not clip and " " in q:  # try a simpler query: the first word (usually the subject)
                clip = pixabay_video(q.split()[0], dest, f"video{i}", key, used, log)
            if clip:
                cache[q] = clip
        clip = clip or last
        last = clip
        out.append({"latar": clip["file"] if clip else None, "subjek": None, "credit": clip["credit"] if clip else ""})
    missing = sum(1 for x in out if not x["latar"])
    log(f"  video stok: {len({x['latar'] for x in out if x['latar']})} klip, {missing} adegan tanpa video")
    return out


STYLE_KARTUN = ("flat 2D cartoon illustration for an educational explainer animation, thick clean dark outlines, "
                "simple rounded shapes, bright cheerful flat colors, minimal soft shading, playful and friendly, "
                "consistent children's book style")
STYLE_BG_KARTUN = STYLE_KARTUN + ", wide scenic background, vertical composition, no text, no letters, no people, no animals"
STYLE_SUBJ_KARTUN = STYLE_KARTUN + (", cute character, centered, full body, single subject, isolated on a plain pure white "
                                    "background, no ground, no shadow, no text")


def build_layers(script, make_image, dest, log=print, kartun=False, max_images=8):
    """Draw backgrounds + subjects for every scene into dest. Returns per-scene dicts with file names (or None).
    kartun=True always uses AI illustrations (no stock video); max_images caps the AI images per video."""
    import os

    key = (os.environ.get("PIXABAY_API_KEY") or "").strip()
    if key and not kartun:
        vids = build_video_layers(script, dest, key, log)
        if any(x["latar"] for x in vids):
            return vids
    st_bg, st_subj = (STYLE_BG_KARTUN, STYLE_SUBJ_KARTUN) if kartun else (STYLE_BG, STYLE_SUBJ)
    out, last_bg, n_bg, n_img = [], None, 0, 0
    for i, sc in enumerate(script["adegan"]):
        item = {"latar": last_bg, "subjek": None}
        lp = (sc.get("latar") or "").strip()
        if ((lp and n_bg < 5) or last_bg is None) and n_img < max_images:
            lp = lp or sc.get("subjek") or script["judul"]
            f = dest / f"latar{i}.jpg"
            n_img += 1
            try:
                make_image(lp, st_bg, f)
                item["latar"] = last_bg = f"work/{f.name}"
                n_bg += 1
            except Exception as e:  # noqa: BLE001
                log(f"  latar {i + 1} gagal: {e}")
        sp = (sc.get("subjek") or "").strip()
        if sp and n_img < max_images:
            raw = dest / f"subjek{i}_raw.jpg"
            png = dest / f"subjek{i}.png"
            n_img += 1
            try:
                make_image(sp, st_subj, raw)
                if cutout(raw, png):
                    item["subjek"] = f"work/{png.name}"
                else:
                    log(f"  subjek {i + 1}: latar putih tidak bersih, pakai emoji")
            except Exception as e:  # noqa: BLE001
                log(f"  subjek {i + 1} gagal: {e}")
        out.append(item)
    log(f"  gambar AI dipakai: {n_img} (maks {max_images})")
    return out


def scene_fields(sc, layer):
    lok = sc.get("lokasi")
    loc = None
    if isinstance(lok, dict):
        try:
            loc = {"nama": str(lok.get("nama", ""))[:34], "lat": float(lok["lat"]), "lon": float(lok["lon"])}
        except (KeyError, TypeError, ValueError):
            loc = None
    gerak = str(sc.get("gerak") or "diam").lower()
    from .motion import _info_fields

    info = _info_fields({**sc, "tipe": "angka" if sc.get("angka") else "perbandingan" if sc.get("perbandingan") else "objek"})
    extra = {k: info[k] for k in ("angka", "perbandingan") if k in info}
    if extra:
        extra["kicker"] = info.get("kicker") or ""
    return {
        **extra,
        "latar": layer["latar"],
        "subjek": layer["subjek"],
        "gerak": gerak if gerak in ("jalan", "terbang", "berenang", "melompat", "diam") else "diam",
        "lokasi": loc,
    }
