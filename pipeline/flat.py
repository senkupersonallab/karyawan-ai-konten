"""Long horizontal video in flat design (motion/src/flat/Panjang.jsx): plan the scenes from the script and the voice
timings, make the sound effects in code, and mix voice + music + effects. Uses pipeline/panjang.py for the script,
the Whisper timings and the scene cuts. Nothing here touches the Shorts pipeline."""

import re
from pathlib import Path

import numpy as np

from .panjang import _waktu_kata

ROOT = Path(__file__).resolve().parent.parent
SR = 48000

# hand-drawn key scenes per video (motion/src/flat/*Kustom.jsx / Borobudur.jsx), with what each one shows
KUSTOM = {
    "telur": "mitos putih telur dibantah: tulisan PUTIH TELUR? dicoret, telur pecah kosong, 'tanpa perekat sama sekali'",
    "candi": "Borobudur di atas bukit dengan gunung Merbabu dan Merapi, kabut pagi, ukuran sisi dasar ±123 m, Diki menyapa",
    "bukit": "potongan candi: bukit asli di dalam, dibungkus lapisan batu",
    "andesit": "balok batu andesit diangkut dari Sungai Progo, angka 55.000 meter kubik",
    "relief": "dinding batu dengan relief yang menyambung melewati banyak batu, 2.672 panel relief, dipahat setelah batu terpasang",
    "kunci": "blueprint dua batu terkunci sambungan ekor burung, daftar 4 jenis sambungan",
    "jaladwara": "hujan, air mengalir keluar dari pancuran makara (jaladwara), angka 100 pancuran",
    "kaki": "kaki asli candi dengan relief Karmawibhangga tertutup batu tambahan, sudut tenggara terbuka",
    "abu": "candi ditinggalkan, tertimbun abu gunung dan ditumbuhi hutan",
    "penemuan": "tahun 1814, 200 pekerja menebang pohon membuka candi dari hutan",
    "pemugaran": "pemugaran UNESCO 1973-1983, batu bernomor dibongkar dan dipasang lagi, angka 1 juta batu",
}

# which video each set of hand-drawn scenes was made for (a word of the title); other videos use only the templates and LATAR
KUSTOM_VIDEO = {"borobudur": list(KUSTOM)}


# which temple the code-drawn scenes show (ojan 27 Des: the Prambanan video showed a Borobudur-shaped temple)
CANDI_HINDU = ("prambanan", "plaosan", "siwagrha", "roro jonggrang", "rara jonggrang", "mataram kuno", "medang", "mpu sindok")


def gaya_candi(judul):
    j = (judul or "").lower()
    return "prambanan" if any(k in j for k in CANDI_HINDU) else "borobudur"


def gaya_video(judul):
    """ojan (27 Des): "jgn gunakan flat design episode 1 dan 2, buat berbeda ya, dan selalu realistis dan detail", then
    "flat designnya yg bagus dan realistis, mungkin dri segi efek". Episodes 1-2 of the series keep the bright drawn look
    they were made in; every other video gets the painted film-matte flat look "lukis"."""
    from .thumb_panjang import cari_episode

    ep = cari_episode(judul or "")
    return "terang" if ep and ep.get("no") in (1, 2) else "lukis"


def nomor_episode(judul):
    """Episode number in the series (each one gets its own colours and objects in the "lukis" look), 0 if none."""
    from .thumb_panjang import cari_episode

    ep = cari_episode(judul or "")
    return int(ep.get("no") or 0) if ep else 0


def latar_untuk(judul):
    """The moving backgrounds this video may use: no Borobudur bell stupas in a Prambanan video."""
    if gaya_video(judul) == "lukis":  # the full-frame drawings belong to the episode 1-2 look
        return {}
    return {k: v for k, v in LATAR.items() if not (gaya_candi(judul) == "prambanan" and k == "stupa")}


def kustom_untuk(judul):
    j = (judul or "").lower()
    return {k: KUSTOM[k] for kunci, daftar in KUSTOM_VIDEO.items() if kunci in j for k in daftar}


# words in the narration that each hand-drawn scene belongs to: the scene goes where most of them are spoken
KUSTOM_KATA = {
    "telur": ["putih", "telur", "perekat"], "candi": ["ukuran", "magelang", "berdiri", "dataran", "meter"], "bukit": ["bukit"],
    "andesit": ["andesit", "progo", "kubik"], "relief": ["pemahat", "dipahat", "relief"],
    "kunci": ["ekor", "burung", "sambungan", "mengunci", "menonjol", "berlekuk"], "jaladwara": ["jaladwara", "pancuran"],
    "kaki": ["kaki", "karmawibhangga", "ditutup"], "abu": ["abu", "hutan", "ditinggalkan", "tertimbun"],
    "penemuan": ["cornelius", "menebang", "pohon"], "pemugaran": ["pemugaran", "unesco", "dibongkar", "kode"],
}


def _skor_kustom(k, teks):
    kata = re.findall(r"[a-z0-9]+", teks.lower())
    return sum(any(w.startswith(x) for w in kata) for x in KUSTOM_KATA.get(k, []))


# reusable animated backgrounds for "teks" scenes (motion/src/flat/Ilustrasi.jsx)
LATAR = {
    "candi_jauh": "candi di kejauhan saat matahari terbit, burung terbang",
    "stupa": "teras bundar dengan stupa-stupa, satu stupa terbuka memperlihatkan arca Buddha",
    "hujan": "hujan deras di teras candi, air mengalir di saluran",
    "kitab": "naskah daun lontar terbuka, tulisan muncul",
    "prasasti": "batu prasasti, tulisan kuno terpahat baris demi baris",
    "arsip": "foto lama candi berwarna sepia diperiksa dengan kaca pembesar",
    "saluran": "potongan lantai candi: lapisan kedap air dan pipa air modern",
    "tanya": "Diki berpikir dengan tanda tanya beterbangan (pertanyaan, misteri, dugaan)",
    "warisan": "medali penghargaan dengan konfeti (pengakuan, warisan dunia, rekor)",
}

PROMPT = """Kamu sutradara video YouTube mendatar 16:9 bergaya ANIMASI FLAT DESIGN (semua digambar, maskot Diki sebagai pemandu).
Judul video: "{judul}". Saran visual penulis naskah per blok:
{saran}

Jenis adegan yang tersedia:
- "kustom": adegan khusus yang sudah digambar, isi "kustom" dengan salah satu nama ini (masing-masing PALING BANYAK SEKALI,
  taruh di adegan yang narasinya paling cocok):
{kustom}
- "teks": judul besar (2-6 kata) dengan satu kata disorot, DI ATAS ilustrasi animasi bergerak yang dipilih di "latar"
  (boleh dipakai berkali-kali, tapi jangan dua adegan berurutan dengan latar sama):
{latar}
- "angka": angka besar yang menghitung naik (misal "123 m", "504 arca", "1.200 tahun") + keterangan singkat.
- "daftar": 2-4 poin (minimal 2) yang muncul satu per satu saat disebut di narasi.
- "waktu": garis waktu 2-4 tahun (minimal 2 tahun berbeda yang disebut di adegan itu) yang muncul saat disebut.
- "peta": peta Jawa dengan 1-3 titik bernama (koordinat akurat), "panah": true kalau narasi menyebut perpindahan dari titik 1 ke titik 2.
- "komik": panel komik kejutan dengan kata seru (maks 2-3 kali di seluruh video, di momen paling mengejutkan).
- "foto": foto asli dari Wikimedia Commons, HANYA 3-4 kali di seluruh video, untuk hal yang lebih kuat dengan foto asli
  (misal foto arsip lama, potret tokoh terkenal).

Adegan:
{adegan}

Jawab JSON: daftar objek, satu per adegan, urut, dengan kunci:
"no", "jenis", "kustom" (nama atau ""), "judul" (teks besar/judul adegan, maks 6 kata, Bahasa Indonesia), "sorot" (satu kata dari judul
untuk diwarnai, atau ""), "label" (pita kecil maks 28 huruf: tempat/tahun/tokoh, atau ""), "angka" (untuk "angka"), "seru" (untuk
"komik", 1-2 kata seru, misal "DUARR!", "HAH?!", "KETEMU!"), "daftar" ([{{"teks": "maks 4 kata", "kata": "satu kata PERSIS dari narasi
saat poin disebut"}}]), "waktu" ([{{"tahun": "1814", "teks": "maks 3 kata", "kata": "satu kata PERSIS dari narasi saat disebut"}}]),
"titik" ([{{"nama": "Magelang", "lat": -7.6079, "lon": 110.2038}}]), "panah" (true/false), "foto" (2-4 kata kunci BAHASA INGGRIS untuk
Wikimedia Commons, hanya untuk "foto"), "latar" (untuk "teks": salah satu nama latar di atas yang paling cocok dengan narasi), "pose" ("sapa", "tunjuk", "kaget", "pikir",
atau "" tanpa Diki).
Variasikan jenis: jangan lebih dari 2 adegan berurutan berjenis sama. Hanya fakta yang ada di narasi."""


