"""Find which version of a real video Instagram accepts (uploads to a REELS container, never publishes)."""
import os
import subprocess
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import env  # noqa: E402
from pipeline.publish import GRAPH, RUPLOAD, fetch_video  # noqa: E402

ig, token = env("IG_USER_ID"), env("FB_PAGE_TOKEN")
vid = os.environ["VIDEO_ID"]
video, meta = fetch_video(vid, Path("/tmp/igv") / vid)
print(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration,bit_rate:stream=codec_name,width,height,r_frame_rate,sample_rate,channels,profile,level",
                      "-of", "compact", str(video)], capture_output=True, text=True).stdout)


def make(name, vf="scale=720:1280", extra=(), dur=None, af=None):
    out = Path(f"/tmp/igv/{name}.mp4")
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-i", str(video)]
    if dur:
        cmd += ["-t", str(dur)]
    cmd += ["-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-profile:v", "high", "-level", "4.1",
            "-r", "30", *extra, "-c:a", "aac", "-b:a", "128k", "-ar", "48000", "-ac", "2"]
    if af:
        cmd += ["-af", af]
    subprocess.run(cmd + ["-movflags", "+faststart", str(out)], check=True)
    return out


def coba(name, f, chunk=None):
    c = requests.post(f"{GRAPH}/{ig}/media", timeout=120, data={"media_type": "REELS", "upload_type": "resumable",
                      "caption": "tes", "access_token": token}).json()
    cid = c["id"]
    uri = c.get("uri") or f"{RUPLOAD}/ig-api-upload/v24.0/{cid}"
    data = f.read_bytes()
    if chunk:
        r = None
        for off in range(0, len(data), chunk):
            r = requests.post(uri, data=data[off:off + chunk], timeout=300, headers={
                "Authorization": f"OAuth {token}", "offset": str(off), "file_size": str(len(data))})
            if not r.ok:
                break
    else:
        r = requests.post(uri, data=data, timeout=300, headers={"Authorization": f"OAuth {token}", "offset": "0",
                                                               "file_size": str(len(data))})
    st = ""
    if r.ok:
        for _ in range(30):
            s = requests.get(f"{GRAPH}/{cid}", params={"fields": "status_code,status", "access_token": token}, timeout=60).json()
            st = s.get("status_code")
            if st in ("FINISHED", "ERROR"):
                st = f"{st} {s.get('status', '')}"
                break
            time.sleep(10)
    print(f"HASIL {name}: {f.stat().st_size / 1e6:.1f} MB upload {r.status_code} {r.text[:120]} | {st}", flush=True)


def make2(name, args):
    out = Path(f"/tmp/igv/{name}.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *args, "-movflags", "+faststart", str(out)], check=True)
    return out


V = ["-vf", "scale=720:1280", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-b:v", "1500k"]
coba("penuh_9MB", make2("l", ["-i", str(video), "-map_metadata", "-1", "-vf", "scale=720:1280", "-c:v", "libx264", "-preset", "medium",
                               "-b:v", "720k", "-maxrate", "900k", "-bufsize", "1800k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-ac", "2"]))
coba("penuh_7MB_540p", make2("m", ["-i", str(video), "-map_metadata", "-1", "-vf", "scale=540:960", "-c:v", "libx264", "-preset", "medium",
                                    "-b:v", "550k", "-maxrate", "700k", "-bufsize", "1400k", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-ac", "2"]))
