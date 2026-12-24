"""TEMP (remove before merge): layout preview + old/new frames from a real "bahan" artifact (stage-1 pictures)."""
import json
import subprocess
import sys
from pathlib import Path

from pipeline import tata_letak
from pipeline.common import load_config
from pipeline.motion import MOTION, PUBLIC_WORK

bahan, hasil = Path(sys.argv[1]), Path(sys.argv[2])
hasil.mkdir(parents=True, exist_ok=True)
script = json.loads((bahan / "naskah.json").read_text())
items = json.loads((bahan / "aset.json").read_text())["items"]
print(json.dumps([{k: sc.get(k) for k in ("judul", "label", "coretan", "angka", "lokasi")} for sc in script["adegan"]], ensure_ascii=False))
print(json.dumps(items, ensure_ascii=False)[:3000])
cfg = load_config()
sheet = tata_letak.buat(script, items, bahan, cfg, hasil / "tata-letak.jpg")
print("sheet", sheet)
for p in sorted(Path("/tmp/tata_letak").glob("*.jp*g")):
    (hasil / f"tl-{p.name}").write_bytes(p.read_bytes())
# the same scenes as video frames (real background), for lama (main) vs baru (this branch)
props = json.loads(Path("/tmp/tata_letak.json").read_text())
props.pop("tataLetak", None)
props["audio"] = "work/voice.wav"
subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(props["duration"] + 1),
                str(PUBLIC_WORK / "voice.wav")], check=True)
Path("/tmp/kolase.json").write_text(json.dumps(props, ensure_ascii=False))
frames = [int((sc["start"] + 0.2 + (sc["end"] - sc["start"]) * 0.44) * 30) for sc in props["scenes"]]
Path("/tmp/frames.txt").write_text(" ".join(map(str, frames)))
print("frames", frames)
