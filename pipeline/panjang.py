"""Long horizontal video (16:9, 8-10 min) from a script ojan writes with Claude and a voice he makes himself
(Google AI Studio Text to speech). Shorts are not touched by anything here.

1. baca_naskah(): the script file (NASKAH TAU DIKIT ... BLOK n. NAMA ... SARAN VISUAL ... LIMA GAMBAR GEMINI ... CHAPTER).
2. selaraskan(): Whisper (faster-whisper, free, CPU) listens to the voice; its words are matched to the script words, so
   every script word gets a start/end time even where Whisper misheard it. Subtitles use the script's own spelling.
3. bagi_adegan(): every block is cut into scenes of about 6-12 s at sentence ends; a picture changes with each scene.
"""
import difflib
import json
import re
import unicodedata
from pathlib import Path

ANGKA = {"nol": "0"}


def _norm(w):
    w = unicodedata.normalize("NFKD", str(w)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"[^a-z0-9]+", "", w)


def baca_naskah(teks):
    """-> {"judul", "thumbnail", "blok": [{"no", "nama", "teks"}], "visual": {no: str}, "gemini": [str], "chapter": [str]}"""
    teks = teks.replace("\r\n", "\n")
    judul = re.search(r"^NASKAH TAU DIKIT:\s*(.+)$", teks, re.M)
    thumb = re.search(r"^Teks thumbnail:\s*(.+)$", teks, re.M)
    bagian = re.split(r"^SARAN VISUAL PER BLOK.*$", teks, maxsplit=1, flags=re.M)
    badan, ekor = bagian[0], (bagian[1] if len(bagian) > 1 else "")
    blok = []
    for m in re.finditer(r"^BLOK (\d+)\.\s*(.+?)\s*$\n(.*?)(?=^BLOK \d+\.|^=====|\Z)", badan, re.M | re.S):
        isi = "\n\n".join(p.strip() for p in m.group(3).strip().split("\n\n") if p.strip())
        blok.append({"no": int(m.group(1)), "nama": m.group(2).strip().title(), "teks": isi})
    if not blok:
        raise ValueError("Naskah tidak punya baris 'BLOK 1. NAMA'.")
    visual = {int(n): v.strip() for n, v in re.findall(r"^Blok (\d+):\s*(.+)$", ekor, re.M)}
    gem = re.search(r"^LIMA GAMBAR GEMINI.*?$\n(.*?)(?=^CHAPTER|\Z)", ekor, re.M | re.S)
    gemini = [g.strip() for g in re.findall(r"^\d+\.\s*(.+)$", gem.group(1), re.M)] if gem else []
    chap = re.search(r"^CHAPTER YOUTUBE.*?$\n(.*?)(?=^=====|\Z)", ekor, re.M | re.S)
    chapter = [re.sub(r"^\d{1,2}:\d{2}\s*", "", c).strip() for c in chap.group(1).strip().split("\n") if c.strip()] if chap else []
    return {"judul": judul.group(1).strip() if judul else blok[0]["nama"], "thumbnail": thumb.group(1).strip() if thumb else "",
            "blok": blok, "visual": visual, "gemini": gemini, "chapter": chapter}


def _whisper(audio, model="small", log=print):
    from faster_whisper import WhisperModel

    import subprocess

    import numpy as np

    # decode with ffmpeg ourselves (faster-whisper's own decoder breaks with some PyAV versions)
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(audio), "-f", "s16le", "-ac", "1", "-ar", "16000", "-"],
                         capture_output=True, check=True).stdout
    pcm = np.frombuffer(raw, np.int16).astype(np.float32) / 32768.0
    m = WhisperModel(model, device="cpu", compute_type="int8")
    segs, info = m.transcribe(pcm, language="id", word_timestamps=True, vad_filter=False, beam_size=5)
    out = []
    for s in segs:
        for w in s.words or []:
            out.append((float(w.start), float(w.end), w.word.strip()))
    log(f"  whisper: {len(out)} kata, {info.duration:.0f} detik")
    return out, float(info.duration)


def cocokkan(naskah_kata, dengar, durasi):
    """Give every script word (str) a time from the heard words [(s, e, w)]. Unmatched runs are spread between the
    matched neighbours by word length. -> [(s, e, kata)] in script order, and the share of words matched."""
    a = [_norm(w) for w in naskah_kata]
    b = [_norm(w[2]) for w in dengar]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    waktu = [None] * len(a)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            s, e, _ = dengar[blk.b + k]
            waktu[blk.a + k] = (s, e)
    cocok = sum(1 for t in waktu if t) / max(len(a), 1)
    # near-misses (whisper wrote "seribu dua ratus" as "1.200", or split/merged words): replace-blocks of equal span
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "replace" and j2 > j1:
            s0, e0 = dengar[j1][0], dengar[j2 - 1][1]
            _sebar(naskah_kata, waktu, i1, i2, s0, e0)
    i = 0
    while i < len(a):  # what is still missing: spread between neighbours
        if waktu[i]:
            i += 1
            continue
        j = i
        while j < len(a) and not waktu[j]:
            j += 1
        s0 = waktu[i - 1][1] if i else 0.0
        e0 = waktu[j][0] if j < len(a) else durasi
        _sebar(naskah_kata, waktu, i, j, s0, max(e0, s0 + 0.05))
        i = j
    out, prev = [], 0.0
    for w, (s, e) in zip(naskah_kata, waktu):  # keep times in order
        s = max(s, prev)
        e = max(e, s + 0.05)
        out.append((round(s, 3), round(e, 3), w))
        prev = s
    return out, cocok


def _sebar(kata, waktu, i1, i2, s0, e0):
    tot = sum(len(kata[k]) + 1 for k in range(i1, i2)) or 1
    acc = 0
    for k in range(i1, i2):
        a = s0 + (e0 - s0) * acc / tot
        acc += len(kata[k]) + 1
        waktu[k] = (a, s0 + (e0 - s0) * acc / tot)


