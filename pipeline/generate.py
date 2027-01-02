"""Make one video: idea -> script -> images -> voice -> subtitles -> mp4 -> Telegram for approval.

Usage: python -m pipeline.generate [--offline] [--topic "..."]
  --offline  skip Gemini/Cloudflare/edge-tts/Telegram and use placeholder
             assets (for testing the video assembly only).
"""
import argparse
import asyncio
import base64
import datetime as dt
import json
import os
import random
import sys
import re
import subprocess
import wave
from pathlib import Path

from . import ide, seo
from . import rumus_hook
from .common import DATA, ROOT, env, gemini_json, load_config, load_json, pendekkan_pembuka, request_with_retry, save_json, tg, tg_say

W, H, FPS = 1080, 1920, 30
OUT = ROOT / "out"
FONT_NAME = "DejaVu Sans"


# ------------------------------------------------------------------ 1. idea + script
# with the talking closing bumper (pipeline/bumper.py) Diki asks for the follow, so the script must not
PENUTUP_BUMPER = """- Adegan terakhir ditutup sesuai aturan penutup di atas (kesimpulan, janji lanjutan bila ada, pertanyaan pilihan). JANGAN menulis ajakan follow,
  like, atau subscribe di naskah (ajakan follow sudah diucapkan maskot di klip penutup)."""
def build_prompt(cfg, recent, tema, motion=False, info=False, peta=False, cerita=False, gelap=False, kolase=False):
    prompt = f"""Kamu adalah penulis konten video pendek (TikTok/Reels) tentang pengetahuan umum.
Tema hari ini: {tema}.
Bahasa: {cfg['bahasa']}.

Buat SATU video tentang satu fakta menarik yang BENAR dan sudah diterima luas secara ilmiah/sejarah.
Jangan memakai fakta yang diragukan, mitos, atau angka yang tidak pasti.
Jangan mengulang topik yang sudah pernah dibuat ini: {json.dumps(recent, ensure_ascii=False)}

Aturan naskah:
- Total narasi {cfg['durasi_detik']} detik jika dibacakan (125-140 kata, JANGAN lebih dari 145 kata; suara narator membaca sekitar 2,2 kata per detik; video jadinya sekitar 75 detik karena ada klip penutup 10 detik).
- Adegan pertama HANYA berisi HOOK yang bikin penasaran: SATU kalimat, maksimal 9 kata (sekitar 3-4 detik), supaya gambar pertama cepat berganti. Penjelasan dimulai di adegan 2.{(chr(10) + rumus_hook.instruksi(rumus_hook.BY_ID[cfg["_pola_hook"]], cfg.get("_hook_hindari", ()))) if cfg.get("_pola_hook") in rumus_hook.BY_ID else ""}
Aturan hook & retensi:
{rumus_hook.ATURAN_UMUM}
{rumus_hook.ATURAN_FLSR}
- Apa pun rumusnya, hook (adegan 1) harus bikin penasaran: jawabannya baru lengkap di akhir.
  DILARANG hook umum seperti "mengubah dunia", "tahukah kamu", "fakta menarik".
- Jika topik punya kaitan dengan Indonesia, angkat kaitan itu ke hook.
- Hook membuka rasa penasaran; jawabannya baru dibayar di babak 3 (open loop).
- Di tengah video (adegan 4-5) beri satu kalimat pemancing lanjut, misal "Tapi yang terjadi berikutnya lebih besar."
- Topik tragedi/perang: nada netral dan hormat, jangan ada kalimat yang terkesan merayakan korban.
- "caption" WAJIB diakhiri satu pertanyaan yang mengajak penonton berkomentar.
- "hashtag": 8-10 hashtag, campur 2 hashtag umum, hashtag spesifik topik, dan kata kunci pencarian yang ramai.
- Jika topik membahas suatu daerah/tempat, salah satu hashtag spesifik WAJIB nama daerah itu atau hal yang sangat terkait
  (misal #timor, #ntt, #krakatau, #banten), tetap dalam batas 8-10 hashtag. Tulis nama daerah persis dan benar.
{PENUTUP_BUMPER if cfg.get('_bumper') else f'''- Adegan terakhir WAJIB diakhiri kalimat persis ini: "{cfg.get('ajakan_follow', 'Follow untuk fakta unik lainnya!')}"
  (boleh didahului satu kalimat penutup singkat).'''}
- Tepat {cfg['jumlah_adegan']} adegan. Adegan 1 maksimal 9 kata (hook). Adegan lain 1-2 kalimat (sekitar {round(117 / (int(cfg['jumlah_adegan']) - 1))}-{round(132 / (int(cfg['jumlah_adegan']) - 1))} kata per adegan, satu adegan kira-kira {round(124 / 2.2 / (int(cfg['jumlah_adegan']) - 1))} detik).
- Tulis angka dengan huruf jika pendek (misal "tiga"), supaya enak dibacakan.

Untuk setiap adegan buat juga prompt gambar dalam BAHASA INGGRIS yang menggambarkan adegan itu secara visual
(subjek di tengah, komposisi vertikal, tanpa tulisan apa pun di gambar).

Balas HANYA JSON dengan format:
{{
  "judul": "judul singkat",
  "musik": "ceria | tenang | misteri  (BAWAAN ceria untuk hampir semua topik: fakta unik, sejarah, sains, hewan, tempat. tenang HANYA untuk topik sedih/serius: bencana, tragedi, kematian, perang, korban jiwa. misteri HANYA untuk misteri yang belum terpecahkan)",
  "caption": "caption untuk media sosial, 1-3 kalimat, boleh pakai emoji, diakhiri pertanyaan pancingan komentar",
  "hashtag": ["#...", "#..."],
  "catatan_fakta": "ringkasan fakta utama + sumber umum yang bisa dicek (misal: NASA, National Geographic)",
  "adegan": [{{"narasi": "...", "prompt_gambar": "..."}}]
}}"""
    if kolase:
        from .kolase import prompt_kolase
        from .latar import prompt_latar
        prompt += prompt_kolase(cfg) + prompt_latar()
    elif gelap:
        from .gelap import PROMPT_GELAP
        prompt += PROMPT_GELAP
    elif cerita:
        from .cerita import PROMPT_CERITA
        prompt += PROMPT_CERITA
    elif peta:
        from .peta import PROMPT_PETA
        prompt += PROMPT_PETA
    elif info:
        from .motion import PROMPT_INFO
        prompt += PROMPT_INFO
    elif motion:
        from .motion import PROMPT_EXTRA
        prompt += PROMPT_EXTRA
    return prompt


