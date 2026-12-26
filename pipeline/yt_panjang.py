"""YouTube untuk video panjang mendatar: thumbnail seri + teks YouTube + tombol unggah di bot.

- kartu(): setelah render (atau dipanggil ulang lewat tahap "kartu"), membuat thumb.jpg dan youtube.json lalu mengirim
  foto thumbnail + judul/deskripsi ke Telegram dengan tombol "📤 Unggah ke YouTube" (callback pj:yt di worker).
- unggah(): tahap "unggah" panjang.yml. Video 1080p dari artifact render, langsung PUBLIK (keputusan ojan 26 Des),
  thumbnail khusus dipasang, link dikirim ke Telegram. Menolak kalau video ini sudah pernah diunggah.
Bahan dari artifact tahap siapkan (out/panjang: naskah.json, props.json, gambar.json) dan data/panjang.json (file_id Gemini).
"""
import json
import re
import subprocess
import time
from pathlib import Path

from . import thumb_panjang
from .panjang import DATA, ROOT, WORK, chapter_youtube, unduh_tg

KREDIT_MUSIK = "tenang-lightless-dawn.mp3"
HASIL = Path("/tmp/yt-panjang.json")  # read by the workflow's status step


def _st():
    return json.loads(DATA.read_text()) if DATA.exists() else {}


def _kalimat(teks, maks=320):
    out = ""
    for k in re.split(r"(?<=[.!?])\s+", teks.strip()):
        if out and len(out) + len(k) > maks:
            break
        out = f"{out} {k}".strip()
    return out


def _latar(naskah, st, work):
    """Background for the thumbnail: the Gemini picture of the earliest scene, else a frame of the video."""
    gambar = json.loads((work / "gambar.json").read_text()) if (work / "gambar.json").exists() else []
    ids = st.get("gemini") or {}
    calon = sorted(((g.get("adegan", 999), n) for n, g in enumerate(gambar, 1) if str(n) in ids))
    if (work / "thumb-latar-khusus.jpg").exists() and not st.get("thumb_file"):  # picture placed with the material
        return work / "thumb-latar-khusus.jpg"
    if st.get("thumb_file"):  # ojan's Gemini picture made for the thumbnail (reply to the thumbnail prompt / "pj thumb")
        try:
            return unduh_tg(st["thumb_file"], work / "thumb-latar-khusus.jpg")
        except Exception as e:  # noqa: BLE001
            print(f"gambar thumbnail gagal: {e}")
    pilih = st.get("thumb_gambar")  # ojan's /thumb N
    if pilih and str(pilih) in ids:
        calon = [(-1, int(pilih))] + calon
    for _, n in calon[:3]:
        p = work / f"thumb-latar-{n}.jpg"
        try:
            return unduh_tg(ids[str(n)], p)
        except Exception as e:  # noqa: BLE001
            print(f"latar {n} gagal: {e}")
    for v in (work / "video.mp4", work / "video-720p.mp4"):
        if v.exists():
            p = work / "thumb-latar-frame.jpg"
            subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", "20", "-i", str(v), "-frames:v", "1", "-q:v", "2", str(p)],
                           check=True)
            return p
    raise RuntimeError("Tidak ada gambar untuk latar thumbnail.")


TEKS_TMP = Path("/tmp/thumb-teks.json")  # the workflow's status step keeps it in data/panjang.json (same text on upload)


def baris_thumb(naskah, ep, st, work):
    """Thumbnail lines: ojan's /thumbteks > saved in data/panjang.json > from the siapkan stage > new from Gemini."""
    if st.get("thumb_teks"):
        return st["thumb_teks"]
    p = work / "thumb-teks.json"
    baris = json.loads(p.read_text()) if p.exists() else thumb_panjang.baris_thumbnail(naskah, ep)
    TEKS_TMP.write_text(json.dumps(baris, ensure_ascii=False))
    return baris