UMUM = {"yang", "dengan", "untuk", "dari", "batu", "candi", "tahun", "angka", "sudah", "lebih", "seperti", "tidak", "ini", "itu", "dan",
        "akan", "pada", "dalam", "mereka", "banyak", "sekitar"}


def _kata(t):
    return {w for w in re.findall(r"[a-z0-9]+", t.lower()) if len(w) > 4 and w not in UMUM}


PARTISI = 16  # scenes per planning request


def rencana(naskah, adegan, log=print):
    from .common import gemini_json

    saran = "\n".join(f"Blok {n}: {v}" for n, v in sorted(naskah["visual"].items())) or "-"
    tersedia = kustom_untuk(naskah["judul"])
    kus = "\n".join(f"  - {k}: {v}" for k, v in tersedia.items()) or "  (belum ada untuk video ini, jangan pakai jenis kustom)"
    LAT = latar_untuk(naskah["judul"])
    lat = "\n".join(f"  - {k}: {v}" for k, v in LAT.items()) or "  (tidak ada: tulis saja judulnya, latar dipilih otomatis)"
    prompt = PROMPT.format(judul=naskah["judul"], saran=saran, kustom=kus, latar=lat, adegan="@@ADEGAN@@")
    # ojan 28 Des: in episode 3 the titles drifted one or two scenes behind the narration from the middle on, and the last
    # scenes got none. The plan is now asked in parts of PARTISI scenes, so each answer stays short and in step.
    per = {}
    for a0 in range(0, len(adegan), PARTISI):
        bag = adegan[a0:a0 + PARTISI]
        teks = "\n".join(f"{a0 + i + 1}. [blok {a['blok']}, {a['end'] - a['start']:.0f} detik] {a['teks']}" for i, a in enumerate(bag))
        try:
            d = gemini_json(prompt.replace("@@ADEGAN@@", teks), temperature=0.6, cadangan=True)
        except Exception as e:  # noqa: BLE001
            log(f"  rencana bagian {a0 + 1}-{a0 + len(bag)} gagal: {e}")
            continue
        d = d if isinstance(d, list) else d.get("adegan", [])
        for i, x in enumerate(d):
            if not isinstance(x, dict):
                continue
            try:
                no = int(x.get("no", a0 + i + 1))
            except (TypeError, ValueError):
                continue
            if a0 < no <= a0 + len(bag):
                per[no] = x
    out = [per.get(i + 1, {"jenis": "teks", "judul": ""}) for i in range(len(adegan))]
    dipakai, batas, hitung = set(), {"foto": 4, "komik": 3, "waktu": 3, "peta": 4, "daftar": 5}, {}
    for x in out:  # each hand-drawn scene once, the special kinds capped
        j = str(x.get("jenis") or "teks")
        if j == "kustom":
            k = str(x.get("kustom") or "")
            if k not in tersedia or k in dipakai:
                x["jenis"] = "teks"
            else:
                dipakai.add(k)
        hitung[j] = hitung.get(j, 0) + 1
        if hitung[j] > batas.get(j, 999):
            x["jenis"] = "teks"
        if x["jenis"] in ("daftar", "waktu") and len(x.get(x["jenis"]) or []) < 2:
            x["jenis"] = "teks"
    for i, x in enumerate(out):  # a hand-drawn scene placed where its words are not spoken moves to where they are
        k = x.get("kustom") if x.get("jenis") == "kustom" else ""
        if not k or k not in KUSTOM_KATA:
            continue
        skor = [(_skor_kustom(k, a["teks"]), -abs(j - i), j) for j, (a, y) in enumerate(zip(adegan, out)) if j == i or y.get("jenis") in ("teks", "angka", "peta")]
        terbaik = max(skor)
        if terbaik[2] != i and terbaik[0] > _skor_kustom(k, adegan[i]["teks"]):
            out[terbaik[2]].update(jenis="kustom", kustom=k)
            x.update(jenis="teks", kustom="", latar="")
    for k, ket in tersedia.items():  # a hand-drawn scene nobody picked goes to the text scene whose narration fits it best
        if k in dipakai:
            continue
        kunci = _kata(ket)
        skor = [(len(kunci & _kata(a["teks"])), i) for i, (a, x) in enumerate(zip(adegan, out)) if x.get("jenis") in ("teks", "angka")]
        if skor and max(skor)[0] >= 2:
            out[max(skor)[1]].update(jenis="kustom", kustom=k)
            dipakai.add(k)
    pakai = {}
    for i, x in enumerate(out):  # every text scene gets a moving drawing behind it: not the one before, each at most 3 times
        if x.get("jenis") != "teks":
            continue
        sebelum = out[i - 1].get("latar") if i and out[i - 1].get("jenis") == "teks" else None
        if x.get("latar") not in LAT or x.get("latar") == sebelum or pakai.get(x.get("latar"), 0) >= 1:
            kata = _kata(adegan[i]["teks"])
            netral = ["candi_jauh", "arsip", "lorong", "stupa", "tanya"]  # when no drawing fits the words, a plain one
            calon = sorted((n for n in LAT if n != sebelum and pakai.get(n, 0) < 1),
                           key=lambda n: (-len(kata & _kata(LAT[n])), netral.index(n) if n in netral else 9, pakai.get(n, 0)))
            x["latar"] = calon[0] if calon else ""  # all drawings used: this scene waits for a Gemini picture
        pakai[x["latar"]] = pakai.get(x["latar"], 0) + 1
    log(f"  rencana flat: {len(out)} adegan, kustom {sorted(dipakai)}, " + ", ".join(
        f"{j} {sum(1 for x in out if x.get('jenis') == j)}" for j in ("teks", "angka", "daftar", "waktu", "peta", "komik", "foto")))
    return out


ZOOM_DETIK = 1.5  # length of the camera flight into the place (Panjang.jsx Peta uses the same 45 frames at 30 fps)


def waktu_zoom(sc, words):
    """ojan (27 Des): the map flies in to the place named last, as its name is spoken. Sets sc["zoom_at"] (seconds)
    and sc["zoom_ke"] (index of that pin). Without a spoken name: near the end of the scene."""
    titik = sc.get("titik") or []
    if not titik:
        return sc
    kapan = []
    for i, x in enumerate(titik):
        kata = max(re.findall(r"[A-Za-z]+", x.get("nama") or "") or [""], key=len)  # the most telling word of the name
        tt = _waktu_kata(kata, words, sc["start"], sc["end"]) if kata else None
        if tt is not None:
            kapan.append((tt, i))
    t, i = max(kapan) if kapan else (None, len(titik) - 1)
    akhir = sc["end"] - ZOOM_DETIK - 0.4  # room to land before the next scene
    t = max(sc["start"] + 1.2, sc["end"] - ZOOM_DETIK - 1.2) if t is None else t
    sc["zoom_at"] = round(max(sc["start"] + 0.8, min(t, akhir)), 3)
    sc["zoom_ke"] = i
    return sc


