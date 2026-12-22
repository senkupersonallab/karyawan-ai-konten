"""Small moving "selingan" objects kept in reserve (ojan, 18 Des): birds, clouds, motorbikes, boats, people walking...

Each object is made ONCE in Gemini as a sprite sheet on magenta (the bot sends the prompts with /selingan and keeps
the picture ojan sends back in data/selingan.json). When a new full-motion video is rendered, Gemini looks at every
scene picture and picks up to two objects from this reserve that belong there (a bird in open sky, a motorbike on the
road, a boat on the water), with their place and their way across, sized to the picture's perspective. The bot keeps
them to a sensible size and pace, off the title, the subtitles and the presenter, and checks by colour that a boat
is on water and a walker on the ground; each is keyed out of the magenta and moves along its way.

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
    di_repo = {f.stem for f in FOLDER.iterdir()} if FOLDER.exists() else set()
    # "ada": its picture is already kept in the repo, so /selingan doesn't ask ojan for it again
    save_json(PROMPT_FILE, {"prompt": [{"id": e["id"], "jenis": e["jenis"], "apa": e["apa"], "prompt": prompt(e),
                                        **({"ada": True} if e["id"] in di_repo else {})} for e in KATALOG]})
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


PILIH = """This is the background picture of one scene of a short vertical (9:16) explainer video. To make the scene feel
alive, small animated objects from the list below are drawn on it, each moving slowly along a short path during the
scene.

Objects (id: what it is, where it belongs), in order of preference when several fit equally well:
{daftar}

{berapa}
Give for each:
- "id"
- "box_2d": [ymin, xmin, ymax, xmax] (0-1000), where the object is drawn at the start. Its SIZE must match the
  perspective of the picture: as big as a real one would look at that spot next to the people, vehicles, trees,
  doors and buildings drawn near it. Something that walks, drives or floats stands with the bottom of its box exactly
  on the ground, road or water surface at that spot. A boat sits fully on open water, never on sand, rocks, a beach
  or the shore line. A person or an animal walks on open ground, a path, a pavement, a beach or a field.
- "ke_2d": [y, x] (0-1000), where the bottom centre of the box is at the end of the scene. The path stays on its
  surface the whole way: along the road (also when the road runs diagonally), across the water, through the sky.

Rules:
- Use the middle ground and foreground, where the object is clearly visible; never so far away that it is a dot,
  never right at the horizon. Something that walks, drives or floats goes between y 520 and y 850.
- Keep the box and the whole path out of these areas: the top 20% of the picture (y below 200, the title), the bottom
  14% (y above 860, the subtitles), and the lower right corner (x above 600 and y above 680, the presenter).
