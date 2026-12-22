"""Uji: suara bumper ElevenLabs tanpa pengaturan (lama) dibanding bumper_semangat (baru). Hasil di out/uji-semangat/."""
import json
import shutil
import subprocess
from pathlib import Path

import numpy as np

from pipeline.common import load_config
from pipeline.fullmotion import suara_bumper

OUT = Path("out/uji-semangat")


def f0(path):
    """Median pitch (Hz) and pitch spread (semitones) of the voiced parts: a flat reading has a small spread."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-ac", "1", "-ar", "16000", "-f", "s16le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.int16).astype(float)
    hz = []
    for i in range(0, len(x) - 640, 320):
        fr = x[i:i + 640] - x[i:i + 640].mean()
        if np.sqrt((fr ** 2).mean()) < 400:
            continue
        ac = np.correlate(fr, fr, "full")[639:]
        lo, hi = 16000 // 400, 16000 // 70
        lag = lo + int(np.argmax(ac[lo:hi]))
        if ac[lag] > 0.4 * ac[0]:
            hz.append(16000 / lag)
    hz = np.array(hz)
    st = 12 * np.log2(hz / np.median(hz))
    return {"median_hz": round(float(np.median(hz)), 1), "sebaran_semitone": round(float(st.std()), 2), "bingkai": len(hz)}


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    hasil = {}
    for nama, smg in (("lama", None), ("baru", "config")):
        cfg = load_config()
        if smg is None:
            cfg.pop("bumper_semangat", None)
        work = OUT / nama
        work.mkdir(exist_ok=True)
        wav = suara_bumper(cfg, work, True)
        shutil.copy(wav, OUT / f"bumper-{nama}.wav")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", wav, "-b:a", "128k", str(OUT / f"bumper-{nama}.mp3")], check=True)
        hasil[nama] = f0(wav) | {"gagal": cfg.get("_suara_gagal"), "model": cfg.get("_model_pengganti") or cfg.get("model_elevenlabs")}
    print("HASIL", json.dumps(hasil, ensure_ascii=False))
    json.dump(hasil, open(OUT / "hasil.json", "w"), indent=1)


if __name__ == "__main__":
    main()
