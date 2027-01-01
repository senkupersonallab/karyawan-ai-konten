"""Narration objects ("objek kata", ojan 1 Jan 2027): in each Kolase scene, up to 3 small objects for the things the
narration names (e.g. "nelayan", "ikan", "tanpa izin"), each popping up in its own row under the main photo the
moment its word is spoken (motion/src/Kolase.tsx, Rak). They never cover the main photo.

Script field per scene: "objek_kata": [{"kata": "<word as spoken>", "cari": "<English object for a cut-out>",
"emoji": "<one emoji>"}]. Manual scripts without it get it from one Gemini call (isi).
Picture per object (ojan 1 Jan evening: "emot2 itu dri objek buatan gemini biar nyambung dgn konteksnya"):
ojan's saved stickers ("stiker <nama>", and every object picture he sent before, saved under its word) -> a picture he
makes in Gemini (stage 1 sends a prompt "🔎 OBJEK k ADEGAN n (kata)", at most config "objek_kata_gemini" per video,
default 6; a grey tile holds the place in the layout preview) -> the Noto emoji when he sends none or the cap is reached
(people, who have no fitting emoji, are then left out). No stock-photo cut-outs: they rarely matched the context.
"""
import json
import os

PROMPT_ATURAN = """- "objek_kata": daftar 2-3 objek pendukung untuk hal yang DISEBUT di narasi adegan itu, urut sesuai urutan diucapkan:
  [{"kata": "1 kata yang PERSIS ada di narasi (misal "nelayan", "ikan", "izin")", "cari": "1-2 kata benda BAHASA INGGRIS untuk
  potongan foto SATU benda nyata (misal "fisherman", "tuna fish", "fishing boat"), atau "" jika lebih jelas sebagai simbol",
  "emoji": "1 emoji Unicode yang paling mewakili (misal "🚫" untuk larangan/tanpa izin, "📄" untuk surat izin)"}].
  Usahakan 2-3 per adegan. Pilih hal yang bisa digambar jelas: orang (nelayan, petugas), hewan, benda, kendaraan, uang,
  dokumen, atau kata yang punya benda/simbol jelas (mancing -> 🎣 alat pancing, dilarang/tanpa izin -> 🚫, denda -> 💸,
  ditahan -> borgol, izin -> 📄 surat). BUKAN kata yang tidak bisa digambar (batas, aturan, generasi, keselamatan,
  kedaulatan), BUKAN kata sambung atau angka, dan BUKAN tempat atau alam luas (laut, pulau, wilayah, perairan: itu sudah
  ditunjukkan foto/peta).
  "emoji" harus menunjukkan BENDA YANG SAMA (🐟 untuk ikan, 🚢 untuk kapal); kalau tidak ada emoji yang benar-benar sama
  (misal nelayan, petugas patroli), isi "". Untuk orang isi "cari" dengan "" (foto orang sulit dipotong rapi).
  "gemini": WAJIB, deskripsi BAHASA INGGRIS singkat satu orang/benda untuk digambar di Gemini, SESUAI KONTEKS naskah
  (zaman, tempat, jenis): misal "small wooden Indonesian fishing boat" (bukan kapal pesiar), "Indonesian fisherman
  holding a fishing net", "red prohibition sign over a fishing net", "stack of Indonesian rupiah banknotes".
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
MAKS_GEMINI = 6  # objects per video that wait for a picture ojan makes in Gemini (config "objek_kata_gemini")
GAYA_GEMINI = ("One subject only, centered, the whole subject visible (the whole body for a person) with space around it, "
               "isolated on a plain pure white background, realistic colourful illustration, soft light. "
               "No text, no letters, no logo, no watermark.")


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
        out.append({"kata": kata[:24], "cari": str(o.get("cari") or "").strip()[:40], "emoji": str(o.get("emoji") or "").strip()[:8],
                    "gemini": str(o.get("gemini") or "").strip()[:120]})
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


def ambil(script, dest, log=print, cek=True, maks_gemini=None):
    """One list per scene of {"kata", "gambar": Pic | None, "emoji": EmojiAsset | None} for the Kolase props.
    Objects waiting for ojan's Gemini picture also carry "gemini" {"k", "prompt", "nama"} and "cadangan" (the emoji
    used when no picture comes)."""
    from . import kolase, stiker_milik
    from .motion import emoji_asset

    if maks_gemini is None:
        from .common import load_config

        maks_gemini = int(load_config().get("objek_kata_gemini", MAKS_GEMINI))
    adegan = script.get("adegan") or []
    semua = [(i, j, o) for i, sc in enumerate(adegan) for j, o in enumerate(sc.get("objek_kata") or [])]
    simpanan, pas = {}, {}
    try:
        simpanan = stiker_milik.muat()
        pas = stiker_milik.pasangkan({n: o["kata"] for n, (_, _, o) in enumerate(semua)}, simpanan, log)
    except Exception as e:  # noqa: BLE001
        log(f"  objek kata: stiker milikmu tidak terbaca: {e}")
    gambar = {}
    for n, (i, j, o) in enumerate(semua):  # 1. a picture ojan already has for this object
        if n in pas:
            got = stiker_milik.ambil(pas[n], simpanan[pas[n]], dest, kolase.cutout_sticker, log)
            if got:
                gambar[n] = {"src": f"work/{got[0].name}", "w": got[1], "h": got[2]}
    # 2. Gemini prompts for the rest, up to the cap: people (no emoji fits) first, then in order of the story;
    # one prompt per word, so "ikan" in two scenes needs one picture
    sisa = [n for n, (_, _, o) in enumerate(semua) if n not in gambar]
    urut = sorted(sisa, key=lambda n: (bool(semua[n][2]["emoji"]), n))
    minta, kata_minta = set(), {}
    for n in urut:
        k = semua[n][2]["kata"].lower()
        if k in kata_minta:
            continue
        if len(kata_minta) >= maks_gemini:
            break
        kata_minta[k] = n
        minta.add(n)
    out = [[] for _ in adegan]
    for n, (i, j, o) in enumerate(semua):
        emoji = emoji_asset(o["emoji"], dest) if o["emoji"] and n not in gambar else None
        k = o["kata"].lower()
        if n in gambar:
            out[i].append({"kata": o["kata"], "gambar": gambar[n], "emoji": None})
            asal = "gambar milikmu"
        elif k in kata_minta:
            m = kata_minta[k]
            gi, gj, go = semua[m]
            out[i].append({"kata": o["kata"], "gambar": _tunggu(dest, i, j, o["kata"]), "cadangan": emoji,
                           "gemini": {"n": gi + 1, "k": gj + 1, "nama": go["kata"].lower(),
                                      "prompt": f"{_deskripsi(go, adegan[gi])}. {GAYA_GEMINI}",
                                      "kirim": n == m}})
            asal = "menunggu gambar Gemini" + ("" if n == m else f" (sama dengan adegan {gi + 1})")
        elif emoji:
            out[i].append({"kata": o["kata"], "gambar": None, "emoji": emoji})
            asal = "emoji (batas gambar Gemini tercapai)"
        else:
            asal = "-"
        log(f"  adegan {i + 1} '{o['kata']}': {asal}")
    return out


def _deskripsi(o, sc):
    """What ojan asks Gemini to draw: the script's English description, else the search word, else the Indonesian word
    with the scene's narration as context (Gemini understands Indonesian)."""
    if o.get("gemini") or o.get("cari"):
        return o.get("gemini") or o["cari"]
    return f'{o["kata"]}, as in this Indonesian narration: "{str(sc.get("narasi") or "")[:140]}"'