- Keep it clear of buildings, trees, cliffs, rocks, people and objects drawn in the picture.
- Birds, clouds and planes fly in open sky. In a view from high above (aerial or bird's-eye), birds may also fly
  over the land and the sea.
- Never pick an object that would look out of place here (a cow on a city street, a car on a beach, a big ship on a
  river, a fish out of water).
- For a picture that is indoors, a map or diagram, or a close-up of things on a table, answer no objects.
Answer JSON only: {{"suasana": "luar" | "dalam" | "peta" | "dekat", "dari_atas": true | false, "objek": [...]}}"""

# height on the picture (share of its height) of each kind, at least and at most, so nothing is a dot or a giant
TINGGI = {"burung": (0.03, 0.07), "awan": (0.05, 0.14), "pesawat": (0.03, 0.07), "kendaraan": (0.045, 0.15),
          "kapal": (0.07, 0.2), "jalan": (0.09, 0.2), "hewan": (0.065, 0.14), "ikan": (0.035, 0.08),
          "kupu": (0.03, 0.05)}
TINGGI_ID = {"kucing": (0.045, 0.08), "ayam": (0.045, 0.08), "burung-kawanan": (0.045, 0.09)}
TENGAH = 0.52  # things on the ground or water stand at least this low (the middle ground), never at the horizon
BERAPA = ("Pick 2 objects that fit this picture naturally: one that flies in the sky, when sky shows, and one that "
          "walks, drives or floats lower down, when there is open ground, road or water. Pick only 1, or none, when "
          "nothing else fits.")
BERAPA_BAWAH = ("Pick 1 object that walks, drives or floats on the open ground, road or water of this picture, "
                "or none when nothing fits.")
# how fast each kind moves, in its own heights per second (a person walks about a third of its height a second here)
CEPAT = {"burung": 0.9, "awan": 0.0, "pesawat": 0.6, "kendaraan": 1.1, "kapal": 0.16, "jalan": 0.3, "hewan": 0.2,
         "ikan": 0.6, "kupu": 0.4}
# places on the picture nothing may enter (picture fractions): title, subtitles, the presenter in the lower right
ATAS, BAWAH = 0.2, 0.86
SUDUT_KANAN = (0.6, 0.68)
# the subtitle pill of full motion (fullmotion.adegan.SUB_Y, ojan 22 Des: raised clear of the apps' caption), with a margin
SUBTITLE = (0.625, 0.695)
DASAR_LANGIT = 0.29  # a sky object's bottom stays below this, as the camera zooms in a little


def _rasio(path, pose):
    """Width / height of the first pose (or of every shape, for clouds and planes) of a sprite sheet, as the renderer
    cuts it: [ratio, ...]."""
    import numpy as np
    from PIL import Image

    im = Image.open(path).convert("RGB")
    im.thumbnail((900, 900))
    a = np.asarray(im, np.float32)
    tepi = np.concatenate([a[:3].reshape(-1, 3), a[-3:].reshape(-1, 3), a[:, :3].reshape(-1, 3),
                           a[:, -3:].reshape(-1, 3)])
    alfa = np.sqrt(((a - np.median(tepi, 0)) ** 2).sum(-1)) > 70
    isi = alfa.sum(0) > max(2, 0.004 * alfa.shape[0])
    run, x, w = [], 0, alfa.shape[1]
    while x < w:
        if isi[x]:
            x1 = x
            while x1 < w and isi[x1]:
                x1 += 1
            if x1 - x > 0.015 * w:
                run.append([x, x1])
            x = x1
        else:
            x += 1
    while len(run) > pose:
        g = min(range(len(run) - 1), key=lambda i: run[i + 1][0] - run[i][1])
        run[g:g + 2] = [[run[g][0], run[g + 1][1]]]
    out = []
    for x0, x1 in run or [[0, w]]:
        ys = np.nonzero(alfa[:, x0:x1].any(1))[0]
        if len(ys):
            out.append((x1 - x0) / max(1, ys.max() - ys.min() + 1))
    return out or [1.5]


def _warna(path):
    """The picture small, as an RGB float array, for the colour checks."""
    import numpy as np
    from PIL import Image

    im = Image.open(path).convert("RGB")
    im.thumbnail((360, 640))
    return np.asarray(im, np.float32)


def _jenis_warna(px):
    """Per pixel: water (clearly blue or teal, also a sunset sea) and sky (blue, white cloud or a warm sunset), from
    colour alone. A grey-blue road is not water; sand and pavement can look like sky, so sky is only used up high."""
    r, g, b = px[..., 0], px[..., 1], px[..., 2]
    terang = px.mean(-1)
    air = (b >= r + 30) & (b >= g - 30) & (terang < 235)
    langit = ((b > r + 15) & (b >= g - 5) & (terang > 110)) | ((terang > 190) & (px.max(-1) - px.min(-1) < 45)) | \
             ((r > 170) & (r >= b) & (g <= r) & (g >= b - 20) & (terang > 140))
    return air, langit


def _pita(arr, x0, x1, y0, y1):
    h, w = arr.shape[:2]
    xa, xb = int(max(0, x0) * w), int(min(1, x1) * w)
    ya, yb = int(max(0, y0) * h), int(min(1, y1) * h)
    return arr[ya:max(ya + 1, yb), xa:max(xa + 1, xb)].reshape(-1, 3)


def tempat_pas(arr, tempat, kotak, dari_atas=False):
    """Is box kotak (x0, y0, x1, y1) on its kind of place, by colour? Water: what is just under the hull is water.
    Ground: what is under the feet is not water. Sky: the box is mostly sky colours (anything goes from high
    above)."""
    import numpy as np

    x0, y0, x1, y1 = kotak
    if tempat == "taman" or (tempat == "langit" and dari_atas):
        return True
    if tempat == "langit":  # not over a building or a tree: sky colours and almost no drawn lines
        px = _pita(arr, x0, x1, y0, y1)
        _, langit = _jenis_warna(px)
        return float(np.mean(langit)) >= 0.6 and float(np.mean(px.mean(-1) < 120)) <= 0.012
    lebar = x1 - x0
    bawah = _pita(arr, x0 + 0.15 * lebar, x1 - 0.15 * lebar, y1 - 0.004, y1 + 0.018)
    air, _ = _jenis_warna(bawah)
    if tempat in ("air", "bawah_air"):
        return float(np.mean(air)) >= 0.7
    return float(np.mean(~air)) >= 0.7


def aman(kotak):
    """Clear of the title, the subtitles, the presenter and the picture's edges."""
    x0, y0, x1, y1 = kotak
    if y0 < ATAS or y1 > BAWAH or x0 < 0.0 or x1 > 1.0:
        return False
    if y0 < SUBTITLE[1] and y1 > SUBTITLE[0]:  # never behind the subtitles
        return False
    return not (x1 > SUDUT_KANAN[0] and y1 > SUDUT_KANAN[1])


def langit_warna(arr):
    """The open sky found by colour, as [top, bottom], or None: the rows below the title that are almost all sky
    (blue, white cloud or a warm sunset), down to the first row that isn't."""
    import numpy as np

    h = arr.shape[0]
    _, langit = _jenis_warna(arr)
    baris = langit.mean(1)
    y = int(ATAS * h)
    while y < h and baris[y] > 0.85:
        y += 1
    bawah = (y - 1) / h
    return [ATAS, round(bawah, 3)] if bawah >= DASAR_LANGIT + 0.03 else None


def _kandidat(kol, sudah, terpakai, acak=None):
    """Objects with a picture: those not yet in this video first, least recently used first (ties shuffled)."""
    acak = acak or random.Random()
    ids = list(kol)
    acak.shuffle(ids)
    ids.sort(key=lambda i: (i in sudah, terpakai.get(i, "")))
    return ids


def tanya_gemini(gambar_path, ids, berapa=BERAPA):
    """Gemini (flash) picks objects for the picture and where they go: (suasana, dari_atas, [(id, box, end)]) with
    box = (x0, y0, x1, y1) and end = (x, y) in picture fractions, or None when it can't look."""
    from .common import gemini_lihat

    daftar = "\n".join(f"- {i}: {PER_ID[i]['objek']}, {TEMPAT[PER_ID[i]['tempat']]}" for i in ids)
    d = None
    for model in ("gemini-flash-latest", "gemini-flash-lite-latest"):  # the lighter one when flash is busy
        d = gemini_lihat(PILIH.format(daftar=daftar, berapa=berapa), gambar_path, model=model, ukuran=1024)
        if isinstance(d, dict):
            break
    if not isinstance(d, dict):
        return None
    out = []
    for o in d.get("objek") or []:
        try:
            i = str(o["id"])
            y0, x0, y1, x1 = [float(v) / 1000 for v in o["box_2d"]]
            ke = o.get("ke_2d") or [y1 * 1000, (x0 + x1) * 500]
            ey, ex = float(ke[0]) / 1000, float(ke[1]) / 1000
        except Exception:  # noqa: BLE001
            continue
        if i in PER_ID and i in ids and x1 > x0 and y1 > y0:
            out.append((i, (x0, y0, x1, y1), (ex, ey)))
    return str(d.get("suasana") or "luar").lower(), bool(d.get("dari_atas")), out


def rancang(i, box, ujung, rasio, durasi, aspek, arr=None, dari_atas=False):
    """The start box and the move [dx, dy] for object i from Gemini's box and end point, with its size kept to its
    kind's range and its speed to its kind's pace; None when it can't be put there cleanly. When Gemini's spot
    doesn't pass, a little to either side is tried, and the other way along. aspek = width / height of the picture."""
    import math

    e = PER_ID[i]
    j, tempat = e["jenis"], e["tempat"]
    x0, y0, x1, y1 = box
    lo, hi = TINGGI_ID.get(i) or TINGGI[j]

    def di(cx, bawah):
        # nearer the viewer (lower), bigger: the least height grows by half from the middle ground to the bottom
        dekat = 1.0 if tempat == "langit" else 1 + 0.5 * max(0.0, bawah - TENGAH) / (BAWAH - TENGAH)
        h = min(hi, max(lo * dekat, y1 - y0))
        w = h * rasio / aspek  # in fractions of the picture's width
        k = [cx - w / 2, bawah - h, cx + w / 2, bawah]
        if k[0] < 0.01:  # nudged in from the picture's side
            k = [0.01, k[1], 0.01 + w, k[3]]
        if k[2] > 0.99:
            k = [0.99 - w, k[1], 0.99, k[3]]
        return k

    pas = lambda k: aman(k) and (arr is None or tempat_pas(arr, tempat, k, dari_atas))  # noqa: E731

    def jalan(kotak):
        # the way it goes: Gemini's direction (or the other way), kept fairly level, at the kind's pace
        h = kotak[3] - kotak[1]
        ex, ey = ujung
        dxp, dyp = (ex - (kotak[0] + kotak[2]) / 2) * aspek, ey - kotak[3]  # in picture heights
        if abs(dxp) < 1e-3:
            dxp = 1.0 if (kotak[0] + kotak[2]) / 2 < 0.5 else -1.0
        miring = 0.3 if tempat == "langit" else 0.6
        dyp = max(-miring * abs(dxp), min(miring * abs(dxp), dyp))
        panjang = math.hypot(dxp, dyp)
        rencana = 0.012 * aspek * float(durasi or 6) if j == "awan" else CEPAT[j] * h * float(durasi or 6)
        if j != "awan" and panjang > 0.05:
            rencana = min(rencana, max(0.5 * rencana, 1.25 * panjang))  # about the stretch Gemini saw
        for arah in (1, -1):
            ux, uy = arah * dxp / panjang, arah * dyp / panjang
            jauh = rencana
            while jauh >= 0.35 * rencana:  # shorter until the end is clear too, but it must really move
                dx, dy = ux * jauh / aspek, uy * jauh
                if pas([kotak[0] + dx, kotak[1] + dy, kotak[2] + dx, kotak[3] + dy]):
                    return [dx, dy]
                jauh *= 0.8
        return [0.0, 0.0] if j == "awan" else None

    langit_bersih = langit_warna(arr) if (arr is not None and j == "awan") else None
    if tempat == "langit":
        coba = [min(BAWAH, max(y1, DASAR_LANGIT, ATAS + lo))]
    else:
        # Gemini often puts it far away and small; made big enough to see, it must also come nearer (lower), or it
        # stands like a giant in the distance. From there down, then up, the first spot on its own surface.
        kurang = max(0.0, lo - (y1 - y0))
        b0 = min(BAWAH, max(TENGAH, y1 + 2.0 * kurang))
        coba = [b0 + 0.015 * n for n in range(int((BAWAH - b0) / 0.015) + 1)]
        coba += [b0 - 0.015 * n for n in range(1, int((b0 - TENGAH) / 0.015) + 1)]
    for b in coba:
        for geser in (0.0, -0.1, 0.1, -0.2, 0.2, -0.3, 0.3):
            kotak = di((x0 + x1) / 2 + geser, b)
            # a cloud is wide: only in the rows that are all sky, never over a skyline or a tower
            if j == "awan" and arr is not None and (not langit_bersih or kotak[3] > langit_bersih[1]):
                continue
            if pas(kotak):
                ke = jalan(kotak)
                if ke is not None:
                    return kotak, ke
    return None


def aktor(i, kotak, ke, k, gambar, pose=POSE, varian=None):
    """The moving actor for object i starting in box kotak and moving ke = [dx, dy] over the scene."""
    e = PER_ID[i]
    ak = {"jenis": e["jenis"], "gambar": gambar, "kotak": [round(float(v), 4) for v in kotak],
          "ke": [round(float(ke[0]), 4), round(float(ke[1]), 4)], "pose_lembar": int(pose), "titik_y": 0.5,
          "_k": 20 + k, "_nama": e["apa"], "_selingan": i, "balik": bool(ke[0] < 0)}
    if varian is not None:
        ak["varian"] = int(varian)
    return ak


def pasang(rencana, work, unduh, log=print, kol=None, acak=None):
    """Add up to two reserve objects to every scene that has its own picture. unduh(file_id, path) fetches a
    Telegram picture. Returns the ids used (to record with catat_terpakai)."""
    kol = koleksi() if kol is None else kol
    if not kol:
        log("selingan: belum ada objek cadangan")
        return []
    terpakai = muat_terpakai()
    sudah, file, rasio = [], {}, {}

    def ambil(i):
        if i not in file:
            src = kol[i]
            file[i] = src.get("path") or str(unduh(src["file_id"], Path(work) / f"selingan-{i}.jpg"))
            rasio[i] = _rasio(file[i], kol[i].get("pose", POSE))
        return file[i]

    for n, sc in enumerate(rencana["adegan"], 1):
        if not sc.get("gambar") or sc.get("video"):  # a video background already moves by itself
            continue
        punya = len(sc.get("_aktor") or [])
        mau = 2 - punya
        if mau <= 0:
            continue
        ids = _kandidat(kol, sudah, terpakai, acak=acak)
        jawab = tanya_gemini(sc["gambar"], ids)
        if jawab is None:
            log(f"adegan {n}: gambar tidak bisa dilihat Gemini, tanpa selingan")
            continue
        suasana, dari_atas, usul = jawab
        if suasana != "luar":  # indoors, a map or a close-up: nothing moves on it
            log(f"adegan {n}: bukan pemandangan luar ({suasana}), tanpa selingan")
            continue
        acak_n = acak or random.Random(f"{sc['gambar']}{n}")
        try:
            arr = _warna(sc["gambar"])
            from PIL import Image
            with Image.open(sc["gambar"]) as im:
                aspek = im.width / im.height
        except Exception:  # noqa: BLE001
            arr, aspek = None, 9 / 16
        dur = sc.get("durasi") or 6
        baru, alasan = [], []
        for i, box, ujung in usul:
            if len(baru) >= mau or any(a["_selingan"] == i for a in baru):
                continue
            try:
                g = ambil(i)
            except Exception as e:  # noqa: BLE001
                log(f"selingan {i} gagal diunduh: {e}")
                continue
            var = acak_n.randrange(len(rasio[i])) if PER_ID[i]["jenis"] in VARIAN else None
            r = rasio[i][var or 0]
            hasil = rancang(i, box, ujung, r, dur, aspek, arr, dari_atas)
            if not hasil:
                alasan.append(i)
                continue
            baru.append(aktor(i, hasil[0], hasil[1], punya + len(baru), g, kol[i].get("pose", POSE), var))
        # nothing on the ground or water yet: Gemini is asked once more, for one of those only
        if len(baru) < mau and not any(PER_ID[a["_selingan"]]["tempat"] != "langit" for a in baru):
            bawah_ids = [i for i in ids if PER_ID[i]["tempat"] != "langit"]
            lagi = tanya_gemini(sc["gambar"], bawah_ids, BERAPA_BAWAH) if bawah_ids else None
            for i, box, ujung in (lagi[2] if lagi and lagi[0] == "luar" else []):
                try:
                    g = ambil(i)
                except Exception as e:  # noqa: BLE001
                    log(f"selingan {i} gagal diunduh: {e}")
                    continue
                hasil = rancang(i, box, ujung, rasio[i][0], dur, aspek, arr, dari_atas)
                usul = usul + [(i, box, ujung)]
                if not hasil:
                    alasan.append(i)
                    continue
                baru.append(aktor(i, hasil[0], hasil[1], punya + len(baru), g, kol[i].get("pose", POSE)))
                break
        # nothing fitted cleanly but there is open sky: a bird or a cloud goes there
        if not baru and arr is not None:
            lw = langit_warna(arr)
            langit_ids = [i for i in ids if PER_ID[i]["tempat"] == "langit"]
            if (lw or dari_atas) and langit_ids:
                i = langit_ids[0]
                try:
                    g = ambil(i)
                    var = acak_n.randrange(len(rasio[i])) if PER_ID[i]["jenis"] in VARIAN else None
                    y0, y1 = lw or (0.3, 0.5)
                    yb = acak_n.uniform(max(DASAR_LANGIT, y0 + 0.5 * (y1 - y0)), max(DASAR_LANGIT, y1 - 0.01))
                    cx = acak_n.uniform(0.25, 0.6)
                    lo, hi = TINGGI_ID.get(i) or TINGGI[PER_ID[i]["jenis"]]
                    box = (cx - 0.05, yb - lo * 1.3, cx + 0.05, yb)
                    hasil = rancang(i, box, (cx + (0.4 if cx < 0.5 else -0.4), yb), rasio[i][var or 0], dur,
                                    aspek, arr, dari_atas)
                    if hasil:
                        baru.append(aktor(i, hasil[0], hasil[1], punya, g, kol[i].get("pose", POSE), var))
                except Exception as e:  # noqa: BLE001
                    log(f"selingan {i} gagal: {e}")
        log(f"adegan {n}: usul Gemini {[(i, [round(v, 2) for v in b]) for i, b, _ in usul]}"
            + (f", ditolak karena tidak pas {alasan}" if alasan else ""))
        for a in baru:
            if a["_selingan"] not in sudah:
                sudah.append(a["_selingan"])
        if baru:
            sc["_aktor"] = (sc.get("_aktor") or []) + baru
            sc["_gerak"] = []  # with objects of its own the background stays still
        log(f"adegan {n}: selingan {[a['_selingan'] for a in baru] or 'tidak ada yang cocok'}")
    return sudah

if __name__ == "__main__":
    print(tulis_file_prompt())
    print(json.dumps(prompt(PER_ID["motor"]), ensure_ascii=False)[:400])
