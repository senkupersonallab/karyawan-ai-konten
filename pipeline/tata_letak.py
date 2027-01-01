"""Layout preview for the Telegram "Cek gambar" step (ojan 24 Des, Natal di Kampung Tugu: the title and place label
covered the ukulele and nobody saw it before the render). Renders one still per scene with the real Kolase layout code
(Kolase composition with prop tataLetak, motion/src/Kolase.tsx) on a plain background: header, photo, cut-out, title tape, label,
map, number card, scribble, vector stickers, Diki and a sample subtitle, all where the video puts them. No voice is
needed: scene times are estimated from the narration (~2.2 words/s). Scenes still waiting for a Gemini picture get a
grey 4:5 placeholder of the same size."""
import json
import os
import shutil
import subprocess
from pathlib import Path

from PIL import Image, ImageDraw

from .motion import MOTION, PUBLIC_WORK, rapikan_gambar
from .pratinjau import _font

KATA_PER_DETIK = 2.2


def _placeholder(dest: Path, n: int):
    im = Image.new("RGB", (800, 1000), (176, 176, 176))
    d = ImageDraw.Draw(im)
    d.rectangle([20, 20, 780, 980], outline=(120, 120, 120), width=8)
    d.text((400, 470), f"Gambar Gemini\nadegan {n}", font=_font(64), fill=(70, 70, 70), anchor="mm", align="center")
    im.save(dest, quality=85)
    return {"src": f"work/{dest.name}", "w": 800, "h": 1000}


def props_tata_letak(script, items, cfg, gemini=(), log=print):
    """Kolase props with estimated times and evenly spread words (the subtitle box shows each scene's first words)."""
    from . import kolase, latar, rencana

    n = len(script["adegan"])
    scenes, words, t = [], [], 0.0
    for i, (sc, it) in enumerate(zip(script["adegan"], items)):
        it = dict(it)
        if (i + 1) in set(gemini) and not it.get("foto"):
            it["foto"] = _placeholder(PUBLIC_WORK / f"_gemini{i + 1}.jpg", i + 1)
        if it.get("foto"):
            it["foto"] = {k: v for k, v in it["foto"].items() if k != "klip"}  # still frame only
        tok = (sc.get("narasi") or "").split()
        d = max(2.5, len(tok) / KATA_PER_DETIK)
        step = d / max(len(tok), 1)
        words += [{"start": round(t + k * step, 3), "end": round(t + (k + 1) * step, 3), "text": w} for k, w in enumerate(tok)]
        item = {"start": round(t, 3), "end": round(t + d + 0.35, 3), "keyword": "", "emoji": [],
                "pose": str(sc.get("pose") or "").strip().lower()}
        item.update(kolase.scene_fields(sc, it, i, n, tunggu=True))
        scenes.append(item)
        t += d + 0.35
    rv = rencana.cocokkan(script)
    pancing = str(script.get("pancing") or (rv or {}).get("pancing") or "").strip()[:30]
    props = {
        "title": rv["judul"] if rv else script["judul"], **({"pancing": pancing} if pancing else {}),
        "handle": cfg.get("handle", "@taudikit.aja"), "audio": "", "music": None, "musicVolume": 0, "amp": [],
        "scenes": scenes, "words": words, "duration": round(t, 3), "varian": 0, "tanpaCta": True, "tataLetak": True,
    }
    env = os.environ.get("DIKI_HIDUP", "").strip().lower()
    props["dikiHidup"] = env in ("1", "ya", "true") if env else bool(cfg.get("diki_hidup", False))
    try:
        latar.terapkan(props, script, cfg, log)  # vector stickers (the background theme itself is not drawn)
    except Exception as e:  # noqa: BLE001
        log(f"  stiker vektor untuk pratinjau dilewati: {e}")
    rapikan_gambar(props["scenes"], log)
    return props


def lembar_tata_letak(stills, out: Path, kolom=5):
    """Contact sheet: each scene still scaled to 400x711, numbered."""
    tw, th = 400, 711
    rows = (len(stills) + kolom - 1) // kolom
    sheet = Image.new("RGB", (tw * kolom + 10 * (kolom + 1), (th + 10) * rows + 10), (31, 42, 92))
    d = ImageDraw.Draw(sheet)
    for i, p in enumerate(stills):
        x, y = 10 + (i % kolom) * (tw + 10), 10 + (i // kolom) * (th + 10)
        im = Image.open(p).convert("RGB").resize((tw, th), Image.LANCZOS)
        sheet.paste(im, (x, y))
        d.rounded_rectangle([x + 8, y + 8, x + 62, y + 58], 10, fill=(255, 201, 60))
        d.text((x + 35, y + 33), str(i + 1), font=_font(34), fill=(31, 42, 92), anchor="mm")
    sheet.save(out, quality=88)
    return out


def buat(script, items, dest: Path, cfg, out: Path, gemini=(), log=print):
    """Render the layout stills of every scene and return the contact sheet path (None if it failed)."""
    try:
        if PUBLIC_WORK.exists():
            shutil.rmtree(PUBLIC_WORK)
        PUBLIC_WORK.mkdir(parents=True)
        for f in dest.iterdir():
            if f.is_file() and not f.name.startswith("_") and f.suffix != ".json":
                shutil.copy(f, PUBLIC_WORK / f.name)
        props = props_tata_letak(script, items, cfg, gemini, log)
        pp = Path("/tmp/tata_letak.json")
        pp.write_text(json.dumps(props, ensure_ascii=False))
        seq = Path("/tmp/tata_letak")
        if seq.exists():
            shutil.rmtree(seq)
        seq.mkdir(parents=True)
        bundle = Path("/tmp/tata_letak_bundle")
        subprocess.run(["npx", "remotion", "bundle", "src/index.ts", f"--out-dir={bundle}", "--log=error"],
                       cwd=MOTION, check=True, timeout=300)
        chrome = os.environ.get("CHROME_PATH")
        for k, sc in enumerate(props["scenes"]):
            # a moment after the camera arrived at scene k (everything is already in place in the preview mode)
            frame = max(16, round(sc["start"] * 30) + 50)
            cmd = ["npx", "remotion", "still", str(bundle), "Kolase", str(seq / f"adegan{k + 1:02d}.jpg"), f"--props={pp}",
                   f"--frame={frame}", "--image-format=jpeg", "--jpeg-quality=85", "--log=error"]
            if chrome:
                cmd.append(f"--browser-executable={chrome}")
            subprocess.run(cmd, cwd=MOTION, check=True, timeout=180)
        stills = sorted(seq.glob("*.jp*g"))
        if not stills:
            raise RuntimeError("tidak ada gambar tata letak")
        log(f"tata letak: {len(stills)} adegan")
        return lembar_tata_letak(stills, out)
    except Exception as e:  # noqa: BLE001
        log(f"pratinjau tata letak gagal (lanjut tanpa): {e}")
        return None
