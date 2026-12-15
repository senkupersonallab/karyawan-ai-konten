"""Pick a library background for a scene (pure Python, no skia, so the bot's offer and script steps can use it)."""
import re

# Library backgrounds in assets/full-motion/ (all made by ojan in Gemini):
#   kota          lively Indonesian city from above, with moving traffic
#   gedung        a row of buildings that pop up: office, apartment, shophouses, house, mosque, school
#   pantai        beach with a green hill
#   pantai_surut  the same beach while the sea recedes (animated from pantai)
#   lempeng       cross-section of tectonic plates under the sea, with moving plate arrows
#   ruang         room inside a building
#   peta          map of Indonesia
LATAR = ["kota", "gedung", "pantai", "pantai_surut", "lempeng", "ruang", "peta"]


def tebak_latar(teks):
    """Library background closest to what a scene talks about (used when it has no picture of its own)."""
    t = (teks or "").lower()
    if re.search(r"surut|air laut mundur|dasar laut terlihat|karang terlihat|karang terbuka", t):
        return "pantai_surut"
    if re.search(r"lempeng|patahan|sesar|subduksi|kerak bumi|megathrust|magma|tektonik|penampang|perut bumi|"
                 r"dasar laut|bawah laut|gunung api|vulkan", t):
        return "lempeng"
    if re.search(r"laut|pantai|samudr|tsunami|ombak|gelombang|pesisir|terumbu|nelayan|selat|bahari", t):
        return "pantai"
    if re.search(r"kantor|rapat|gaji|komputer|internet|pekerja|karyawan|kamar|meja|ruangan|dalam gedung|"
                 r"dalam rumah|belajar|sekolah online", t):
        return "ruang"
    if re.search(r"provinsi|wilayah|peta|sebaran|nusantara|kepulauan|sabang|merauke", t):
        return "peta"
    if re.search(r"gedung|bangunan|apartemen|masjid|ruko|konstruksi|arsitek|rumah", t):
        return "gedung"
    return "kota"


def teks_adegan(sc):
    """All words of a scene that hint at its background."""
    bits = [sc.get("apa"), sc.get("judul_layar"), sc.get("teks_besar"), sc.get("teks_kecil"), sc.get("narasi")]
    for key in ("label", "pesan", "langkah"):
        for it in sc.get(key) or []:
            bits.append(it.get("teks") if isinstance(it, dict) else it)
    return " ".join(str(b) for b in bits if b)


def jenis_latar(sc):
    """The background a scene is drawn on: its own picture, the library background it names, or a guess."""
    j = str(sc.get("latar") or "").lower()
    if sc.get("gambar"):  # a picture sent for this scene always wins over the library background the script named
        return "gambar"
    if j in LATAR:
        return j
    return tebak_latar(teks_adegan(sc))
