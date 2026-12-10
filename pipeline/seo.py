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
- Hashtag huruf kecil tanpa spasi, ejaan BENAR (cek ulang tiap huruf), relevan dengan topik (jangan hashtag umum yang tidak nyambung).

Balas HANYA JSON:
{{
  "judul_youtube": "judul YouTube Shorts maks 70 huruf, ada kata kunci utama di depan, bikin penasaran (tanpa #Shorts)",
  "judul_alternatif": ["2 judul lain dengan sudut berbeda"],
  "youtube": "deskripsi YouTube 2 paragraf pendek kaya kata kunci (hook dulu), lalu ajakan subscribe, lalu 3-5 hashtag",
  "instagram": "hook 1 baris, baris kosong, 2-3 kalimat pendek isi menarik, baris kosong, ajakan simpan/bagikan/follow, baris kosong, 8-12 hashtag campuran populer dan spesifik",
  "facebook": "gaya ngobrol 2-4 kalimat, akhiri dengan pertanyaan untuk memancing komentar, lalu 2-4 hashtag",
  "tiktok": "maks 150 huruf: hook + pertanyaan pancingan komentar, lalu 3-5 hashtag"
}}"""

LIMIT = {"youtube": 4500, "instagram": 2100, "facebook": 5000, "tiktok": 2000}


def _tags(text):
    return {t.lower() for t in re.findall(r"#\w+", text)}


def tulis(script, cfg, extra_lines=""):
    """Return {"judul_youtube", "judul_alternatif", "captions": {platform: text}} or None on failure."""
    naskah = "\n".join(s.get("narasi", "") for s in script.get("adegan", []))
    try:
        d = gemini_json(PROMPT.format(judul=script.get("judul", ""), naskah=naskah[:4000]), temperature=0.9)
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
        missing = [h for h in tetap if h.lower() not in _tags(t)]
        if missing:
            t += ("\n" if p != "tiktok" else " ") + " ".join(missing)
        if extra_lines and p != "tiktok":
            t += "\n" + extra_lines
        caps[p] = t[:LIMIT[p]]
    judul = re.sub(r"\s*#shorts\b", "", str(d.get("judul_youtube") or ""), flags=re.I).strip()[:80]
    alt = [str(x)[:80] for x in (d.get("judul_alternatif") or []) if x][:2]
    print(f"SEO: judul YouTube \"{judul}\"")
    return {"judul_youtube": judul or script.get("judul", ""), "judul_alternatif": alt, "captions": caps}
