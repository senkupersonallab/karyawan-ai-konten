"""AI SEO copywriter: per-platform captions written by (free) Gemini after the script is ready.

Runs automatically for daily and /naskah scripts. If Gemini fails, returns None and the old caption is used.
"""
import re

from .common import gemini_json

PROMPT = """Kamu adalah tim SEO & copywriter media sosial untuk akun edukasi "Tau Dikit" (IG/TikTok @taudikit.aja,
YouTube @taudikit_aja). Gaya bahasa: Indonesia santai, cerdas, bikin penasaran. Tulis caption untuk video pendek ini.

JUDUL VIDEO: {judul}
NASKAH (narasi lengkap):
{naskah}

ATURAN WAJIB:
- Kalimat PERTAMA setiap caption adalah HOOK: pertanyaan yang bikin penasaran ATAU fakta mengejutkan dari naskah.
  DILARANG membuka dengan ringkasan datar seperti "Video ini membahas..." atau "Yuk simak...".
- Hanya pakai fakta yang ADA di naskah. Jangan menambah klaim, angka, atau tahun baru. Jangan clickbait bohong.
- Emoji secukupnya (maksimal 3 per caption).
- Pakai kata kunci yang dicari orang (nama tokoh/tempat/peristiwa + kata seperti "sejarah", "fakta", "asal-usul").
- Setiap caption WAJIB diakhiri (sebelum hashtag) satu pertanyaan yang mengajak penonton berkomentar.
- Topik tragedi/perang: nada netral dan hormat, jangan terkesan merayakan korban.
- JUDUL YOUTUBE (dan judul alternatif) WAJIB berupa pertanyaan atau kontradiksi yang memancing penasaran, dengan nama
  tempat/tokoh/benda utama di dalamnya (contoh: "Kenapa Natuna Masuk Indonesia, Bukan Malaysia?",
  "Kenapa Pulau Timor Terbagi Dua?"). DILARANG membuka judul dengan kata "Sejarah" atau pola "Sejarah X:", karena di
  statistik akun judul seperti itu hanya dapat 3-35 views walau videonya ditonton sampai habis.
- JUMLAH HASHTAG per platform: YouTube 8-10, Facebook 6-8, TikTok 6-8, Instagram TEPAT 5 (batas maksimal Instagram).
  Campur 2 hashtag umum (pilih dari {umum}), hashtag spesifik topik, dan hashtag kata kunci pencarian yang ramai.
- Jika topik membahas suatu daerah/tempat, salah satu hashtag spesifik WAJIB nama daerah itu atau hal yang sangat terkait
  (misal #timor, #ntt, #krakatau, #banten), tetap dalam batas jumlah tiap platform. Tulis nama daerah persis dan benar.
- Hashtag huruf kecil tanpa spasi, ejaan BENAR (cek ulang tiap huruf), relevan dengan topik (jangan hashtag umum yang tidak nyambung).

Balas HANYA JSON:
{{
  "judul_youtube": "judul YouTube Shorts maks 70 huruf berupa pertanyaan/kontradiksi, kata kunci utama di 40 huruf pertama, tidak diawali kata Sejarah (tanpa #Shorts)",
  "judul_alternatif": ["2 judul lain dengan sudut berbeda, aturan sama"],
  "youtube": "deskripsi YouTube 2 paragraf pendek kaya kata kunci (hook dulu), lalu ajakan subscribe dan pertanyaan pancingan komentar, lalu 8-10 hashtag",
  "instagram": "hook 1 baris, baris kosong, 2-3 kalimat pendek isi menarik, baris kosong, ajakan simpan/bagikan/follow + pertanyaan pancingan komentar, baris kosong, tepat 5 hashtag",
  "facebook": "gaya ngobrol 2-4 kalimat, akhiri dengan pertanyaan untuk memancing komentar, lalu 6-8 hashtag",
  "tiktok": "maks 150 huruf: hook + pertanyaan pancingan komentar (hashtag tidak dihitung), lalu 6-8 hashtag",
  "fakta_kartu": "SATU fakta paling mengejutkan dari naskah, 1 kalimat utuh maks 120 huruf, untuk kartu gambar",
  "caption_foto": "caption postingan FOTO Facebook (beda dari caption video): 1-2 kalimat menggoda tentang fakta itu, ajak nonton videonya di halaman ini, akhiri pertanyaan pancingan komentar, lalu 6-8 hashtag"
}}"""

