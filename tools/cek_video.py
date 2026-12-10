"""Probe the free video-clip sources (no AI, no posting)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import sumber_video  # noqa: E402

out = Path("/tmp/cekvideo"); out.mkdir(exist_ok=True)
for q in ("ocean waves", "volcano eruption", "rice field", "rocket launch", "rain forest", "dry soil"):
    for name in sumber_video.SUMBER:
        r = sumber_video.cari(q, out, f"{name}_{q.replace(' ', '_')}", set(), urutan=(name,), log=print)
        print(f"HASIL {q:18} {name:8} {('OK %dx%d credit=%r' % (r['w'], r['h'], r['credit'])) if r else '-'}")
