"""Background theme ("latar") and vector stickers for the Kolase video.

- Theme: the script may name one ("latar"); otherwise it is guessed from the topic words. config "latar":
  "otomatis" (default) picks per topic, "warna" keeps the old colourful board, or a theme name forces that theme.
- Stickers: extra vector stickers (Noto Emoji SVGs in motion/public/stiker/) on top of the photos and cut-outs,
  never instead of them. The script may list them per scene ("stiker"); otherwise they are matched from the
  scene's words. config "stiker_vektor" (default true) turns them off.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DAFTAR = ROOT / "motion" / "public" / "stiker" / "daftar.json"

TEMA = {
    "meja": "meja penjelajah dengan peta kuno (geografi, negara, pulau, tempat, perjalanan, penjelajahan)",
    "detektif": "papan detektif dengan benang merah (misteri, kasus, kejahatan, teka-teki, konspirasi, hilang)",
    "senja": "langit senja dan gunung (alam, gunung, cuaca, bencana alam, iklim, gletser)",
    "malam": "langit malam berbintang (luar angkasa, planet, bintang, astronomi, hal gaib)",
    "sepia": "langit sepia hangat (sejarah, zaman dulu, kerajaan, perang, tokoh lama)",
    "hijau": "hutan tropis rimbun (tumbuhan, flora, hutan, bunga, serangga)",
    "jurnal": "buku catatan terbuka (sains sehari-hari, penemuan, bahasa, budaya, topik umum)",
    "bola": "bola dunia berputar ke lokasi (perbandingan negara, rekor dunia, peta dunia, topik global)",
    "dapur": "dapur dengan meja kayu dan bahan masakan (kuliner, makanan, minuman, resep, bumbu)",
    "satwa": "sabana sore dengan satwa liar (hewan, satwa endemik, burung, reptil, mamalia)",
    "tubuh": "layar lab biru dengan sel darah dan DNA (tubuh manusia, organ, kesehatan, kebiasaan tubuh)",
    "laut": "bawah laut dengan karang, ikan dan kapal karam (laut, samudra, palung, makhluk laut, kapal tenggelam)",
    "stadion": "stadion malam dengan lampu sorot dan penonton (olahraga, atlet, pertandingan, juara)",
    "teknologi": "cetak biru dengan sirkuit menyala (teknologi, internet, gawai, robot, satelit komunikasi)",
}

# topic words -> theme, checked in this order (first theme with the most hits wins).
# Narrow themes (laut, satwa, dapur, tubuh, stadion, teknologi) come before the broad ones so a tie goes to the narrow one.
KATA = {
    "detektif": "misteri misterius rahasia kasus kejahatan detektif hilang lenyap konspirasi teka-teki penyelidikan pembunuhan pencurian mencuri hantu kutukan aneh",
    "malam": "planet bintang galaksi astronomi antariksa angkasa nasa roket astronot bulan matahari komet meteor asteroid alien ufo orbit satelit tata surya lubang hitam",
    "laut": "laut lautan samudra samudera palung mariana kedalaman karang terumbu ikan hiu paus lumba-lumba gurita ubur-ubur penyu kapal karam bangkai titanic penyelam menyelam selam",
    "satwa": "hewan binatang satwa fauna burung reptil mamalia harimau gajah orangutan komodo cenderawasih badak banteng anoa tarsius kanguru jerapah singa monyet primata buaya ular kadal endemik spesies predator punah",
    "hijau": "flora tumbuhan tanaman pohon hutan bunga anggrek rafflesia daun jamur lumut serangga kupu-kupu lebah semut",
    "dapur": "makanan masakan kuliner resep rendang sate soto rawon gudeg bakso tempe sambal bumbu rempah koki memasak dimasak kue jajanan camilan minuman teh cokelat gurih pedas lezat kerupuk martabak gorengan restoran mi mie instan indomie",
    "tubuh": "tubuh otak jantung darah sel organ tulang otot kulit jari telinga gigi paru-paru ginjal saraf hormon menguap mengantuk tidur keriput bersin cegukan keringat kesehatan penyakit virus bakteri dokter medis imun",
    "stadion": "olahraga sepak bulu tangkis badminton bulutangkis atlet juara pertandingan turnamen olimpiade medali piala stadion pemain timnas pelatih gol liga raket kok smes renang tinju balap",
    "teknologi": "teknologi internet komputer ponsel smartphone aplikasi robot digital chip elektronik satelit palapa telekomunikasi telepon televisi sinyal jaringan wifi baterai perangkat",
    "sepia": "sejarah kerajaan raja ratu sultan perang kolonial belanda jepang kemerdekaan pahlawan kuno purba abad masehi prasasti candi zaman dinasti kekaisaran",
    "senja": "gunung gletser es salju pantai danau sungai air terjun cuaca iklim badai banjir gempa tsunami letusan vulkanik alam gurun",
    "meja": "pulau negara kota provinsi daerah wilayah peta perbatasan penjelajah ekspedisi perjalanan geografi benua desa",
    "jurnal": "sains ilmuwan penemuan kimia fisika listrik bahasa",
}
DEFAULT = "jurnal"


def _norm(t):
    return re.sub(r"[^a-z0-9\- ]", " ", str(t or "").lower())


def _teks(script):
    parts = [script.get("judul"), script.get("tema"), script.get("caption")]
    for sc in script.get("adegan") or []:
        if isinstance(sc, dict):
            parts += [sc.get("narasi"), sc.get("judul"), sc.get("label")]
    return " " + _norm(" ".join(str(p) for p in parts if p)) + " "


def tebak_latar(script):
    teks = _teks(script)
    best, skor = DEFAULT, 0
    for tema, kata in KATA.items():
        n = sum(teks.count(f" {k} ") for k in kata.split())
        if n > skor:
            best, skor = tema, n
    # a geography topic with several real places looks best on the turning globe
    lok = sum(1 for sc in script.get("adegan") or [] if isinstance(sc, dict) and isinstance(sc.get("lokasi"), dict))
    if best == "meja" and lok >= 2:
        best = "bola"
    return best


def pilih_latar(script, cfg, log=print):
    mode = str(cfg.get("latar", "otomatis") or "otomatis").lower()
    if mode in TEMA or mode == "warna":
        return "" if mode == "warna" else mode
    dari = str(script.get("latar") or "").lower().strip()
    tema = dari if dari in TEMA else tebak_latar(script)
    log(f"latar video: {tema}" + ("" if dari in TEMA else " (ditebak dari topik)"))
    return tema


def daftar_stiker():
    try:
        return json.loads(DAFTAR.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _cocok(sc, daftar):
    """Sticker names whose keywords appear in the scene's own words, best match first."""
    teks = " " + _norm(" ".join(str(sc.get(k) or "") for k in ("narasi", "judul", "label", "coretan"))) + " "
    hasil = []
    for nama, kata in daftar.items():
        hits = sum(1 for k in kata.split() if len(k) > 1 and f" {k} " in teks)
        if hits:
            pos = min(teks.find(f" {k} ") for k in kata.split() if len(k) > 1 and f" {k} " in teks)
            hasil.append((-hits, pos, nama))
    return [n for _, _, n in sorted(hasil)]


