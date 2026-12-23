"""Motion-graphic video style: brain mascot presenter + animated emoji objects + kinetic text.

Rendered with Remotion (motion/ folder). No image AI needed, so it does not use the Cloudflare quota.
"""
import json
import random
import re
import os
import shutil
import subprocess
import requests

from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MOTION = ROOT / "motion"
PUBLIC_WORK = MOTION / "public" / "work"
FPS = 30
NOTO = "https://fonts.gstatic.com/s/e/notoemoji/latest/{cp}/{name}"
FALLBACK_EMOJI = "💡"

PROMPT_EXTRA = """
Video ini bergaya MOTION GRAPHIC: maskot otak menjelaskan, dan di tengah layar muncul emoji animasi sebagai objek yang
sedang dijelaskan. Jadi untuk setiap adegan, selain narasi, isi juga:
- "emoji": daftar 1 atau 2 emoji Unicode standar yang paling pas menggambarkan objek adegan itu (misal ["🐙"] atau ["🌊", "🐋"]).
  Pilih emoji yang umum (hewan, benda, alam, makanan, wajah, simbol). Jangan pakai bendera atau gabungan warna kulit.
- "kata_kunci": 1-3 kata singkat paling penting di adegan itu, untuk teks besar di layar (misal "3 JANTUNG", "DARAH BIRU").
- "pose": pose maskot Diki (bola dunia penjelajah) yang paling cocok dengan adegan, pilih salah satu:
  "menyapa" (pembuka), "menjelaskan", "berpikir" (pertanyaan), "terkejut" (fakta mengejutkan), "mencari" (menyelidiki),
  "jempol" (kesimpulan/positif), "lari" (perjalanan/gerak cepat). Variasikan posenya.
Isi "prompt_gambar" dengan string kosong.
Format setiap adegan: {"narasi": "...", "emoji": ["..."], "kata_kunci": "...", "pose": "...", "prompt_gambar": ""}
"""


PROMPT_INFO = """
Video ini bergaya MOTION GRAPHIC INFOGRAFIS (kartu-kartu UI yang rapi, tanpa foto). Tambahkan di JSON utama:
- "aksen_judul": satu kata dari "judul" yang diberi warna oranye.
Untuk setiap adegan isi:
- "narasi": seperti biasa.
- "label_kecil": 1-3 kata label kecil di atas judul (misal "FAKTA 1", "CARA KERJA", "TERNYATA").
- "judul": 2-5 kata judul adegan yang menarik. Adegan pertama pakai judul video.
- "aksen": satu kata dari "judul" adegan itu yang diberi warna oranye.
- "tipe": pilih salah satu yang paling pas dengan isi narasi:
   "angka" (ada angka penting), "perbandingan" (membandingkan dua hal), "daftar" (2-4 poin), "objek" (menunjukkan satu/dua benda).
   Usahakan variasi, jangan semua "objek".
- "emoji": daftar 1-2 emoji Unicode standar untuk objek utama adegan.
- "angka": jika tipe "angka": {"nilai": angka (number, bukan teks), "satuan": "teks pendek", "keterangan": "3-6 kata"}.
- "perbandingan": jika tipe "perbandingan": [{"emoji": "🐘", "label": "1-2 kata", "nilai": "teks pendek"}, {...}] (tepat 2).
- "daftar": jika tipe "daftar": 2-4 poin, masing-masing maksimal 3 kata.
- "stiker": opsional, 1-2 kata seru untuk stiker miring (misal "WOW!", "BENERAN!"), boleh string kosong. Pakai di 2-3 adegan saja.
- "prompt_gambar": string kosong.
"""


def _ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args], check=True)


def _codepoints(e):
    full = "_".join(f"{ord(c):x}" for c in e)
    plain = "_".join(f"{ord(c):x}" for c in e if ord(c) != 0xFE0F)
    return list(dict.fromkeys([full, plain, f"{plain}_fe0f"]))


def emoji_asset(e, dest: Path, offline=False):
    """Download the Noto animated emoji (Lottie) or, if that emoji has no animation, its 512px PNG."""
    for cp in _codepoints(e):
        for name, kind in (("lottie.json", "lottie"), ("512.png", "png")):
            f = dest / f"{cp}.{ 'json' if kind == 'lottie' else 'png'}"
            if not f.exists():
                try:
                    r = requests.get(NOTO.format(cp=cp, name=name), timeout=30)
                except requests.RequestException:
                    continue
                if r.status_code != 200:
                    continue
                f.write_bytes(r.content)
            return {"file": f"work/{f.name}", "type": kind}
    if e != FALLBACK_EMOJI:
        return emoji_asset(FALLBACK_EMOJI, dest, offline)
    return None