def selaraskan(naskah, audio, model="small", log=print):
    """-> words [{"start","end","text","blok"}], blok times [{"no","nama","start","end"}], match share, duration."""
    kata, milik = [], []
    for b in naskah["blok"]:
        for w in b["teks"].split():
            kata.append(w)
            milik.append(b["no"])
    dengar, durasi = _whisper(audio, model, log)
    waktu, cocok = cocokkan(kata, dengar, durasi)
    words = [{"start": s, "end": e, "text": w, "blok": n} for (s, e, w), n in zip(waktu, milik)]
    blok = []
    for b in naskah["blok"]:
        ws = [w for w in words if w["blok"] == b["no"]]
        blok.append({"no": b["no"], "nama": b["nama"], "start": ws[0]["start"], "end": ws[-1]["end"]})
    log(f"  selaras: {cocok:.0%} kata naskah terdengar persis")
    return words, blok, cocok, durasi


def bagi_adegan(naskah, words, durasi, target=(6.0, 12.0)):
    """Cut every block into scenes at sentence ends, each about 6-12 s. -> [{"blok", "start", "end", "teks"}]"""
    adegan = []
    for b in naskah["blok"]:
        ws = [w for w in words if w["blok"] == b["no"]]
        kal, cur = [], []
        for w in ws:  # sentences
            cur.append(w)
            if re.search(r"[.!?]$", w["text"]):
                kal.append(cur)
                cur = []
        if cur:
            kal.append(cur)
        grup = []
        for k in kal:
            if grup and (k[-1]["end"] - grup[-1][0]["start"] <= target[1] or grup[-1][-1]["end"] - grup[-1][0]["start"] < target[0]):
                grup[-1] = grup[-1] + k
            else:
                grup.append(k)
        if len(grup) > 1 and grup[-1][-1]["end"] - grup[-1][0]["start"] < target[0] * 0.7:  # tiny tail: join the one before
            ekor = grup.pop()
            grup[-1] = grup[-1] + ekor
        for g in grup:
            adegan.append({"blok": b["no"], "start": g[0]["start"], "end": g[-1]["end"], "teks": " ".join(w["text"] for w in g)})
    for i, a in enumerate(adegan):  # no gaps: a scene lasts until the next one starts (pauses included)
        a["start"] = 0.0 if i == 0 else a["start"]
        a["end"] = adegan[i + 1]["start"] if i + 1 < len(adegan) else durasi
    return adegan


def chapter_youtube(naskah, blok):
    """YouTube chapter lines "00:00 Name". The script's chapter list can be shorter than the blocks (two blocks in one
    chapter): each name goes to the block whose title fits it best, in order; a block without a name joins the chapter
    before it."""
    nama = naskah.get("chapter") or []
    if not nama:
        pasang = [(b, b["nama"]) for b in blok]
    elif len(nama) >= len(blok):
        pasang = list(zip(blok, nama))
    else:
        pasang, j = [], 0
        for i, n in enumerate(nama):
            akhir = len(blok) - (len(nama) - i)
            calon = range(j, akhir + 1) if i else range(0, 1)
            k = max(calon, key=lambda c: difflib.SequenceMatcher(None, _norm(n), _norm(blok[c]["nama"])).ratio())
            pasang.append((blok[k], n))
            j = k + 1
    out = []
    for i, (b, n) in enumerate(pasang):
        t = 0 if i == 0 else int(b["start"])
        out.append(f"{t // 60:02d}:{t % 60:02d} {n}")
    return out


# ---------------------------------------------------------------- visuals per scene (Gemini, free)
PROMPT_VISUAL = """Kamu sutradara video dokumenter YouTube mendatar 16:9 bergaya KOLASE: foto asli di bingkai putih dengan selotip,
peta kertas asli, label mesin ketik, coretan tangan merah, angka besar, daftar poin, garis waktu, dan beberapa ilustrasi Gemini.
Judul video: "{judul}".

Berikut adegan-adegan video (sudah dipotong sesuai suara). Untuk SETIAP adegan tentukan visualnya.
Saran visual dari penulis naskah per blok (ikuti sebisanya):
{saran}

Gambar Gemini yang akan dibuat sendiri oleh pemilik channel (nomor: isi):
{gemini}
Pasang setiap gambar Gemini TEPAT di satu adegan yang paling cocok (pakai blok yang disebut saran visual).

Adegan:
{adegan}

Jawab JSON: {{"subjek": "1-2 kata BAHASA INGGRIS subjek utama video untuk foto umum cadangan, misal \"Borobudur\"", "adegan": [...]}}.
Isi "adegan" dengan daftar objek, satu per adegan, urut, dengan kunci:
- "no": nomor adegan
- "jenis": "foto" (satu foto besar), "dua" (dua foto berdampingan, untuk membandingkan), "peta" (peta asli + foto kecil),
  "gemini" (adegan memakai gambar Gemini), "daftar" (poin-poin yang muncul satu per satu, untuk penjelasan berurutan
  seperti jenis-jenis atau jawaban), "waktu" (garis waktu tahun). Variasikan: jangan lebih dari 3 adegan berurutan berjenis sama.
  Pakai "peta" 2-4 kali saja, "daftar" dan "waktu" hanya kalau narasinya memang menyebut beberapa hal/tahun berurutan.
- "foto": 2-4 kata kunci BAHASA INGGRIS untuk mencari foto asli di Wikimedia Commons (tempat, benda, peristiwa, foto arsip; BUKAN
  orang kecuali tokoh terkenal yang disebut namanya, misal "Thomas Stamford Raffles portrait"). Spesifik, misal
  "Borobudur aerial", "Borobudur relief", "Karmawibhangga relief", "Borobudur 1873". Kata pertama nama tempat/benda utamanya.
  Jangan pakai kata sifat atau suasana (pagi, berkabut, close up). Wajib untuk foto/dua/peta/daftar. Usahakan tiap adegan beda foto.
- "foto2": kata kunci foto kedua untuk "dua", selain itu "".
- "gemini": nomor gambar Gemini (1-5) untuk jenis "gemini", selain itu 0.
- "judul": 1-4 kata pita judul hitam, di sekitar 1 dari 3 adegan, selain itu "".
- "label": label mesin ketik maks 22 huruf (tahun/tempat/nama), atau "". Jangan sama dengan "angka" atau "judul".
- "angka": angka penting dari narasi adegan itu, singkat, misal "123 m", "2.672 relief", "±1.200 tahun", atau "".
- "coretan": 1-2 kata coretan merah yang seru, di 1 dari 4 adegan saja, atau "".
- "lokasi": untuk "peta": {{"nama": "Magelang", "lat": -7.6079, "lon": 110.2038}} koordinat akurat, selain itu null.
- "daftar": untuk "daftar": [{{"teks": "maks 4 kata", "kata": "satu kata PERSIS dari narasi adegan itu saat poin ini disebut"}}], selain itu [].
- "waktu": untuk "waktu": [{{"tahun": "780", "teks": "maks 3 kata keterangan peristiwanya (BUKAN tahun yang ditulis dengan huruf)", "kata": "satu kata PERSIS dari narasi saat tahun ini disebut"}}], selain itu [].
- "aksen": 1-2 kata penting dari narasi adegan untuk diwarnai kuning di subtitle.
Isi semua teks layar dalam Bahasa Indonesia, dan hanya fakta yang ada di narasi."""