def add_follow(data, cfg):
    ajakan = cfg.get("ajakan_follow")
    last = data["adegan"][-1]
    if ajakan and ajakan.lower().rstrip("!.") not in last["narasi"].lower():
        last["narasi"] = f"{last['narasi'].rstrip()} {ajakan}"


def write_script(cfg, history, topic_hint=None, **style):
    recent = [h["judul"] for h in history[-120:]]
    tema = topic_hint or random.choice(cfg["tema"])
    data = gemini_json(build_prompt(cfg, recent, tema, **style))
    if not data.get("adegan"):
        raise RuntimeError(f"Naskah kosong dari Gemini: {data}")
    data["tema"] = tema
    add_follow(data, cfg)
    return data


# ------------------------------------------------------------------ 2. images
FAL_SEED = random.randint(1, 10**8)  # one seed per video keeps the drawing style consistent


def fal_image(prompt, style, path):
    """fal.ai (paid, pay-as-you-go). Model from env FAL_MODEL or config fal_model,
    e.g. fal-ai/flux-2/klein/4b (~$0.005/img) or fal-ai/flux/schnell (~$0.003/img)."""
    model = (env("FAL_MODEL", required=False) or load_config().get("fal_model") or "fal-ai/flux-2/klein/4b").strip().strip("/")
    r = request_with_retry(
        "POST", f"https://fal.run/{model}", tries=3, timeout=180,
        headers={"Authorization": f"Key {env('FAL_KEY')}"},
        json={"prompt": f"{prompt}. {style}", "image_size": {"width": 720, "height": 1280},
              "num_images": 1, "seed": FAL_SEED, "output_format": "jpeg", "enable_safety_checker": True},
    )
    if r.status_code != 200:
        raise RuntimeError(f"fal.ai {model} {r.status_code}: {r.text[:300]}")
    url = r.json()["images"][0]["url"]
    if url.startswith("data:"):
        path.write_bytes(base64.b64decode(url.split(",", 1)[1]))
    else:
        path.write_bytes(request_with_retry("GET", url, timeout=120).content)


