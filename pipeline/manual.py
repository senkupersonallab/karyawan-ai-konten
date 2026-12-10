"""Manual script mode: ojan writes the script in a Claude chat and sends the JSON via Telegram /naskah
(or the generate.yml 'naskah' input). Gemini is skipped entirely."""
import json
import re

GAYA = ("kolase", "scrapbook", "motion", "info", "cerita", "kartun", "gelap")
POSES = ("menyapa", "menjelaskan", "berpikir", "terkejut", "mencari", "jempol", "lari")
MUSIK = ("ceria", "misteri", "tenang")


def _extract_json(text):
    text = text.strip()
    text = re.sub(r"^/naskah(@\w+)?", "", text).strip()
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    a, b = text.find("{"), text.rfind("}")
    if a < 0 or b <= a:
        raise ValueError("Tidak ada JSON di pesan. Salin seluruh jawaban Claude yang diawali { dan diakhiri }.")
    raw = text[a:b + 1]
    raw = raw.replace("“", '"').replace("”", '"').replace("’", "'")  # phone keyboards
    try:
        return json.loads(raw)
    except json.JSONDecodeError as e:
        hint = raw[max(0, e.pos - 40):e.pos + 40].replace("\n", " ")
        raise ValueError(f"JSON rusak/terpotong di sekitar: …{hint}…\n"
                         "Kemungkinan pesannya terpotong karena terlalu panjang. Kirim sebagai file .txt dengan caption /naskah.") from e


def parse_naskah(text, cfg):
    d = _extract_json(text)
    if not isinstance(d, dict):
        raise ValueError("JSON harus berupa objek { ... }.")
    errors = []
    judul = str(d.get("judul") or "").strip()
    if not judul:
        errors.append('- "judul" kosong.')
    adegan = d.get("adegan")
    if not isinstance(adegan, list) or not adegan:
        errors.append('- "adegan" harus berupa daftar adegan.')
        adegan = []
    elif not 3 <= len(adegan) <= 14:
        errors.append(f"- Jumlah adegan {len(adegan)}; harus 3 sampai 14.")
    for i, sc in enumerate(adegan, 1):
        if not isinstance(sc, dict) or not str(sc.get("narasi") or "").strip():
            errors.append(f'- Adegan {i} tidak punya "narasi".')
    kata = sum(len(str(sc.get("narasi", "")).split()) for sc in adegan if isinstance(sc, dict))
    if adegan and kata > 260:
        errors.append(f"- Narasi terlalu panjang ({kata} kata, maksimal ±200 supaya video di bawah 90 detik).")
    gaya = str(d.get("gaya") or "").strip().lower()
    if gaya and gaya not in GAYA:
        errors.append(f'- "gaya" tidak dikenal: {gaya}. Pilih: {", ".join(GAYA)}.')
    if errors:
        raise ValueError("\n".join(errors))

    for sc in adegan:
        sc["narasi"] = str(sc["narasi"]).strip()
        sc.setdefault("prompt_gambar", "")
        if str(sc.get("pose", "")).lower() not in POSES:
            sc["pose"] = ""
        if isinstance(sc.get("emoji"), str):
            sc["emoji"] = [sc["emoji"]]
    d["judul"] = judul
    d["adegan"] = adegan
    d["gaya"] = gaya
    d["musik"] = str(d.get("musik") or "").lower() if str(d.get("musik") or "").lower() in MUSIK else "ceria"
    d.setdefault("caption", judul)
    tags = d.get("hashtag") or []
    if isinstance(tags, str):
        tags = tags.split()
    d["hashtag"] = ["#" + t.lstrip("#") for t in tags if str(t).strip()]
    d.setdefault("catatan_fakta", "Naskah manual (ditulis lewat Claude).")
    d["tema"] = str(d.get("tema") or "naskah manual")
    from .generate import add_follow

    add_follow(d, cfg)
    return d