def rencana_visual(naskah, adegan, log=print):
    from .common import gemini_json

    saran = "\n".join(f"Blok {n}: {v}" for n, v in sorted(naskah["visual"].items())) or "-"
    gem = "\n".join(f"{i + 1}. {g}" for i, g in enumerate(naskah["gemini"])) or "(tidak ada)"
    teks = "\n".join(f"{i + 1}. [blok {a['blok']}, {a['end'] - a['start']:.0f} detik] {a['teks']}" for i, a in enumerate(adegan))
    d = gemini_json(PROMPT_VISUAL.format(judul=naskah["judul"], saran=saran, gemini=gem, adegan=teks), temperature=0.6, cadangan=True)
    if isinstance(d, dict):
        naskah["subjek"] = str(d.get("subjek") or "").strip()[:40]
    d = d if isinstance(d, list) else d.get("adegan", [])
    per = {int(x.get("no", i + 1)): x for i, x in enumerate(d) if isinstance(x, dict)}
    out = [per.get(i + 1, {"jenis": "foto", "foto": naskah["judul"]}) for i in range(len(adegan))]
    batas, hitung = {"waktu": 2, "daftar": 4, "peta": 4, "dua": 5}, {}
    for x in out:  # the special layouts lose their punch when every other scene uses them
        j = str(x.get("jenis") or "foto")
        hitung[j] = hitung.get(j, 0) + 1
        if hitung[j] > batas.get(j, 999):
            x["jenis"] = "foto"
    log(f"  rencana visual: {len(out)} adegan, " + ", ".join(f"{j} {sum(1 for x in out if x.get('jenis') == j)}"
                                                             for j in ("foto", "dua", "peta", "gemini", "daftar", "waktu")))
    return out


def _waktu_kata(kata, words, a, b):
    """Time of the first word in [a, b) whose spelling matches `kata` (for list items and timeline years)."""
    k = _norm(kata)
    for w in words:
        if a <= w["start"] < b and k and (_norm(w["text"]) == k or (len(k) > 3 and _norm(w["text"]).startswith(k))):
            return w["start"]
    return None


def _ukuran(p):
    from PIL import Image

    with Image.open(p) as im:
        return im.size


def _kecilkan(p, maks=1600):
    """Keep photos at most 1600 px wide (enough for 1080p) so the render stays light."""
    from PIL import Image

    with Image.open(p) as im:
        if im.width > maks or im.mode not in ("RGB", "L"):
            im = im.convert("RGB")
            im.thumbnail((maks, maks))
            im.save(p, "JPEG", quality=90)


def cari_foto(q, sc_teks, dest, used, log=print, umum="", hanya_commons=False):
    """A free photo for the query: Wikimedia Commons first (full query, then shorter: Commons needs every word to match),
    then the other free sources and Pixabay, and last a general photo of the video's main subject (`umum`).
    Gemini checks that it fits the scene."""
    import os

    from . import kolase, sumber_foto

    kata = q.split()
    coba = list(dict.fromkeys([q, " ".join(kata[:3]), " ".join(kata[:2])]))
    ditolak = 0
    for qq in coba:
        got = kolase.commons_photo(qq, dest, used, log, lebar=1600)
        if not got:
            continue
        if not _bisa_dibuka(got[0]):
            continue
        cek = kolase.cocok_gambar(got[0], {"narasi": sc_teks}, q, "foto", log)
        if cek is False or (hanya_commons and cek is not True):
            ditolak += 1
            if ditolak >= 2:
                break
            continue
        hasil = _jadi_foto(got[0], got[3], qq, log)
        if hasil:
            return hasil
    if hanya_commons:  # flat videos: only a checked Commons photo, otherwise the scene stays drawn
        log(f"  foto '{q}': tidak ketemu di Commons")
        return None
    f = sumber_foto.cari(q, dest, used, urutan=("met", "smithsonian", "nasa", "openverse"), log=log)
    if f and _bisa_dibuka(f[0]) and kolase.cocok_gambar(f[0], {"narasi": sc_teks}, q, "foto", log) is not False:
        hasil = _jadi_foto(f[0], f[1], q, log)
        if hasil:
            return hasil
    key = (os.environ.get("PIXABAY_API_KEY") or "").strip()
    for qq in coba[1:] if key else []:
        p = kolase.pixabay_photo(qq, dest, key, used, log)
        if p and _bisa_dibuka(p) and kolase.cocok_gambar(p, {"narasi": sc_teks}, qq, "foto", log) is not False:
            hasil = _jadi_foto(p, "Pixabay", qq, log)
            if hasil:
                return hasil
    if umum:  # a general photo of the subject: a scene with a fitting picture beats an empty one
        for _ in range(2):
            got = kolase.commons_photo(umum, dest, used, log, lebar=1600)
            if got and _bisa_dibuka(got[0]) and kolase.cocok_gambar(got[0], {"narasi": sc_teks}, umum, "foto", log) is not False:
                hasil = _jadi_foto(got[0], got[3], umum, log)
                if hasil:
                    return hasil
    log(f"  foto '{q}': tidak ketemu")
    return None


def _bisa_dibuka(p):
    from PIL import Image

    try:
        with Image.open(p) as im:
            im.verify()
        return True
    except Exception:  # noqa: BLE001
        return False


def _jadi_foto(path, kredit, q, log):
    """Photo props, or None when the download is not a readable picture (then the next source is tried)."""
    try:
        _kecilkan(path)
        w, h = _ukuran(path)
    except Exception as e:  # noqa: BLE001
        log(f"  foto '{q}': file rusak ({type(e).__name__}), coba sumber lain")
        return None
    log(f"  foto '{q}' -> {w}x{h}")
    return {"src": f"work/{path.name}", "w": w, "h": h, **({"kredit": f"Foto: {kredit}"} if kredit else {})}


