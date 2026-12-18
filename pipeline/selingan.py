"""Small moving "selingan" objects kept in reserve (ojan, 18 Des): birds, clouds, motorbikes, boats, people walking...

Each object is made ONCE in Gemini as a sprite sheet on magenta (the bot sends the prompts with /selingan and keeps
the picture ojan sends back in data/selingan.json). When a new full-motion video is rendered, Gemini looks at every
scene picture and finds its open stretches of sky, road, ground or water; up to two objects from this reserve that
belong there (a bird in open sky, a motorbike on the road, a boat on the water) are placed on them,
keyed out of the magenta and moving along the stretch.

  python -m pipeline.selingan        writes data/selingan-prompt.json (read by the worker for /selingan)
"""
import datetime as dt
import json
import random
from pathlib import Path

from .common import DATA, ROOT, load_json, save_json

SIMPAN = DATA / "selingan.json"  # {"objek": {id: {"file_id", "waktu"}}}, filled by the worker
TERPAKAI = DATA / "selingan-terpakai.json"  # {id: when last used}, so the same object doesn't show every video
PROMPT_FILE = DATA / "selingan-prompt.json"
FOLDER = ROOT / "assets" / "full-motion" / "selingan"  # objects kept in the repo: <id>.jpg / .png

# where an object belongs, said to Gemini when it picks
TEMPAT = {
    "langit": "flies in open sky",
    "jalan": "drives on a road or street",
    "tanah": "walks on the ground, a path, a field, a yard or a pavement",
    "air": "floats on the surface of a sea, river or lake",
    "bawah_air": "swims underwater",
    "taman": "flutters near flowers, plants or grass",
}

# the motion of each kind, as Gemini draws it in 6 poses; kinds in VARIAN are 6 different shapes, not 6 poses
GERAK = {  # 6 poses each (ojan 18 Des: 6 frames per picture, smoother than 4)
    "burung": ("a wing-flap cycle in flight (wings fully up, wings half up, wings level, wings half down, wings fully "
               "down, wings rising back to level)"),
    "kendaraan": "driving, the wheels turned a sixth further in each frame",
    "kapal": ("gentle rocking on calm water (tilted slightly back, less, level, tilted slightly forward, less, level), "
              "flags and sails shifting a little in the wind"),
    "jalan": ("a walking cycle (left foot forward, body lowest, legs passing, right foot forward, body lowest, legs "
              "passing)"),
    "hewan": "a walking cycle of one full stride in six even steps",
    "ikan": ("a swimming cycle (tail far to one side, tail halfway, tail straight, tail halfway to the other side, "
             "tail far to the other side, tail halfway back)"),
    "kupu": ("a wing-flap cycle (wings wide open, wings two-thirds open, wings half closed, wings closed upright, wings "
             "half closed, wings two-thirds open)"),
}
POSE = 6  # frames in one sheet
VARIAN = {"awan", "pesawat"}

# moved per second of the scene, as a share of the picture's width; and the widest each kind may be
LAJU = {"burung": 0.05, "awan": 0.008, "pesawat": 0.035, "kendaraan": 0.045, "kapal": 0.012, "jalan": 0.012,
        "hewan": 0.008, "ikan": 0.025, "kupu": 0.02}
LEBAR = {"burung": 0.14, "awan": 0.45, "pesawat": 0.22, "kendaraan": 0.3, "kapal": 0.45, "jalan": 0.12,
         "hewan": 0.2, "ikan": 0.16, "kupu": 0.07}

