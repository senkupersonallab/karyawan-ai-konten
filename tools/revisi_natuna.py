"""One-off (30 Des): replace scene 2 visuals of "Garis Batas Natuna" (vid 20261230-1130) and keep its audio as is.
TAHAP=lihat: frames + audio silences to out/hasil for a look. TAHAP=buat: build out/baru and send to Telegram."""
import os
import subprocess
from pathlib import Path

ASLI = Path("out/asli")
HASIL = Path("out/hasil")
HASIL.mkdir(parents=True, exist_ok=True)


def run(*a):
    return subprocess.run(list(a), capture_output=True, text=True)


def lihat():
    v = ASLI / "video.mp4"
    print(run("ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,bit_rate,sample_rate,channels",
              "-show_entries", "format=duration", "-of", "compact", str(v)).stdout)
    # one frame every 0.5 s for the first 32 s, tiled 8 per row with timestamps
    run("ffmpeg", "-y", "-loglevel", "error", "-t", "32", "-i", str(v), "-vf",
        "fps=2,scale=270:-1,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='%{pts\\:hms}':x=6:y=6:fontsize=22:fontcolor=yellow:box=1:boxcolor=black,tile=8x8",
        "-frames:v", "1", str(HASIL / "lembar.jpg"))
    run("ffmpeg", "-y", "-loglevel", "error", "-ss", "70", "-i", str(v), "-vf",
        "fps=4,scale=200:-1,drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf:text='%{pts\\:hms}':x=4:y=4:fontsize=16:fontcolor=yellow:box=1:boxcolor=black,tile=10x9",
        "-frames:v", "1", str(HASIL / "akhir.jpg"))
    for t in (2, 6, 10, 14, 18, 22):
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", str(t), "-i", str(v), "-frames:v", "1", str(HASIL / f"f{t:02d}.jpg"))
    sd = run("ffmpeg", "-i", str(v), "-af", "silencedetect=n=-30dB:d=0.15", "-f", "null", "-").stderr
    (HASIL / "sunyi.txt").write_text("\n".join(l for l in sd.splitlines() if "silence_" in l))




# ------------------------------------------------------------------ TAHAP=buat
VID = "20261230-1130"
SEJAK = "2026-12-30T05:39:00+00:00"  # ojan's new scene-2 picture comes after this (12.39 WIB)
CUT_A, CUT_B, XF = 77.0, 81.3, 0.3  # scene 10 (spoken follow call, said again by the bumper) is cut out
FONT = "motion/public/fonts/Poppins-800.ttf"


def tunggu_gambar(maks_menit=150):
    """Poll data/foto-adegan.json on main until ojan's "adegan 2" picture (sent after SEJAK) is there."""
    import base64
    import datetime as dt
    import json
    import time

    import requests

    repo, tok = os.environ["GITHUB_REPOSITORY"], os.environ["GITHUB_TOKEN"]
    sejak = dt.datetime.fromisoformat(SEJAK)
    for _ in range(maks_menit * 2):
        r = requests.get(f"https://api.github.com/repos/{repo}/contents/data/foto-adegan.json?ref=main",
                         headers={"Authorization": f"Bearer {tok}"}, timeout=30)
        if r.ok:
            d = json.loads(base64.b64decode(r.json()["content"]))
            v = (d.get("adegan") or {}).get("2")
            if v and v.get("jenis") != "video":
                t = dt.datetime.fromisoformat(v["waktu"].replace("Z", "+00:00"))
                if t >= sejak:
                    print("gambar adegan 2 masuk", v["waktu"])
                    return v["file_id"]
        time.sleep(30)
    raise SystemExit("gambar adegan 2 tidak datang")


def unduh(fid, dest):
    import io

    import requests
    from PIL import Image

    from pipeline.common import tg

    f = tg("getFile", file_id=fid)
    r = requests.get(f"https://api.telegram.org/file/bot{os.environ['TELEGRAM_BOT_TOKEN'].strip()}/{f['file_path']}", timeout=120)
    r.raise_for_status()
    Image.open(io.BytesIO(r.content)).convert("RGB").save(dest, quality=95)


def jendela_adegan2(v):
    """Seconds where scene 2's white ruler photo fills the frame (bright centre), searched in 2-27 s."""
    import numpy as np

    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-ss", "2", "-t", "25", "-i", str(v), "-vf",
                          "fps=10,crop=700:400:200:550,scale=70:40,format=gray", "-f", "rawvideo", "-"],
                         capture_output=True).stdout
    fr = np.frombuffer(raw, np.uint8).reshape(-1, 40 * 70).mean(axis=1)
    terang = fr > 228
    best, cur, mulai = (0, 0), 0, 0
    for i, b in enumerate(terang):
        if b:
            if cur == 0:
                mulai = i
            cur += 1
            if cur > best[1] - best[0]:
                best = (mulai, i + 1)
        else:
            cur = 0
    a, b = 2 + best[0] / 10, 2 + best[1] / 10
    print(f"adegan 2 terang: {a:.1f}-{b:.1f} s")
    if b - a < 10:
        raise SystemExit("jendela adegan 2 tidak ketemu")
    return a, b