def bangun_adegan(naskah, words, adegan, rencana, dest, gemini_milik=None, pratinjau=False, log=print):
    """Scene props for KolaseMendatar. gemini_milik: {n: path} of ojan's Gemini pictures; a missing one becomes the scene's
    photo in the video, and an empty numbered frame in the layout preview (pratinjau=True)."""
    gemini_milik = gemini_milik or {}
    used, out = set(), []
    umum = str(naskah.get("subjek") or "")
    # every Gemini picture goes to ONE scene: the first one in the block the script's visual notes name for it
    def no_gemini(r):
        try:
            return int(r.get("gemini") or 0) if str(r.get("jenis")) == "gemini" else 0
        except (TypeError, ValueError):
            return 0

    tempat = {}
    for i, (a, r) in enumerate(zip(adegan, rencana)):
        n = no_gemini(r)
        if not n:
            continue
        cocok_blok = f"gemini {n}" in str(naskah["visual"].get(a["blok"], "")).lower()
        if n not in tempat or (cocok_blok and not tempat[n][1]):
            tempat[n] = (i, cocok_blok)
    for i, r in enumerate(rencana):
        if str(r.get("jenis")) == "gemini" and tempat.get(no_gemini(r), (None,))[0] != i:
            r["jenis"] = "foto"
    for i, (a, r) in enumerate(zip(adegan, rencana)):
        jenis = str(r.get("jenis") or "foto")
        sc = {"start": round(a["start"], 3), "end": round(a["end"], 3), "blok": a["blok"], "jenis": jenis,
              "judul": str(r.get("judul") or "")[:30], "label": str(r.get("label") or "")[:24],
              "coretan": str(r.get("coretan") or "")[:18], "angka": str(r.get("angka") or "")[:16],
              "aksen": [str(x) for x in (r.get("aksen") or [])][:3]}
        if jenis == "gemini":
            try:
                n = int(r.get("gemini") or 0)
            except (TypeError, ValueError):
                n = 0
            sc["geminiNo"] = n
            sc["geminiIde"] = naskah["gemini"][n - 1][:150] if 0 < n <= len(naskah["gemini"]) else ""
            g = gemini_milik.get(n)
            if g:
                import shutil

                g = Path(shutil.copy(g, dest / f"gemini{n}{Path(g).suffix}"))
                _kecilkan(g)
                w, h = _ukuran(g)
                sc["gemini"] = {"src": f"work/{g.name}", "w": w, "h": h}
        q = str(r.get("foto") or "").strip()
        if q:
            sc["foto"] = cari_foto(q, a["teks"], dest / f"foto{i}.jpg", used, log, umum=umum)
        if not q and jenis not in ("waktu",) and umum:
            sc["foto"] = cari_foto(umum, a["teks"], dest / f"foto{i}.jpg", used, log)
        if jenis == "dua" and str(r.get("foto2") or "").strip():
            sc["foto2"] = cari_foto(str(r["foto2"]), a["teks"], dest / f"foto{i}b.jpg", used, log)
        lok = r.get("lokasi")
        if jenis == "peta" and isinstance(lok, dict):
            try:
                sc["lokasi"] = {"nama": str(lok.get("nama", ""))[:28], "lat": float(lok["lat"]), "lon": float(lok["lon"])}
            except (KeyError, TypeError, ValueError):
                pass
        if jenis == "daftar":
            isi = []
            for x in r.get("daftar") or []:
                t = _waktu_kata(str(x.get("kata") or ""), words, a["start"], a["end"])
                isi.append({"teks": str(x.get("teks") or "")[:34], "at": round(t if t is not None else a["start"] + 1, 3)})
            sc["daftar"] = isi[:5]
        if jenis == "waktu":
            isi = []
            for x in r.get("waktu") or []:
                t = _waktu_kata(str(x.get("kata") or x.get("tahun") or ""), words, a["start"], a["end"])
                isi.append({"tahun": str(x.get("tahun") or "")[:10], "teks": str(x.get("teks") or "")[:26],
                            "at": round(t if t is not None else a["start"] + 1, 3)})
            sc["waktu"] = isi[:5]
        # fall back when the planned layout has nothing to show
        if jenis == "gemini" and not sc.get("gemini") and sc.get("foto") and not pratinjau:
            sc["jenis"] = "foto"
        if sc["jenis"] == "dua" and not sc.get("foto2"):
            sc["jenis"] = "foto"
        if sc["jenis"] == "peta" and not sc.get("lokasi"):
            sc["jenis"] = "foto"
        if sc["jenis"] == "daftar" and not sc.get("daftar"):
            sc["jenis"] = "foto"
        if sc["jenis"] == "waktu" and not sc.get("waktu"):
            sc["jenis"] = "foto"
        log(f"  adegan {i + 1} ({sc['jenis']}): foto={'ya' if sc.get('foto') else '-'}")
        out.append(sc)
    return out


def props(naskah, words, blok, scenes, durasi, cfg, audio="work/suara.wav"):
    import random

    bab = [{"no": b["no"], "nama": b["nama"], "start": b["start"], "end": b["end"]} for b in blok]
    return {"title": naskah["judul"], "handle": (cfg.get("sosmed") or {}).get("youtube", {}).get("handle") or cfg.get("handle", "@taudikit.aja"),
            "audio": audio, "music": None, "musicVolume": 0.1,
            "words": [{"start": w["start"], "end": w["end"], "text": w["text"]} for w in words],
            "scenes": scenes, "bab": bab, "duration": round(durasi + 0.8, 3), "varian": random.randrange(10000)}



# ---------------------------------------------------------------- bot stages (workflow panjang.yml)
# data/panjang.json (written by the Cloudflare worker): {"status", "naskah_file_id", "suara": [file_id, ...],
#   "suara_link": Google Drive share link for one big file, "gemini": {"2": file_id, ...}, "run_siapkan": id}
ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "panjang.json"
WORK = ROOT / "out" / "panjang"
PUBLIC = ROOT / "motion" / "public" / "work"