# id, kind, where it belongs, what it is (Indonesian, shown to ojan), the object for the prompt (English)
KATALOG = [
    ("burung-camar", "burung", "langit", "burung camar", "a white seagull with grey wings"),
    ("burung-walet", "burung", "langit", "burung walet kecil", "a small dark blue swallow bird"),
    ("burung-kawanan", "burung", "langit", "kawanan burung kecil",
     "a small flock of five little dark birds flying together in a loose V shape"),
    ("burung-elang", "burung", "langit", "burung elang", "a brown eagle with white head soaring"),
    ("awan-putih", "awan", "langit", "awan putih tebal", "fluffy white cumulus clouds"),
    ("awan-tipis", "awan", "langit", "awan tipis memanjang", "long thin wispy white clouds"),
    ("pesawat", "pesawat", "langit", "pesawat terbang", "small white passenger airplanes seen from the side"),
    ("motor", "kendaraan", "jalan", "orang naik motor", "a person in a helmet riding a red scooter motorbike"),
    ("motor-bonceng", "kendaraan", "jalan", "motor berboncengan",
     "two people on a motorbike, a driver in a green jacket and a passenger behind, both in helmets"),
    ("mobil", "kendaraan", "jalan", "mobil kecil", "a small white city car"),
    ("angkot", "kendaraan", "jalan", "angkot", "a small light blue Indonesian minibus van (angkot)"),
    ("truk-sayur", "kendaraan", "jalan", "mobil bak sayur", "a small orange pickup truck carrying vegetables"),
    ("sepeda", "kendaraan", "jalan", "anak bersepeda", "a child in a yellow shirt riding a bicycle"),
    ("becak", "kendaraan", "jalan", "becak", "an Indonesian cycle rickshaw (becak) with the driver pedaling at the back"),
    ("perahu-nelayan", "kapal", "air", "perahu nelayan", "a small wooden fishing boat with one fisherman"),
    ("kapal-layar", "kapal", "air", "kapal layar", "a big wooden sailing ship with white sails"),
    ("kapal-pinisi", "kapal", "air", "kapal pinisi", "a traditional Indonesian pinisi sailing ship with white sails"),
    ("perahu-dayung", "kapal", "air", "perahu dayung", "a small canoe with one person paddling"),
    ("orang-pria", "jalan", "tanah", "pria berjalan", "a young man in a light blue shirt and dark trousers walking"),
    ("orang-wanita", "jalan", "tanah", "wanita berhijab berjalan",
     "a woman in a long orange dress and a cream hijab walking"),
    ("anak-lari", "jalan", "tanah", "anak berlari", "a small child in a red shirt running happily"),
    ("petani", "jalan", "tanah", "petani", "a farmer with a conical straw hat carrying a hoe on his shoulder, walking"),
    ("kucing", "hewan", "tanah", "kucing", "an orange tabby cat walking"),
    ("ayam", "hewan", "tanah", "ayam", "a brown hen walking"),
    ("sapi", "hewan", "tanah", "sapi", "a brown cow walking slowly"),
    ("kambing", "hewan", "tanah", "kambing", "a white goat walking"),
    ("ikan-badut", "ikan", "bawah_air", "ikan badut", "a small orange and white clownfish"),
    ("ikan-kawanan", "ikan", "bawah_air", "kawanan ikan kecil", "a small school of six little silver fish swimming together"),
    ("penyu", "ikan", "bawah_air", "penyu", "a green sea turtle swimming"),
    ("kupu-kupu", "kupu", "taman", "kupu-kupu", "a yellow butterfly"),
]
KATALOG = [{"id": i, "jenis": j, "tempat": t, "apa": a, "objek": o} for i, j, t, a, o in KATALOG]
PER_ID = {e["id"]: e for e in KATALOG}

LEMBAR = ("Object: {objek}. A sprite sheet: exactly 6 frames side by side in ONE horizontal row, showing this same "
          "object 6 times in 6 consecutive poses of {gerak}. Seen from the side, facing and moving to the right in all "
          "6 frames. ")
LEMBAR_VARIAN = ("Objects: {objek}. A sprite sheet: exactly 6 DIFFERENT ones side by side in ONE horizontal row, "
                 "each a separate variation in shape, similar in size. {arah}")
AKHIR = ("Every frame is the same size and the same scale, evenly spaced with a wide empty gap between frames, "
         "nothing touching or overlapping, the whole object inside each frame. Plain flat solid magenta background "
         "(#FF00FF) everywhere, no shadow, no ground, no floor line, no water, no scenery, no frame borders. Do not "
         "use pink or magenta in the object itself. Wide landscape image, 21:9.")


def prompt(e):
    """The text to paste into Gemini for object e (the style first, as the scene pictures have it)."""
    from .fullmotion import STYLE

    if e["jenis"] in VARIAN:
        arah = "Seen from the side, flying to the right. " if e["jenis"] == "pesawat" else ""
        isi = LEMBAR_VARIAN.format(objek=e["objek"], arah=arah)
    else:
        isi = LEMBAR.format(objek=e["objek"], gerak=GERAK[e["jenis"]])
    return f"{STYLE}\n\n{isi}{AKHIR}"


def tulis_file_prompt():
    save_json(PROMPT_FILE, {"prompt": [{"id": e["id"], "jenis": e["jenis"], "apa": e["apa"], "prompt": prompt(e)}
                                       for e in KATALOG]})
    return PROMPT_FILE


