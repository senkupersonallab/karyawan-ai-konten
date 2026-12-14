"""List recent Instagram comments (read only), or post replies from KIRIM_BALASAN (JSON {comment_id: text})."""
import json
import os
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import env  # noqa: E402
from pipeline.publish import GRAPH  # noqa: E402

ig, token = env("IG_USER_ID"), env("FB_PAGE_TOKEN")
balas = os.environ.get("KIRIM_BALASAN", "").strip()
if balas:
    for cid, teks in json.loads(balas).items():
        r = requests.post(f"{GRAPH}/{cid}/replies", data={"message": teks, "access_token": token}, timeout=60)
        print("BALAS", cid, r.status_code, r.text[:200])
    sys.exit(0)
media = requests.get(f"{GRAPH}/{ig}/media", params={"fields": "id,caption,permalink,comments_count,timestamp", "limit": 15,
                                                    "access_token": token}, timeout=60).json()
if "error" in media:
    print("ERROR", media["error"])
for m in media.get("data", []):
    if not m.get("comments_count"):
        continue
    print(f"\n=== {m['permalink']} | {(m.get('caption') or '')[:70]!r} | {m['comments_count']} komentar")
    c = requests.get(f"{GRAPH}/{m['id']}/comments", params={"fields": "id,text,username,timestamp,replies{id,text,username}",
                                                           "limit": 50, "access_token": token}, timeout=60).json()
    if "error" in c:
        print("ERROR", c["error"])
    for k in c.get("data", []):
        print(f"KOMENTAR {k['id']} @{k.get('username')}: {k.get('text')}")
        for r in (k.get("replies") or {}).get("data", []):
            print(f"   balasan @{r.get('username')}: {r.get('text')}")
