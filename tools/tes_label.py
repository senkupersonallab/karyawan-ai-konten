"""Check that Instagram accepts the AI label field: creates a REELS container (no upload, never published)."""
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import env  # noqa: E402
from pipeline.publish import GRAPH  # noqa: E402

ig, token = env("IG_USER_ID"), env("FB_PAGE_TOKEN")
c = requests.post(f"{GRAPH}/{ig}/media", timeout=120, data={"media_type": "REELS", "upload_type": "resumable",
                  "caption": "tes label", "is_ai_generated": "true", "access_token": token})
print("IG container + is_ai_generated:", c.status_code, c.text[:300])
