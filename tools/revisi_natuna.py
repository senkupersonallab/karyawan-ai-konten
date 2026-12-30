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


if __name__ == "__main__":
    {"lihat": lihat}[os.environ.get("TAHAP", "lihat")]()