def peta_satelit(dest, log=print):
    """Real satellite relief for the map scenes (ojan 26 Des: "peta buat yang realistis"): NASA Blue Marble with shaded
    relief and sea floor (public domain), cut from NASA GIBS to exactly the Mercator frame that Panjang.jsx draws its
    pins in (d3 geoMercator, center 110.4E 7.4S, scale 9000, centre at pixel 1000,560 of a 1920x1080 frame).
    Returns the path under motion/public, or "" when the download fails (the flat drawn map is used then)."""
    import math
    import urllib.request

    out = Path(dest) / "peta.jpg"
    if out.exists() and out.stat().st_size > 50_000:
        return "work/peta.jpg"
    R, s = 6378137.0, 9000.0
    lam = math.radians(110.4)
    m = math.log(math.tan(math.pi / 4 + math.radians(-7.4) / 2))
    x0, x1 = R * (lam - 1000 / s), R * (lam + 920 / s)
    y1, y0 = R * (m + 560 / s), R * (m - 520 / s)
    url = ("https://gibs.earthdata.nasa.gov/wms/epsg3857/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0"
           "&LAYERS=BlueMarble_ShadedRelief_Bathymetry&STYLES=&CRS=EPSG:3857"
           f"&BBOX={x0:.0f},{y0:.0f},{x1:.0f},{y1:.0f}&WIDTH=1920&HEIGHT=1080&FORMAT=image/jpeg")
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "karyawan-ai-konten"}), timeout=60) as r:
            data = r.read()
        if len(data) < 50_000 or not data.startswith(b"\xff\xd8"):
            raise ValueError(f"bukan gambar ({len(data)} byte)")
        out.write_bytes(data)
        log("  peta satelit NASA siap")
        return "work/peta.jpg"
    except Exception as e:  # noqa: BLE001
        log(f"  peta satelit gagal, pakai peta gambar: {e}")
        return ""


def bangun(naskah, words, adegan, ren, dest, log=print):
    """Scene props for FlatPanjang."""
    from .panjang import cari_foto

    used, out = set(), []
    for i, (a, r) in enumerate(zip(adegan, ren)):
        j = str(r.get("jenis") or "teks")
        sc = {"start": round(a["start"], 3), "end": round(a["end"], 3), "blok": a["blok"], "jenis": j,
              "kustom": str(r.get("kustom") or ""), "judul": str(r.get("judul") or "")[:60], "sorot": str(r.get("sorot") or "")[:20],
              "label": str(r.get("label") or "")[:30], "angka": str(r.get("angka") or "")[:16], "seru": str(r.get("seru") or "")[:14],
              "latar": str(r.get("latar") or "") if j == "teks" else "",
              "pose": r.get("pose") if r.get("pose") in ("sapa", "tunjuk", "kaget", "pikir") else ""}
        if j == "daftar":
            sc["daftar"] = []
            for x in (r.get("daftar") or [])[:4]:
                t = _waktu_kata(str(x.get("kata") or ""), words, a["start"], a["end"])
                sc["daftar"].append({"teks": str(x.get("teks") or "")[:30], "at": round(t if t is not None else a["start"] + 0.5, 3)})
        if j == "waktu":
            sc["waktu"] = []
            for x in (r.get("waktu") or [])[:4]:
                t = _waktu_kata(str(x.get("kata") or x.get("tahun") or ""), words, a["start"], a["end"])
                ket = str(x.get("teks") or "")
                if re.search(r"ratus|ribu|puluh|belas", ket.lower()) or len(ket) > 22:  # a number spelled out, not a caption
                    ket = ""
                sc["waktu"].append({"tahun": str(x.get("tahun") or "")[:8], "teks": ket, "at": round(t if t is not None else a["start"] + 0.5, 3)})
        if j == "peta":
            sc["titik"] = []
            for x in (r.get("titik") or [])[:3]:
                try:
                    sc["titik"].append({"nama": str(x.get("nama") or "")[:22], "lat": float(x["lat"]), "lon": float(x["lon"])})
                except (KeyError, TypeError, ValueError):
                    pass
            sc["panah"] = bool(r.get("panah")) and len(sc["titik"]) > 1
            waktu_zoom(sc, words)
            if sc["titik"]:
                sc["peta_img"] = peta_satelit(dest, log)
        if j == "foto":
            sc["foto"] = cari_foto(str(r.get("foto") or naskah["judul"]), a["teks"], dest / f"foto{i}.jpg", used, log, hanya_commons=True) if str(r.get("foto") or "").strip() else None
        # nothing to show in the planned layout: big text instead
        if (j == "daftar" and not sc.get("daftar")) or (j == "waktu" and not sc.get("waktu")) or (j == "peta" and not sc.get("titik")) \
                or (j == "foto" and not sc.get("foto")) or (j == "angka" and not re.search(r"\d", sc["angka"])):  # words in the number slot
            sc["jenis"] = "teks"
        if sc["jenis"] == "teks" and not sc["judul"]:
            sc["judul"] = " ".join(a["teks"].split()[:6]).rstrip(".,")
        out.append(sc)
    return atur_latar(adegan, out)


# ---------------------------------------------------------------- sound effects (made in code, no samples)
def _lp(x, a):
    from scipy.signal import lfilter

    return lfilter([a], [1, -(1 - a)], x)


def _bp_sweep(x, f0, f1):
    from scipy.signal import butter, sosfilt

    n, out, blk = len(x), np.zeros(len(x)), 1024
    for i in range(0, n, blk):
        f = f0 + (f1 - f0) * (i / n)
        sos = butter(2, [max(f * 0.6, 40) / (SR / 2), min(f * 1.6, 20000) / (SR / 2)], btype="band", output="sos")
        seg = x[max(0, i - 512):i + blk]
        y = sosfilt(sos, seg)
        out[i:i + blk] = y[-len(out[i:i + blk]):]
    return out


