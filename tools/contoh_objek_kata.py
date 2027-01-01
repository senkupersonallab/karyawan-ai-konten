"""TEMP (hapus sebelum digabung): preview of the narration objects row (objek kata, 1 Jan) on real stage-1 pictures.
Usage: python tools/contoh_objek_kata.py <bahan dir> <out dir>"""
import json
import shutil
import subprocess
import sys
import wave
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from pipeline import objek_kata  # noqa: E402
from pipeline.common import load_config  # noqa: E402
from pipeline.motion import MOTION, PUBLIC_WORK  # noqa: E402
from pipeline.tata_letak import lembar_tata_letak, props_tata_letak  # noqa: E402

bahan, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
if PUBLIC_WORK.exists():
    shutil.rmtree(PUBLIC_WORK)
PUBLIC_WORK.mkdir(parents=True)
for f in bahan.iterdir():
    if f.is_file() and not f.name.startswith("_") and f.suffix != ".json":
        shutil.copy(f, PUBLIC_WORK / f.name)
with wave.open(str(PUBLIC_WORK / "sunyi.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(b"\0\0" * 16000)
script = json.loads((bahan / "naskah.json").read_text())
items = json.loads((bahan / "aset.json").read_text())["items"]
print("judul:", script.get("judul"))
objek_kata.isi(script)
for it, lst in zip(items, objek_kata.ambil(script, PUBLIC_WORK)):
    it["objekKata"] = lst
from pipeline.pratinjau import objek_menunggu  # noqa: E402

(out / "prompt-objek.txt").write_text("\n\n".join(f"🔎 OBJEK {k} ADEGAN {n} ({kata})\n{pr}" for n, k, kata, pr in objek_menunggu(items)))
props = props_tata_letak(script, items, load_config())
props.update(tataLetak=False, audio="work/sunyi.wav", varian=1)
(out / "props.json").write_text(json.dumps(props, ensure_ascii=False, indent=1))
(out / "objek.json").write_text(json.dumps([{"narasi": sc.get("narasi"), "objek_kata": sc.get("objek_kata")} for sc in script["adegan"]],
                                           ensure_ascii=False, indent=1))
for f in PUBLIC_WORK.glob("ok*.png"):
    shutil.copy(f, out / f.name)
pp = out / "props.json"
bundle = Path("/tmp/bundle_objek")
subprocess.run(["npx", "remotion", "bundle", "src/index.ts", f"--out-dir={bundle}", "--log=error"], cwd=MOTION, check=True, timeout=300)
akhir = []
for k, sc in enumerate(props["scenes"]):
    a, b = sc["start"] * 30, sc["end"] * 30
    frames = {"akhir": round(b) - 8}
    if k < 3:
        frames.update({"a1": round(a + (b - a) * 0.3), "a2": round(a + (b - a) * 0.6)})
    for nama, fr in frames.items():
        f = out / f"adegan{k + 1:02d}-{nama}.jpg"
        subprocess.run(["npx", "remotion", "still", str(bundle), "Kolase", str(f), f"--props={pp.resolve()}", f"--frame={fr}",
                        "--image-format=jpeg", "--jpeg-quality=85", "--log=error"], cwd=MOTION, check=True, timeout=180)
        if nama == "akhir":
            akhir.append(f)
lembar_tata_letak(akhir, out / "lembar.jpg")
print("selesai", out)