def unduh_tg(file_id, dest):
    import requests

    from .common import env, tg

    import time

    for i in range(4):  # Telegram sometimes resets the connection (26 Des: 2 of 25 pictures lost): retry
        try:
            f = tg("getFile", file_id=file_id)
            r = requests.get(f"https://api.telegram.org/file/bot{env('TELEGRAM_BOT_TOKEN')}/{f['file_path']}", timeout=300)
            r.raise_for_status()
            dest.write_bytes(r.content)
            return dest
        except Exception:  # noqa: BLE001
            if i == 3:
                raise
            time.sleep(5 * (i + 1))


def unduh_drive(link, dest):
    """A Google Drive file shared as "anyone with the link": download it without signing in."""
    import requests

    m = re.search(r"/d/([\w-]{20,})", link) or re.search(r"[?&]id=([\w-]{20,})", link)
    if not m:
        raise ValueError("Link Google Drive tidak dikenali.")
    url = f"https://drive.usercontent.google.com/download?id={m.group(1)}&export=download&confirm=t"
    r = requests.get(url, timeout=600)
    if not r.ok or r.headers.get("content-type", "").startswith("text/html"):
        raise ValueError("File Google Drive tidak bisa diunduh. Pastikan aksesnya \"Siapa saja yang memiliki link\".")
    dest.write_bytes(r.content)
    return dest


def _ffmpeg(*args):
    import subprocess

    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", *args], check=True)


def gabung_suara(parts, dest):
    """All voice parts (in the order sent) -> one 24 kHz mono WAV with a short pause between parts."""
    lst = dest.parent / "suara.txt"
    pads = []
    for i, p in enumerate(parts):
        q = dest.parent / f"bagian{i}.wav"
        _ffmpeg("-i", str(p), "-af", "apad=pad_dur=0.4" if i < len(parts) - 1 else "anull", "-ar", "24000", "-ac", "1", str(q))
        pads.append(q)
    lst.write_text("".join(f"file '{q}'\n" for q in pads))
    _ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(dest))
    return dest