def efek():
    """All effects as mono float arrays at 48 kHz, each normalised to peak 0.9."""
    rng = np.random.default_rng(7)
    e = {}
    n = int(0.6 * SR); t = np.linspace(0, 1, n)
    e["whoosh"] = _bp_sweep(rng.standard_normal(n), 300, 3500) * np.sin(np.pi * t) ** 2
    n = int(2.5 * SR); t = np.arange(n) / SR; f = 60 * np.exp(-t * 1.2) + 28
    e["boom"] = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 1.8) + 0.6 * _lp(rng.standard_normal(n), 0.02) * np.exp(-t * 2.5) + 0.25 * rng.standard_normal(n) * np.exp(-t * 25)
    n = int(3 * SR); t = np.arange(n) / SR
    e["gemuruh"] = _lp(_lp(rng.standard_normal(n), 0.01), 0.05) * (t / 3) ** 1.5 * (1 - np.exp(-(3 - t) * 8))
    n = int(2 * SR); t = np.arange(n) / SR; g = _lp(rng.standard_normal(n), 0.02) * np.exp(-t * 1.2); k = np.zeros(n)
    for _ in range(60):
        p = int(rng.uniform(0, 1.6) * SR); L = int(0.03 * SR)
        k[p:p + L] += rng.standard_normal(L) * np.exp(-np.linspace(0, 6, L)) * rng.uniform(0.2, 0.6)
    e["runtuh"] = g + k * 0.5
    n = int(0.5 * SR); t = np.arange(n) / SR
    e["hentak"] = np.sin(2 * np.pi * (55 + 40 * np.exp(-t * 30)) * t) * np.exp(-t * 9) + 0.3 * rng.standard_normal(n) * np.exp(-t * 60)
    n = int(0.15 * SR); t = np.arange(n) / SR
    e["blip"] = np.sin(2 * np.pi * (900 + 500 * t / 0.15) * t) * np.exp(-t * 30)
    n = int(0.25 * SR); t = np.arange(n) / SR  # stone on stone: a short low knock
    e["klak"] = (np.sin(2 * np.pi * 180 * t) + 0.5 * np.sin(2 * np.pi * 410 * t)) * np.exp(-t * 28) + 0.4 * _lp(rng.standard_normal(n), 0.3) * np.exp(-t * 40)
    n = int(0.2 * SR); t = np.arange(n) / SR  # a soft pop for numbers and labels
    e["pop"] = np.sin(2 * np.pi * (300 + 600 * np.exp(-t * 40)) * t) * np.exp(-t * 22)
    n = int(1.2 * SR); t = np.arange(n) / SR  # counting ticks under a number that runs up
    e["hitung"] = sum(np.sin(2 * np.pi * 1500 * (t - q)) * np.exp(-np.maximum(t - q, 0) * 120) * (t >= q) for q in np.arange(0, 1.1, 0.07))
    n = int(4 * SR)  # rain: filtered noise with drops, looped under rain scenes
    hujan = _lp(rng.standard_normal(n), 0.35) * 0.4
    for _ in range(400):
        p = int(rng.uniform(0, 3.95) * SR); L = int(0.01 * SR)
        hujan[p:p + L] += rng.standard_normal(L) * np.exp(-np.linspace(0, 5, L)) * rng.uniform(0.3, 1)
    e["hujan"] = hujan
    n = int(1.5 * SR); t = np.arange(n) / SR  # the map camera flying in: a rising whoosh that swells and cuts at landing
    e["terbang"] = _bp_sweep(rng.standard_normal(n), 250, 4200) * (t / 1.5) ** 1.6 * (1 - np.exp(-(1.5 - t) * 30))
    n = int(1.0 * SR); t = np.arange(n) / SR  # and landing: a soft deep thump
    e["dentum"] = np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t * 3) + 38) / SR) * np.exp(-t * 4.5) + 0.25 * _lp(rng.standard_normal(n), 0.05) * np.exp(-t * 9)
    n = int(1.5 * SR); t = np.arange(n) / SR  # wood chops for the clearing of 1814
    e["tebang"] = sum((np.sin(2 * np.pi * 220 * (t - q)) + 0.6 * rng.standard_normal(n)) * np.exp(-np.maximum(t - q, 0) * 35) * (t >= q) for q in (0, 0.45, 0.9))
    # ojan 28 Des (Disney principles from make-disney-animation, MIT): sounds for the big moments
    n = int(1.4 * SR); t = np.arange(n) / SR  # a rising tension tone before the moment, cut just before it
    fr = 420 * (2400 / 420) ** (t / 1.4)
    e["naik"] = (np.sin(2 * np.pi * np.cumsum(fr) / SR) * 0.5 + _bp_sweep(rng.standard_normal(n), 400, 3000) * 0.5) * (t / 1.4) ** 2 * (1 - np.exp(-(1.4 - t) * 40))
    n = int(1.6 * SR); t = np.arange(n) / SR  # the hit: a deep bass drop under a short crack
    e["bas"] = np.sin(2 * np.pi * np.cumsum(155 * (26 / 155) ** np.minimum(t / 0.9, 1)) / SR) * np.exp(-t * 2.2) \
        + 0.35 * _lp(rng.standard_normal(n), 0.04) * np.exp(-t * 5) + 0.3 * rng.standard_normal(n) * np.exp(-t * 70)
    n = int(3.5 * SR); t = np.arange(n) / SR  # a warm closing chord at the end card
    e["lonceng"] = sum(a * np.sin(2 * np.pi * hz * t) * np.exp(-t * d) for hz, a, d in
                       ((523.25, 1, 1.1), (659.25, 0.8, 1.3), (783.99, 0.7, 1.5), (1046.5, 0.35, 2.2), (1568, 0.15, 3))) * (1 - np.exp(-t * 300))
    # ojan 28 Des ("Tdk ada suara dentuman" on a phone): hits whose weight sits where a phone speaker can play it.
    # The low body is saturated so its harmonics carry the boom; no rising tone (it sounded like a whistle).
    n = int(1.3 * SR); t = np.arange(n) / SR
    badan = np.sin(2 * np.pi * np.cumsum(55 + 165 * np.exp(-t * 18)) / SR) * np.exp(-t * 3.2)
    e["dentuman"] = np.tanh(2.8 * badan) * 0.8 + 0.5 * _bp_sweep(rng.standard_normal(n), 900, 250) * np.exp(-t * 9) \
        + 0.45 * rng.standard_normal(n) * np.exp(-t * 90) + 0.3 * _lp(rng.standard_normal(n), 0.03) * np.exp(-t * 2.5)
    n = int(2.2 * SR); t = np.arange(n) / SR  # version B: a heavier boom with a stone crack and a longer rumble
    badan = np.sin(2 * np.pi * np.cumsum(45 + 120 * np.exp(-t * 10)) / SR) * np.exp(-t * 2)
    krak = sum(rng.standard_normal(n) * np.exp(-np.maximum(t - q, 0) * 60) * (t >= q) for q in (0, 0.05, 0.11))
    e["dentuman_b"] = np.tanh(3.5 * badan) * 0.75 + 0.35 * _bp_sweep(krak, 2500, 600) + 0.5 * _lp(_lp(rng.standard_normal(n), 0.04), 0.1) * np.exp(-t * 1.6)
    return {k: v / (np.abs(v).max() + 1e-9) * 0.9 for k, v in e.items()}


def jadwal_efek(scenes, bab, fps=30):
    """(name, start seconds, volume) for every effect, from what each scene shows."""
    ev = []
    for i, s in enumerate(scenes):
        a, j, k = s["start"], s["jenis"], s.get("kustom")
        if i:
            ev.append(("whoosh", a, 0.28))
        if j == "teks":
            ev.append(("hentak", a + 0.15, 0.35))
        if j == "angka":
            ev += [("pop", a + 0.1, 0.4), ("hitung", a + 0.25, 0.2)]
        sebelum = -99.0
        for x in s.get("daftar") or []:  # same spacing as Daftar in Panjang.jsx (items at least 0.7 s apart)
            t = max(a + 8 / fps, x["at"], sebelum + 21 / fps)
            sebelum = t
            ev += [("whoosh", t, 0.16), ("blip", t + 0.13, 0.35)]
        for x in s.get("waktu") or []:
            ev.append(("pop", max(a + 0.2, x["at"]), 0.4))
        for x in s.get("info") or []:  # graphics over a Gemini picture (ojan 27 Des)
            ev += [("whoosh", x["at"] - 0.08, 0.14), ("pop", x["at"] + 0.05, 0.32)] + ([("hitung", x["at"] + 0.2, 0.18)] if x["tipe"] == "angka" else [])
        for q in range(len(s.get("titik") or [])):
            ev.append(("blip", a + (10 + q * 18) / fps, 0.35))
        if s.get("zoom_at") is not None:  # the camera flies in to the place (ojan 27 Des)
            z = s["zoom_at"]
            ev += [("terbang", z, 0.42), ("dentum", z + ZOOM_DETIK - 0.12, 0.5), ("pop", z + ZOOM_DETIK, 0.35)]
        if j == "komik":
            ev.append(("boom", a + 0.1, 0.4))
        if j == "kustom":
            ev += {
                "telur": [("hentak", a + 0.15, 0.5), ("runtuh", a + 2.0, 0.25)],
                "kunci": [("klak", a + 2.5, 0.8)],
                "jaladwara": [("hujan", a, 0.35), ("pop", a + 0.9, 0.35), ("hitung", a + 1.1, 0.2)],
                "andesit": [("klak", a + 0.6, 0.5), ("klak", a + 1.4, 0.4), ("hitung", a + 0.8, 0.2)],
                "abu": [("gemuruh", a + 0.2, 0.45)],
                "penemuan": [("tebang", a + 0.7, 0.5), ("tebang", a + 2.2, 0.4)],
                "pemugaran": [("klak", a + 0.5, 0.5), ("klak", a + 1.2, 0.45), ("hitung", a + 0.7, 0.2)],
                "kaki": [("runtuh", a + 1.0, 0.3)],
                "relief": [("blip", a + 1.0, 0.25)],
            }.get(k, [])
        if j == "gambar":
            ev += {"hujan": [("hujan", a, 0.3)], "abu": [("gemuruh", a + 0.1, 0.35)], "asap": [("tebang", a + 0.8, 0.3)] if "cornelius" in s.get("asal", "") else []}.get(s.get("efek"), [])
            if any(w in s.get("asal", "") for w in ("pemahat", "pemugaran", "progo")):
                ev += [("klak", a + 0.5 + q * 0.4, 0.2) for q in range(5)]
        if j == "teks":
            ev += {"pahat": [("klak", a + 0.4 + q * 0.33, 0.25) for q in range(6)], "gunung": [("gemuruh", a + 0.1, 0.4)],
                   "hujan": [("hujan", a, 0.3)], "pekerja": [("klak", a + 1.0, 0.25), ("klak", a + 2.6, 0.25)],
                   "warisan": [("pop", a + 0.2, 0.45)], "prasasti": [("klak", a + 0.5 + q * 0.3, 0.2) for q in range(5)]}.get(s.get("latar"), [])
    # ojan 28 Des: "Jelek efek suara yg baru itu" (the rising tone sounded like a whistle, the bass drop was too low for a
    # phone): no rising tone, silence, closing chord or panned whoosh; just one hit a phone can play
    for s in scenes:
        if s.get("puncak") is not None:
            ev.append((DENTUMAN, s["puncak"], 1.2))  # ojan chose version A; louder so it carries over the voice
    for b in bab[1:]:
        ev.append(("hentak", b["start"] + 0.1, 0.5))
    return ev