def amplitude(audio: Path, frames: int):
    """Loudness per video frame (0..1) to drive the mascot's mouth."""
    rate = 16000
    raw = subprocess.run(
        ["ffmpeg", "-loglevel", "error", "-i", str(audio), "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"],
        capture_output=True, check=True,
    ).stdout
    import array

    pcm = array.array("h", raw)
    per = rate // FPS
    vals = []
    for i in range(frames):
        chunk = pcm[i * per:(i + 1) * per]
        vals.append((sum(x * x for x in chunk) / len(chunk)) ** 0.5 if chunk else 0.0)
    peak = sorted(vals)[int(len(vals) * 0.95)] if vals else 1
    peak = peak or 1
    out, prev = [], 0.0
    for v in vals:
        v = min(1.0, v / peak)
        v = 0.0 if v < 0.12 else v
        prev = prev * 0.35 + v * 0.65  # light smoothing so the mouth doesn't flicker
        out.append(round(prev, 3))
    return out


def render(script, scene_audio, cfg, work: Path, duration_fn, offline=False, template="Video", make_image=None, kartun=False):
    """scene_audio: list of (audio_path, word_timings or None) per scene. Returns path of the final mp4."""
    if PUBLIC_WORK.exists():
        shutil.rmtree(PUBLIC_WORK)
    PUBLIC_WORK.mkdir(parents=True)

    area = None
    if template == "Peta":
        from . import peta

        pts = []
        for sc in script["adegan"]:
            fk = sc.get("fokus") or {}
            try:
                pts.append((float(fk["lat"]), float(fk["lon"])))
            except (KeyError, TypeError, ValueError):
                pass
        lu = script.get("lokasi_utama") or {}
        if not pts and lu.get("lat") is not None:
            pts.append((float(lu["lat"]), float(lu["lon"])))
        if not pts:
            raise RuntimeError("Naskah peta tidak punya koordinat.")
        area = peta.build_area(pts, PUBLIC_WORK)
        print(f"  peta: zoom {area['zoom']}, {area['size'] / 1000:.1f} km, sumber {area['source']}")

    layers = None
    if template == "Cerita":
        from . import cerita

        layers = cerita.build_layers(script, make_image, PUBLIC_WORK, kartun=kartun,
                                     max_images=int(cfg.get("maks_gambar_ai", 8)))
        print(f"  gambar: {sum(1 for x in layers if x['subjek'])} objek, {len({x['latar'] for x in layers if x['latar']})} latar")

    if template == "Kolase":
        from . import kolase

        if script.get("_aset_siap"):  # pictures approved in the Telegram preview
            assets, script["_kredit"], src = script["_aset_siap"]
            for f in Path(src).iterdir():
                if f.is_file():
                    shutil.copy(f, PUBLIC_WORK / f.name)
        else:
            assets, script["_kredit"] = kolase.build_assets(
                script, PUBLIC_WORK, make_image, max_ai=int(cfg.get("maks_gambar_ai_kolase", 2)),
                ilustrasi=bool(cfg.get("ilustrasi_tokoh_ai", False)), stiker=bool(cfg.get("stiker_otomatis", True)))

    if template == "Gelap":
        from . import gelap

        video_for = gelap.make_video_lookup(PUBLIC_WORK)

    # 1. one voice track with short pauses between scenes; timings for scenes + words
    parts, scenes, words, t = [], [], [], 0.0
    n = len(script["adegan"])
    for i, (sc, (audio, wt)) in enumerate(zip(script["adegan"], scene_audio)):
        d = duration_fn(audio)
        gap = 0.35 if i < n - 1 else 1.2
        padded = work / f"pad{i}.wav"
        _ffmpeg("-i", str(audio), "-af", f"apad=pad_dur={gap}", "-ar", "24000", "-ac", "1", str(padded))
        parts.append(padded)
        if not wt:
            wt = [(s, e, txt) for s, e, txt in _even_words(sc["narasi"], d)]
        for s, e, txt in wt:
            words.append({"start": round(t + s, 3), "end": round(t + e, 3), "text": txt})
        emo = [emoji_asset(e, PUBLIC_WORK, offline) for e in (sc.get("emoji") or [FALLBACK_EMOJI])[:2]]
        item = {"start": round(t, 3), "end": round(t + d + gap, 3),
                "keyword": sc.get("kata_kunci") or "", "emoji": [x for x in emo if x],
                "pose": str(sc.get("pose") or "").strip().lower()}
        if template == "Info":
            item.update(_info_fields(sc, script if i == 0 else None))
        elif template == "Gelap":
            item.update(gelap.scene_fields(sc, emoji_asset, PUBLIC_WORK, video_for))
        elif template == "Cerita":
            item.update(cerita.scene_fields(sc, layers[i]))
        elif template == "Kolase":
            item.update(kolase.scene_fields(sc, assets[i], i, n))
        elif template == "Peta":
            item.update(peta.scene_fields(sc, area))
        scenes.append(item)
        t += d + gap
    lst = work / "voices.txt"
    lst.write_text("".join(f"file '{p}'\n" for p in parts))
    voice = PUBLIC_WORK / "voice.wav"
    _ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(voice))
    total = duration_fn(voice)


    from . import rencana

    rv = rencana.cocokkan(script)  # weekly plan video: clear title on every scene, short teaser on scene 1 + cover only
    pancing = str(script.get("pancing") or (rv or {}).get("pancing") or "").strip()[:30]
    props = {
        "title": rv["judul"] if rv else script["judul"],
        **({"pancing": pancing} if pancing and template == "Kolase" else {}),
        "handle": cfg.get("handle", "@taudikit.aja"),
        "audio": "work/voice.wav",
        "music": None,  # music is mixed afterwards with ducking (add_music)
        "musicVolume": cfg.get("volume_musik", 0.12),
        "amp": amplitude(voice, int(total * FPS) + 2),
        "scenes": scenes,
        "words": words,
        "duration": round(total, 3),
        "varian": random.randrange(10000),  # colour theme / pattern / layout differ per video
        "titleSecs": 2.2,
        "tanpaCta": bool(cfg.get("_bumper")),  # the closing bumper asks for the follow instead
    }
    if template == "Kolase":  # animated Diki host (config diki_hidup; env DIKI_HIDUP=1/0 overrides)
        env = os.environ.get("DIKI_HIDUP", "").strip().lower()
        props["dikiHidup"] = env in ("1", "ya", "true") if env else bool(cfg.get("diki_hidup", False))
        from . import latar
        latar.terapkan(props, script, {**cfg, **({"latar": os.environ["LATAR"]} if os.environ.get("LATAR") else {})})
    if template == "Gelap":
        props["totalLangkah"] = max([s.get("langkah", 0) for s in scenes] + [0])
        props["langkahLabel"] = str(script.get("label_langkah") or "fakta")[:10]
    if area:
        props.update({"areaSize": area["size"], "tanggal": str(script.get("tanggal") or "")[:30],
                      "attribution": peta.ATTRIBUTION if area["source"] == "satelit" else "Ketinggian: AWS Terrain Tiles"})
    if template == "Kolase":
        rapikan_gambar(props["scenes"])
    props_path = work / "props.json"
    props_path.write_text(json.dumps(props, ensure_ascii=False))

    final = work / "video.mp4"
    cmd = ["npx", "remotion", "render", "src/index.ts", template, str(final), f"--props={props_path}",
           "--codec=h264", "--crf=20", "--concurrency=" + os.environ.get("REMOTION_CONCURRENCY", "2")]
    if template == "Peta":
        cmd.append("--gl=" + os.environ.get("REMOTION_GL", "angle"))
    chrome = os.environ.get("CHROME_PATH")
    if chrome:
        cmd.append(f"--browser-executable={chrome}")
    subprocess.run(cmd, cwd=MOTION, check=True)
    if template == "Kolase":  # designed cover for YouTube thumbnail
        still = ["npx", "remotion", "still", "src/index.ts", "KolaseThumb", str(work / "thumb.png"), f"--props={props_path}"]
        if chrome:
            still.append(f"--browser-executable={chrome}")
        try:
            subprocess.run(still, cwd=MOTION, check=True)
            _ffmpeg("-i", str(work / "thumb.png"), "-q:v", "3", str(work / "thumb.jpg"))
        except subprocess.CalledProcessError as e:
            print("thumbnail gagal:", e)
    if cfg.get("_bumper") and not offline:  # before the music, so the track runs on under the bumper
        from .bumper import sambung

        final = sambung(final, cfg, work, bool(cfg.get("_bumper_eleven")), duration_fn)
    return add_music(final, script.get("musik"), cfg, work)