def koleksi():
    """{id: {"file_id"} or {"path"}} for every object that has a picture (Telegram or repo)."""
    kol = {}
    if FOLDER.exists():  # pose.json: how many poses a repo picture has when it is not 6 (1 = one still object)
        pose = load_json(FOLDER / "pose.json", {}) or {}
        for f in sorted(FOLDER.iterdir()):
            if f.stem in PER_ID and f.suffix.lower() in (".jpg", ".jpeg", ".png"):
                kol[f.stem] = {"path": str(f), "pose": int(pose.get(f.stem, POSE))}
    for i, v in ((load_json(SIMPAN, {}) or {}).get("objek") or {}).items():
        if i in PER_ID and v.get("file_id"):  # a picture ojan sent replaces the repo one
            kol[i] = {"file_id": v["file_id"], "pose": int(v.get("pose") or POSE)}
    return kol


def muat_terpakai():
    return load_json(TERPAKAI, {}) or {}


def catat_terpakai(ids):
    if not ids:
        return
    t = muat_terpakai()
    now = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    for i in ids:
        t[i] = now
    save_json(TERPAKAI, t)


JALUR = """This is the background picture of one scene of a short vertical explainer video. Small animated objects
will move sideways (left to right) across it. Find the open stretches where they can move, only of these kinds:
{tempat_info}
For each stretch give {{"tempat": "<kind>", "box_2d": [ymin, xmin, ymax, xmax]}} (coordinates 0-1000). The box must
hold ONLY that kind of place: open sky with nothing in it but clouds; open water with no land, rocks or ships in it;
a road or path that runs left-right across the picture (not one that goes away from the viewer or runs
diagonally); open ground or pavement with nothing standing on it. Keep the boxes off buildings, trees, cliffs, the
picture's main subject and people. Give at most 4 stretches, the biggest clear ones.
Also say what the picture is: "suasana": "luar" (an outdoor view: landscape, street, town, sea), "dalam" (indoors),
"peta" (a map or diagram) or "dekat" (a close-up of things on a table or in hands). Only "luar" has stretches.
Answer JSON only: {{"suasana": "...", "jalur": [...]}}"""

# usual width of each kind as a share of the picture's width, when near the viewer
BESAR = {"burung": 0.09, "awan": 0.34, "pesawat": 0.15, "kendaraan": 0.17, "kapal": 0.17, "jalan": 0.07,
         "hewan": 0.1, "ikan": 0.1, "kupu": 0.05}
ATAS = 0.2  # the title sits in the top fifth: no stretch starts above it
DASAR_LANGIT = 0.29  # and a sky object's bottom stays below this, as the camera zooms in a little


def lihat_jalur(gambar_path, tempat):
    """Gemini (flash-lite, quick) finds the open stretches of the asked kinds of place. [(kind, box)] or None."""
    from .common import gemini_lihat

    info = "\n".join(f'- "{t}": where an object that {TEMPAT[t]}' for t in tempat)
    d = gemini_lihat(JALUR.format(tempat_info=info), gambar_path, model="gemini-flash-lite-latest", ukuran=768)
    if not isinstance(d, dict):
        return None
    if str(d.get("suasana") or "luar").lower() != "luar":
        return ["bukan luar"]
    out = []
    for j in d.get("jalur") or []:
        try:
            t = str(j.get("tempat"))
            y0, x0, y1, x1 = [float(v) / 1000 for v in j["box_2d"]]
        except Exception:  # noqa: BLE001
            continue
        y0 = max(y0, ATAS)
        if t == "langit" and y1 < DASAR_LANGIT + 0.01:
            continue
        if t in tempat and 0 <= x0 < x1 <= 1 and y0 < y1 <= 1 and x1 - x0 >= 0.25 and y1 - y0 >= 0.03:
            out.append((t, [x0, y0, x1, y1]))
    return out


def _warna(path):
    """The picture small, as an RGB float array, for the colour check of a place."""
    import numpy as np
    from PIL import Image

    im = Image.open(path).convert("RGB")
    im.thumbnail((360, 640))
    return np.asarray(im, np.float32)