DENTUMAN = "dentuman"  # or "dentuman_b"
SUNYI = 0.28  # seconds of silence (music and effects) right before a big moment
KATA_PUNCAK = ("meletus", "letusan", "perang", "menyerang", "serangan", "hancur", "runtuh", "gempa", "tewas", "terbunuh",
               "membakar", "terbakar", "ledakan", "meledak", "tenggelam", "menghancurkan", "pemberontakan", "tumbang", "porak")


def pilih_puncak(scenes, words, maks=5, jarak=60.0):
    """ojan 28 Des (Disney principles): a few big moments per video, at the word that names them (an eruption, a war,
    a fall), at least a minute apart. The video punches in, shakes and flashes there; the sound goes quiet just before."""
    calon = []
    for s in scenes:
        if s["jenis"] in ("peta", "komik", "foto") or s["end"] - s["start"] < 3:
            continue
        for w in words:
            if s["start"] + 0.8 <= w["start"] < s["end"] - 0.8 and re.sub(r"[^a-z]", "", w["text"].lower()) in KATA_PUNCAK:
                calon.append((w["start"], s))
                break
    pilih = []
    for t, s in calon:
        if all(abs(t - u) >= jarak for u, _ in pilih):
            pilih.append((t, s))
    if len(pilih) > maks:  # spread over the video
        pilih = [pilih[round(k * (len(pilih) - 1) / (maks - 1))] for k in range(maks)]
    for t, s in pilih:
        s["puncak"] = round(t, 3)
    return [t for t, _ in pilih]


def jalur_efek(scenes, bab, durasi, dest):
    """One WAV with every effect at its time (rain is looped over its whole scene)."""
    import wave

    fx = efek()
    out = np.zeros(int((durasi + 3) * SR))
    kiri, kanan, geser = np.zeros_like(out), np.zeros_like(out), 0
    for nama, t, vol in jadwal_efek(scenes, bab):
        x = fx[nama]
        if nama == "hujan":  # loop over the scene it starts
            akhir = next((s["end"] for s in scenes if abs(s["start"] - t) < 0.01), t + 8)
            n = int((akhir - t) * SR)
            x = np.tile(x, n // len(x) + 1)[:n] * np.minimum(1, np.minimum(np.arange(n), n - np.arange(n)) / (0.6 * SR))
        p = int(t * SR)
        x = x[:len(out) - p] * vol
        if False:  # panned whoosh, turned off (ojan 28 Des)  # sweeps across the stereo field, every other one the other way
            u = np.linspace(0, 1, len(x)) if geser % 2 == 0 else np.linspace(1, 0, len(x))
            kiri[p:p + len(x)] += x * np.cos(u * np.pi / 2) * 1.2; kanan[p:p + len(x)] += x * np.sin(u * np.pi / 2) * 1.2
            geser += 1
        else:
            out[p:p + len(x)] += x
    kiri, kanan = kiri + out, kanan + out
    kiri, kanan = (np.clip(c * 0.55, -0.98, 0.98) for c in (kiri, kanan))  # effects sit well under the voice
    st = (np.stack([kiri, kanan], 1) * 32767).astype(np.int16)
    with wave.open(str(dest), "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
    return dest


def campur(video, suara, efek_wav, musik, out, musik_vol=0.32, sunyi=()):
    """Voice on top, music ducked under the voice, effects; loudness -14 LUFS like YouTube."""
    import subprocess

    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(video)],
                               capture_output=True, text=True, check=True).stdout)
    fc = (f"[1:a]aresample=48000,asplit[v1][v2];"
          f"[2:a]aresample=48000,volume={musik_vol}{''.join(f",volume=0:enable='between(t,{z - SUNYI:.2f},{z:.2f})'" for z in sunyi)},afade=t=in:d=2,afade=t=out:st={max(dur - 3, 0):.2f}:d=3,atrim=0:{dur:.2f}[m];"
          f"[m][v1]sidechaincompress=threshold=0.025:ratio=7:attack=15:release=450[md];"
          f"[3:a]aresample=48000[fx];"
          f"[v2][md][fx]amix=inputs=3:normalize=0:duration=first,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(video), "-i", str(suara), "-stream_loop", "-1", "-i", str(musik),
                    "-i", str(efek_wav), "-filter_complex", fc, "-map", "0:v", "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast",
                    "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart",
                    "-t", f"{dur:.2f}", str(out)], check=True)
    return out


def waktu_foto(s):
    """When to take a scene's preview still: after its last list or timeline item has appeared."""
    item = [x["at"] for x in (s.get("daftar") or s.get("waktu") or [])]
    t = max(item) + 1.2 if item else s["start"] + 4.0
    return max(s["start"] + 0.5, min(t, s["end"] - 0.4))


# ---------------------------------------------------------------- Gemini pictures (ojan makes them from our prompts)
TETAP = {"telur", "bukit", "kunci"}
ULANG_MAKS = 2  # hand-drawn diagrams that a picture would not explain better
GERAK = ["masuk", "kanan", "keluar", "kiri", "naik", "masuk", "turun"]


def pasang_gambar(adegan, scenes, daftar, src_dir, dest, log=print):
    """Put each picture on the scene whose narration says most of its words (each picture once, a second time where
    another text scene fits it well). Hand-drawn scenes other than the diagrams in TETAP give way to a picture."""
    import shutil

    boleh = lambda s: s["jenis"] in ("teks", "kustom") and s.get("kustom") not in TETAP  # noqa: E731
    skor = lambda g, i: sum(k in adegan[i]["teks"].lower() for k in g["kata"])  # noqa: E731
    pasang, pakai = {}, {}
    for n, g in enumerate(daftar):  # pictures planned for a given scene (bot flow) go straight there
        i = g.get("adegan")
        if isinstance(i, int) and 0 <= i < len(scenes) and i not in pasang:
            pasang[i], pakai[n] = n, 1
    pasangan = sorted(((skor(g, i), -i, n, i) for n, g in enumerate(daftar) if g.get("kata") for i in range(len(scenes)) if boleh(scenes[i])), reverse=True)
    for sk, _, n, i in pasangan:  # strongest match first; every picture once
        if sk < 1 or i in pasang or n in pakai:
            continue
        pasang[i], pakai[n] = n, 1
    ulang = 0  # ojan (26 Des): no picture comes back, at most 2 pictures may appear a second time in a video
    for sk, _, n, i in pasangan:
        if ulang >= ULANG_MAKS or sk < 2 or i in pasang or pakai.get(n, 0) >= 2 or any(pasang.get(j) == n for j in (i - 1, i + 1)):
            continue
        pasang[i], pakai[n] = n, 2
        ulang += 1
    for k, (i, n) in enumerate(sorted(pasang.items())):
        g = daftar[n]
        nama = f"g{n + 1:02d}{Path(g['file']).suffix or '.jpg'}"
        if not (dest / nama).exists():
            shutil.copy(Path(src_dir) / g["file"], dest / nama)
        sc = scenes[i]
        sc.update(jenis="gambar", kustom="", latar="", gambar=f"work/{nama}", asal=g["file"], efek=g.get("efek", "debu"), gerak=GERAK[k % len(GERAK)],
                  tokoh=bool(g.get("tokoh")))  # a real person drawn by Gemini gets a small "Ilustrasi" tag (ojan 26 Des)
        if g.get("klip_file"):  # ojan 29 Des: a Google Flow clip for this picture (fitted in pasang_klip)
            sc["klip_asal"] = g["klip_file"]
        if not sc.get("judul"):
            sc["judul"] = " ".join(adegan[i]["teks"].split()[:5]).rstrip(".,")
    atur_latar(adegan, scenes)
    log(f"  gambar: {len(pasang)} adegan dari {len(pakai)} gambar; tidak terpakai: "
        + (", ".join(g["file"] for n, g in enumerate(daftar) if n not in pakai) or "-"))
    return scenes


