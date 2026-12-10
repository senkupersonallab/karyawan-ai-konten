"""Probe every free photo source with a few queries (no AI, no posting)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import sumber_foto  # noqa: E402

out = Path("/tmp/cekfoto"); out.mkdir(exist_ok=True)
for q in ("sword", "moon landing", "ancient coin", "lighthouse", "volcano", "steam locomotive"):
    for name in sumber_foto.SUMBER:
        r = sumber_foto.cari(q, out / f"{name}_{q.replace(' ', '_')}.jpg", set(), urutan=(name,), log=print)
        print(f"{q:18} {name:12} {'OK ' + str(r[0].stat().st_size // 1024) + 'KB credit=' + repr(r[1]) if r else '-'}")
