"""TEMP (hapus sebelum digabung): stills of real stage-1 pictures with the current Kolase code, for the
"foto lebih besar" preview (29 Des). Usage: python tools/contoh_foto_besar.py <bahan dir> <out dir> <props json>
The props are built once (first call writes them) so the old and new code render the same scenes."""
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline.common import load_config  # noqa: E402
from pipeline.motion import MOTION, PUBLIC_WORK  # noqa: E402

bahan, out, pp = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
if PUBLIC_WORK.exists():
    shutil.rmtree(PUBLIC_WORK)
PUBLIC_WORK.mkdir(parents=True)
for f in bahan.iterdir():
    if f.is_file() and not f.name.startswith("_") and f.suffix != ".json":
        shutil.copy(f, PUBLIC_WORK / f.name)
with wave.open(str(PUBLIC_WORK / "sunyi.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(b"\0\0" * 16000)
if not pp.exists():
    from pipeline.tata_letak import props_tata_letak

    script = json.loads((bahan / "naskah.json").read_text())
    items = json.loads((bahan / "aset.json").read_text())["items"]
    print("judul:", script.get("judul"))
    for i, it in enumerate(items):
        print(i + 1, "foto", (it.get("foto") or {}).get("src"), (it.get("foto") or {}).get("w"), (it.get("foto") or {}).get("h"),
              "| objek", (it.get("objek") or {}).get("src"))
    props = props_tata_letak(script, items, load_config())
    props["tataLetak"] = False
    props["audio"] = "work/sunyi.wav"
    props["varian"] = 1
    pp.write_text(json.dumps(props, ensure_ascii=False))
props = json.loads(pp.read_text())
bundle = Path("/tmp/bundle_foto_besar")
if bundle.exists():
    shutil.rmtree(bundle)
subprocess.run(["npx", "remotion", "bundle", "src/index.ts", f"--out-dir={bundle}", "--log=error"], cwd=MOTION, check=True, timeout=300)
for k, sc in enumerate(props["scenes"]):
    a, b = sc["start"] * 30, sc["end"] * 30
    frames = {"tiba": round(a) + 40, "dorong": round(a + (b - a) * 0.45) + 30}
    for nama, fr in frames.items():
        subprocess.run(["npx", "remotion", "still", str(bundle), "Kolase", str(out / f"adegan{k + 1:02d}-{nama}.jpg"),
                        f"--props={pp.resolve()}", f"--frame={fr}", "--image-format=jpeg", "--jpeg-quality=85", "--log=error"],
                       cwd=MOTION, check=True, timeout=180)
print("selesai", out)