GAYA_GAMBAR = ("Style: detailed flat vector illustration with soft cel shading, gentle long shadows, warm rim light, subtle paper grain "
               "texture, layered depth with foreground, middle ground and background. Warm palette of terracotta, cream, mustard yellow, "
               "sage green and deep teal. No text, no letters, no watermark. Keep the upper-left quarter calm and simple for a title "
               "overlay. Landscape 16:9.")

GAYA_GAMBAR_LUKIS = ("Style: highly detailed cinematic flat illustration, like a painted film matte: clean flat shapes with soft "
                     "gradient shading, golden-hour volumetric light and god rays, atmospheric haze between layers, rim light on "
                     "edges, realistic soft shadows, fine painterly grain texture, deep layered depth with a slightly blurred "
                     "foreground. Rich realistic colours of stone, earth, foliage and sky, accurate period details. No text, no "
                     "letters, no watermark. Keep the upper-left quarter calm for a title overlay. Landscape 16:9.")

PROMPT_GAMBAR = """Video YouTube mendatar "{judul}" memakai animasi buatan kode, ditambah beberapa ilustrasi yang dibuat di Gemini untuk
momen yang butuh gambar nyata: tokoh, tempat, peristiwa, benda bersejarah, suasana zaman dulu. Peta, angka, daftar dan diagram TIDAK perlu.
Tulis prompt gambar untuk SEMUA {n} adegan di bawah (satu gambar per adegan), karena animasi kode untuk adegan-adegan ini akan
terlihat polos. Tiap gambar harus berbeda isinya. Untuk adegan yang berupa penjelasan umum atau pertanyaan, gambarkan suasana atau benda
yang paling dekat dengan isinya.

Adegan:
{adegan}

Jawab JSON: daftar objek {{"adegan": nomor adegan, "prompt": "deskripsi gambar BAHASA INGGRIS 2-4 kalimat: apa yang terlihat, tempat,
zaman, pakaian dan bangunan yang akurat untuk zamannya, cahaya dan suasana; tanpa tulisan", "efek": salah satu "debu", "kabut", "hujan",
"abu", "asap" (gerakan partikel yang cocok dengan gambarnya), "tokoh": true kalau gambar menampilkan wajah atau sosok tokoh nyata
yang punya nama (raja, penjelajah, arsitek, pejabat), selain itu false, "gerak": prompt BAHASA INGGRIS 1-2 kalimat untuk mengubah gambar
itu jadi klip video 8 detik di Google Flow: gerakan kamera pelan (dolly, pan, orbit) dan gerakan alami di dalam gambar (air mengalir,
asap, kain berkibar, orang berjalan, kapal berlayar), tanpa tokoh baru, "klip": true hanya untuk adegan yang paling hidup kalau bergerak
(ada air, api, asap, keramaian, kapal, pasukan, alam), paling banyak {klip} adegan}}. Hanya fakta yang ada di narasi."""

KLIP_SARAN = 10  # ojan 29 Des: Google Flow clips per long video the bot suggests (each costs Flow credits); any picture may get one
GAYA_GERAK = ("Keep the exact art style, colours and composition of the starting image. Slow cinematic camera move, gentle natural "
              "motion only, no new characters, no text, no talking, no cuts. 16:9.")
KLIP_LAMBAT = 0.7  # a clip shorter than its scene plays down to 0.7x speed, then holds its last frame


def tandai_tokoh(gambar, adegan, log=print):
    """ojan (27 Des): the "Ilustrasi" tag was missing on pictures of historical figures (Gunadharma, Cornelius, Raffles...),
    because the image prompts rarely name the person. Ask Gemini per picture with its prompt AND the narration of its scene."""
    from .common import gemini_json

    daftar = "\n".join(f"{n}. Gambar: {g['prompt'][:260]}\n   Narasi adegan: {adegan[g['adegan']]['teks'][:260] if 0 <= g.get('adegan', -1) < len(adegan) else ''}"
                       for n, g in enumerate(gambar, 1))
    try:
        d = gemini_json(
            "Video sejarah memberi label kecil \"Ilustrasi\" pada gambar AI yang memperlihatkan sosok orang sungguhan dalam sejarah. "
            "Pilih nomor gambar yang menampilkan wajah atau sosok utama seorang tokoh tertentu: raja, ratu, pangeran, arsitek atau "
            "pemahat legendaris, penjelajah, pejabat kolonial, insinyur, fotografer, ulama, pahlawan, baik namanya disebut di narasi "
            "maupun hanya digambarkan sebagai tokoh tertentu. Jangan pilih gambar yang hanya berisi pekerja tanpa nama, kerumunan, "
            "siluet kecil, bangunan, atau pemandangan. Balas JSON {\"nomor\": [..], \"alasan\": {\"nomor\": \"siapa\"}}.\n\n" + daftar,
            temperature=0.2, cadangan=True)
        tk = {int(x) for x in (d.get("nomor") or []) if str(x).strip().isdigit()}
        log(f"  tokoh (Ilustrasi): {sorted(tk)} {d.get('alasan') or ''}")
    except Exception as e:  # noqa: BLE001
        log(f"  tanda tokoh gagal: {e}")
        return gambar
    for n, g in enumerate(gambar, 1):
        g["tokoh"] = bool(g.get("tokoh")) or n in tk
    return gambar


GAMBAR_MIN = 40  # ojan 28 Des: at least 40 Gemini pictures per long video, more where drawing a scene is hard


def rencana_gambar(naskah, adegan, scenes, log=print):
    """The Gemini pictures this video should get: one per ~40 s, for scenes that are not maps, numbers, lists or diagrams."""
    from .common import gemini_json

    # ojan (26 Des): whatever code cannot draw well goes to a Gemini picture. Code keeps only what it draws well: maps,
    # numbers, lists, timelines, comic bursts and the hand-drawn diagrams in TETAP; every other scene gets a picture.
    boleh = [i for i, sc in enumerate(scenes) if sc["jenis"] in ("teks", "kustom", "foto") and sc.get("kustom") not in TETAP]
    # ojan 28 Des: "gambar gemini minimal 40 gambar ya, bsa lebih": no upper limit any more, and when the drawable scenes
    # give fewer than 40, number, list and timeline scenes are turned into pictures too (their graphics then move over the
    # picture), spread evenly over the video
    if len(boleh) < GAMBAR_MIN:
        lain = [i for i, sc in enumerate(scenes) if sc["jenis"] in ("angka", "daftar", "waktu", "komik") and i not in boleh]
        perlu = min(GAMBAR_MIN - len(boleh), len(lain))
        if perlu:
            boleh = sorted(boleh + [lain[round(k * (len(lain) - 1) / max(perlu - 1, 1))] for k in range(perlu)])
    out = prompt_gambar_untuk(naskah, adegan, boleh, log)
    log(f"  rencana gambar Gemini: {len(out)} gambar, adegan {[g['adegan'] + 1 for g in out]}")
    return out


def prompt_gambar_untuk(naskah, adegan, boleh, log=print):
    """Gemini picture prompts for the given scenes, asked in parts of PARTISI scenes."""
    from .common import gemini_json

    d = []
    for a0 in range(0, len(boleh), PARTISI):  # in parts, like the plan (ojan 28 Des)
        bag = boleh[a0:a0 + PARTISI]
        teks = "\n".join(f"{i + 1}. [{int(adegan[i]['start']) // 60}:{int(adegan[i]['start']) % 60:02d}] {adegan[i]['teks']}" for i in bag)
        try:
            r = gemini_json(PROMPT_GAMBAR.format(judul=naskah["judul"], n=len(bag), adegan=teks,
                                                 klip=max(1, round(KLIP_SARAN * len(bag) / max(len(boleh), 1)))), temperature=0.5, cadangan=True)
        except Exception as e:  # noqa: BLE001
            log(f"  prompt gambar bagian {a0 + 1} gagal: {e}")
            continue
        d += r if isinstance(r, list) else r.get("gambar", [])
    out, dipakai = [], set()
    for x in d:
        try:
            i = int(x.get("adegan")) - 1
        except (TypeError, ValueError):
            continue
        if i not in boleh or i in dipakai or not str(x.get("prompt") or "").strip():
            continue
        dipakai.add(i)
        gaya = GAYA_GAMBAR_LUKIS if gaya_video(naskah["judul"]) == "lukis" else GAYA_GAMBAR
        out.append({"adegan": i, "prompt": str(x["prompt"]).strip() + " " + gaya,
                    "efek": x.get("efek") if x.get("efek") in ("debu", "kabut", "hujan", "abu", "asap") else "debu",
                    "tokoh": x.get("tokoh") is True,
                    "gerak": (str(x.get("gerak") or "").strip() + " " + GAYA_GERAK).strip() if x.get("gerak") else "",
                    "klip": x.get("klip") is True and bool(x.get("gerak"))})
    out.sort(key=lambda g: g["adegan"])
    saran = [g for g in out if g["klip"]]
    if len(saran) > KLIP_SARAN:  # keep at most KLIP_SARAN suggestions, spread over the video
        for k, g in enumerate(saran):
            g["klip"] = k in {round(j * (len(saran) - 1) / (KLIP_SARAN - 1)) for j in range(KLIP_SARAN)}
    return out


