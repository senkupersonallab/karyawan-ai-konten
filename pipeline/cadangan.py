"""Backup backgrounds ("cadangan latar"): Gemini pictures ojan makes once, kept for later full motion videos so that a
scene without its own picture gets a fresh-looking background instead of the same few library pictures.

ojan 18 Des: "mending saya generate saja di gemini buat cadangan gambar di projek ini ... itu sudah bagus tadi, cuma
kurang". The bot sends the prompts (/cadangan), ojan replies to each prompt message with the Gemini picture; the
Cloudflare worker stores its Telegram file_id in data/cadangan-latar.json. Pictures can also be put straight into
assets/full-motion/cadangan/<jenis>/ in the repo.

Pure Python (no skia), so the script step and the worker's data can use it."""
import datetime as dt
import json
import random
import re
from pathlib import Path

from .common import DATA, ROOT

FILE = DATA / "cadangan-latar.json"  # written by the worker: {"gambar": {id: {"jenis", "file_id", "waktu"}}}
TERPAKAI = DATA / "cadangan-terpakai.json"  # written by the render: {id: last ISO time used}
PROMPT_FILE = DATA / "cadangan-prompt.json"  # read by the worker for /cadangan
FOLDER = ROOT / "assets" / "full-motion" / "cadangan"

# kind: (short Indonesian description for the script writer, words in a scene that point to it)
JENIS = {
    "langit": ("langit biru berawan dengan burung di kejauhan", r"langit|awan|udara|cuaca|terbang|burung|angin"),
    "laut": ("laut lepas dengan ombak dan kapal di kejauhan", r"laut|samudr|ombak|gelombang|kapal|pelayaran|selat"),
    "pantai": ("pantai tropis dengan pohon kelapa", r"pantai|pesisir|pasir|kelapa|nelayan"),
    "bawah_air": ("bawah laut dengan terumbu karang dan ikan", r"bawah laut|terumbu|karang|ikan|penyelam|dasar laut"),
    "hutan": ("hutan hujan tropis yang lebat", r"hutan|pohon|rimba|satwa|orangutan|harimau|burung|hewan"),
    "gunung": ("pegunungan hijau dengan gunung api", r"gunung|bukit|lereng|vulkan|kawah|letusan|pendaki"),
    "sawah": ("sawah bertingkat dan desa", r"sawah|padi|petani|panen|beras|pertanian|kebun|ladang"),
    "desa": ("jalan desa dengan rumah-rumah kampung", r"desa|kampung|warga|rumah adat|tradisi|adat"),
    "sungai": ("sungai berkelok di tengah hutan", r"sungai|danau|air tawar|banjir|hulu|hilir|perahu"),
    "senja": ("pemandangan senja jingga di tepi laut", r"senja|sore|matahari terbenam|petang|akhir hari"),
    "malam": ("langit malam berbintang di atas bukit", r"malam|bintang|bulan|galaksi|gelap|angkasa|antariksa"),
    "ruang": ("ruang kerja atau kelas yang terang", r"kantor|ruangan|kelas|sekolah|belajar|meja|kamar|rapat"),
}

# library backgrounds that a backup picture may replace (the others have their own animation: traffic, plates...)
GANTI_KOLEKSI = {"pantai", "ruang"}

STYLE = ("STYLE: clean flat 2.5D vector illustration, crisp dark navy line art (#1b2b55) with even line weight, soft "
         "cel shading with one light source from the upper right, bright daytime palette (sky blue #7fd0fb to "
         "#2c6ccc, fresh green #2fd08a, warm sand #f2d28b, coral accent #ff7a6b, sunflower yellow #ffd34d), clean "
         "edges, gentle gradients, no grain, no photorealism, no 3D render look, friendly and modern explainer-video "
         "style. Absolutely no text, letters, numbers, signs with words, logos or watermarks anywhere in the image.")
AKHIR = ("Vertical 9:16. Leave calm open space in the top third for a title and keep the lower right corner simple "
         "for a small mascot. A background only: no people in the foreground, no close-up animals.")

