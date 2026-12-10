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
- "gerak": cara objek bergerak: "jalan", "terbang", "berenang", "melompat", atau "diam".
- "lokasi": jika adegan menyebut tempat nyata: {"nama": "Danau Natron, Tanzania", "lat": -2.4, "lon": 36.0}, jika tidak null.
  Koordinat harus akurat. Cukup 1-3 adegan yang punya lokasi.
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


def build_layers(script, make_image, dest, log=print):
    """Draw backgrounds + subjects for every scene into dest. Returns per-scene dicts with file names (or None)."""
    out, last_bg, n_bg = [], None, 0
    for i, sc in enumerate(script["adegan"]):
        item = {"latar": last_bg, "subjek": None}
        lp = (sc.get("latar") or "").strip()
        if (lp and n_bg < 5) or last_bg is None:
            lp = lp or sc.get("subjek") or script["judul"]
            f = dest / f"latar{i}.jpg"
            try:
                make_image(lp, STYLE_BG, f)
                item["latar"] = last_bg = f"work/{f.name}"
                n_bg += 1
            except Exception as e:  # noqa: BLE001
                log(f"  latar {i + 1} gagal: {e}")
        sp = (sc.get("subjek") or "").strip()
        if sp:
            raw = dest / f"subjek{i}_raw.jpg"
            png = dest / f"subjek{i}.png"
            try:
                make_image(sp, STYLE_SUBJ, raw)
                if cutout(raw, png):
                    item["subjek"] = f"work/{png.name}"
                else:
                    log(f"  subjek {i + 1}: latar putih tidak bersih, pakai emoji")
            except Exception as e:  # noqa: BLE001
                log(f"  subjek {i + 1} gagal: {e}")
        out.append(item)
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
    return {
        "latar": layer["latar"],
        "subjek": layer["subjek"],
        "gerak": gerak if gerak in ("jalan", "terbang", "berenang", "melompat", "diam") else "diam",
        "lokasi": loc,
    }