def durasi_klip(path):
    import subprocess

    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                         capture_output=True, text=True, check=True).stdout.strip()
    return float(out)


def poster_klip(src, dest):
    """First frame of a clip as the scene's still (used when ojan sent only the clip, no picture)."""
    import subprocess

    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-frames:v", "1", "-q:v", "2", str(dest)], check=True, timeout=120)
    return dest


def siapkan_klip(src, dest, detik, fps=30):
    """ojan 29 Des (Google Flow clips): a clip -> silent 1920x1080 30 fps video exactly `detik` long. A clip longer than
    the scene is cut; a shorter one plays slower (down to KLIP_LAMBAT) and then holds its last frame. Vertical or square
    clips are cropped to fill the frame. Returns (speed, seconds of real motion)."""
    import subprocess

    asli = durasi_klip(src)
    laju = 1.0 if asli >= detik else max(KLIP_LAMBAT, asli / detik)
    gerak = min(detik, asli / laju)
    vf = (f"scale=1920:1080:force_original_aspect_ratio=increase,crop=1920:1080,setsar=1,setpts=PTS/{laju:.4f},fps={fps},"
          f"tpad=stop_mode=clone:stop_duration={max(0.0, detik - gerak) + 1:.2f}")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(src), "-an", "-vf", vf, "-t", f"{detik:.3f}", "-c:v", "libx264",
                    "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(dest)],
                   check=True, timeout=900)
    return laju, gerak


def pasang_klip(scenes, src_dir, dest, fps=30, log=print):
    """Scenes whose picture came with a clip play the clip instead (only the picture's first scene; a second use stays
    a still). Each clip is fitted to its scene (+ the crossfade into the next one)."""
    dipakai = set()
    for i, sc in enumerate(scenes):
        k = sc.pop("klip_asal", None)
        if not k or k in dipakai:
            sc.pop("klip", None)
            continue
        dipakai.add(k)
        detik = (sc["end"] - sc["start"]) + 10 / fps
        nama = f"k{i + 1:02d}.mp4"
        try:
            laju, gerak = siapkan_klip(Path(src_dir) / k, Path(dest) / nama, detik, fps)
        except Exception as e:  # noqa: BLE001
            log(f"  klip {k} gagal disiapkan, adegan {i + 1} memakai gambar: {e}")
            sc.pop("klip", None)
            continue
        sc["klip"] = f"work/{nama}"
        log(f"  klip adegan {i + 1}: {k}, {detik:.1f} dtk, laju {laju:.2f}, bergerak {gerak:.1f} dtk")
    return scenes


IKON_KATA = [  # ojan 28 Des: every drawn title scene showed the same volcano; the object in focus now follows the narration
    ("perang", ("serang", "pasukan", "perang", "pemberontak", "ancaman", "menyerbu", "musuh", "kemenangan", "tentara", "pertempuran")),
    ("prasasti", ("prasasti", "batu bertulis", "tulisan", "piagam", "bertanggal")),
    ("kapal", ("kapal", "armada", "laut", "pelabuhan", "berlayar", "dagang", "perdagangan", "maluku", "laksamana", "pesisir")),
    ("sungai", ("sungai", "brantas", "bendungan", "lembah", "aliran", "air ")),
    ("gunung", ("merapi", "gunung", "letusan", "meletus", "abu", "sindoro", "gempa", "guntur", "endapan", "geologi")),
    ("candi", ("candi", "prambanan", "borobudur", "situs", "bangunan suci", "tugu", "arca", "mahameru")),
    ("lontar", ("kitab", "naskah", "daftar", "catatan", "sejarawan", "ahli", "teori", "penelitian", "peneliti", "dugaan", "wabah", "tafsir")),
    ("joglo", ("istana", "raja", "kerajaan", "takhta", "ibu kota", "keraton", "wangsa", "rakyat", "pesta", "pernikahan", "desa", "permukiman")),
]


IKON_EPISODE = {3: "gunung", 4: "kapal", 5: "joglo", 6: "candi", 7: "kapal", 8: "joglo", 9: "perang", 10: "kapal", 11: "joglo",
                12: "kapal", 13: "joglo", 14: "lontar", 15: "gunung", 16: "kapal", 17: "perang", 18: "sungai", 19: "lontar",
                20: "lontar", 21: "joglo", 22: "perang", 23: "perang"}  # the fallback object when the narration names none


def ikon_episode(no):
    return IKON_EPISODE.get(int(no or 0), "lontar")


LATAR_KATA = [  # ojan 28 Des: the scenery behind each drawn scene follows its narration and changes from scene to scene
    ("laut", ("laut", "pelabuhan", "kapal", "armada", "berlayar", "pesisir", "pantai", "maluku", "samudra")),
    ("sungai", ("sungai", "brantas", "bendungan", "lembah", "aliran")),
    ("sawah", ("sawah", "panen", "petani", "rakyat", "pajak", "beras", "padi", "tanah")),
    ("desa", ("desa", "warga", "permukiman", "rumah", "penduduk", "kampung")),
    ("candi", ("candi", "prambanan", "borobudur", "tempat suci", "bangunan suci", "arca", "tugu")),
    ("gunung", ("merapi", "gunung", "letusan", "meletus", "abu", "sindoro", "gempa", "mahameru", "penanggungan")),
    ("kota", ("istana", "ibu kota", "keraton", "kota", "museum")),
    ("hutan", ("hutan", "semak", "sunyi", "hilang", "terkubur", "tertimbun")),
]
WAKTU = ["pagi", "siang", "senja", "malam"]


def pilih_latar(scenes, words):
    """Scenery and time of day for each drawn scene: what its narration names, never the same as the drawn scene before."""
    seb_p, seb_w, n = None, None, 0
    for s in scenes:
        if s["jenis"] not in ("teks", "angka", "daftar", "waktu"):
            continue
        t = (" ".join(w["text"] for w in words if s["start"] <= w["start"] < s["end"]) + " " + str(s.get("judul") or "")).lower()
        skor = [(sum(len(re.findall(r"\b" + re.escape(k), t)) for k in kata), -i, nm) for i, (nm, kata) in enumerate(LATAR_KATA)]
        cocok = [nm for sk, _, nm in sorted(skor, reverse=True) if sk > 0]
        cadangan = ["padang", "hutan", "sawah", "desa", "gunung", "sungai"]
        s["pemandangan"] = next(nm for nm in cocok + cadangan[n % 6:] + cadangan if nm != seb_p)
        if re.search(r"\b(malam|bulan|bintang|gelap)\b", t):
            w = "malam"
        elif re.search(r"\b(senja|sore|akhir|runtuh|sunyi|terakhir)\b", t):
            w = "senja"
        else:
            w = WAKTU[n % 4]
        # "jam", not "waktu": "waktu" is the year timeline of a timeline scene (the 28 Des render broke on that)
        s["jam"] = w if w != seb_w else WAKTU[(WAKTU.index(w) + 1) % 4]
        seb_p, seb_w, n = s["pemandangan"], s["jam"], n + 1
    return scenes


