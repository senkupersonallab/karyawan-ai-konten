"""Debug Instagram upload: makes small test videos and uploads them to a REELS container WITHOUT publishing."""
import subprocess
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import env  # noqa: E402
from pipeline.publish import GRAPH, RUPLOAD  # noqa: E402

ig, token = env("IG_USER_ID"), env("FB_PAGE_TOKEN")
print("GRAPH", GRAPH, "RUPLOAD", RUPLOAD)
me = requests.get(f"{GRAPH}/{ig}", params={"fields": "username", "access_token": token}, timeout=60)
print("akun", me.status_code, me.text[:200])
lim = requests.get(f"{GRAPH}/{ig}/content_publishing_limit", params={"fields": "quota_usage,config", "access_token": token}, timeout=60)
print("limit", lim.status_code, lim.text[:300])
out = Path("/tmp/igt"); out.mkdir(exist_ok=True)
L = "testsrc2=s=1080x1920:r=30:d=50"
tests = {
    "50s_1M": ["-f", "lavfi", "-i", L, "-f", "lavfi", "-i", "sine=f=440:d=50:sample_rate=48000", "-b:v", "1M"],
    "20s_3M": ["-f", "lavfi", "-i", L.replace("d=50", "d=20"), "-f", "lavfi", "-i", "sine=f=440:d=20:sample_rate=48000", "-b:v", "3M"],
    "50s_720_1500k": ["-f", "lavfi", "-i", "testsrc2=s=720x1280:r=30:d=50", "-f", "lavfi", "-i", "sine=f=440:d=50:sample_rate=48000", "-b:v", "1500k"],
}
for name, src in tests.items():
    f = out / f"{name}.mp4"
    extra = src[-2:] if src[-2] == "-b:v" else []
    src = src[:-2] if extra else src
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *src, *extra, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-ac", "2", "-movflags", "+faststart", "-shortest", str(f)], check=True)
    print(name, f.stat().st_size / 1e6, "MB")
    for variant in ("uri",):
        c = requests.post(f"{GRAPH}/{ig}/media", timeout=120, data={"media_type": "REELS", "upload_type": "resumable",
                          "caption": "tes", "access_token": token})
        print(name, "container", c.status_code, c.text[:200])
        if not c.ok:
            break
        cid = c.json()["id"]
        data = f.read_bytes()
        uri = c.json().get("uri") or f"{RUPLOAD}/ig-api-upload/v24.0/{cid}"
        if variant == "uri":
            r = requests.post(uri, data=data, timeout=300, headers={
                "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data))})
        else:
            step = 4 * 1024 * 1024
            for off in range(0, len(data), step):
                r = requests.post(uri, data=data[off:off + step], timeout=300, headers={
                    "Authorization": f"OAuth {token}", "offset": str(off), "file_size": str(len(data))})
                print("  chunk", off, r.status_code, r.text[:120])
                if not r.ok:
                    break
        print(name, variant, "upload", r.status_code, r.text[:300])
        if r.ok:
            break