def _tunggu(dest, i, j, kata):
    """Grey placeholder tile for an object that waits for ojan's Gemini picture (layout preview only)."""
    from PIL import Image, ImageDraw

    from .pratinjau import _font

    im = Image.new("RGBA", (420, 420), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 410, 410], 40, fill=(176, 176, 176, 255), outline=(255, 255, 255, 255), width=10)
    d.text((210, 170), "Gemini", font=_font(54), fill=(70, 70, 70), anchor="mm")
    d.text((210, 250), kata[:14], font=_font(44), fill=(40, 40, 40), anchor="mm")
    f = dest / f"ok_tunggu{i}_{j}.png"
    im.save(f)
    return {"src": f"work/{f.name}", "w": 420, "h": 420}


def pasang_gemini(items, dest, log=print):
    """Stage 2: put ojan's Gemini pictures ("🔎 OBJEK k ADEGAN n" replies) in place of the grey tiles; tiles without a
    picture get their emoji back (people, with no emoji, are dropped). An object on white becomes a cut-out, anything
    else is used as it is. The worker also saved each picture as ojan's sticker under its word, for later videos."""
    from . import foto_kiriman, kolase

    tunggu = any(o.get("gemini") for it in items for o in it.get("objekKata") or [])
    if not tunggu:
        return
    kiriman = foto_kiriman.unduh_objek(foto_kiriman.muat_objek(), dest, log)
    for i, it in enumerate(items):
        baru = []
        for o in it.get("objekKata") or []:
            g = o.get("gemini")
            if not g:
                baru.append(o)
                continue
            kunci = f"{g.get('n', i + 1)}.{g['k']}"
            f = kiriman.get(kunci)
            if not f:
                if o.get("cadangan"):
                    baru.append({"kata": o["kata"], "gambar": None, "emoji": o["cadangan"]})
                    log(f"  adegan {i + 1} objek '{o['kata']}': gambar Gemini tidak dikirim, pakai emoji")
                else:
                    log(f"  adegan {i + 1} objek '{o['kata']}': gambar Gemini tidak dikirim, objek dilewati")
                continue
            png = dest / f"okg{kunci.replace('.', '_')}.png"
            if png.exists():
                wh = kolase._size(png)
            else:
                wh = kolase.cutout_sticker(f, png, log) if foto_kiriman.latar_putih(f) else None
            gb = {"src": f"work/{png.name}", "w": wh[0], "h": wh[1]} if wh else \
                {"src": f"work/{f.name}", "w": kolase._size(f)[0], "h": kolase._size(f)[1]}
            baru.append({"kata": o["kata"], "gambar": gb, "emoji": None})
            log(f"  adegan {i + 1} objek '{o['kata']}': gambar Gemini kirimanmu dipakai")
        it["objekKata"] = baru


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
