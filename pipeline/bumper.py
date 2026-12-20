"""Talking closing bumper for the normal (non full-motion) videos.

ojan, 14 Dec: the closing bumper goes on every kind of video, and its voice is always made fresh in the same voice as
the narration of that video. The clip is ojan's Gemini animation (assets/full-motion/penutup_gemini_v2.mp4, 10 s,
no sound); Diki says "Follow Tau Dikit Aja!", "Biar makin tahu banyak hal!", "Mulai dari sejarah, sampai sains,"
"semua ada di sini!" at the moments his mouth moves (the lines and timing are shared with full motion: pipeline.fullmotion.BUMPER2_BARIS).

Because the bumper asks for the follow, the script's own follow call is dropped and the templates hide their follow
card (props.tanpaCta). Config "bumper_penutup": false turns it off; env BUMPER_PENUTUP=0/1 overrides for a test run.
"""
import os
import re

from .common import ROOT

KLIP = ROOT / "assets" / "full-motion" / "penutup_gemini_v2.mp4"
SAMBUNG = 0.3  # seconds of cross-fade from the last scene into the clip (taken out of the last scene's silent tail)

# follow calls the script may end with (config ajakan_follow_variasi, the old default, a manual script's own wording)
AJAKAN = re.compile(r"\s*(?:Jangan lupa\s+)?Follow\b[^.!?]*[.!?]?", re.I)


def aktif(cfg):
    env = os.environ.get("BUMPER_PENUTUP", "").strip().lower()
    mau = env in ("1", "ya", "true") if env else bool(cfg.get("bumper_penutup", True))
    return mau and KLIP.exists()


def tanpa_ajakan(script):
    """Drop the follow call from the last scene: Diki says it in the bumper, so it is not said twice."""
    a = script["adegan"][-1]
    baru = AJAKAN.sub("", a["narasi"]).strip()
    if baru:  # never leave a scene without narration
        a["narasi"] = baru
    return script


def sambung(video, cfg, work, eleven, durasi):
    """video (narration only, no music yet) + the 10 s talking clip with Diki's lines in the narration's voice.
    Returns the new mp4; music is mixed over the whole thing afterwards (motion.add_music), so it runs under the
    bumper too and ducks under Diki's lines."""
    from .fullmotion import suara_bumper
    from .generate import ffmpeg

    from .kredit_ai import lapisan, pengaturan

    suara = suara_bumper(cfg, work, eleven)
    d = durasi(video)
    off = max(0.0, d - SAMBUNG)
    out = work / "video_bumper.mp4"
    # ojan 20 Des: the clip says the video was made with AI Gemini ("Gemini Plus"), bottom left, fading in at 0.4 s
    aktif, teks, label = pengaturan(cfg)
    ins, kredit = [], ""
    if aktif:
        png = work / "kredit_gemini.png"
        lapisan(teks, label).save(png)
        ins = ["-loop", "1", "-t", "10", "-i", str(png)]
        kredit = "[3:v]format=rgba,fade=in:st=0.4:d=0.5:alpha=1[k];[v1][k]overlay=0:0:format=auto,format=yuv420p[v1k];"
    v1 = "[v1k]" if aktif else "[v1]"
    fc = (f"[0:v]fps=30,scale=1080:1920,setsar=1,format=yuv420p[v0];"
          f"[1:v]fps=30,scale=1080:1920:flags=lanczos,setsar=1,format=yuv420p[v1];"
          f"{kredit}"
          f"[v0]{v1}xfade=transition=fade:duration={SAMBUNG}:offset={off:.3f}[v];"
          f"[0:a]aresample=48000,aformat=channel_layouts=stereo,atrim=0:{off:.3f}[a0];"
          f"[2:a]aresample=48000,aformat=channel_layouts=stereo[a1];"
          f"[a0][a1]concat=n=2:v=0:a=1[a]")
    ffmpeg("-i", str(video), "-i", str(KLIP), "-i", str(suara), *ins, "-filter_complex", fc, "-map", "[v]",
           "-map", "[a]", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-c:a", "aac", "-b:a", "192k",
           str(out))
    print(f"bumper penutup disambung: {d:.1f} s + 10 s, suara {'ElevenLabs' if eleven and not cfg.get('_suara_gagal') else 'Ardi'} (sama dengan narasi)")
    return out