# two or three pictures per kind, different views so a kind can repeat without looking the same
PROMPT = [
    ("langit", "Bright blue tropical sky with big soft white cumulus clouds, a few small birds flying far away, a thin "
               "line of green hills and calm sea along the very bottom."),
    ("langit", "Wide view from a grassy hilltop: layered fluffy clouds drifting over a valley, distant islands on the "
               "horizon, a small flock of birds, sunlight from the upper right."),
    ("laut", "Open Indonesian sea seen from a low angle: rolling turquoise waves, a traditional wooden sailing ship "
             "(pinisi) small on the horizon, a few clouds, seagulls far away."),
    ("laut", "Calm sea from above at a slight angle: deep blue water with gentle wave lines, a small green island with "
             "white sand, two small fishing boats leaving white wakes."),
    ("pantai", "Tropical beach: white sand curving to the right, leaning coconut palms, clear shallow water turning "
               "from turquoise to blue, a small outrigger boat pulled up on the sand."),
    ("pantai", "Rocky coast with a green headland, waves breaking softly on the rocks, a small lighthouse far away, "
               "warm sand in the foreground."),
    ("bawah_air", "Underwater coral reef: colourful corals and sea fans along the bottom, a few small tropical fish, "
                  "sunbeams coming down through blue water, bubbles."),
    ("bawah_air", "Open blue water under the sea: a sea turtle and a school of small silver fish in the distance, sandy "
                  "sea floor with seagrass, soft light rays from the surface."),
    ("hutan", "Dense tropical rainforest: tall trees with buttress roots, hanging vines, ferns and big leaves, misty "
              "light falling between the trees, a hornbill perched far away."),
    ("hutan", "Rainforest seen from above the canopy: rounded green tree crowns down to the horizon, mist in the "
              "valleys, a river glinting between the trees, birds far away."),
    ("gunung", "Green volcanic mountain with a thin plume of white steam, terraced slopes and forest at its foot, "
               "blue sky with clouds."),
    ("gunung", "Mountain range at sunrise: layered blue-green ridges fading into the distance, a small winding road, "
               "morning mist in the valleys."),
    ("sawah", "Balinese-style rice terraces in bright green steps, coconut palms, a small bamboo hut, a mountain in "
              "the distance under a blue sky."),
    ("sawah", "Flat golden rice field ready for harvest, a narrow dirt path between the paddies, a scarecrow, a "
              "village with red-tiled roofs far away."),
    ("desa", "Quiet Indonesian village street: small houses with red-tiled roofs and wooden porches, banana trees, a "
             "bicycle leaning on a fence, a mosque dome in the distance."),
    ("desa", "Traditional stilt houses by a calm river, wooden walkways, potted plants, a small boat tied to a post, "
             "palm trees behind."),
    ("sungai", "A wide brown-green river winding through rainforest, seen from a riverbank, a long wooden boat in the "
               "middle distance, tall trees on both sides."),
    ("sungai", "Clear mountain stream with smooth rocks and a small waterfall, ferns and mossy stones, sunlight "
               "through the leaves."),
    ("senja", "Sunset over the sea: orange and pink sky, the sun low on the horizon, a silhouette of a small island "
              "and a sailing boat, gentle reflections on the water."),
    ("senja", "Evening view of a coastal town from a hill: warm orange sky, rooftops and palm trees in soft "
              "silhouette, first lights in the windows."),
    ("malam", "Starry night sky over a quiet hill, the Milky Way across the sky, a crescent moon, a few trees in dark "
              "blue silhouette. Night palette: navy, indigo and soft gold, still the same clean line style."),
    ("malam", "Calm sea at night under a full moon, moonlight path on the water, a small fishing boat with a lantern, "
              "stars above. Night palette: navy, indigo and soft gold."),
    ("ruang", "Bright, tidy classroom: rows of wooden desks, a blank green chalkboard, windows with daylight and "
              "plants on the sill. The chalkboard must stay empty."),
    ("ruang", "Cozy modern work room: a desk with a laptop seen from behind, bookshelves, a globe, a window with "
              "a city view, warm daylight."),
]


def daftar_prompt():
    """The prompt list with ids (laut-1, laut-2, ...), in the order above."""
    out, n = [], {}
    for jenis, teks in PROMPT:
        n[jenis] = n.get(jenis, 0) + 1
        out.append({"id": f"{jenis}-{n[jenis]}", "jenis": jenis, "apa": JENIS[jenis][0],
                    "prompt": f"{STYLE}\n\n{teks}\n{AKHIR}"})
    return out


def tulis_file_prompt():
    PROMPT_FILE.write_text(json.dumps({"prompt": daftar_prompt()}, ensure_ascii=False, indent=1) + "\n")


def _load(p, default):
    try:
        return json.loads(Path(p).read_text())
    except (OSError, ValueError):
        return default


def koleksi():
    """{id: {"jenis", "file_id"} or {"jenis", "repo"}} of all backup pictures, from Telegram and from the repo."""
    out = {}
    for k, v in (_load(FILE, {}).get("gambar") or {}).items():
        if isinstance(v, dict) and v.get("jenis") in JENIS and v.get("file_id"):
            out[k] = {"jenis": v["jenis"], "file_id": v["file_id"]}
    if FOLDER.is_dir():
        for p in sorted(FOLDER.glob("*/*")):
            if p.parent.name in JENIS and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
                out[f"repo:{p.parent.name}/{p.name}"] = {"jenis": p.parent.name, "repo": str(p.relative_to(ROOT))}
    return out


def jenis_tersedia(kol=None):
    """Kinds that have at least one backup picture."""
    return sorted({v["jenis"] for v in (kol if kol is not None else koleksi()).values()})


def tebak(teks, tersedia):
    """A backup kind that fits a scene's words, among the kinds that have pictures, or None."""
    t = (teks or "").lower()
    for jenis in JENIS:  # the order of JENIS breaks ties (sky before sea before beach...)
        if jenis in tersedia and re.search(JENIS[jenis][1], t):
            return jenis
    return None


def pilih(jenis, kol, sudah, terpakai, rnd=random):
    """The backup picture of this kind used longest ago (never used first), not already in this video."""
    calon = [k for k, v in kol.items() if v["jenis"] == jenis and k not in sudah]
    if not calon:
        return None
    rnd.shuffle(calon)
    return min(calon, key=lambda k: str(terpakai.get(k) or ""))


def muat_terpakai():
    return _load(TERPAKAI, {})


def catat_terpakai(ids, waktu=None):
    d = muat_terpakai()
    w = waktu or dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    for k in ids:
        d[k] = w
    TERPAKAI.write_text(json.dumps(d, ensure_ascii=False, indent=1, sort_keys=True) + "\n")


if __name__ == "__main__":
    tulis_file_prompt()
    print(f"{len(PROMPT)} prompt ditulis ke {PROMPT_FILE.relative_to(ROOT)}")
