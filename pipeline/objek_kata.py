"""Narration objects ("objek kata", ojan 1 Jan 2027): in each Kolase scene, up to 3 small objects for the things the
narration names (e.g. "nelayan", "ikan", "tanpa izin"), each popping up in its own row under the main photo the
moment its word is spoken (motion/src/Kolase.tsx, Rak). They never cover the main photo.

Script field per scene: "objek_kata": [{"kata": "<word as spoken>", "cari": "<English object for a cut-out>",
"emoji": "<one emoji>"}]. Manual scripts without it get it from one Gemini call (isi).
Picture per object, first that works: ojan's saved stickers ("stiker <nama>") -> Pixabay photo cut out (rembg) and
checked by Gemini -> the Noto emoji (animated when Google has the animation).
"""
import json
import os

PROMPT_ATURAN = """- "objek_kata": daftar 2-3 objek pendukung untuk hal yang DISEBUT di narasi adegan itu, urut sesuai urutan diucapkan:
  [{"kata": "1 kata yang PERSIS ada di narasi (misal "nelayan", "ikan", "izin")", "cari": "1-2 kata benda BAHASA INGGRIS untuk
  potongan foto SATU benda nyata (misal "fisherman", "tuna fish", "fishing boat"), atau "" jika lebih jelas sebagai simbol",
  "emoji": "1 emoji Unicode yang paling mewakili (misal "🚫" untuk larangan/tanpa izin, "📄" untuk surat izin)"}].
  HANYA benda nyata yang bisa digambar jelas: orang (nelayan, petugas), hewan, benda, kendaraan, uang, dokumen, atau
  larangan (tanda 🚫). BUKAN kata abstrak (batas, aturan, generasi, keselamatan, pelayaran, penahanan), BUKAN kata sambung,
  kata kerja umum, angka, dan BUKAN tempat atau alam luas (laut, pulau, wilayah: itu sudah ditunjukkan foto/peta).
  "emoji" harus menunjukkan BENDA YANG SAMA (🐟 untuk ikan, 🚢 untuk kapal); kalau tidak ada emoji yang benar-benar sama
  (misal nelayan, petugas patroli), isi "". Untuk orang isi "cari" dengan "" (foto orang sulit dipotong rapi).
  Jangan ulang benda yang sama dengan adegan sebelumnya. Boleh [] jika adegan tidak menyebut benda nyata.
"""

PROMPT_ISI = """Kamu membantu video pendek edukasi "Tau Dikit". Untuk tiap adegan di bawah, pilih objek pendukung yang
muncul di layar tepat saat katanya diucapkan, supaya penonton langsung paham apa yang dibicarakan.
Aturan:
""" + PROMPT_ATURAN + """
Adegan (nomor: narasi):
{adegan}

Jawab JSON: {"adegan": [{"no": 1, "objek_kata": [...]}, ...]} untuk SEMUA adegan."""

MAKS = 3


def _bersih(daftar, narasi):
    """Keep well-formed items whose word really is in the narration, at most MAKS."""
    low = " " + str(narasi or "").lower() + " "
    out = []
    for o in daftar if isinstance(daftar, list) else []:
        if not isinstance(o, dict):
            continue
        kata = str(o.get("kata") or "").strip()
        if not kata or kata.lower().split()[0][:4] not in low:
            continue
        out.append({"kata": kata[:24], "cari": str(o.get("cari") or "").strip()[:40], "emoji": str(o.get("emoji") or "").strip()[:8]})
    return out[:MAKS]