def render_fakta(work, fakta):
    """4:5 fact card (Facebook photo post) from the Kolase props of this video. Returns the jpg or None."""
    props_path = work / "props.json"
    if not props_path.exists():
        return None
    props = json.loads(props_path.read_text())
    props["fakta"] = fakta
    pp = work / "props_fakta.json"
    pp.write_text(json.dumps(props, ensure_ascii=False))
    cmd = ["npx", "remotion", "still", "src/index.ts", "FaktaCard", str(work / "fakta.png"), f"--props={pp}"]
    if os.environ.get("CHROME_PATH"):
        cmd.append(f"--browser-executable={os.environ['CHROME_PATH']}")
    try:
        subprocess.run(cmd, cwd=MOTION, check=True)
        _ffmpeg("-i", str(work / "fakta.png"), "-q:v", "2", str(work / "fakta.jpg"))
        return work / "fakta.jpg"
    except Exception as e:  # noqa: BLE001
        print("kartu fakta gagal:", e)
        return None


MOODS = ("ceria", "misteri", "tenang")
SOCIAL_V = ["-c:v", "libx264", "-preset", "veryfast", "-crf", "22", "-maxrate", "6M", "-bufsize", "12M", "-pix_fmt", "yuv420p", "-color_range", "tv",
            "-profile:v", "high", "-level", "4.1", "-r", "30", "-g", "60"]


