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
tests = {
    "kecil": ["-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=6", "-f", "lavfi", "-i", "sine=f=440:d=6:sample_rate=48000"],
}
for name, src in tests.items():
    f = out / f"{name}.mp4"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *src, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-ac", "2", "-movflags", "+faststart", "-shortest", str(f)], check=True)
    for variant in ("v24.0", "v23.0", "v22.0"):
        c = requests.post(f"{GRAPH}/{ig}/media", timeout=120, data={"media_type": "REELS", "upload_type": "resumable",
                          "caption": "tes", "access_token": token})
        print(name, "container", c.status_code, c.text[:200])
        if not c.ok:
            break
        cid = c.json()["id"]
        data = f.read_bytes()
        r = requests.post(f"{RUPLOAD}/ig-api-upload/{variant}/{cid}", data=data, timeout=300, headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data))})
        print(name, variant, "upload", r.status_code, r.text[:300])
        if r.ok:
            break