def isi(script, log=print, tanya=None):
    """Fill "objek_kata" in every scene that lacks it (one Gemini call). Scenes that already have it keep theirs."""
    adegan = script.get("adegan") or []
    kosong = [i for i, sc in enumerate(adegan) if isinstance(sc, dict) and "objek_kata" not in sc]
    if kosong:
        from .common import gemini_json

        tanya = tanya or (lambda p: gemini_json(p, temperature=0.4, tries=3, timeout=90, cadangan=True))
        teks = "\n".join(f"{i + 1}: {adegan[i].get('narasi', '')}" for i in kosong)
        try:
            d = tanya(PROMPT_ISI.replace("{adegan}", teks))
            for x in d.get("adegan", []) if isinstance(d, dict) else []:
                i = int(x.get("no", 0)) - 1
                if i in kosong:
                    adegan[i]["objek_kata"] = x.get("objek_kata") or []
        except Exception as e:  # noqa: BLE001
            log(f"objek kata: Gemini tidak bisa memilih objek ({str(e)[:120]}), video tanpa objek kata")
    for sc in adegan:
        if isinstance(sc, dict):
            sc["objek_kata"] = _bersih(sc.get("objek_kata"), sc.get("narasi"))
    log("objek kata: " + " | ".join(",".join(o["kata"] for o in sc.get("objek_kata", [])) or "-" for sc in adegan))
    return script


def ambil(script, dest, log=print, cek=True):
    """One list per scene of {"kata", "gambar": Pic | None, "emoji": EmojiAsset | None} for the Kolase props."""
    from . import kolase, stiker_milik
    from .motion import emoji_asset

    key = (os.environ.get("PIXABAY_API_KEY") or "").strip()
    adegan = script.get("adegan") or []
    semua = [(i, j, o) for i, sc in enumerate(adegan) for j, o in enumerate(sc.get("objek_kata") or [])]
    simpanan, pas = {}, {}
    try:
        simpanan = stiker_milik.muat()
        pas = stiker_milik.pasangkan({n: o["cari"] or o["kata"] for n, (_, _, o) in enumerate(semua)}, simpanan, log)
    except Exception as e:  # noqa: BLE001
        log(f"  objek kata: stiker milikmu tidak terbaca: {e}")
    used, out = set(), [[] for _ in adegan]
    for n, (i, j, o) in enumerate(semua):
        sc, gambar, emoji = adegan[i], None, None
        if n in pas:
            got = stiker_milik.ambil(pas[n], simpanan[pas[n]], dest, kolase.cutout_sticker, log)
            if got:
                gambar = {"src": f"work/{got[0].name}", "w": got[1], "h": got[2]}
        if not gambar and o["cari"] and key:
            for t in range(2):
                raw = kolase.pixabay_photo(o["cari"], dest / f"ok{i}_{j}_raw.jpg", key, used, log)
                if not raw:
                    break
                try:
                    wh = kolase.cutout_sticker(raw, dest / f"ok{i}_{j}.png", log)
                except Exception as e:  # noqa: BLE001
                    log(f"  objek kata '{o['cari']}': gagal dipotong ({e})")
                    wh = None
                if wh and cek:
                    # an unchecked cut-out is not used (Gemini busy or out of quota): the emoji is safer (22 Des lesson)
                    if kolase.cocok_gambar(dest / f"ok{i}_{j}.png", sc, o["cari"], "stiker", log) is not True:
                        wh = None
                if wh:
                    gambar = {"src": f"work/ok{i}_{j}.png", "w": wh[0], "h": wh[1]}
                    break
        if not gambar and o["emoji"]:
            emoji = emoji_asset(o["emoji"], dest)
        if gambar or emoji:
            out[i].append({"kata": o["kata"], "gambar": gambar, "emoji": emoji})
        else:  # no fitting picture: an object ojan could make in Gemini (white background)
            script.setdefault("_objek_tanpa_gambar", []).append({"adegan": i + 1, "kata": o["kata"]})
        log(f"  adegan {i + 1} '{o['kata']}': {'foto potong' if gambar and n not in pas else 'stiker milikmu' if gambar else 'emoji' if emoji else '-'}")
    return out


def terapkan(props, script, dest, log=print, cek=True):
    """Fill props["scenes"][k]["objekKata"]."""
    isi(script, log)
    for item, lst in zip(props["scenes"], ambil(script, dest, log, cek)):
        if lst:
            item["objekKata"] = lst
    return props


if __name__ == "__main__":  # quick look: python -m pipeline.objek_kata naskah.json
    import sys

    s = json.loads(open(sys.argv[1], encoding="utf-8").read())
    print(json.dumps(isi(s)["adegan"], ensure_ascii=False, indent=1)[:3000])