def lembar(stills, ket, dest, kolom=3):
    """Contact sheet of scene stills with their number and time."""
    from PIL import Image, ImageDraw, ImageFont

    w, h = 640, 360
    rows = (len(stills) + kolom - 1) // kolom
    sheet = Image.new("RGB", (kolom * (w + 12) + 12, rows * (h + 52) + 12), "white")
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype(str(ROOT / "motion" / "public" / "fonts" / "Poppins-700.ttf"), 26)
    except OSError:
        font = ImageFont.load_default()
    for i, (p, k) in enumerate(zip(stills, ket)):
        x, y = 12 + (i % kolom) * (w + 12), 12 + (i // kolom) * (h + 52)
        sheet.paste(Image.open(p).convert("RGB").resize((w, h)), (x, y))
        d.text((x + 4, y + h + 8), k, fill="black", font=font)
    sheet.save(dest, quality=85)
    return dest


def _stills(props_path, out, times):
    import os
    import subprocess

    subprocess.run(["node", "still-panjang.mjs", str(props_path), str(out), *[f"{t:.2f}" for t in times]],
                   cwd=ROOT / "motion", check=True, env=os.environ)
    return [out / f"still-{i + 1:02d}.png" for i in range(len(times))]


def siapkan():
    """Stage 1: script + voice -> timings, flat scene plan -> preview sheets in Telegram (style: motion/src/flat)."""
    import shutil

    from . import flat
    from .common import env, load_json, teks_prompt, tg, tg_say

    st = load_json(DATA, {})
    WORK.mkdir(parents=True, exist_ok=True)
    shutil.rmtree(PUBLIC, ignore_errors=True)
    PUBLIC.mkdir(parents=True)
    teks = unduh_tg(st["naskah_file_id"], WORK / "naskah.txt").read_text(encoding="utf-8-sig")
    naskah = baca_naskah(teks)
    parts = []
    if st.get("suara_link"):
        parts.append(unduh_drive(st["suara_link"], WORK / "suara-drive"))
    for i, fid in enumerate(st.get("suara") or []):
        parts.append(unduh_tg(fid, WORK / f"suara-tg{i}"))
    if not parts:
        raise ValueError("Belum ada suara.")
    suara = gabung_suara(parts, PUBLIC / "suara.wav")
    tg_say(f"🎙️ Suara diterima ({len(parts)} file). Mencocokkan suara dengan naskah \"{naskah['judul']}\"...")
    words, blok, cocok, durasi = selaraskan(naskah, suara)
    adegan = bagi_adegan(naskah, words, durasi)
    ren = flat.rencana(naskah, adegan)
    scenes = flat.bangun(naskah, words, adegan, ren, PUBLIC)
    pr = {"words": [{"start": w["start"], "end": w["end"], "text": w["text"]} for w in words], "scenes": scenes,
          "bab": [{"no": b["no"], "nama": b["nama"], "start": b["start"], "end": b["end"]} for b in blok], "duration": round(durasi + 0.8, 3),
          "candi": flat.gaya_candi(naskah["judul"]), "suasana": flat.gaya_video(naskah["judul"]),
          "episode": flat.nomor_episode(naskah["judul"])}
    (WORK / "props.json").write_text(json.dumps(pr, ensure_ascii=False))
    (WORK / "naskah.json").write_text(json.dumps(naskah, ensure_ascii=False))
    import subprocess

    times = [flat.waktu_foto(s) for s in scenes]
    subprocess.run(["node", "still-flat-panjang.mjs", str(WORK / "props.json"), str(WORK / "still"), *[f"{t:.2f}" for t in times]],
                   cwd=ROOT / "motion", check=True)
    stills = [WORK / "still" / f"still-{i + 1:02d}.png" for i in range(len(scenes))]
    peringatan = ("\n⚠️ Hanya " + f"{cocok:.0%}" + " kata naskah terdengar persis. Kalau suara dan naskah berbeda (blok dilewati atau "
                  "diubah), subtitle bisa meleset.") if cocok < 0.7 else ""
    tg_say(f"🎞️ VIDEO PANJANG \"{naskah['judul']}\": {durasi / 60:.0f} menit {durasi % 60:.0f} detik, {len(scenes)} adegan, "
           f"{len(blok)} bab.{peringatan}\n\nChapter YouTube:\n" + "\n".join(chapter_youtube(naskah, blok)))
    chat = env("TELEGRAM_CHAT_ID")
    for a in range(0, len(scenes), 12):  # sheets of 12 scenes
        idx = list(range(a, min(a + 12, len(scenes))))
        ket = [f"{i + 1} · {int(scenes[i]['start']) // 60}:{int(scenes[i]['start']) % 60:02d} · {scenes[i].get('kustom') or scenes[i]['jenis']}" for i in idx]
        f = lembar([stills[i] for i in idx], ket, WORK / f"lembar{a // 12 + 1}.jpg")
        tg("sendPhoto", files={"photo": (f.name, f.read_bytes(), "image/jpeg")}, chat_id=chat, caption=f"Adegan {idx[0] + 1}-{idx[-1] + 1}")
    gambar = flat.rencana_gambar(naskah, adegan, scenes)
    (WORK / "gambar.json").write_text(json.dumps(gambar, ensure_ascii=False))
    for n, g in enumerate(gambar, 1):  # one message per picture: ojan replies to it with the Gemini image
        a = adegan[g["adegan"]]
        tg("sendMessage", chat_id=chat, **teks_prompt(
            f"🎨 GAMBAR GEMINI {n} VIDEO PANJANG (adegan {g['adegan'] + 1}, {int(a['start']) // 60}:{int(a['start']) % 60:02d}, "
            f"{a['end'] - a['start']:.0f} dtk){' 🎥' if g.get('klip') else ''}\n\n"
            f"Ketuk prompt di bawah untuk menyalin, tempel di Gemini, lalu BALAS (reply) pesan ini dengan gambarnya. Bisa juga kirim "
            f"gambar dengan caption \"pj {n}\".", g["prompt"], kedua=pesan_flow(n, g)))
    try:  # one more picture just for the YouTube thumbnail (fixed frame added by pipeline/thumb_panjang.py)
        from .thumb_panjang import prompt_thumbnail

        tg("sendMessage", chat_id=chat, **teks_prompt(
            "🖼️ PROMPT THUMBNAIL VIDEO PANJANG\n\nKetuk prompt di bawah untuk menyalin, tempel di Gemini, lalu BALAS (reply) pesan "
            "ini dengan gambarnya (atau kirim gambar dengan caption \"pj thumb\"). Teks, lencana seri, dan Diki ditambahkan bot.",
            prompt_thumbnail(naskah)))
        from .thumb_panjang import baris_thumbnail, cari_episode

        ep = cari_episode(naskah["judul"], " ".join(b["teks"] for b in naskah["blok"]))
        (WORK / "thumb-teks.json").write_text(json.dumps(baris_thumbnail(naskah, ep), ensure_ascii=False))
    except Exception as e:  # noqa: BLE001
        print("pesan/teks thumbnail gagal:", e)
    saran = [str(n) for n, g in enumerate(gambar, 1) if g.get("klip")]
    tg("sendMessage", chat_id=chat, text=(
        f"Setelah gambar Gemini terkirim ({len(gambar)} gambar), tekan 🎬 Render. Foto di atas masih tanpa gambar Gemini; "
        "gambar yang tidak dikirim diganti animasi biasa. Video dirender dengan suaramu, musik latar, dan efek suara."
        + (f"\n\n🎥 Klip Google Flow (boleh, tidak wajib): paling cocok untuk gambar {', '.join(saran)}. Gambar lain juga bisa diberi "
           "klip: BALAS pesan promptnya dengan video, atau caption \"pj N\"." if saran else "")),
       reply_markup={"inline_keyboard": [[{"text": "🎬 Render", "callback_data": "pj:render"}, {"text": "❌ Batal", "callback_data": "pj:batal"}]]})


def pesan_flow(n, g):
    """ojan 29 Des: the Google Flow motion prompt under a picture prompt the planner marked as lively in motion."""
    if not (g.get("klip") and g.get("gerak")):
        return None
    return (f"🎥 Cocok jadi klip bergerak. Di Google Flow pilih Frames to Video, pakai gambar Gemini ini sebagai frame awal, "
            f"tempel prompt gerak di bawah, lalu BALAS pesan ini dengan videonya (atau caption \"pj {n}\"). Suara klip tidak dipakai.",
            g["gerak"])


def unduh_klip(isi, dest):
    """A clip ojan sent for a picture: {"file_id"} from Telegram or {"link"} on Google Drive."""
    if isinstance(isi, str):
        isi = {"file_id": isi}
    if isi.get("link"):
        return unduh_drive(isi["link"], dest)
    return unduh_tg(isi["file_id"], dest)


def render_video():
    """Stage 2: render the flat video 1920x1080 (silent), add voice, ducked music and sound effects, send to Telegram."""
    import os
    import subprocess

    from . import flat
    from .common import env, tg, tg_say

    pr = json.loads((WORK / "props.json").read_text())
    naskah = json.loads((WORK / "naskah.json").read_text())
    st = json.loads(DATA.read_text()) if DATA.exists() else {}
    gambar = json.loads((WORK / "gambar.json").read_text()) if (WORK / "gambar.json").exists() else []
    gdir = WORK / "gemini"
    gdir.mkdir(exist_ok=True)
    if gambar and not any(g.get("tokoh") for g in gambar):  # no "Ilustrasi" tag planned: check with the narration too
        teks_adegan = [{"teks": " ".join(w["text"] for w in pr["words"] if sc["start"] <= w["start"] < sc["end"])} for sc in pr["scenes"]]
        flat.tandai_tokoh(gambar, teks_adegan)
    ada, gagal = [], []
    tb = st.get("tambahan") or {}
    nomor = list(enumerate(gambar, 1))
    if tb and str(tb.get("run")) == str(st.get("run_siapkan")):  # pictures added later, others dropped (ojan 28 Des)
        nomor = [(n, g) for n, g in nomor if n not in tb.get("lepas", [])] + [(x["n"], x) for x in tb.get("gambar", [])]
    klip = st.get("klip") or {}
    for n, g in nomor:  # ojan's Gemini pictures, by the number of the prompt message he replied to
        fid = (st.get("gemini") or {}).get(str(n))
        k = klip.get(str(n))
        g = {**g}
        if k:  # ojan 29 Des: a moving clip (Google Flow) for this picture's scene
            try:
                unduh_klip(k, gdir / f"klip{n}.mp4")
                flat.durasi_klip(gdir / f"klip{n}.mp4")  # readable as a video?
                g["klip_file"] = f"klip{n}.mp4"
            except Exception as e:  # noqa: BLE001
                print(f"klip {n} gagal diunduh: {e}")
                gagal.append(f"klip {n}")
                continue
        if fid:
            try:
                unduh_tg(fid, gdir / f"{n}.jpg")
                ada.append({**g, "file": f"{n}.jpg"})
            except Exception as e:  # noqa: BLE001
                print(f"gambar {n} gagal diunduh: {e}")
                gagal.append(f"gambar {n}")
        elif k:  # only the clip: its first frame stands in for the picture
            flat.poster_klip(gdir / f"klip{n}.mp4", gdir / f"{n}.jpg")
            ada.append({**g, "file": f"{n}.jpg"})
    if gagal:  # ojan (26 Des): say so, he sends it again; no hour-long render without his picture
        Path("/tmp/render-batal").write_text(",".join(map(str, gagal)))
        nomor = ", ".join(map(str, gagal))
        tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), text=(
            f"⚠️ {nomor[0].upper() + nomor[1:]} gagal diunduh, jadi render belum dimulai.\n\nKirim ulang: balas pesan prompt aslinya, atau kirim "
            f"dengan caption \"pj {gagal[0].split()[-1]}\". Klip dari Google Drive harus berakses \"Siapa saja yang "
            "memiliki link\". Bisa juga /hapusklip N kalau klipnya tidak jadi dipakai. Setelah itu tekan 🎬 Render."),
           reply_markup={"inline_keyboard": [[{"text": "🎬 Render", "callback_data": "pj:render"}]]})
        return
    if ada:
        adegan = [{"teks": " ".join(w["text"] for w in pr["words"] if sc["start"] <= w["start"] < sc["end"])} for sc in pr["scenes"]]
        flat.pasang_gambar(adegan, pr["scenes"], ada, gdir, PUBLIC)
        flat.pasang_klip(pr["scenes"], gdir, PUBLIC)
        (WORK / "props.json").write_text(json.dumps(pr, ensure_ascii=False))
    pr.setdefault("episode", flat.nomor_episode(naskah["judul"]))
    pr["suasana"] = flat.gaya_video(naskah["judul"]) if pr.get("suasana") != "gelap" else "gelap"  # ojan 27 Des: ep 1-2 bright drawn, later ones "lukis"; follows the title, also for videos prepared before
    pr["candi"] = flat.gaya_candi(naskah["judul"])
    for sc in pr["scenes"]:  # scenes planned before the latest updates (re-render of an older siapkan run)
        if sc.get("latar") == "stupa" and pr["candi"] == "prambanan":  # planned before the Prambanan temple existed
            sc["latar"] = "candi_jauh"
        if sc.get("titik") and not sc.get("peta_img"):
            sc["peta_img"] = flat.peta_satelit(PUBLIC)
        if sc.get("titik") and sc.get("zoom_at") is None:  # planned before the map zoom existed
            flat.waktu_zoom(sc, pr["words"])
        if sc.get("jenis") == "angka" and not re.search(r"\d", str(sc.get("angka") or "")):
            sc["jenis"] = "teks"
            if not sc.get("judul"):
                sc["judul"] = " ".join(w["text"] for w in pr["words"] if sc["start"] <= w["start"] < sc["end"]).split()[:6]
                sc["judul"] = " ".join(sc["judul"]).rstrip(".,")
    if not pr.get("judul_dicek"):  # ojan 28 Des: titles must fit their own narration, also for videos prepared earlier
        flat.perbaiki_judul(naskah["judul"], pr["scenes"], pr["words"])
        pr["judul_dicek"] = True
    if pr["suasana"] == "lukis":  # the object in each drawn title scene follows its narration
        flat.pilih_ikon(pr["scenes"], pr["words"], flat.ikon_episode(pr.get("episode")))
        flat.pilih_latar(pr["scenes"], pr["words"])
        if int(pr.get("episode") or 0) >= 4:  # ojan 28 Des: Disney-style big moments from episode 4 on
            flat.pilih_puncak(pr["scenes"], pr["words"])
    flat.info_gambar(naskah["judul"], pr["scenes"], pr["words"])  # ojan 27 Des: moving graphics over the Gemini pictures
    (WORK / "props.json").write_text(json.dumps(pr, ensure_ascii=False))
    mentah = WORK / "video-bisu.mp4"
    subprocess.run(["npx", "remotion", "render", "src/index.ts", "FlatPanjang", str(mentah), f"--props={WORK / 'props.json'}",
                    "--codec=h264", "--crf=20", "--muted", "--concurrency=" + os.environ.get("REMOTION_CONCURRENCY", "3")],
                   cwd=ROOT / "motion", check=True)
    suara = WORK / "suara48.wav"
    _ffmpeg("-i", str(PUBLIC / "suara.wav"), "-ar", "48000", "-ac", "2", str(suara))
    fx = flat.jalur_efek(pr["scenes"], pr["bab"], pr["duration"], WORK / "efek.wav")
    musik = ROOT / "assets" / "music" / "tenang-lightless-dawn.mp3"
    final = flat.campur(mentah, suara, fx, musik, WORK / "video.mp4")
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(final)],
                               capture_output=True, text=True, check=True).stdout)
    # Telegram bots may send at most 50 MB: a lighter 720p copy to watch, the full 1080p file stays on GitHub
    kecil = WORK / "video-720p.mp4"
    kbps = int(44 * 8 * 1024 / dur) - 64
    _ffmpeg("-i", str(final), "-vf", "scale=1280:-2", "-c:v", "libx264", "-preset", "veryfast", "-b:v", f"{kbps}k",
            "-maxrate", f"{int(kbps * 1.3)}k", "-bufsize", f"{kbps * 2}k", "-c:a", "aac", "-b:a", "64k", "-movflags", "+faststart", str(kecil))
    chap = "\n".join(chapter_youtube(naskah, pr["bab"]))
    run = f"{os.environ.get('GITHUB_SERVER_URL', 'https://github.com')}/{os.environ.get('GITHUB_REPOSITORY', '')}/actions/runs/{os.environ.get('GITHUB_RUN_ID', '')}"
    teks = (f"🎬 Video panjang \"{naskah['judul']}\" jadi ({dur / 60:.0f} menit {dur % 60:.0f} detik).\n"
            f"Ini versi ringan 720p untuk dicek. File 1080p untuk YouTube ada di bagian Artifacts: {run}")
    if kecil.stat().st_size < 49 * 1024 * 1024:
        tg("sendVideo", files={"video": ("video.mp4", kecil.read_bytes(), "video/mp4")}, chat_id=env("TELEGRAM_CHAT_ID"),
           caption=teks[:1000], supports_streaming="true", width=1280, height=720, duration=int(dur))
    else:
        tg_say(teks)
    try:  # thumbnail + YouTube text + upload button (pipeline/yt_panjang.py)
        from . import yt_panjang

        yt_panjang.kartu(WORK)
    except Exception as e:  # noqa: BLE001
        print("kartu YouTube gagal:", e)
        kredit = json.loads((musik.parent / "kredit.json").read_text(encoding="utf-8")).get(musik.name, "")
        tg_say(f"📋 Untuk YouTube:\nJudul: {naskah['judul']}\n\nChapter (tempel di deskripsi):\n{chap}" + (f"\n\n{kredit}" if kredit else "")
               + f"\n\n(Thumbnail dan tombol unggah gagal dibuat: {str(e)[:150]})")