def cocok_tempat(arr, jalur, kotak, jauh, tempat=None):
    """Share of the area the object covers on its way (its box widened by how far it moves) that has the main colour
    of its stretch: low when the stretch Gemini gave also holds an island, a cliff or a desk."""
    import numpy as np

    h, w = arr.shape[:2]
    lx0, ly0, lx1, ly1 = jalur
    x0, _, x1, y1 = kotak
    tinggi = (x1 - x0) * w / h * 0.6  # a sprite is about 0.6 as tall as wide
    pot = lambda a, b, n: (int(max(0, a) * n), max(int(max(0, a) * n) + 1, int(min(1, b) * n)))
    ya, yb = pot(ly0, ly1, h)
    xa, xb = pot(lx0, lx1, w)
    utama = np.median(arr[ya:yb, xa:xb].reshape(-1, 3), 0)
    ya, yb = pot(y1 - tinggi, y1, h)
    xa, xb = pot(max(lx0, x0 - jauh), min(lx1, x1 + jauh), w)
    isi = arr[ya:yb, xa:xb].reshape(-1, 3)
    if not len(isi):
        return 0.0
    ok = np.sqrt(((isi - utama) ** 2).sum(-1)) < 70
    r, g, b = isi[:, 0], isi[:, 1], isi[:, 2]
    if tempat in ("air", "bawah_air"):  # water is blue or teal, never green land or sand
        ok &= (b >= r - 5) & (b >= g - 25)
    elif tempat == "langit":  # sky is bright and not green (blue, white, or orange at sunset)
        ok &= (isi.mean(1) > 110) & (g <= np.maximum(r, b) + 15)
    return float(ok.mean())


def langit_warna(arr):
    """The open sky found by colour, as a stretch [0, top, 1, bottom], or None: the rows below the title that are
    almost all blue sky or white cloud, down to the first row that isn't (Gemini sometimes misses the sky)."""
    import numpy as np

    h = arr.shape[0]
    r, g, b = arr[..., 0], arr[..., 1], arr[..., 2]
    biru = (b > r + 15) & (b >= g - 5) & (arr.mean(-1) > 110)
    awan = (arr.mean(-1) > 195) & (arr.max(-1) - arr.min(-1) < 45)
    baris = (biru | awan).mean(1)
    y = int(ATAS * h)
    while y < h and baris[y] > 0.9:
        y += 1
    bawah = (y - 1) / h
    return [0.0, ATAS, 1.0, round(bawah, 3)] if bawah >= DASAR_LANGIT + 0.03 else None


def letakkan(i, jalur, acak):
    """Start box for object i inside its stretch: sky things in its upper part, the rest with their bottom on it;
    smaller the higher it stands (farther away)."""
    e = PER_ID[i]
    x0, y0, x1, y1 = jalur
    if e["tempat"] == "langit":
        a = max(y0 + 0.4 * (y1 - y0), DASAR_LANGIT)
        bawah = acak.uniform(a, max(a, y0 + 0.9 * (y1 - y0)))
        skala = 1.0
    elif e["tempat"] in ("bawah_air", "taman"):
        bawah = acak.uniform(y0 + 0.4 * (y1 - y0), y0 + 0.9 * (y1 - y0))
        skala = 1.0
    else:
        bawah = acak.uniform(y0 + 0.5 * (y1 - y0), y1)
        skala = max(0.45, min(1.0, 0.45 + (bawah - 0.35) / 0.6 * 0.55))
    lebar = min(BESAR[e["jenis"]] * skala, 0.45 * (x1 - x0))
    tengah = acak.uniform(x0 + lebar / 2, x1 - lebar / 2)
    return [tengah - lebar / 2, max(0.0, bawah - lebar), tengah + lebar / 2, bawah]


def _kandidat(kol, sudah, terpakai, n=14, acak=None):
    """Objects with a picture, at most n: those not yet in this video first, least recently used first (ties
    shuffled); with a small reserve, objects already in this video come after them."""
    acak = acak or random.Random()
    ids = list(kol)
    acak.shuffle(ids)
    ids.sort(key=lambda i: (i in sudah, terpakai.get(i, "")))
    return ids[:n]