def pick_music(mood):
    """Random track for the mood from assets/music/<mood>*.mp3 (falls back to any track)."""
    folder = ROOT / "assets" / "music"
    mood = str(mood or "").strip().lower()
    mood = mood if mood in MOODS else "ceria"
    tracks = sorted(folder.glob(f"{mood}*.mp3")) or sorted(folder.glob("*.mp3"))
    return random.choice(tracks) if tracks else None


def _ke_lufs(path, target):
    """dB to bring a file's integrated loudness to target LUFS (0 when target is None or it can't be measured),
    limited to -12..+12 dB so a near-silent file is not blown up."""
    if target is None:
        return 0.0
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-vn", "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    if not m or float(m[-1]) < -60:
        return 0.0
    return max(-12.0, min(12.0, float(target) - float(m[-1])))


def add_music(video, mood, cfg, work):
    """Mix a background track under the narration: loop, fade in/out, duck while voice plays."""
    track = pick_music(mood) if cfg.get("musik", True) else None
    if not track:
        out = work / "video_final.mp4"
        _ffmpeg("-i", str(video), *SOCIAL_V, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
                "-movflags", "+faststart", str(out))
        return out
    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0",
                                str(video)], capture_output=True, text=True, check=True).stdout.strip())
    vol = cfg.get("volume_musik", 0.35)
    # Even out the levels before mixing (ojan, 14 Dec: "Backsong terllau keras divideo bensin trakhir"): the
    # ElevenLabs narration comes out quieter than Ardi, so at the same volume_musik the song sat several dB higher
    # under it, and the tracks differ too (ceria-wallpaper is 5 LU hotter). suara_lufs / musik_lufs bring the
    # narration and the song to fixed loudness first, so every video gets the balance of the Ardi samples.
    gain_suara = cfg.get("suara_gain_db", 3) + _ke_lufs(video, cfg.get("suara_lufs"))
    vol = vol * 10 ** (_ke_lufs(track, cfg.get("musik_lufs")) / 20)
    fc = (f"[1:a]volume={vol:.4f},afade=t=in:d=1.5,afade=t=out:st={max(dur - 2.5, 0):.2f}:d=2.5,"
          f"atrim=0:{dur:.2f}[m];"
          f"[0:a]volume={gain_suara:.2f}dB,asplit=2[v][sc];"
          f"[m][sc]sidechaincompress=threshold=0.03:ratio={cfg.get('musik_duck_ratio', 6)}:attack=80:release=600[duck];"
          # loudnorm: -14 LUFS like most Reels/Shorts, so the narration is not quieter than other videos
          "[v][duck]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[a]")
    out = work / "video_musik.mp4"
    # re-encode video as limited-range yuv420p + faststart: Instagram rejects Remotion's yuvj420p / moov-at-end files
    _ffmpeg("-i", str(video), "-stream_loop", "-1", "-i", str(track), "-filter_complex", fc,
            "-map", "0:v", "-map", "[a]", *SOCIAL_V, "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", "-shortest", str(out))
    print(f"musik latar: {track.name} (suasana {mood or '-'}), volume {vol:.2f}, suara {gain_suara:+.1f} dB")
    try:  # CC-BY tracks need a credit line in the caption
        k = json.loads((track.parent / "kredit.json").read_text(encoding="utf-8")).get(track.name)
    except (OSError, ValueError):
        k = None
    if k:
        cfg["_musik_kredit"] = k
    return out