def tambah_gambar(jumlah=10):
    """ojan 28 Des ("10 gambar baru dri gemini sja yg episode 3"): for a video prepared before the pictures were spread,
    send prompts for `jumlah` new pictures in the later scenes and drop as many where the pictures crowd together, so the
    video keeps at most 30 and mixes pictures and drawn scenes to the end. Saved in data/panjang.json as "tambahan"."""
    from . import flat
    from .common import env, teks_prompt, tg

    pr = json.loads((WORK / "props.json").read_text())
    naskah = json.loads((WORK / "naskah.json").read_text())
    st = json.loads(DATA.read_text()) if DATA.exists() else {}
    gambar = json.loads((WORK / "gambar.json").read_text())
    scenes, words = pr["scenes"], pr["words"]
    adegan = [{"teks": " ".join(w["text"] for w in words if s["start"] <= w["start"] < s["end"]), "start": s["start"]} for s in scenes]
    ada = sorted(g["adegan"] for g in gambar)
    boleh = [i for i, s in enumerate(scenes) if s["jenis"] in ("teks", "kustom", "foto") and s.get("kustom") not in flat.TETAP and i not in ada]
    calon = [i for i in boleh if i > ada[-1] + 1] or boleh
    if len(calon) > jumlah:
        calon = [calon[round(k * (len(calon) - 1) / (jumlah - 1))] for k in range(jumlah)]
    baru = flat.prompt_gambar_untuk(naskah, adegan, calon)
    simpan = {n: g["adegan"] for n, g in enumerate(gambar, 1)}
    lepas = []
    while False and len(lepas) < len(baru) and len(simpan) > 2:  # ojan 28 Des: no upper limit any more, nothing is dropped
        k = sorted(simpan.items(), key=lambda x: x[1])
        jarak = [(k[i + 1][1] - k[i - 1][1], k[i][0]) for i in range(1, len(k) - 1)]
        n = min(jarak)[1]
        lepas.append(n)
        del simpan[n]
    mulai = len(gambar) + 1
    chat = env("TELEGRAM_CHAT_ID")
    out = []
    for j, g in enumerate(baru):
        n = mulai + j
        a = adegan[g["adegan"]]
        out.append({**g, "n": n})
        tg("sendMessage", chat_id=chat, **teks_prompt(
            f"🎨 GAMBAR GEMINI {n} VIDEO PANJANG (adegan {g['adegan'] + 1}, {int(a['start']) // 60}:{int(a['start']) % 60:02d}, tambahan)\n\n"
            f"Ketuk prompt di bawah untuk menyalin, tempel di Gemini, lalu BALAS (reply) pesan ini dengan gambarnya. Bisa juga kirim "
            f"gambar dengan caption \"pj {n}\".", g["prompt"], kedua=pesan_flow(n, g)))
    tg("sendMessage", chat_id=chat, text=(
        f"Ada {len(out)} gambar tambahan untuk bagian akhir video ({mulai}-{mulai + len(out) - 1}). "
        "Setelah gambar tambahan terkirim, tekan 🎬 Render."),
       reply_markup={"inline_keyboard": [[{"text": "🎬 Render", "callback_data": "pj:render"}]]})
    Path("/tmp/panjang-tambahan.json").write_text(json.dumps({"run": st.get("run_siapkan"), "lepas": sorted(lepas), "gambar": out}, ensure_ascii=False))
    print("tambahan:", [g["adegan"] + 1 for g in out], "lepas:", sorted(lepas))