def siapkan_meta(work=WORK, st=None, latar=None):
    """-> (thumb path, meta dict) and writes work/thumb.jpg + work/youtube.json."""
    from .publish import sosmed

    st = st if st is not None else _st()
    naskah = json.loads((work / "naskah.json").read_text())
    pr = json.loads((work / "props.json").read_text())
    semua = " ".join(b["teks"] for b in naskah["blok"])
    ep = thumb_panjang.cari_episode(naskah["judul"], semua)
    teks = naskah.get("thumbnail") or " ".join(naskah["judul"].split()[:3])
    seri = json.loads(thumb_panjang.SERI.read_text(encoding="utf-8")) if thumb_panjang.SERI.exists() else {}
    gaya = next((s.get("gaya", "rame") for s in seri.get("seri", []) if ep and s["nama"] == ep["seri"]), "rame")
    baris = baris_thumb(naskah, ep, st, work)
    thumb = thumb_panjang.buat(latar or _latar(naskah, st, work), teks, ep, work / "thumb.jpg", gaya, baris=baris)

    judul = naskah["judul"].replace("<", "").replace(">", "")[:100]
    kredit = json.loads((ROOT / "assets/music/kredit.json").read_text(encoding="utf-8")).get(KREDIT_MUSIK, "")
    bagian = [judul, _kalimat(naskah["blok"][0]["teks"])]
    if ep:
        bagian.append(f"Seri {ep['seri']}, episode {ep['no']}: {ep['kota']}.")
    bagian.append("Bab:\n" + "\n".join(chapter_youtube(naskah, pr["bab"])))
    bagian.append("Gambar ilustrasi dibuat dengan bantuan AI (Gemini); suara narasi dengan Google AI Studio.")
    if kredit:
        bagian.append(kredit)
    tagar = ["#TauDikit", "#SejarahIndonesia"]
    if ep:
        tagar += ["#" + ep["seri"].replace(" ", ""), "#" + ep["kota"].replace(" ", "")]
    desk = "\n\n".join(b for b in bagian if b) + sosmed("youtube") + "\n\n" + " ".join(tagar)
    tags = ["tau dikit", "sejarah indonesia", "fakta sejarah"] + ([ep["seri"].lower(), ep["kota"].lower()] if ep else [])
    meta = {"judul": judul, "deskripsi": desk.replace("<", "").replace(">", "")[:4900], "tags": tags, "episode": ep}
    (work / "youtube.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
    meta["baris"] = baris
    return thumb, meta


def kartu(work=WORK):
    """Send the thumbnail + YouTube text with the upload button."""
    from .common import env, tg

    st = _st()
    thumb, meta = siapkan_meta(work, st)
    ep = meta["episode"]
    cap = f"🖼️ Thumbnail {'seri ' + ep['seri'] + ' #' + str(ep['no']) if ep else 'video panjang'}"
    tg("sendPhoto", files={"photo": ("thumb.jpg", thumb.read_bytes(), "image/jpeg")}, chat_id=env("TELEGRAM_CHAT_ID"), caption=cap)
    if st.get("youtube_id"):
        tombol = None
        akhir = f"\n\nSudah diunggah: https://youtu.be/{st['youtube_id']}"
    else:
        tombol = {"inline_keyboard": [[{"text": "📤 Unggah ke YouTube (langsung publik)", "callback_data": "pj:yt"}]]}
        akhir = "\n\nTekan tombol di bawah: video 1080p langsung tayang PUBLIK di YouTube dengan judul, deskripsi, bab, dan thumbnail ini."
    br = meta.get("baris") or {}
    ubah = " | ".join([br.get("utama", ""), br.get("kedua", ""), br.get("pukul", "")] + (br.get("sub") or []))
    akhir += f"\n\nTeks thumbnail bisa diganti: /thumbteks {ubah}\nGambar latar: balas pesan prompt thumbnail dengan gambar Gemini."
    teks = f"📋 Untuk YouTube:\nJudul: {meta['judul']}\n\nDeskripsi:\n{meta['deskripsi']}"
    teks = teks[: 4000 - len(akhir)] + akhir
    tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), text=teks, **({"reply_markup": tombol} if tombol else {}))


def unggah(video: Path, work=WORK):
    import requests

    from .common import tg_say
    from .publish import _check, set_youtube_thumb, youtube_token

    st = _st()
    if st.get("youtube_id"):
        tg_say(f"ℹ️ Video panjang ini sudah diunggah sebelumnya: https://youtu.be/{st['youtube_id']}")
        return
    thumb, meta = siapkan_meta(work, st)
    tok = youtube_token()
    body = {
        "snippet": {"title": meta["judul"], "description": meta["deskripsi"], "tags": meta["tags"], "categoryId": "27",
                    "defaultLanguage": "id", "defaultAudioLanguage": "id"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
    }
    ukuran = video.stat().st_size
    init = requests.post("https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
                         json=body, timeout=60,
                         headers={"Authorization": f"Bearer {tok}", "X-Upload-Content-Type": "video/mp4",
                                  "X-Upload-Content-Length": str(ukuran)})
    if init.status_code != 200 or "Location" not in init.headers:
        raise RuntimeError(f"YouTube mulai unggah gagal: {init.status_code} {init.text[:400]}")
    with video.open("rb") as f:
        up = requests.put(init.headers["Location"], data=f, timeout=3600,
                          headers={"Authorization": f"Bearer {tok}", "Content-Type": "video/mp4", "Content-Length": str(ukuran)})
    hasil = _check(up, "YouTube unggah")
    yid = hasil["id"]
    HASIL.write_text(json.dumps({"youtube_id": yid, "waktu": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}))
    status = hasil.get("status", {}).get("privacyStatus")
    time.sleep(20)
    err = set_youtube_thumb(youtube_token(), yid, thumb)
    catatan = []
    if status != "public":
        catatan.append(f"YouTube mencatatnya sebagai {status}, jadi ubah ke Publik di YouTube Studio")
    if err:
        catatan.append(f"thumbnail belum terpasang ({err}), pasang manual di YouTube Studio")
    tg_say(f"✅ Video panjang tayang di YouTube: https://youtu.be/{yid}" + (f"\n⚠️ {'; '.join(catatan)}." if catatan else
                                                                      "\nThumbnail seri sudah terpasang."))


if __name__ == "__main__":
    import sys

    if sys.argv[1] == "kartu":
        kartu()
    elif sys.argv[1] == "unggah":
        unggah(Path(sys.argv[2]))
    elif sys.argv[1] == "uji":  # offline: python -m pipeline.yt_panjang uji DIR GAMBAR (DIR: naskah.json, props.json)
        w = Path(sys.argv[2])
        th, m = siapkan_meta(w, {}, Path(sys.argv[3]))
        print(th, "\n", m["deskripsi"])