def pilih_ikon(scenes, words, ep_ikon="gunung"):
    """The drawn object for each title scene, from its narration and title; never the same twice in a row."""
    sebelum, hitung = None, {}
    for s in scenes:
        if s["jenis"] != "teks":
            continue
        t = (" ".join(w["text"] for w in words if s["start"] <= w["start"] < s["end"]) + " " + str(s.get("judul") or "") + " " + str(s.get("label") or "")).lower()
        skor = [(sum(len(re.findall(r"\b" + re.escape(k), t)) for k in kata), -n, ik) for n, (ik, kata) in enumerate(IKON_KATA)]
        cocok = [ik for sk, _, ik in sorted(skor, reverse=True) if sk > 0]
        if cocok and (cocok[0] != sebelum or len(cocok) == 1):  # what the narration names, even twice in a row
            s["ikon"] = cocok[0]
        else:  # otherwise the next match, or a fallback that differs from the scene before
            s["ikon"] = next(ik for ik in cocok[1:] + [ep_ikon, "lontar", "joglo", "candi"] if ik != sebelum)
        sebelum = s["ikon"]
        s["varian"] = hitung.get(s["ikon"], 0)  # ojan 28 Des: the same kind of object drawn in another form each time
        hitung[s["ikon"]] = s["varian"] + 1
    return scenes


PROMPT_JUDUL = """Video sejarah "{judul}". Tiap adegan di bawah punya judul layar dan label kecil, lalu narasinya. Periksa apakah judul dan
label cocok dengan narasi ADEGAN ITU SENDIRI (bukan adegan sebelum atau sesudahnya). Kalau tidak cocok atau kosong, tulis yang baru:
judul 2-5 kata (singkat, tanpa "dan"), label paling banyak 28 huruf (tempat, tahun, atau tokoh yang disebut di narasi itu, atau kosong), "sorot" satu kata dari
judul. Hanya fakta yang ada di narasi itu. Kalau sudah cocok, jangan diubah.

Adegan:
{adegan}

Jawab JSON: daftar objek HANYA untuk adegan yang diubah: {{"no": nomor, "judul": "...", "label": "...", "sorot": "..."}}."""


def perbaiki_judul(judul, scenes, words, log=print):
    """ojan 28 Des ("Armada Cheng Ho" over the narration about Mahendradatta): titles checked against their own narration,
    in parts, at render time, so a video prepared before the fix gets right titles too."""
    from .common import gemini_json

    from concurrent.futures import ThreadPoolExecutor

    idx = [i for i, s in enumerate(scenes) if s["jenis"] in ("teks", "angka", "gambar", "daftar")]
    ubah = 0

    def tanya(bag):  # all parts at once and few retries: this runs inside the render, which should not wait long
        teks = "\n".join(f"{i + 1}. judul: {scenes[i].get('judul') or '-'} | label: {scenes[i].get('label') or '-'} | narasi: "
                         + " ".join(w["text"] for w in words if scenes[i]["start"] <= w["start"] < scenes[i]["end"]) for i in bag)
        try:
            return bag, gemini_json(PROMPT_JUDUL.format(judul=judul, adegan=teks), temperature=0.2, tries=3, timeout=90, cadangan=True)
        except Exception as e:  # noqa: BLE001
            log(f"  cek judul gagal: {e}")
            return bag, []

    with ThreadPoolExecutor(4) as ex:
        hasil = list(ex.map(tanya, [idx[a0:a0 + PARTISI] for a0 in range(0, len(idx), PARTISI)]))
    for bag, d in hasil:
        for x in d if isinstance(d, list) else d.get("adegan", []):
            try:
                i = int(x.get("no")) - 1
            except (TypeError, ValueError, AttributeError):
                continue
            if i in bag and str(x.get("judul") or "").strip() and len(str(x["judul"]).split()) <= 6:
                s = scenes[i]
                s["judul"] = str(x["judul"]).strip()[:60]
                s["label"] = str(x.get("label") or "").strip()[:28]
                s["sorot"] = str(x.get("sorot") or "").strip()
                ubah += 1
    log(f"  cek judul: {ubah} judul diperbaiki")
    return scenes


PROMPT_INFO = """Video sejarah "{judul}". Adegan di bawah menampilkan gambar ilustrasi penuh. Supaya tidak sepi, di atas gambar akan
muncul grafik kecil bergerak tepat saat narasi menyebut hal penting. Untuk tiap adegan, pilih 1-2 hal dari narasinya:
- "angka": jumlah atau ukuran dengan satuan, nilai pakai angka, contoh "3 ton", "47 meter", "1.200 tahun"
- "tahun": tahun atau tanggal, contoh "929 M", "12 Nov 856"
- "tempat": nama tempat, contoh "Malang"
- "tokoh": nama orang, label perannya, contoh nilai "Mpu Sindok", label "Raja Medang"
- "fakta": inti kalimat dalam 3-7 kata, kalau tidak ada angka, tahun, tempat atau tokoh
Hanya fakta yang ada di narasi. Tulis angka dengan digit walau di narasi dieja. nilai paling banyak 28 huruf, label paling banyak 30.
"kata": satu kata PERSIS dari narasi saat hal itu diucapkan (untuk waktu munculnya).

Adegan:
{adegan}

Jawab JSON: daftar objek {{"adegan": nomor, "tipe": "angka|tahun|tempat|tokoh|fakta", "nilai": "...", "label": "...", "kata": "..."}}."""


def info_gambar(judul, scenes, words, log=print):
    """ojan (27 Des): numbers, years, places, names or a short fact shown as moving graphics over the Gemini pictures."""
    from .common import gemini_json

    idx = [i for i, s in enumerate(scenes) if s["jenis"] == "gambar" and "info" not in s]
    if not idx:
        return scenes
    teks = lambda s: " ".join(w["text"] for w in words if s["start"] <= w["start"] < s["end"])  # noqa: E731
    daftar = "\n".join(f"{n + 1}. {teks(scenes[i])}" for n, i in enumerate(idx))
    try:
        d = gemini_json(PROMPT_INFO.format(judul=judul, adegan=daftar), temperature=0.3, cadangan=True)
    except Exception as e:  # noqa: BLE001
        log(f"  info gambar gagal: {e}")
        return scenes
    d = d if isinstance(d, list) else d.get("info", [])
    for i in idx:
        scenes[i]["info"] = []
    for x in d:
        try:
            i = idx[int(x.get("adegan")) - 1]
        except (TypeError, ValueError, IndexError):
            continue
        s = scenes[i]
        tipe, nilai = str(x.get("tipe") or ""), str(x.get("nilai") or "").strip()[:28]
        if tipe not in ("angka", "tahun", "tempat", "tokoh", "fakta") or not nilai or len(s["info"]) >= 2:
            continue
        kata = re.sub(r"\W", "", str(x.get("kata") or "").lower())
        at = next((w["start"] for w in words if s["start"] <= w["start"] < s["end"] and kata and kata in re.sub(r"\W", "", w["text"].lower())), None)
        at = min(max(at if at is not None else s["start"] + 1.0 + 1.6 * len(s["info"]), s["start"] + 0.5), s["end"] - 1.2)
        if any(abs(at - y["at"]) < 1.0 for y in s["info"]):
            at += 1.0
        s["info"].append({"tipe": tipe, "nilai": nilai, "label": str(x.get("label") or "").strip()[:30], "at": round(at, 2)})
    log(f"  info di gambar: {sum(len(scenes[i]['info']) for i in idx)} grafik di {len(idx)} adegan")
    return scenes


def atur_latar(adegan, scenes):
    """Give every text scene a different code drawing (each at most once, ojan 26 Des), best word match first;
    once all are used the scene keeps a plain title card."""
    pakai = set()
    teks = [i for i, sc in enumerate(scenes) if sc["jenis"] == "teks"]
    netral = {"candi_jauh": 4, "stupa": 2, "arsip": 1}  # when no drawing fits the words, a plain one
    skor = lambda i, n: (len(_kata(adegan[i]["teks"]) & _kata(LATAR[n])) + (2 if n == "tanya" and "?" in adegan[i]["teks"] else 0)  # noqa: E731
                         + (1 if n == "hujan" and "hujan" in adegan[i]["teks"].lower() else 0))
    pasangan = sorted(((skor(i, n), netral.get(n, 0), -i, n, i) for i in teks for n in LATAR), reverse=True)
    dapat = {}
    for sk, _, _, n, i in pasangan:
        if i in dapat or n in pakai:
            continue
        dapat[i] = n
        pakai.add(n)
    for i in teks:
        scenes[i]["latar"] = dapat.get(i, "")
    return scenes
