"""TEMP (branch ganti-latar-bawang): render a finished Kolase video again with a new background, keeping its
voice, music and closing bumper exactly as they were (no new Classai voice). ojan 2 Jan: "Pervaiki background
tannpa ganti suafa baru, biar hemat".

Env: VIDEO_LAMA = folder with the old artifact (video.mp4, meta.json); NARASI = seconds of the old video before
the bumper (from the old run's log, "bumper penutup disambung: 62.5 s + 10 s"); LANJUT = stage-1 run (bahan in
out/bahan); LATAR = desk to use. Scene lengths are read from the old video (camera glide at every scene start);
each scene's "voice" is that stretch of the old audio, so timings and Diki's mouth match. Output: out/ganti/.
"""
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

OLD = Path(os.environ["VIDEO_LAMA"])
NARASI = float(os.environ["NARASI"])
OUTD = Path("out/ganti")
OUTD.mkdir(parents=True, exist_ok=True)
old_mp4 = OLD / "video.mp4"


def run(*a):
    return subprocess.run(a, check=True, capture_output=True, text=True)


# 1. motion per frame of the old video (inside the narration part)
r = subprocess.run(["ffmpeg", "-i", str(old_mp4), "-t", str(NARASI - 0.5), "-vf",
                    "scale=216:384,select='gte(scene,0)',metadata=print:file=-", "-an", "-f", "null", "-"],
                   capture_output=True, text=True)
scores = [float(x) for x in re.findall(r"lavfi\.scene_score=([\d.]+)", r.stdout)]
print("frames:", len(scores))
naskah = json.loads(Path("out/bahan/naskah.json").read_text())
from pipeline.common import pendekkan_pembuka  # noqa: E402

tmp = json.loads(json.dumps(naskah))
pendekkan_pembuka(tmp.get("adegan"))
n = len(tmp["adegan"])
print("adegan:", n)
# smooth over 5 frames, then the n-1 strongest peaks at least 50 frames apart
sm = [sum(scores[max(0, k - 2):k + 3]) for k in range(len(scores))]
order = sorted(range(30, len(sm)), key=lambda k: -sm[k])
peaks = []
for k in order:
    if all(abs(k - p) >= 50 for p in peaks):
        peaks.append(k)
    if len(peaks) == n - 1:
        break
peaks.sort()
# the glide runs frames sFrom..sFrom+20 with the most motion around sFrom+10; refine with the onset of motion
starts = [0.0]
for p in peaks:
    base = sorted(sm[max(0, p - 40):p - 15])[len(sm[max(0, p - 40):p - 15]) // 2] if p > 45 else 0
    k = p
    while k > p - 18 and sm[k - 1] > base + (sm[p] - base) * 0.12:
        k -= 1
    starts.append(round((k - 1) / 30, 3))
print("mulai adegan (s):", starts)
ends = starts[1:] + [NARASI]
dur = []
for i, (s, e) in enumerate(zip(starts, ends)):
    gap = 0.35 if i < n - 1 else 1.2
    dur.append(round(e - s - gap, 3))
kata = [len(sc["narasi"].split()) for sc in tmp["adegan"]]
print("durasi suara per adegan:", dur)
print("kata per detik:", [round(k / d, 2) for k, d in zip(kata, dur)])
assert all(d > 1.0 for d in dur), "deteksi adegan gagal"

# 2. the old audio, cut per scene, stands in for the voice clips
audio = OUTD / "audio-lama.wav"
run("ffmpeg", "-y", "-i", str(old_mp4), "-vn", "-ac", "2", "-ar", "48000", str(audio))

import pipeline.generate as G  # noqa: E402
import pipeline.motion as M  # noqa: E402
import pipeline.bumper as B  # noqa: E402


def suara_lama(text, cfg, base_path, eleven=False, extra=None):
    i = int(re.search(r"voice(\d+)$", base_path.name).group(1))
    mp3 = base_path.with_suffix(".mp3")
    run("ffmpeg", "-y", "-ss", str(starts[i]), "-t", str(dur[i]), "-i", str(audio), "-ac", "1", "-ar", "24000", str(mp3))
    tokens = text.split()
    w = [len(re.sub(r"\W", "", t)) + 2 + (4 if re.search(r"[.,!?;:]$", t) else 0) for t in tokens]
    b, f = 0.05, max(0.4, dur[i] - 0.15)
    acc, tot, out = 0.0, sum(w) or 1, []
    for t, k in zip(tokens, w):
        s = b + (f - b) * acc / tot
        acc += k
        out.append((s, b + (f - b) * acc / tot, t))
    print(f"  suara adegan {i + 1}: potongan lama {starts[i]:.2f}-{starts[i] + dur[i]:.2f} s")
    return mp3, out


G.make_voice = suara_lama
B.sambung = lambda final, *a, **k: final  # the old bumper is kept as it was
M.add_music = lambda final, *a, **k: final  # the old music is kept as it was
G.main()

vid = (Path("out") / "latest_id").read_text().strip()
baru = Path("out") / vid / "video.mp4"
print("render baru:", baru)
# 3. new picture up to the bumper cross-fade, the old bumper after it, the old sound over all of it
cut = NARASI - 0.3
run("ffmpeg", "-y", "-i", str(baru), "-i", str(old_mp4), "-i", str(old_mp4), "-filter_complex",
    f"[0:v]trim=0:{cut},setpts=PTS-STARTPTS,fps=30,format=yuv420p[a];"
    f"[1:v]trim={cut},setpts=PTS-STARTPTS,fps=30,format=yuv420p[b];[a][b]concat=n=2:v=1:a=0[v]",
    "-map", "[v]", "-map", "2:a", *M.SOCIAL_V, "-c:a", "aac", "-b:a", "192k", "-shortest", str(OUTD / "video.mp4"))
shutil.copy(OLD / "meta.json", OUTD / "meta.json")
for nm in ("thumb.jpg", "fakta.jpg"):
    src = Path("out") / vid / nm
    shutil.copy(src if src.exists() else OLD / nm, OUTD / nm)
for p in (OLD / "video.mp4", OUTD / "video.mp4"):
    print(p, run("ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)).stdout.strip())