MAKS_PX = 2400  # longest side of a photo the browser has to decode (huge originals can fail to load mid-render)
FORMAT_BROWSER = ("JPEG", "PNG", "WEBP", "GIF")


def rapikan_gambar(scenes, log=print):
    """Every picture a scene uses (dicts with "src" under work/) must be one the render browser can load: a JPEG/PNG/
    WEBP/GIF of at most MAKS_PX. Others (TIFF, BMP, huge originals...) are converted in place; a file that cannot be
    opened at all is dropped from its scene instead of failing the whole render (23 Des: foto2.jpg from Openverse
    stopped the Kolase render at frame 721)."""
    from PIL import Image

    for k, sc in enumerate(scenes):
        for key, v in list(sc.items()):
            if not (isinstance(v, dict) and str(v.get("src") or "").startswith("work/")):
                continue
            path = PUBLIC_WORK / v["src"][len("work/"):]
            if path.suffix.lower() not in (".jpg", ".jpeg", ".png", ".webp", ".gif"):
                continue
            try:
                with Image.open(path) as im:
                    fmt, size, mode = im.format, im.size, im.mode
                    if fmt in FORMAT_BROWSER and max(size) <= MAKS_PX and mode in ("RGB", "RGBA", "L", "LA", "P"):
                        continue
                    im.load()
                    alpha = mode in ("RGBA", "LA", "P") and path.suffix.lower() == ".png"
                    im = im.convert("RGBA" if alpha else "RGB")
                    im.thumbnail((MAKS_PX, MAKS_PX))
                    im.save(path, "PNG" if alpha else "JPEG", quality=90)
                    if "w" in v and "h" in v:
                        v["w"], v["h"] = im.size
                log(f"  gambar adegan {k + 1} ({path.name}) dirapikan: {fmt} {size[0]}x{size[1]} {mode}")
            except Exception as e:  # noqa: BLE001
                sc[key] = None
                log(f"  gambar adegan {k + 1} ({path.name}) tidak bisa dibuka, dilewati: {e}")


def _even_words(text, dur):
    tokens = text.split()
    step = dur / max(len(tokens), 1)
    return [(i * step, (i + 1) * step, tok) for i, tok in enumerate(tokens)]


def _info_fields(sc, script=None):
    tipe = (sc.get("tipe") or "objek").strip().lower()
    out = {
        "kicker": (sc.get("label_kecil") or "").strip()[:28],
        "judul": (sc.get("judul") or sc.get("kata_kunci") or "").strip(),
        "aksen": (sc.get("aksen") if isinstance(sc.get("aksen"), str) else "").strip(),
        "tipe": tipe if tipe in ("objek", "angka", "perbandingan", "daftar") else "objek",
        "stiker": (sc.get("stiker") or "").strip()[:18],
    }
    if script is not None:  # first scene shows the video title
        out["judul"] = script["judul"]
        out["aksen"] = script.get("aksen_judul") or out["aksen"]
    a = sc.get("angka")
    if isinstance(a, dict):
        try:
            out["angka"] = {"nilai": float(str(a.get("nilai", 0)).replace(",", ".")),
                            "satuan": str(a.get("satuan", ""))[:14], "keterangan": str(a.get("keterangan", ""))[:48]}
            if out["angka"]["nilai"].is_integer():
                out["angka"]["nilai"] = int(out["angka"]["nilai"])
        except ValueError:
            out["tipe"] = "objek"
    pb = sc.get("perbandingan")
    if isinstance(pb, list) and len(pb) >= 2:
        out["perbandingan"] = [{"emoji": emoji_asset(x.get("emoji") or FALLBACK_EMOJI, PUBLIC_WORK),
                                "label": str(x.get("label", ""))[:20], "nilai": str(x.get("nilai", ""))[:18]}
                               for x in pb[:2]]
    dl = sc.get("daftar")
    if isinstance(dl, list):
        out["daftar"] = [str(x)[:26] for x in dl[:4]]
    return out