def aktor(i, kotak, durasi, k, gambar, pose=POSE, batas=None):
    """The moving actor for object i starting in box kotak, for a scene of `durasi` seconds."""
    e = PER_ID[i]
    j = e["jenis"]
    x0, y0, x1, y1 = kotak
    lebar = min(x1 - x0, LEBAR[j])
    tengah = (x0 + x1) / 2
    lx0, lx1 = batas or (0.0, 1.0)
    # it moves toward the roomier side of its stretch, and not past the stretch's end
    arah = 1 if tengah - lx0 < lx1 - tengah else -1
    ruang = (lx1 - tengah) if arah > 0 else (tengah - lx0)
    jarak = min(LAJU[j] * max(3.0, float(durasi or 6)), max(0.03, ruang - lebar / 2)) if batas else \
        LAJU[j] * max(3.0, float(durasi or 6))
    dy = 0.0
    ak = {"jenis": j, "gambar": gambar, "kotak": [round(tengah - lebar / 2, 4), round(y0, 4),
                                                  round(tengah + lebar / 2, 4), round(y1, 4)],
          "ke": [round(arah * jarak, 4), round(dy, 4)], "pose_lembar": pose, "titik_y": 0.5, "_k": 20 + k,
          "_nama": e["apa"], "_selingan": i, "balik": arah < 0}
    if j in VARIAN and pose >= 2:
        ak["varian"] = random.Random(f"{i}{k}").randrange(pose)
    return ak


def pasang(rencana, work, unduh, log=print, kol=None, acak=None):
    """Add up to two reserve objects to every scene that has its own picture. unduh(file_id, path) fetches a
    Telegram picture. Returns the ids used (to record with catat_terpakai)."""
    kol = koleksi() if kol is None else kol
    if not kol:
        log("selingan: belum ada objek cadangan")
        return []
    terpakai = muat_terpakai()
    sudah, file = [], {}
    for n, sc in enumerate(rencana["adegan"], 1):
        if not sc.get("gambar"):
            continue
        punya = len(sc.get("_aktor") or [])
        mau = 2 if punya == 0 else 1 if punya == 1 else 0
        ids = _kandidat(kol, sudah, terpakai, acak=acak)
        if not mau or not ids:
            continue
        tempat = sorted({PER_ID[i]["tempat"] for i in ids})
        jalur = lihat_jalur(sc["gambar"], tempat)
        if jalur is None:
            log(f"adegan {n}: gambar tidak bisa dilihat Gemini, tanpa selingan")
            continue
        if jalur == ["bukan luar"]:  # indoors, a map or a close-up: nothing moves on it
            log(f"adegan {n}: bukan pemandangan luar, tanpa selingan")
            continue
        acak_n = acak or random.Random(f"{sc['gambar']}{n}")
        try:
            arr = _warna(sc["gambar"])
        except Exception:  # noqa: BLE001
            arr = None
        if arr is not None and "langit" in tempat and not any(t == "langit" for t, _ in jalur):
            lw = langit_warna(arr)
            if lw:
                jalur.append(("langit", lw))
        pil = []
        for t, kotak in sorted(jalur, key=lambda tk: -(tk[1][2] - tk[1][0]) * (tk[1][3] - tk[1][1])):
            if len(pil) >= mau:
                break
            cocok = [i for i in ids if PER_ID[i]["tempat"] == t and all(i != p[0] for p in pil)]
            if not cocok or any(PER_ID[p[0]]["tempat"] == t for p in pil):  # one object per kind of place
                continue
            i = cocok[0]
            jauh = LAJU[PER_ID[i]["jenis"]] * max(3.0, float(sc.get("durasi") or 6))
            # a few tries for a spot whose surroundings really are the stretch's sky, water or road
            for _ in range(10):
                kt = letakkan(i, kotak, acak_n)
                if arr is None or cocok_tempat(arr, kotak, kt, jauh, t) >= 0.6:
                    pil.append((i, kt, (kotak[0], kotak[2])))
                    break
        log(f"adegan {n}: tempat terbuka {[(t, [round(v, 2) for v in k]) for t, k in jalur]}")
        baru = []
        for k, (i, kotak, batas) in enumerate(pil):
            if i not in file:
                src = kol[i]
                try:
                    file[i] = src.get("path") or str(unduh(src["file_id"], Path(work) / f"selingan-{i}.jpg"))
                except Exception as e:  # noqa: BLE001
                    log(f"selingan {i} gagal diunduh: {e}")
                    continue
            baru.append(aktor(i, kotak, sc.get("durasi"), punya + k, file[i], kol[i].get("pose", POSE), batas))
            if i not in sudah:
                sudah.append(i)
        if baru:
            sc["_aktor"] = (sc.get("_aktor") or []) + baru
            sc["_gerak"] = []  # with objects of its own the background stays still
        log(f"adegan {n}: selingan {[a['_selingan'] for a in baru] or 'tidak ada yang cocok'}")
    return sudah


if __name__ == "__main__":
    print(tulis_file_prompt())
    print(json.dumps(prompt(PER_ID["motor"]), ensure_ascii=False)[:400])