LIMIT = {"youtube": 4500, "instagram": 2100, "facebook": 5000, "tiktok": 2000}


def _tags(text):
    return {t.lower() for t in re.findall(r"#\w+", text)}


MAKS_TAG = {"youtube": 10, "instagram": 5, "facebook": 8, "tiktok": 8}  # Instagram allows at most 5 since Dec 2025


def _batasi_tag(t, tetap, maks=5):
    """Keep at most `maks` hashtags; add a general one if fewer than 3."""
    seen, out = [], []
    for tok in re.split(r"(\s+)", t):
        if tok.startswith("#") and re.fullmatch(r"#\w+", tok):
            if tok.lower() in seen or len(seen) >= maks:
                continue
            seen.append(tok.lower())
        out.append(tok)
    t = re.sub(r"[ \t]+\n", "\n", "".join(out)).rstrip()
    extra = [h for h in tetap if h.lower() not in seen][:max(0, 3 - len(seen))]
    return t + (" " + " ".join(extra) if extra else "")


def _awal_sejarah(judul):
    return bool(re.match(r"\s*sejarah\b", judul or "", flags=re.I))


def _buang_sejarah(judul):
    """'Sejarah Natuna: Kenapa Masuk RI?' -> 'Kenapa Masuk RI?' (keeps the part after the colon if it is long enough)."""
    sisa = judul.split(":", 1)[1].strip() if ":" in judul else ""
    if len(sisa) >= 15:
        return sisa
    return re.sub(r"^\s*sejarah\s+", "", judul, flags=re.I).strip()


def tulis(script, cfg, extra_lines=""):
    """Return {"judul_youtube", "judul_alternatif", "captions": {platform: text}} or None on failure."""
    naskah = "\n".join(s.get("narasi", "") for s in script.get("adegan", []))
    from . import rencana

    rv = rencana.cocokkan(script)  # planned video (data/rencana.json): the YouTube title is fixed by the plan
    try:
        d = gemini_json(PROMPT.format(judul=rv["judul_youtube"] if rv else script.get("judul", ""), naskah=naskah[:4000], umum=" ".join(cfg.get("hashtag_tetap", []))), temperature=0.9)
    except Exception as e:  # noqa: BLE001
        print(f"SEO caption gagal, pakai caption bawaan: {e}")
        return None
    tetap = cfg.get("hashtag_tetap", [])
    caps = {}
    for p in ("youtube", "instagram", "facebook", "tiktok"):
        t = str(d.get(p) or "").strip()
        if len(t) < 20:
            print(f"SEO: caption {p} kosong, pakai bawaan")
            return None
        t = _batasi_tag(t, tetap, MAKS_TAG[p])
        if extra_lines and p != "tiktok":
            t += "\n" + extra_lines
        caps[p] = t[:LIMIT[p]]
    judul = re.sub(r"\s*#shorts\b", "", str(d.get("judul_youtube") or ""), flags=re.I).strip()[:80]
    alt = [str(x)[:80] for x in (d.get("judul_alternatif") or []) if x][:2]
    if _awal_sejarah(judul):  # statistik 10-16 Des: judul "Sejarah X:" sepi penonton
        ganti = next((a for a in alt if not _awal_sejarah(a)), "")
        judul = ganti or _buang_sejarah(judul)
    if rv:
        alt = [a for a in [judul] + alt if a and a != rv["judul_youtube"]][:2]
        judul = rv["judul_youtube"]
        print(f"SEO: judul YouTube dari rencana {rv['kode']}")
    print(f"SEO: judul YouTube \"{judul}\"")
    foto = str(d.get("caption_foto") or "").strip()
    return {"judul_youtube": judul or script.get("judul", ""), "judul_alternatif": alt, "captions": caps,
            "fakta_kartu": str(d.get("fakta_kartu") or "").strip()[:160],
            "caption_foto": _batasi_tag(foto, tetap, 8) if len(foto) > 20 else ""}