def kartu(src, out):
    """ojan's picture as a taped scrapbook photo (white border, shadow, tilted like the original frame) + 200 mil box."""
    from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps

    W, H, B = 1015, 900, 18
    foto = ImageOps.fit(Image.open(src).convert("RGB"), (W - 2 * B, H - 2 * B), Image.LANCZOS, centering=(0.5, 0.45))
    c = Image.new("RGBA", (W, H), (255, 255, 255, 255))
    c.paste(foto, (B, B))
    # "200 mil" number box (the fact stays on screen, the ruler goes)
    f = ImageFont.truetype(FONT, 76)
    t = "200 mil"
    tw, th = f.getbbox(t)[2], f.getbbox(t)[3]
    bw, bh = tw + 70, th + 46
    box = Image.new("RGBA", (bw + 14, bh + 16), (0, 0, 0, 0))
    d = ImageDraw.Draw(box)
    d.rounded_rectangle((8, 12, bw + 8, bh + 12), 26, fill=(27, 36, 84, 255))
    d.rounded_rectangle((0, 0, bw, bh), 26, fill=(255, 199, 44, 255))
    d.text((35, 14), t, font=f, fill=(27, 36, 84, 255))
    box = box.rotate(4, expand=True, resample=Image.BICUBIC)
    c.alpha_composite(box, (W - box.width - 30, H - box.height - 40))
    c = c.rotate(-3.2, expand=True, resample=Image.BICUBIC)
    sh = Image.new("RGBA", (c.width + 60, c.height + 60), (0, 0, 0, 0))
    sh.paste((0, 0, 0, 110), (30, 38), c.split()[3])
    sh = sh.filter(ImageFilter.GaussianBlur(14))
    sh.alpha_composite(c, (30, 30))
    canvas = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0))
    x, y = 540 - sh.width // 2, 922 - sh.height // 2
    canvas.alpha_composite(sh, (x, y))
    canvas.save(out)
    return out


def buat():
    import json
    import shutil

    from pipeline.common import tg

    v = ASLI / "video.mp4"
    baru = Path("out/baru")
    baru.mkdir(parents=True, exist_ok=True)
    fid = tunggu_gambar()
    unduh(fid, HASIL / "gemini.jpg")
    a, b = jendela_adegan2(v)
    k = kartu(HASIL / "gemini.jpg", HASIL / "kartu.png")
    dur = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(v)).stdout)
    fi, fo = a, b - 0.25
    fc = (f"[1:v]format=rgba,fade=t=in:st={fi:.2f}:d=0.25:alpha=1,fade=t=out:st={fo:.2f}:d=0.25:alpha=1[k];"
          f"[0:v][k]overlay=0:0:enable='between(t,{a:.2f},{b:.2f})'[v0];"
          f"[v0]split[va][vb];[va]trim=0:{CUT_A},setpts=PTS-STARTPTS[a1];[vb]trim={CUT_B}:{dur},setpts=PTS-STARTPTS[b1];"
          f"[a1][b1]xfade=transition=fade:duration={XF}:offset={CUT_A - XF:.2f},format=yuv420p[v];"
          f"[0:a]asplit[x][y];[x]atrim=0:{CUT_A},asetpts=PTS-STARTPTS[xa];[y]atrim={CUT_B}:{dur},asetpts=PTS-STARTPTS[ya];"
          f"[xa][ya]acrossfade=d={XF}[a]")
    r = run("ffmpeg", "-y", "-loglevel", "error", "-i", str(v), "-loop", "1", "-t", f"{dur:.2f}", "-i", str(k),
            "-filter_complex", fc, "-map", "[v]", "-map", "[a]", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-maxrate", "3500k", "-bufsize", "7000k",
            "-r", "30", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(baru / "video.mp4"))
    if r.returncode:
        raise SystemExit(r.stderr[-2000:])
    total = float(run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(baru / "video.mp4")).stdout)
    meta = json.loads((ASLI / "meta.json").read_text(encoding="utf-8"))
    meta["durasi"] = round(total, 1)
    if meta.get("naskah"):
        meta["naskah"] = meta["naskah"][:-1] if "follow" in meta["naskah"][-1].lower() else meta["naskah"]
    (baru / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    shutil.copy(ASLI / "thumb.jpg", baru / "thumb.jpg")
    for t in (a + 2, (a + b) / 2, b - 1.5, CUT_A - 0.5, CUT_A + 0.6):
        run("ffmpeg", "-y", "-loglevel", "error", "-ss", f"{t:.2f}", "-i", str(baru / "video.mp4"), "-frames:v", "1",
            str(HASIL / f"baru_{t:05.1f}.jpg"))
    # the picture was for this revision only: the next /naskah video must not reuse it
    Path("/tmp/foto-terpakai.json").write_text(json.dumps([fid]))
    print("siap", total)


def kirim():
    """Sent only after the new video-<vid> artifact is uploaded, so ✅ posts the revised file."""
    import json

    from pipeline.common import tg

    baru = Path("out/baru")
    total = json.loads((baru / "meta.json").read_text(encoding="utf-8"))["durasi"]
    teks = (f"🎬 Revisi \"Garis Batas Natuna\" siap dicek ({total:.0f} detik)\n\n"
            "• Adegan 2: penggaris diganti gambar Gemini kirimanmu\n"
            "• Ajakan follow yang terucap dua kali dibuang\n"
            "• Suara narasinya sama persis dengan versi sebelumnya\n\n"
            "Tekan ✅ di video ini untuk posting.")
    tg("sendVideo", files={"video": ("video.mp4", (baru / "video.mp4").read_bytes(), "video/mp4")},
       chat_id=os.environ["TELEGRAM_CHAT_ID"].strip(), caption=teks, supports_streaming="true", width=1080, height=1920,
       duration=int(total), reply_markup={"inline_keyboard": [[
           {"text": "✅ Posting", "callback_data": f"ok:{VID}"}, {"text": "❌ Tolak", "callback_data": f"no:{VID}"}]]})
    print("terkirim", total)


if __name__ == "__main__":
    {"lihat": lihat, "buat": buat, "kirim": kirim}[os.environ.get("TAHAP", "lihat")]()