if __name__ == "__main__":
    import argparse
    import sys

    ap = argparse.ArgumentParser()
    ap.add_argument("tahap", nargs="?", default="")
    ap.add_argument("naskah", nargs="?")
    ap.add_argument("audio", nargs="?")
    ap.add_argument("--model", default="small")
    ap.add_argument("--out", default="selaras.json")
    a = ap.parse_args()
    if a.tahap == "siapkan":
        siapkan()
        sys.exit(0)
    if a.tahap == "tambah":
        tambah_gambar()
        sys.exit(0)
    if a.tahap == "render":
        render_video()
        sys.exit(0)
    if a.tahap in ("kartu", "unggah"):  # YouTube: resend thumbnail + button / upload public (pipeline/yt_panjang.py)
        from . import yt_panjang

        yt_panjang.kartu(WORK) if a.tahap == "kartu" else yt_panjang.unggah(Path(a.naskah or "/tmp/hasil/video.mp4"))
        sys.exit(0)
    # test: python -m pipeline.panjang uji NASKAH AUDIO
    n = baca_naskah(Path(a.naskah).read_text(encoding="utf-8"))
    words, blok, cocok, dur = selaraskan(n, a.audio, a.model)
    adegan = bagi_adegan(n, words, dur)
    Path(a.out).write_text(json.dumps({"words": words, "blok": blok, "cocok": cocok, "durasi": dur, "adegan": adegan,
                                       "chapter": chapter_youtube(n, blok)}, ensure_ascii=False, indent=1))
    print("\n".join(chapter_youtube(n, blok)))
    print(f"{len(adegan)} adegan, cocok {cocok:.0%}")
