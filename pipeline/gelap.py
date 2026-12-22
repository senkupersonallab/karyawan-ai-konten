"""'UI gelap' style: dark app-like cards with blur transitions, narration on top, Diki sticker.
Optional Pixabay clips inside video cards (PIXABAY_API_KEY)."""
import os

PROMPT_GELAP = """
Video ini bergaya MOTION GRAPHIC "UI GELAP": kartu-kartu seperti aplikasi di layar gelap, teks narasi di atas.
Susun isinya sebagai beberapa FAKTA BERNOMOR (2-4 fakta) supaya ada penanda langkah 1-2-3-4.
Tambahkan di JSON utama: "label_langkah": 1 kata untuk penanda langkah (misal "fakta", "alasan", "cara").
Untuk setiap adegan isi:
- "narasi": seperti biasa.
- "langkah": nomor fakta (1, 2, 3, ...) jika adegan ini membahas satu fakta bernomor, selain itu 0 (pembuka/penutup).
- "aksen": 1-2 kata PENTING yang ada di narasi adegan itu (persis sama tulisannya) untuk ditonjolkan.
- "label": 1-3 kata judul kartu (misal "Danau Natron", "Fakta 1").
- "tipe": pilih yang paling cocok: "video" (perlu cuplikan video asli), "angka" (ada angka penting), "perbandingan" (dua hal),
  "daftar" (2-4 poin), "grid" (2-4 benda/hal dengan ikon), "objek" (satu-dua benda). Variasikan, pakai "video" di 2-3 adegan.
- "video": 1-2 kata BAHASA INGGRIS (kata benda, bukan aksi) untuk mencari video stok asli: subjek utama adegan,
  misal "flamingo", "sea otter", "salt flat". Jangan menulis aksi/emosi. Isi di SEMUA adegan.
- "emoji": 1-2 emoji Unicode standar untuk objek adegan.
- "angka": jika tipe "angka": {"nilai": angka (number), "satuan": "teks pendek", "keterangan": "3-6 kata"}.
- "perbandingan": jika tipe "perbandingan": [{"emoji": "🐘", "label": "1-2 kata", "nilai": "teks pendek"}, {...}].
- "daftar": jika tipe "daftar": 2-4 poin, masing-masing maksimal 3 kata.
- "grid": jika tipe "grid": 2-4 item [{"emoji": "🦩", "label": "1-2 kata"}].
- "pose": pose maskot Diki: "menyapa", "menjelaskan", "berpikir", "terkejut", "mencari", "jempol", atau "lari".
- "prompt_gambar": string kosong.
"""


def scene_fields(sc, emoji_asset, dest, video_for):
    from .motion import _info_fields

    tipe = str(sc.get("tipe") or "objek").lower()
    info = _info_fields({**sc, "aksen": "", "tipe": tipe if tipe in ("angka", "perbandingan", "daftar") else "objek"})
    out = {
        "tipe": tipe if tipe in ("video", "angka", "perbandingan", "daftar", "grid", "objek") else "objek",
        "label": str(sc.get("label") or "")[:26],
        "aksen": [str(a) for a in (sc.get("aksen") or [])][:3] if isinstance(sc.get("aksen"), list) else [str(sc.get("aksen") or "")],
        "langkah": int(sc.get("langkah") or 0) if str(sc.get("langkah") or "0").isdigit() else 0,
        "pose": str(sc.get("pose") or "").lower(),
        "video": video_for(sc),
    }
    for k in ("angka", "perbandingan", "daftar"):
        if k in info:
            out[k] = info[k]
    g = sc.get("grid")
    if isinstance(g, list) and len(g) >= 2:
        out["grid"] = [{"emoji": emoji_asset(x.get("emoji") or "💡", dest), "label": str(x.get("label", ""))[:18]}
                       for x in g[:4] if isinstance(x, dict)]
    return out


def make_video_lookup(dest, log=print):
    """Returns a function scene -> 'work/videoN.mp4' or None, using Pixabay when a key is set."""
    key = (os.environ.get("PIXABAY_API_KEY") or "").strip()
    if not key:
        return lambda sc: None
    from .cerita import pixabay_video

    used, cache, n = set(), {}, [0]

    def lookup(sc):
        q = (sc.get("video") or "").strip().lower()
        if not q:
            return None
        if q not in cache:
            n[0] += 1
            clip = pixabay_video(q, dest, f"video{n[0]}", key, used, log)
            if not clip and " " in q:
                clip = pixabay_video(q.split()[0], dest, f"video{n[0]}", key, used, log)
            cache[q] = clip["file"] if clip else None
        return cache[q]

    return lookup