def pilih_stiker(adegan, maks=2):
    """One list of sticker names per scene (may be empty). Script choices first, then word matches; no sticker twice."""
    daftar = daftar_stiker()
    if not daftar:
        return [[] for _ in adegan]
    dipakai, out = set(), []
    for sc in adegan:
        sc = sc if isinstance(sc, dict) else {}
        mau = sc.get("stiker") or []
        if isinstance(mau, str):
            mau = re.split(r"[,\s]+", mau)
        pilih = [str(m).strip().lower().replace(" ", "_") for m in mau]
        pilih = [m for m in pilih if m in daftar and m not in dipakai]
        for m in _cocok(sc, daftar):
            if len(pilih) >= maks:
                break
            if m not in dipakai and m not in pilih:
                pilih.append(m)
        pilih = pilih[:maks]
        dipakai.update(pilih)
        out.append(pilih)
    return out


def terapkan(props, script, cfg, log=print):
    """Fill props["latar"] and each scene's "stiker" for the Kolase composition."""
    props["latar"] = pilih_latar(script, cfg, log)
    if cfg.get("stiker_vektor", True):
        adegan = script.get("adegan") or []
        for item, st in zip(props["scenes"], pilih_stiker(adegan)):
            item["stiker"] = st
        log("stiker vektor: " + ", ".join("/".join(s) or "-" for s in (x.get("stiker", []) for x in props["scenes"])))


PROMPT_LATAR = """
Tambahan untuk video KOLASE:
- Di JSON utama isi "latar": tema latar video yang paling cocok dengan topik, pilih SATU dari:
""" + "\n".join(f"  {k} = {v}" for k, v in TEMA.items()) + """
- Di tiap adegan isi "stiker": daftar 1-2 nama stiker vektor TAMBAHAN yang cocok dengan isi adegan (bukan pengganti foto/objek),
  pilih HANYA dari daftar ini: {daftar}
  Kalau tidak ada yang cocok, isi [].
"""


def prompt_latar():
    return PROMPT_LATAR.replace("{daftar}", ", ".join(daftar_stiker().keys()))
