"""SEMENTARA (2 Jan 2027): rewrite the YouTube title + captions of already-approved videos whose plan entry was
overwritten (Microsleep 20270101-2228, Sipadan 20270101-2320 got titles of other topics). Reads out/fix/<vid>/meta.json
(downloaded artifact), runs seo.tulis with the restored plan, writes meta.json back. Prints old and new."""
import json
import sys
from pathlib import Path

from pipeline import rencana, seo
from pipeline.common import load_config

KATA = {"20270101-2228": ("microsleep", "tidur", "mobil", "tol", "sopir", "kantuk"),
        "20270101-2320": ("sipadan", "ligitan", "penyu", "mercusuar", "pulau", "malaysia")}

for vid in sys.argv[1:]:
    p = Path("out/fix") / vid / "meta.json"
    meta = json.loads(p.read_text())
    print(f"==== {vid} LAMA: judul_youtube={meta.get('judul_youtube')!r}")
    print(json.dumps({k: meta.get(k) for k in ("captions", "foto_fb", "judul_alternatif", "caption")}, ensure_ascii=False, indent=1))
    script = {"judul": meta["judul"], "rencana": meta.get("rencana"), "adegan": [{"narasi": n} for n in meta.get("naskah", [])]}
    rv = rencana.cocokkan(script)
    assert rv and rv["judul"] == meta["judul"], f"rencana belum cocok untuk {vid}: {rv}"
    kredit = "\n".join(b for b in str(meta.get("caption", "")).splitlines() if b.startswith(("🎥", "📷", "🎵")))
    baru = seo.tulis(script, load_config(), kredit)
    assert baru, "SEO gagal"
    meta["judul_youtube"] = baru["judul_youtube"]
    meta["judul_alternatif"] = baru["judul_alternatif"]
    meta["captions"] = baru["captions"]
    meta["rencana"] = rv["kode"]
    f = meta.get("foto_fb")
    if f:
        low = str(f.get("fakta", "")).lower()
        if any(k in low for k in KATA.get(vid, ())):
            if baru.get("caption_foto"):
                f["caption"] = baru["caption_foto"]
        else:
            print("foto fakta Facebook dilewati: teks kartunya tidak sesuai topik:", f.get("fakta"))
            meta.pop("foto_fb")
    p.write_text(json.dumps(meta, ensure_ascii=False, indent=1))
    print(f"==== {vid} BARU: judul_youtube={meta['judul_youtube']!r}")
    print(json.dumps({k: meta.get(k) for k in ("captions", "foto_fb", "judul_alternatif")}, ensure_ascii=False, indent=1))