def classai_image(prompt, style, path):
    """Classai Router (Indonesia, top-up via QRIS), OpenAI-style images API.
    Model from env CLASSAI_MODEL or config classai_model (flux-2-klein / z-image-turbo)."""
    model = (env("CLASSAI_MODEL", required=False) or load_config().get("classai_model") or "flux-2-klein").strip()
    body = {"model": model, "prompt": f"{prompt}. {style}", "n": 1, "size": "720x1280"}
    url = "https://router.classai.id/v1/images/generations"
    headers = {"Authorization": f"Bearer {env('CLASSAI_API_KEY')}"}
    r = request_with_retry("POST", url, tries=3, timeout=180, headers=headers, json=body)
    if r.status_code == 400:  # size not supported -> let the provider pick
        body.pop("size")
        r = request_with_retry("POST", url, tries=2, timeout=180, headers=headers, json=body)
    if r.status_code != 200:
        raise RuntimeError(f"Classai {model} {r.status_code}: {r.text[:300]}")
    d = r.json()["data"][0]
    if d.get("b64_json"):
        path.write_bytes(base64.b64decode(d["b64_json"]))
    else:
        path.write_bytes(request_with_retry("GET", d["url"], timeout=120).content)
    from PIL import Image
    with Image.open(path) as im:  # keep jpg + portrait framing for the layers
        im = im.convert("RGB")
        if im.width > im.height:
            w = int(im.height * 9 / 16)
            im = im.crop(((im.width - w) // 2, 0, (im.width + w) // 2, im.height))
        im.save(path, "JPEG", quality=92)


def make_image(prompt, style, path):
    """Paid provider if its key is set (FAL_KEY, then CLASSAI_API_KEY); otherwise Cloudflare FLUX
    (free 10k neurons/day), then Pollinations."""
    for key, fn, name in (("FAL_KEY", fal_image, "fal.ai"), ("CLASSAI_API_KEY", classai_image, "Classai")):
        if env(key, required=False):
            try:
                return fn(prompt, style, path)
            except Exception as e:  # noqa: BLE001
                print(f"{name} gagal ({str(e)[:200]}); coba berikutnya.")
    account = env("CLOUDFLARE_ACCOUNT_ID")
    url = f"https://api.cloudflare.com/client/v4/accounts/{account}/ai/run/@cf/black-forest-labs/flux-1-schnell"
    try:
        r = request_with_retry(
            "POST", url, tries=2,
            headers={"Authorization": f"Bearer {env('CLOUDFLARE_API_TOKEN')}"},
            json={"prompt": f"{prompt}. {style}", "steps": 4},
        )
        if r.status_code == 200:
            path.write_bytes(base64.b64decode(r.json()["result"]["image"]))
            return
        err = f"{r.status_code}: {r.text[:300]}"
    except RuntimeError as e:
        err = str(e)[:300]
    print(f"Cloudflare gagal ({err}); pakai Pollinations.")
    from urllib.parse import quote
    r = request_with_retry(
        "GET", "https://image.pollinations.ai/prompt/" + quote(f"{prompt}. {style}"),
        params={"width": 768, "height": 1344, "nologo": "true", "model": "flux", "seed": random.randint(1, 10**6)},
        timeout=180,
    )
    if r.status_code != 200 or not r.headers.get("content-type", "").startswith("image"):
        raise RuntimeError(f"Gambar gagal dibuat. Cloudflare: {err} | Pollinations: {r.status_code}")
    path.write_bytes(r.content)


# ------------------------------------------------------------------ 3. voice
async def _edge_tts(text, voice, rate, mp3_path):
    import edge_tts

    comm = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    words = []
    with open(mp3_path, "wb") as f:
        async for chunk in comm.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 1e7
                words.append((start, start + chunk["duration"] / 1e7, chunk["text"]))
    return words


def gemini_tts(text, wav_path):
    """Backup voice if edge-tts stops working (Gemini TTS, free tier)."""
    model = os.environ.get("GEMINI_TTS_MODEL") or "gemini-2.5-flash-preview-tts"
    r = request_with_retry(
        "POST",
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        headers={"x-goog-api-key": env("GEMINI_API_KEY")},
        json={
            "contents": [{"parts": [{"text": f"Bacakan dengan semangat dan jelas: {text}"}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {"voiceConfig": {"prebuiltVoiceConfig": {"voiceName": "Puck"}}},
            },
        },
    )
    if r.status_code != 200:
        raise RuntimeError(f"Gemini TTS error {r.status_code}: {r.text[:500]}")
    pcm = base64.b64decode(r.json()["candidates"][0]["content"]["parts"][0]["inlineData"]["data"])
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(24000)
        w.writeframes(pcm)


def gaya_suara(cfg, gaya):
    """True when this style should use ElevenLabs (config elevenlabs_untuk, e.g. ["kolase"]) and a key is set."""
    want = [str(x).lower() for x in cfg.get("elevenlabs_untuk", [])]
    return bool(env("CLASSAI_API_KEY", required=False)) and ("semua" in want or any(gaya.startswith(x) for x in want))


def estimate_words(text, audio, spoken=None):
    """Word timings for voices without timestamps: spread words by length over the spoken part of the clip."""
    out = subprocess.run(["ffmpeg", "-i", str(audio), "-af", "silencedetect=n=-38dB:d=0.12", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    total = duration(audio)
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]
    ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    begin = ends[0] if starts and starts[0] < 0.05 and ends else 0.0
    finish = starts[-1] if starts and (not ends or starts[-1] > ends[-1]) else total
    tokens = text.split()
    weights = [len(re.sub(r"\W", "", spoken(w) if spoken else w)) + 2 + (4 if re.search(r"[.,!?;:]$", w) else 0) for w in tokens]
    span, acc, words = max(finish - begin, 0.3), 0.0, []
    tot = sum(weights) or 1
    for w, k in zip(tokens, weights):
        s = begin + span * acc / tot
        acc += k
        words.append((s, begin + span * acc / tot, w))
    return words


def make_voice(text, cfg, base_path, eleven=False, extra=None):
    """Returns (audio_path, word_timings or None)."""
    mp3 = base_path.with_suffix(".mp3")
    if eleven:
        from .lafal import lafal
        from .suara import eleven_tts

        try:
            ucap = lafal(text, cfg)  # spoken form only (PBB -> "Pé Bé Bé"); subtitles keep the original words
            if ucap != text:
                print("lafal:", ", ".join(sorted(set(re.findall(r"(?<![\w-])[A-Z]{2,6}(?![a-z])", text)))))
            model = cfg.get("model_elevenlabs", "elevenlabs-v4-turbo")
            dipakai, model_dipakai = eleven_tts(ucap, mp3, cfg.get("suara_elevenlabs", "Raka"), model,
                                                voice_id=cfg.get("suara_elevenlabs_id"),
                                                cadangan=cfg.get("suara_elevenlabs_cadangan", []),
                                                model_cadangan=cfg.get("model_elevenlabs_cadangan", []), extra=extra)
            if model_dipakai != model:
                print(f"Model {model} sedang dimatikan Classai, dipakai model cadangan: {model_dipakai}")
                cfg["_model_pengganti"] = model_dipakai
            if dipakai.lower() != cfg.get("suara_elevenlabs", "").lower():
                print(f"Suara {cfg.get('suara_elevenlabs')} tidak tersedia, dipakai suara pria lain: {dipakai}")
                cfg["_suara_pengganti"] = dipakai
            if mp3.stat().st_size > 1000:
                return mp3, estimate_words(text, mp3, spoken=lambda w: lafal(w, cfg))
        except Exception as e:  # noqa: BLE001
            print(f"ElevenLabs gagal ({str(e)[:200]}); pakai suara Ardi.")
            cfg["_suara_gagal"] = str(e)[:160]  # shown in the Telegram review message, so a silent switch is noticed
    # edge-tts sometimes drops one request; retry before falling back, or one scene ends up in another voice
    # (ojan, 14 Dec: "kenapa voice overnya campur2?")
    for coba in range(4):
        try:
            words = asyncio.run(_edge_tts(text, cfg["suara"], cfg["kecepatan_suara"], mp3))
            if mp3.stat().st_size > 1000:
                return mp3, words
        except Exception as e:  # noqa: BLE001
            print(f"edge-tts gagal (percobaan {coba + 1}): {str(e)[:120]}")
        import time
        time.sleep(4 * (coba + 1))
    print("edge-tts tetap gagal; pakai suara cadangan Gemini.")
    wav = base_path.with_suffix(".wav")
    gemini_tts(text, wav)
    return wav, None


def duration(path):
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        capture_output=True, text=True, check=True,
    ).stdout
    return float(out.strip())


# ------------------------------------------------------------------ 4. subtitles
def chunk_words(words, text, dur, max_words=3):
    """Group words into short caption chunks: [(start, end, text)]."""
    if not words:  # no timings: spread the text evenly over the clip
        tokens = text.split()
        words, step = [], dur / max(len(tokens), 1)
        for i, t in enumerate(tokens):
            words.append((i * step, (i + 1) * step, t))
    chunks, cur = [], []
    for w in words:
        cur.append(w)
        if len(cur) >= max_words or re.search(r"[.,!?;:]$", w[2]):
            chunks.append(cur)
            cur = []
    if cur:
        chunks.append(cur)
    out = []
    for i, c in enumerate(chunks):
        end = chunks[i + 1][0][0] if i + 1 < len(chunks) else max(c[-1][1], dur - 0.05)
        out.append((c[0][0], end, " ".join(x[2] for x in c)))
    return out


def ass_time(t):
    t = max(t, 0)
    h, rem = divmod(t, 3600)
    m, s = divmod(rem, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


def write_ass(lines, path, title=None, title_secs=2.2):
    head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,{FONT_NAME},104,&H0000F7FF,&H0000FFFF,&H00000000,&HA0000000,-1,0,0,0,100,100,0,0,1,9,4,8,70,70,260,1
Style: Main,{FONT_NAME},86,&H00FFFFFF,&H0000FFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,3,2,80,80,620,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    body = []
    if title:  # big title on the first frames = thumbnail on every platform
        t = title.upper().replace("{", "(").replace("}", ")")
        body.append(f"Dialogue: 1,{ass_time(0)},{ass_time(title_secs)},Title,,0,0,0,,{{\\fad(0,250)}}{t}")
    for i, (s, e, text) in enumerate(lines):
        text = text.upper().replace("{", "(").replace("}", ")")
        colour = r"{\c&H00F7FF&}" if i % 2 else ""  # alternate white / yellow
        body.append(f"Dialogue: 0,{ass_time(s)},{ass_time(e)},Main,,0,0,0,,{{\\fad(60,0)}}{colour}{text}")
    path.write_text(head + "\n".join(body) + "\n", encoding="utf-8")


# ------------------------------------------------------------------ 5. video
def ffmpeg(*args):
    subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], check=True)


def render_scene(img, audio, dur, idx, out):
    frames = int(dur * FPS) + 1
    # cover 1080x1920, upscale 2x for smooth motion, then slow zoom in/out
    if idx % 2 == 0:
        z = f"min(1+0.12*on/{frames},1.12)"
    else:
        z = f"max(1.12-0.12*on/{frames},1)"
    vf = (
        f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},"
        f"zoompan=z='{z}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:s={W}x{H}:fps={FPS},"
        "format=yuv420p"
    )
    ffmpeg(
        "-loop", "1", "-framerate", str(FPS), "-i", str(img), "-i", str(audio),
        "-filter_complex", f"[0:v]{vf}[v];[1:a]apad,aresample=48000[a]",
        "-map", "[v]", "-map", "[a]", "-t", f"{dur:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-r", str(FPS),
        "-c:a", "aac", "-b:a", "160k", "-ac", "2", str(out),
    )


def assemble(scene_files, ass_path, music, music_vol, out):
    lst = out.parent / "scenes.txt"
    lst.write_text("".join(f"file '{p.name}'\n" for p in scene_files))
    joined = out.parent / "joined.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(lst), "-c", "copy", str(joined))
    sub = f"subtitles={ass_path.name}:fontsdir=/usr/share/fonts"
    args = ["-i", joined.name]
    if music and music.exists():
        args += ["-stream_loop", "-1", "-i", str(music)]
        fc = f"[0:v]{sub}[v];[1:a]volume={music_vol}[m];[0:a][m]amix=inputs=2:duration=first:normalize=0[a]"
        maps = ["-map", "[v]", "-map", "[a]"]
    else:
        fc = f"[0:v]{sub}[v]"
        maps = ["-map", "[v]", "-map", "0:a"]
    cwd = os.getcwd()
    os.chdir(out.parent)  # subtitles filter is happiest with a relative path
    try:
        ffmpeg(
            *args, "-filter_complex", fc, *maps,
            "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-g", str(FPS * 2),
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", out.name,
        )
    finally:
        os.chdir(cwd)


# ------------------------------------------------------------------ offline placeholders
def fake_script(cfg):
    lines = [
        "Tahukah kamu, gurita punya tiga jantung?",
        "Dua jantung memompa darah ke insang, tempat gurita bernapas.",
        "Satu jantung lagi memompa darah ke seluruh tubuhnya.",
        "Uniknya, darah gurita berwarna biru, bukan merah.",
        "Warna biru itu berasal dari protein bernama hemosianin yang mengandung tembaga.",
        "Saat gurita berenang, jantung utamanya malah berhenti berdetak.",
        "Follow untuk fakta unik lainnya, dan tulis di komentar hewan favoritmu!",
    ]
    emo = [["🐙"], ["🫀", "🌊"], ["🫀"], ["🩸", "💙"], ["🧪"], ["🏊", "🐙"], ["🧠"]]
    keys = ["3 jantung?", "insang", "seluruh tubuh", "darah biru", "hemosianin", "jantung berhenti", "follow"]
    info = [
        {"label_kecil": "FAKTA UNIK", "tipe": "objek", "stiker": "WOW!"},
        {"label_kecil": "JANTUNG 1 & 2", "judul": "Khusus untuk Insang", "aksen": "Insang", "tipe": "daftar",
         "daftar": ["Jantung kiri", "Jantung kanan", "Ke insang"]},
        {"label_kecil": "JANTUNG 3", "judul": "Pompa Seluruh Tubuh", "aksen": "Tubuh", "tipe": "angka",
         "angka": {"nilai": 3, "satuan": "jantung", "keterangan": "dalam satu tubuh gurita"}},
        {"label_kecil": "TERNYATA", "judul": "Darahnya Biru", "aksen": "Biru", "tipe": "perbandingan",
         "perbandingan": [{"emoji": "🧍", "label": "Manusia", "nilai": "Merah"}, {"emoji": "🐙", "label": "Gurita", "nilai": "Biru"}],
         "stiker": "BENERAN!"},
        {"label_kecil": "KENAPA?", "judul": "Ada Hemosianin", "aksen": "Hemosianin", "tipe": "objek"},
        {"label_kecil": "UNIKNYA", "judul": "Jantung Berhenti", "aksen": "Berhenti", "tipe": "objek"},
        {"label_kecil": "PENUTUP", "judul": "Follow Yuk", "aksen": "Follow", "tipe": "objek"},
    ]
    peta_fk = [
        ("Pulau Ambon", -3.70, 128.15, "jauh", "MALUKU", None),
        ("Negeri Lima", -3.672, 128.007, "sedang", "DESA", {"nilai": 3000, "satuan": "jiwa", "keterangan": "warga desa"}),
        ("Gunung Ulakhatu", -3.655, 128.03, "dekat", "JULI 2012", None),
        ("Danau Way Ela", -3.66, 128.02, "dekat", "DANAU BARU", {"nilai": 186.9, "satuan": "m", "keterangan": "tinggi air danau"}),
        ("Negeri Lima", -3.672, 128.007, "sedang", "25 JULI 2013", {"nilai": 470, "satuan": "rumah", "keterangan": "rumah hanyut"}),
        ("Teluk Ambon", -3.68, 128.1, "sedang", "SELAMAT", None),
        ("Pulau Ambon", -3.70, 128.15, "jauh", "", None),
    ]
    for x, (n, la, lo, j, k, an) in zip(info, peta_fk):
        x.update({"fokus": {"nama": n, "lat": la, "lon": lo}, "jarak": j, "label_kecil": k or x["label_kecil"], "angka": an or x.get("angka")})
    gel = [("objek", 0, ["gurita", "jantung"]), ("grid", 1, ["insang"]), ("angka", 2, ["seluruh"]),
           ("perbandingan", 3, ["biru"]), ("daftar", 3, ["tembaga"]), ("objek", 0, ["berhenti"]), ("objek", 0, ["Follow"])]
    for x, (tp, lk, ak) in zip(info, gel):
        x.update({"tipe": tp, "langkah": lk, "aksen": ak, "label": x.get("label_kecil", ""),
                  "grid": [{"emoji": "🫀", "label": "Jantung kiri"}, {"emoji": "🫀", "label": "Jantung kanan"},
                           {"emoji": "🫁", "label": "Insang"}, {"emoji": "🐙", "label": "Tubuh"}]})
    gerak = ["berenang", "diam", "melompat", "berenang", "diam", "berenang", "diam"]
    for j, x in enumerate(info):
        x.update({"latar": "deep blue ocean reef" if j in (0, 3) else "", "subjek": "an octopus" if j != 1 else "a heart",
                  "gerak": gerak[j], "lokasi": {"nama": "Samudra Pasifik", "lat": 0, "lon": -150} if j == 0 else
                  ({"nama": "Bali, Indonesia", "lat": -8.4, "lon": 115.2} if j == 3 else None)})
    return {
        "lokasi_utama": {"nama": "Pulau Ambon", "lat": -3.68, "lon": 128.08}, "tanggal": "JULI 2013",
        "aksen_judul": "jantung",
        "judul": "Gurita punya tiga jantung", "musik": "misteri", "tema": "fakta unik hewan",
        "caption": "Gurita ternyata punya 3 jantung dan darah biru! 🐙", "hashtag": ["#gurita"],
        "catatan_fakta": "Contoh offline.",
        "adegan": [{"narasi": t, "prompt_gambar": "octopus", "emoji": e, "kata_kunci": k, **x}
                   for t, e, k, x in zip(lines, emo, keys, info)],
    }


def fake_image(i, path):
    colours = ["0x1e3a8a", "0x7c3aed", "0x0f766e", "0xb45309", "0xbe123c", "0x15803d", "0x334155"]
    ffmpeg("-f", "lavfi", "-i", f"color=c={colours[i % 7]}:s=1024x1024,drawgrid=w=128:h=128:t=3:c=white@0.3",
           "-frames:v", "1", str(path))


def fake_layer_image(prompt, style, path):
    """Offline stand-in for AI images: gradient landscape for backgrounds, a Noto emoji on white for subjects."""
    import requests as rq
    if "white background" in style:
        emo = {"flamingo": "1f9a9", "octopus": "1f419", "heart": "1fac0"}
        cp = next((v for k, v in emo.items() if k in prompt.lower()), "1f419")
        img = rq.get(f"https://fonts.gstatic.com/s/e/notoemoji/latest/{cp}/512.png", timeout=30).content
        from PIL import Image
        import io
        e = Image.open(io.BytesIO(img)).convert("RGBA")
        bg = Image.new("RGBA", (1024, 1024), "white")
        bg.alpha_composite(e.resize((700, 700)), (162, 162))
        bg.convert("RGB").save(path)
    else:
        ffmpeg("-f", "lavfi", "-i", "gradients=s=1024x1024:c0=0xff9a6b:c1=0x3a6ea5:x0=0:y0=0:x1=0:y1=1024:d=1",
               "-vf", "drawbox=x=0:y=700:w=1024:h=324:color=0x2e8b57:t=fill", "-frames:v", "1", str(path))


def fake_voice(text, base):
    wav = base.with_suffix(".wav")
    secs = max(len(text.split()) * 0.38, 1.5)
    ffmpeg("-f", "lavfi", "-i", f"sine=frequency=330:duration={secs}", "-af", "volume=0.2", str(wav))
    return wav, None


def make_photo_video(script, cfg, work, offline):
    """Original style: one AI image per scene with a slow zoom."""
    scene_files, subs, t = [], [], 0.0
    for i, sc in enumerate(script["adegan"]):
        img = work / f"img{i}.jpg"
        if offline:
            fake_image(i, img)
            audio, words = fake_voice(sc["narasi"], work / f"voice{i}")
        else:
            make_image(sc["prompt_gambar"], cfg["gaya_gambar"], img)
            audio, words = make_voice(sc["narasi"], cfg, work / f"voice{i}")
        d = duration(audio) + (0.35 if i < len(script["adegan"]) - 1 else 0.8)
        for s, e, txt in chunk_words(words, sc["narasi"], d - 0.2):
            subs.append((t + s, t + e, txt))
        scene = work / f"scene{i}.mp4"
        render_scene(img, audio, d, i, scene)
        scene_files.append(scene)
        t += duration(scene)
        print(f"  adegan {i + 1}: {d:.1f}s")

    ass = work / "subs.ass"
    write_ass(subs, ass, title=script["judul"])
    final = work / "video.mp4"
    from .motion import pick_music
    assemble(scene_files, ass, pick_music(script.get("musik")), cfg["volume_musik"] * 0.4, final)
    return final



CEK_FAKTA = """Kamu pemeriksa fakta untuk video edukasi. Baca naskah ini dan cari klaim yang SALAH, meragukan, atau
angka/tahun/nama yang kemungkinan keliru. Jangan mengomentari gaya bahasa.
JUDUL: {judul}
NASKAH:
{naskah}
Balas HANYA JSON: {{"catatan": ["kalimat pendek per klaim yang perlu dicek, beserta koreksi yang benar jika tahu"]}}
Jika semua klaim benar, balas {{"catatan": []}}."""


def cek_fakta(script):
    """Free Gemini fact-check pass; returns a list of doubtful claims (empty = looks fine, None = check failed)."""
    try:
        d = gemini_json(CEK_FAKTA.format(judul=script["judul"], naskah="\n".join(s["narasi"] for s in script["adegan"])),
                        temperature=0.2)
        lst = d if isinstance(d, list) else d.get("catatan", [])
        return [str(x)[:200] for x in lst if x][:5]
    except Exception as e:  # noqa: BLE001
        print(f"Cek fakta gagal: {e}")
        return None


# ------------------------------------------------------------------ main
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--offline", action="store_true")
    ap.add_argument("--topic", default=os.environ.get("TOPIC") or None)
    a = ap.parse_args()

    cfg = load_config()
    history = load_json(DATA / "history.json", [])
    # variety so the uploads don't look/sound templated: closing line + hook pattern rotate per video
    if cfg.get("ajakan_follow_variasi"):
        cfg["ajakan_follow"] = random.choice(cfg["ajakan_follow_variasi"])
    from . import bumper

    if bumper.aktif(cfg):  # talking closing clip on every video; it says the follow call, so the script does not
        cfg["_bumper"] = True
        cfg["ajakan_follow"] = ""
    cfg["_pola_hook"] = rumus_hook.pilih(history)["id"]  # opening formula rotates, none of the last 3 (pipeline/rumus_hook.py)
    cfg["_hook_hindari"] = rumus_hook.terakhir(history)  # the fallback formula is not one of the last 3 either
    vid = dt.datetime.now(dt.timezone(dt.timedelta(hours=7))).strftime("%Y%m%d-%H%M")
    work = OUT / vid
    work.mkdir(parents=True, exist_ok=True)

    # daily automatic video (Cloudflare cron, no input) can be switched off: config "video_otomatis": false
    if (not cfg.get("video_otomatis", True) and not os.environ.get("NASKAH", "").strip() and not a.topic
            and not os.environ.get("SUMBER", "").strip() and not os.environ.get("LANJUT", "").strip() and not a.offline):
        print("Video otomatis dimatikan (config video_otomatis=false); tidak ada naskah/topik, selesai.")
        sys.exit(78)
    manual = None
    lanjut = os.environ.get("LANJUT", "").strip()  # stage 2 of the picture preview: reuse the approved pictures
    aset_siap = None
    if lanjut:
        from . import pratinjau

        # "3,8" drops all pictures of scenes 3 and 8; "7s" drops only scene 7's sticker (the photo stays)
        pilih = re.findall(r"(\d+)\s*(s?)", os.environ.get("BUANG", "").lower())
        buang = [int(n) for n, s in pilih if not s]
        manual, items, kredit = pratinjau.tahap_dua(work / "aset", buang, buang_stiker=[int(n) for n, s in pilih if s])
        aset_siap = (items, kredit, work / "aset")
        print("Lanjut render dari pratinjau", lanjut, "| dibuang:", buang or "-")
    elif os.environ.get("NASKAH", "").strip() and not a.offline:
        from .manual import parse_naskah

        try:
            manual = parse_naskah(os.environ["NASKAH"], cfg)
        except ValueError as e:
            tg_say(f"⚠️ Naskah manual belum bisa dipakai:\n{e}\n\nPerbaiki lalu kirim lagi dengan /naskah.")
            print("Naskah manual ditolak:", e)
            sys.exit(78)
        kata = sum(len(sc["narasi"].split()) for sc in manual["adegan"])
        # measured 15 Dec (Reyy, ElevenLabs Turbo): 91 spoken words = 45.0 s of scenes incl. 3.25 s of pauses,
        # i.e. ~2.2 words/s; the 10 s closing bumper (-0.3 s cross-fade) comes on top. With the bumper the script's own
        # follow call is already dropped here (manual.buang_ajakan), so the count is spoken words only.
        # 125-140 words = ~70-77 s finished video.
        ikut = 0 if cfg.get("_bumper") else 9
        detik = round((kata - ikut) / 2.2 + 3.3 + 9.7)
        pendek = (f"\n⚠️ Naskahnya {kata} kata (video ±{detik} detik), di luar target sekitar 75 detik. "
                  "Lain kali minta Claude menulis 125-140 kata.") if kata < 115 + ikut or kata > 150 + ikut else ""
        tg_say(f"✍️ Naskah manual diterima: \"{manual['judul']}\" ({len(manual['adegan'])} adegan, {kata} kata). "
               + ("Gambar per adegan sedang dicari, preview-nya dikirim ±3-5 menit lagi." if cfg.get("pratinjau_gambar")
                  and str(manual.get("gaya") or cfg.get("gaya_video") or "").startswith(("kolase", "scrapbook"))
                  else "Video sedang dibuat, ±10-15 menit.") + pendek)
    gaya = ((manual or {}).get("gaya") or os.environ.get("GAYA_VIDEO") or cfg.get("gaya_video") or "foto").strip().lower()
    info_style = gaya.startswith("info")
    peta_style = gaya.startswith("peta")
    kartun_style = gaya.startswith("kartun") or gaya.startswith("2d")
    cerita_style = gaya.startswith("cerita") or kartun_style
    gelap_style = gaya.startswith("gelap") or gaya.startswith("ui")
    kolase_style = gaya.startswith("kolase") or gaya.startswith("scrapbook")
    motion_style = gaya.startswith("motion") or info_style or peta_style or cerita_style or gelap_style or kolase_style
    script = manual if manual else fake_script(cfg) if a.offline else write_script(
        cfg, history, a.topic or ide.ide_hari_ini(), motion=motion_style, info=info_style, peta=peta_style, cerita=cerita_style, gelap=gelap_style, kolase=kolase_style)
    print("Judul:", script["judul"], "| gaya:", gaya)
    if gaya_suara(cfg, gaya) and not a.offline:
        from .suara import pilih_suara_slot

        pilih_suara_slot(cfg, script)  # Reyy pagi, Pratama sore (ojan 24 Des), before narration and bumper
    pindah = pendekkan_pembuka(script.get("adegan"))  # first picture changes at ~3-4 s (manual and automatic scripts)
    if pindah:
        print(f"adegan 1 dipendekkan: {pindah} kata pindah ke adegan 2")
        if manual and not lanjut:
            tg_say(f"✂️ Adegan 1 dipendekkan jadi hook saja ({pindah} kata pindah ke adegan 2), supaya gambar pertama berganti di detik 3-4.")
    if cfg.get("_bumper"):
        bumper.tanpa_ajakan(script)
        cfg["_bumper_eleven"] = gaya_suara(cfg, gaya) and not a.offline  # bumper lines in the narration's voice
    if aset_siap:
        script["_aset_siap"] = aset_siap
    elif kolase_style and cfg.get("pratinjau_gambar", False) and not a.offline and not os.environ.get("CONTOH"):
        # stage 1: find the pictures, send them to Telegram for a check, stop before the (paid) voice and the render
        from . import foto_kiriman, kolase, pratinjau

        if manual:
            ids = foto_kiriman.muat()
            if ids:
                script["_milik"] = foto_kiriman.unduh(ids, work)
        pratinjau.BAHAN.mkdir(parents=True, exist_ok=True)
        items, kredit = kolase.build_assets(
            script, pratinjau.BAHAN, make_image, max_ai=int(cfg.get("maks_gambar_ai_kolase", 2)),
            ilustrasi=bool(cfg.get("ilustrasi_tokoh_ai", False)), stiker=bool(cfg.get("stiker_otomatis", True)))
        if script.get("_milik_ditolak"):
            tg_say(f"⚠️ Gambar adegan {', '.join(map(str, script['_milik_ditolak']))} tidak dipakai: adegan tokoh nyata hanya memakai foto asli.")
        gemini = kolase.pilih_gemini(script, cfg)
        try:  # ojan 2 Jan: scenes whose photo was turned down or not found also get a Gemini prompt
            gemini = kolase.tambah_gemini(script, items, gemini)
        except Exception as e:  # noqa: BLE001
            print("prompt Gemini tambahan dilewati:", e)
        pratinjau.tahap_satu(script, items, kredit, pratinjau.BAHAN, gemini=gemini)
        sys.exit(79)
    if manual and kolase_style and not aset_siap:
        from . import foto_kiriman

        ids = foto_kiriman.muat()
        if ids:
            script["_milik"] = foto_kiriman.unduh(ids, work)
            print("gambar kiriman untuk adegan:", ", ".join(str(i + 1) for i in sorted(script["_milik"])))

    if motion_style:
        from . import motion

        voices = []
        for i, sc in enumerate(script["adegan"]):
            if a.offline:
                voices.append(fake_voice(sc["narasi"], work / f"voice{i}"))
            else:
                voices.append(make_voice(sc["narasi"], cfg, work / f"voice{i}", eleven=gaya_suara(cfg, gaya)))
        final = motion.render(script, voices, cfg, work, duration, offline=a.offline,
                              template="Kolase" if kolase_style else "Gelap" if gelap_style else "Cerita" if cerita_style else "Peta" if peta_style else "Info" if info_style else "Video",
                              make_image=fake_layer_image if a.offline else make_image, kartun=kartun_style)
    else:
        final = make_photo_video(script, cfg, work, a.offline)
        if cfg.get("_bumper") and not a.offline:  # music is already mixed here, so it stops where the bumper starts
            final = bumper.sambung(final, cfg, work, False, duration)
    if final != work / "video.mp4":  # the artifact/publisher take video.mp4: make it the finished (music) version
        final.replace(work / "video.mp4")
        final = work / "video.mp4"
    total = duration(final)
    # thumbnail = a frame with the big title on it
    if not (work / "thumb.jpg").exists():
        ffmpeg("-ss", "0.6", "-i", str(final), "-frames:v", "1", "-q:v", "3", str(work / "thumb.jpg"))
    print(f"Video jadi: {final} ({total:.1f} detik)")

    tags = list(dict.fromkeys(script.get("hashtag", []) + cfg["hashtag_tetap"]))[:10]  # fallback caption: up to 10 (per-platform limits applied in seo.py)
    caption = f"{script['caption']}\n\n{' '.join(tags)}"
    kredit = ""
    if ((cerita_style and not kartun_style) or gelap_style) and os.environ.get("PIXABAY_API_KEY"):
        kredit += "\n🎥 Video: Pixabay"
    if kolase_style and script.get("_kredit"):
        kredit += "\n📷 Foto: Wikimedia Commons / " + ", ".join(script["_kredit"])[:300]
    if cfg.get("_musik_kredit"):
        kredit += "\n🎵 " + cfg["_musik_kredit"]
    caption += kredit
    # AI SEO copywriter (free Gemini): per-platform captions + YouTube title; falls back to `caption`
    seo_out = None if a.offline else seo.tulis(script, cfg, kredit.strip())
    foto_fb = None
    if kolase_style and not a.offline:  # extra Facebook photo post (fact card), published a few hours after the video
        from . import motion as _motion

        fakta = (seo_out or {}).get("fakta_kartu") or re.split(r"(?<=[.!?])\s", script["adegan"][min(1, len(script["adegan"]) - 1)]["narasi"])[0]
        card = _motion.render_fakta(work, fakta)
        if card:
            foto_fb = {"file": card.name, "fakta": fakta,
                       "caption": (seo_out or {}).get("caption_foto") or f"{fakta}\n\nSudah tahu belum? 👇\n\n{' '.join(tags)}"}
    from . import rencana

    rv = rencana.cocokkan(script)  # planned video (data/rencana.json): fixed YouTube title, also when SEO failed
    meta = {"id": vid, "judul": script["judul"], "tema": script["tema"], "caption": caption,
            **({"rencana": rv["kode"], "judul_youtube": rv["judul_youtube"]} if rv else {}),
            **({"foto_fb": foto_fb} if foto_fb else {}),
            **({"captions": seo_out["captions"], "judul_youtube": seo_out["judul_youtube"],
                "judul_alternatif": seo_out["judul_alternatif"]} if seo_out else {}),
            "catatan_fakta": script.get("catatan_fakta", ""), "naskah": [s["narasi"] for s in script["adegan"]],
            "durasi": round(total, 1)}
    save_json(work / "meta.json", meta)
    (OUT / "latest_id").write_text(vid)

    if a.offline or os.environ.get("CONTOH"):  # trial render: no history, no Telegram
        return

    history.append({"id": vid, "judul": script["judul"], "tema": script["tema"], "status": "menunggu",
                    **({"pola_hook": cfg["_pola_hook"]} if not manual else {}),
                    **({"pola_hook": rv["rumus"], "rencana": rv["kode"]} if rv else {})})
    fakta = cek_fakta(script)
    cek = ("\n🤖 Cek fakta otomatis: " + ("tidak ada yang mencurigakan." if not fakta else "PERLU DICEK:\n- " + "\n- ".join(fakta))
           if fakta is not None else "")
    save_json(DATA / "history.json", history)

    text = (
        f"🎬 Video baru siap dicek ({total:.0f} detik)\n\n"
        f"📌 {script['judul']}\n"
        + (f"▶️ Judul YouTube: {seo_out['judul_youtube']}\n" if seo_out else
           f"▶️ Judul YouTube: {rv['judul_youtube']}\n" if rv else "")
        + (f"📅 Rencana {rencana.label_waktu(rv)}. Kalau ✅ ditekan sebelum jam itu, bot menunggu jam tayangnya.\n"
           if rv and rencana.waktu_tayang(rv) > dt.datetime.now(rencana.WIB) else "")
        + (f"🖼️ Gambar/video kamu dipakai di adegan {', '.join(str(i + 1) for i in sorted(script['_milik']))}. "
           "Kalau gambarnya realistis, centang label AI saat posting manual (TikTok).\n" if script.get("_milik") else "")
        + (f"🧩 Stiker milikmu dipakai: {', '.join(f'adegan {n} ({nm})' for n, nm in sorted(script['_stiker_milik'].items()))}.\n"
           if script.get("_stiker_milik") else "")
        + (f"⚠️ Gambar adegan {', '.join(map(str, script['_milik_ditolak']))} tidak dipakai: adegan tokoh nyata hanya memakai foto asli.\n"
           if script.get("_milik_ditolak") else "")
        + (("⚠️ Cek gambar otomatis: " + "; ".join(script["_cek_foto"][:4]) + "\n") if script.get("_cek_foto") else "")
        + (f"🎙️ Suara {cfg.get('_suara_pengganti') or cfg.get('suara_elevenlabs')} ({cfg['_slot_suara']}).\n"
           if cfg.get("_slot_suara") and not cfg.get("_suara_gagal") else "")
        + (f"ℹ️ Suara {cfg.get('suara_elevenlabs')} sedang tidak ada di Classai, video ini memakai suara pria ElevenLabs lain: "
           f"{cfg['_suara_pengganti']}.\n" if cfg.get("_suara_pengganti") else "")
        + (f"ℹ️ Model {cfg.get('model_elevenlabs')} sedang dimatikan Classai, suara video ini dibuat dengan model cadangan "
           f"{cfg['_model_pengganti']}.\n" if cfg.get("_model_pengganti") else "")
        + (f"⚠️ Suara {cfg.get('suara_elevenlabs', 'Reyy')} GAGAL, video ini memakai suara cadangan Ardi "
           f"({cfg['_suara_gagal'][:90]}). Tekan ❌ kalau mau dibuat ulang.\n" if cfg.get("_suara_gagal") else "")
        + f"\n🔎 Cek fakta: {meta['catatan_fakta']}{cek}\n\n"
        + (f"📝 Caption Instagram:\n{seo_out['captions']['instagram']}" if seo_out else f"📝 Caption:\n{caption}")
    )[:1024]
    tg(
        "sendVideo",
        files={"video": ("video.mp4", final.read_bytes(), "video/mp4")},
        chat_id=env("TELEGRAM_CHAT_ID"),
        caption=text,
        supports_streaming="true",
        width=W, height=H, duration=int(total),
        reply_markup={"inline_keyboard": [[
            {"text": "✅ Posting", "callback_data": f"ok:{vid}"},
            {"text": "❌ Tolak", "callback_data": f"no:{vid}"},
        ], [
            {"text": "🔁 Buat video lain", "callback_data": f"redo:{vid}"},
        ]]},
    )
    if seo_out:  # full per-platform captions, for info (posting uses them automatically)
        c = seo_out["captions"]
        alt = "\n".join(f"• {j}" for j in seo_out["judul_alternatif"])
        try:
            tg_say((f"✍️ Caption dari tim SEO untuk \"{script['judul']}\" (otomatis dipakai saat ✅):\n\n"
                    f"▶️ YouTube: {seo_out['judul_youtube']}\n" + (f"Judul lain:\n{alt}\n" if alt else "") +
                    f"\n{c['youtube']}\n\n📘 Facebook:\n{c['facebook']}\n\n🎵 TikTok:\n{c['tiktok']}")[:4000])
        except Exception as e:  # noqa: BLE001
            print(f"Pesan caption SEO gagal dikirim: {e}")
    print("Terkirim ke Telegram untuk dicek.")


if __name__ == "__main__":
    main()
