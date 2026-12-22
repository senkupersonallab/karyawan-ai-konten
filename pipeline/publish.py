"""Read Telegram button presses; on approve, post the video to Facebook + Instagram.

Runs every hour from GitHub Actions. TikTok is posted by hand from Telegram.
"""
import datetime as dt
import io
import json
import time
import zipfile
from pathlib import Path

import requests

from .common import DATA, ROOT, env, load_config, load_json, request_with_retry, save_json, tg, tg_say

GRAPH = "https://graph.facebook.com/v24.0"
RUPLOAD = "https://rupload.facebook.com"


# ------------------------------------------------------------------ GitHub artifact
def gh(method, path, **kw):
    headers = {"Authorization": f"Bearer {env('GITHUB_TOKEN')}", "Accept": "application/vnd.github+json"}
    return request_with_retry(method, f"https://api.github.com/repos/{env('GITHUB_REPOSITORY')}{path}",
                              headers=headers, **kw)


def fetch_video(vid, dest: Path):
    r = gh("GET", f"/actions/artifacts?name=video-{vid}&per_page=5")
    arts = [a for a in r.json().get("artifacts", []) if not a.get("expired")]
    if not arts:
        raise RuntimeError("File video sudah tidak ada (lewat 7 hari). Tekan 🔁 untuk buat video baru.")
    z = gh("GET", f"/actions/artifacts/{arts[0]['id']}/zip", timeout=600)
    if z.status_code != 200:
        raise RuntimeError(f"Gagal mengunduh video: {z.status_code}")
    dest.mkdir(parents=True, exist_ok=True)
    zipfile.ZipFile(io.BytesIO(z.content)).extractall(dest)
    meta = json.loads((dest / "meta.json").read_text(encoding="utf-8"))
    return dest / "video.mp4", meta


def rerun_generate():
    r = gh("POST", "/actions/workflows/generate.yml/dispatches", json={"ref": "main", "inputs": {"sumber": "ulang"}})
    if r.status_code not in (200, 204):
        raise RuntimeError(f"Gagal memulai video baru: {r.status_code} {r.text[:300]}")


# ------------------------------------------------------------------ Meta
def _check(r, what):
    if r.status_code != 200:
        raise RuntimeError(f"{what} gagal: {r.status_code} {r.text[:500]}")
    return r.json()


def _upload_bytes(url, token, data):
    r = requests.post(url, data=data, timeout=900, headers={
        "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(len(data)),
        "Content-Type": "application/octet-stream",
    })
    return _check(r, "Upload video")


def post_facebook(video: Path, caption: str):
    page, token = env("FB_PAGE_ID"), env("FB_PAGE_TOKEN")
    start = _check(requests.post(f"{GRAPH}/{page}/video_reels", timeout=120,
                                 data={"upload_phase": "start", "access_token": token}), "Facebook start")
    vid = start["video_id"]
    _upload_bytes(f"{RUPLOAD}/video-upload/v24.0/{vid}", token, video.read_bytes())
    data = {"upload_phase": "finish", "video_id": vid, "video_state": "PUBLISHED", "description": caption,
            "is_ai_generated": "true", "access_token": token}  # Meta "AI info" label (ojan's choice, 2026-12-11)
    r = requests.post(f"{GRAPH}/{page}/video_reels", timeout=120, data=data)
    if not r.ok and "is_ai_generated" in r.text:  # older API version without the field: post without the label
        print("Facebook menolak label AI, diposting tanpa label:", r.text[:200])
        data.pop("is_ai_generated")
        r = requests.post(f"{GRAPH}/{page}/video_reels", timeout=120, data=data)
    _check(r, "Facebook publish")
    _FB["video_id"] = vid  # Instagram can fetch this file when its own upload server refuses ours
    return f"https://www.facebook.com/reel/{vid}"


_FB = {}


def _fb_source(token):
    """Public mp4 URL of the Facebook reel just posted (or FB_VIDEO_ID), for Instagram's video_url."""
    import os
    vid = _FB.get("video_id") or os.environ.get("FB_VIDEO_ID", "").strip()
    if not vid:
        return None
    for _ in range(30):  # Facebook needs a moment to finish processing
        j = requests.get(f"{GRAPH}/{vid}", timeout=60, params={"fields": "source,status", "access_token": token}).json()
        if j.get("source"):
            return j["source"]
        time.sleep(10)
    print("IG: sumber video Facebook belum siap:", str(j)[:200])
    return None


def ig_ready(video: Path, rate: str = "2M") -> Path:
    """Instagram only accepts limited-range yuv420p H.264 + AAC with the moov atom first; convert if needed."""
    import subprocess

    probe = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=pix_fmt",
                            "-of", "csv=p=0", str(video)], capture_output=True, text=True).stdout.strip().strip(",")
    head = video.read_bytes()[:4_000_000]
    moov_first = 0 <= head.find(b"moov") < max(head.find(b"mdat"), 0) or (head.find(b"moov") >= 0 > head.find(b"mdat"))
    size_mb = video.stat().st_size / 1e6
    print(f"IG: video {video.name} {size_mb:.1f} MB, pix_fmt {probe}, moov di depan {moov_first}")
    out = video.with_name("video_ig.mp4")
    print(f"IG: konversi video ({probe}, moov di depan: {moov_first})")
    if rate == "540p":  # 2026-12-13: Instagram refused every 720p version of an 86 s video; 540p went through
        v = ["-vf", "scale=540:960:flags=lanczos", "-c:v", "libx264", "-preset", "medium", "-b:v", "550k", "-maxrate", "700k",
             "-bufsize", "1400k", "-b:a", "96k"]
    else:
        v = ["-vf", "scale=720:1280:flags=lanczos", "-c:v", "libx264", "-preset", "veryfast", "-crf", "23", "-maxrate", rate,
             "-bufsize", rate, "-profile:v", "high", "-level", "4.1", "-b:a", "128k"]
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(video), "-map_metadata", "-1", *v, "-pix_fmt", "yuv420p",
                    "-color_range", "tv", "-r", "30", "-c:a", "aac", "-ar", "48000", "-ac", "2", "-movflags", "+faststart",
                    str(out)], check=True)
    print(f"IG: hasil konversi {out.stat().st_size / 1e6:.1f} MB")
    return out


def post_instagram(video: Path, caption: str):
    ig, token = env("IG_USER_ID"), env("FB_PAGE_TOKEN")
    # Instagram's upload server rejects long 1080p files (ProcessingFailedError); 720p uploads fine.
    for rate in ("2M", "540p"):
        clip = ig_ready(video, rate)
        data = {"media_type": "REELS", "upload_type": "resumable", "caption": caption, "share_to_feed": "true",
                "thumb_offset": "300", "is_ai_generated": "true", "access_token": token}  # Meta "AI info" label
        r = requests.post(f"{GRAPH}/{ig}/media", timeout=120, data=data)
        if not r.ok and "is_ai_generated" in r.text:
            print("Instagram menolak label AI, diposting tanpa label:", r.text[:200])
            data.pop("is_ai_generated")
            r = requests.post(f"{GRAPH}/{ig}/media", timeout=120, data=data)
        c = _check(r, "Instagram container")
        cid = c["id"]
        try:
            _upload_bytes(c.get("uri") or f"{RUPLOAD}/ig-api-upload/v24.0/{cid}", token, clip.read_bytes())
            break
        except Exception as e:  # noqa: BLE001
            print(f"IG: upload {rate} gagal: {e}")
            if rate == "540p":
                # Instagram's upload server sometimes refuses longer videos (ProcessingFailedError):
                # let Instagram fetch the same video from the Facebook reel instead
                src = _fb_source(token)
                if not src:
                    raise
                print("IG: coba lewat video Facebook (video_url)")
                data.pop("upload_type", None)
                data["video_url"] = src
                r = requests.post(f"{GRAPH}/{ig}/media", timeout=120, data=data)
                if not r.ok and "is_ai_generated" in r.text:
                    data.pop("is_ai_generated")
                    r = requests.post(f"{GRAPH}/{ig}/media", timeout=120, data=data)
                cid = _check(r, "Instagram container (video_url)")["id"]
    for _ in range(60):  # wait up to ~10 minutes for Instagram to process
        s = _check(requests.get(f"{GRAPH}/{cid}", timeout=60,
                                params={"fields": "status_code,status", "access_token": token}), "Instagram status")
        if s.get("status_code") == "FINISHED":
            break
        if s.get("status_code") in ("ERROR", "EXPIRED"):
            raise RuntimeError(f"Instagram menolak video: {s}")
        time.sleep(10)
    else:
        raise RuntimeError("Instagram terlalu lama memproses video.")
    p = _check(requests.post(f"{GRAPH}/{ig}/media_publish", timeout=120,
                             data={"creation_id": cid, "access_token": token}), "Instagram publish")
    link = requests.get(f"{GRAPH}/{p['id']}", timeout=60,
                        params={"fields": "permalink", "access_token": token}).json().get("permalink")
    return link or "(terposting)"


# ------------------------------------------------------------------ YouTube Shorts
def set_youtube_thumb(tok, video_id, thumb, tries=3):
    """Returns None on success, else a short reason. Right after upload YouTube sometimes answers 403, so retry."""
    t = None
    for i in range(tries):
        t = requests.post(f"https://www.googleapis.com/upload/youtube/v3/thumbnails/set?videoId={video_id}",
                          data=thumb.read_bytes(), timeout=120,
                          headers={"Authorization": f"Bearer {tok}", "Content-Type": "image/jpeg"})
        if t.status_code == 200:
            return None
        print("thumbnail error:", t.status_code, t.text[:300])
        time.sleep(60 * (i + 1))
    try:
        return t.json()["error"]["errors"][0].get("reason") or str(t.status_code)
    except Exception:  # noqa: BLE001
        return str(t.status_code)


def youtube_token():
    return _check(requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
        "client_id": env("YT_CLIENT_ID"), "client_secret": env("YT_CLIENT_SECRET"),
        "refresh_token": env("YT_REFRESH_TOKEN"), "grant_type": "refresh_token",
    }), "YouTube login")["access_token"]

def youtube_enabled():
    import os
    return bool(os.environ.get("YT_REFRESH_TOKEN"))


def post_youtube(video: Path, caption: str, title: str):
    tok = _check(requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
        "client_id": env("YT_CLIENT_ID"), "client_secret": env("YT_CLIENT_SECRET"),
        "refresh_token": env("YT_REFRESH_TOKEN"), "grant_type": "refresh_token",
    }), "YouTube login")["access_token"]
    title = (title[:90] + " #Shorts").replace("<", "").replace(">", "")
    meta = {
        "snippet": {"title": title, "description": caption.replace("<", "").replace(">", ""),
                    "categoryId": "27", "defaultLanguage": "id", "defaultAudioLanguage": "id"},
        "status": {"privacyStatus": "public", "selfDeclaredMadeForKids": False, "containsSyntheticMedia": True},
    }
    init = requests.post(
        "https://www.googleapis.com/upload/youtube/v3/videos?uploadType=resumable&part=snippet,status",
        json=meta, timeout=60,
        headers={"Authorization": f"Bearer {tok}", "X-Upload-Content-Type": "video/mp4"},
    )
    if init.status_code != 200 or "Location" not in init.headers:
        raise RuntimeError(f"YouTube mulai upload gagal: {init.status_code} {init.text[:400]}")
    up = requests.put(init.headers["Location"], data=video.read_bytes(), timeout=900,
                      headers={"Authorization": f"Bearer {tok}", "Content-Type": "video/mp4"})
    body = _check(up, "YouTube upload")
    status = body.get("status", {}).get("privacyStatus")
    thumb = video.parent / "thumb.jpg"
    thumb_note = ""
    if thumb.exists():
        err = set_youtube_thumb(tok, body["id"], thumb)
        if err:
            thumb_note = f" (thumbnail otomatis gagal: {err}; video tetap tayang)"
    note = "" if status == "public" else " (masih PRIVATE: ubah ke Publik di YouTube Studio sampai audit API disetujui)"
    return f"https://youtube.com/shorts/{body['id']}{note}{thumb_note}"


# ------------------------------------------------------------------ main
def set_status(history, vid, status):
    for h in history:
        if h["id"] == vid:
            h["status"] = status
            return
    history.append({"id": vid, "judul": "", "tema": "", "status": status})


def sosmed(platform):
    """Links to our other accounts (config "sosmed"), leaving out the platform we post on.
    Full links where they are clickable (YouTube, Facebook), @handles elsewhere."""
    akun = {k: v for k, v in (load_config().get("sosmed") or {}).items() if k != platform}
    if not akun:
        return ""
    if platform in ("youtube", "facebook"):
        return "\n\nIkuti Tau Dikit juga di:\n" + "\n".join(f"{v['emoji']} {v['nama']}: {v['link']}" for v in akun.values())
    return "\n\nCek juga: " + " · ".join(f"{v['nama']} {v['handle']}" for v in akun.values())


def post_facebook_photo(image: Path, caption: str, delay_hours=3):
    """Photo post on the Page, scheduled a few hours after the video (falls back to posting now)."""
    page, token = env("FB_PAGE_ID"), env("FB_PAGE_TOKEN")
    when = int(time.time() + delay_hours * 3600)
    data = {"message": caption, "access_token": token, "published": "false", "scheduled_publish_time": str(when)}
    r = requests.post(f"{GRAPH}/{page}/photos", data=data, timeout=180,
                      files={"source": (image.name, image.read_bytes(), "image/jpeg")})
    if r.status_code == 200:
        jam = time.strftime("%H:%M", time.gmtime(when + 7 * 3600))
        return f"dijadwalkan tayang jam {jam} WIB"
    print("jadwal foto FB gagal, posting sekarang:", r.status_code, r.text[:300])
    r = requests.post(f"{GRAPH}/{page}/photos", data={"message": caption, "access_token": token}, timeout=180,
                      files={"source": (image.name, image.read_bytes(), "image/jpeg")})
    _check(r, "Foto Facebook")
    return "diposting sekarang"


def cap(meta, platform):
    """Per-platform caption from the SEO step (else the standard caption) + links to our other accounts."""
    from .seo import MAKS_TAG, _batasi_tag

    platform = platform.lower()
    teks = (meta.get("captions") or {}).get(platform) or meta["caption"]
    return _batasi_tag(teks, [], MAKS_TAG.get(platform, 8)) + sosmed(platform)  # Instagram: max 5 hashtags


def post_all(vid, history, only=None):
    video, meta = fetch_video(vid, ROOT / "out" / "publish" / vid)
    hasil = []
    targets = [("Facebook", post_facebook), ("Instagram", post_instagram)]
    if youtube_enabled():
        targets.append(("YouTube", lambda v, c: post_youtube(v, c, meta.get("judul_youtube") or meta["judul"])))
    if only:
        targets = [t for t in targets if t[0].lower() == only.lower()]
    for name, fn in targets:
        try:
            hasil.append(f"✅ {name}: {fn(video, cap(meta, name))}")
        except Exception as e:  # noqa: BLE001
            hasil.append(f"⚠️ {name} gagal: {e}")
    foto = meta.get("foto_fb") or {}
    img = video.parent / str(foto.get("file") or "fakta.jpg")
    if foto and img.exists() and any(h.startswith("✅ Facebook") for h in hasil):
        try:  # never blocks the video posts
            hasil.append(f"🖼️ Foto fakta Facebook: {post_facebook_photo(img, foto['caption'] + sosmed('facebook'))}")
        except Exception as e:  # noqa: BLE001
            hasil.append(f"ℹ️ Foto fakta Facebook tidak terposting: {e}")
    print("\n".join(hasil))  # also visible in the GitHub log
    ok = any(h.startswith("✅") for h in hasil)
    set_status(history, vid, "terposting" if ok else "gagal")
    tg_say(
        f"📤 Hasil posting \"{meta['judul']}\":\n" + "\n".join(hasil) +
        "\n\n📱 TikTok: simpan video di atas, lalu upload di aplikasi TikTok dengan caption:\n\n"
        f"{cap(meta, 'tiktok')}\n\n(Nyalakan label \"Konten buatan AI\" di pengaturan postingan TikTok.)"
    )
    return ok


def youtube_only(vid):
    """Manual run: upload an already-made video to YouTube only."""
    video, meta = fetch_video(vid, ROOT / "out" / "publish" / vid)
    try:
        msg = f"✅ YouTube: {post_youtube(video, cap(meta, 'youtube'), meta.get('judul_youtube') or meta['judul'])}"
    except Exception as e:  # noqa: BLE001
        msg = f"⚠️ YouTube gagal: {e}"
    print(msg)
    tg_say(f"📤 \"{meta['judul']}\"\n{msg}")


def handle(action, vid, history, done):
    """One button press: ok / no / redo for video `vid`."""
    if done.get(vid) in ("terposting", "ditolak"):
        return  # repeated button presses: ignore quietly
    if action == "no":
        set_status(history, vid, "ditolak")
        done[vid] = "ditolak"
        tg_say(f"❌ Video {vid} ditolak, tidak diposting.")
    elif action == "redo":
        set_status(history, vid, "ditolak")
        done[vid] = "ditolak"
        rerun_generate()
        tg_say("🔁 Oke, sedang membuat video lain. Tunggu sekitar 5–10 menit.")
    elif action == "ok":
        if jadwalkan(vid, history):
            done[vid] = "terjadwal"
            return
        ok = post_all(vid, history)
        done[vid] = "terposting" if ok else "gagal"
    elif action == "skrg":  # "Posting sekarang" on a scheduled planned video
        ok = post_all(vid, history)
        done[vid] = "terposting" if ok else "gagal"


def jadwalkan(vid, history):
    """✅ on a planned video (data/rencana.json) before its posting time: wait for that time instead of posting now.
    posting-terjadwal.yml posts it; the "Posting sekarang" button (skrg:<id>) posts at once. True when scheduled."""
    from . import rencana

    h = next((x for x in history if x.get("id") == vid), None)
    rv = rencana.cocokkan(h) if h else None
    if not rv:
        return False
    waktu = rencana.waktu_tayang(rv)
    if waktu <= dt.datetime.now(rencana.WIB) + dt.timedelta(minutes=10):
        return False
    set_status(history, vid, "terjadwal")
    h["jadwal"] = waktu.isoformat()
    # a waiting job posts it at the slot (GitHub's schedule alone missed the 06.30 slot on 23 Des)
    r = gh("POST", "/actions/workflows/tunggu-posting.yml/dispatches",
           json={"ref": "main", "inputs": {"video_id": vid, "jadwal": waktu.isoformat()}})
    print("tunggu-posting:", r.status_code)
    tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"),
       text=(f"🕔 \"{h.get('judul')}\" dijadwalkan tayang {rencana.label_waktu(rv)} sesuai rencana "
             "(Facebook, Instagram, YouTube; pesan caption TikTok menyusul saat itu). "
             "Biasanya terposting 2-3 menit setelah jam itu. Mau tayang sekarang? Tekan tombol di bawah."),
       reply_markup={"inline_keyboard": [[{"text": "▶️ Posting sekarang", "callback_data": f"skrg:{vid}"}]]})
    return True


def posting_terjadwal():
    """Run by posting-terjadwal.yml (light job, own concurrency group): for every scheduled video whose time has
    come, start the normal posting run (publish.yml, action skrg) so it queues behind renders in the "pipeline" group.
    A repeated start is harmless: publish skips a video that is already posted. Returns the ids started."""
    history = load_json(DATA / "history.json", [])
    now = dt.datetime.now(dt.timezone.utc)
    jatuh = [h["id"] for h in history if h.get("status") == "terjadwal" and h.get("jadwal")
             and dt.datetime.fromisoformat(h["jadwal"]) <= now]
    for vid in jatuh:
        r = gh("POST", "/actions/workflows/publish.yml/dispatches",
               json={"ref": "main", "inputs": {"action": "skrg", "video_id": vid}})
        print(vid, r.status_code)
    return jatuh


def main():
    import os
    if os.environ.get("YT_THUMB"):  # "<video id>:<youtube id>": set the thumbnail again
        vid, yid = os.environ["YT_THUMB"].strip().split(":", 1)
        video, _ = fetch_video(vid, ROOT / "out" / "publish" / vid)
        err = set_youtube_thumb(youtube_token(), yid, video.parent / "thumb.jpg")
        tg_say(f"🖼️ Thumbnail YouTube {yid}: " + ("berhasil dipasang ✅" if not err else f"masih gagal ({err})"))
        print("thumbnail:", err or "OK")
        return
    if os.environ.get("YOUTUBE_ONLY_ID"):
        return youtube_only(os.environ["YOUTUBE_ONLY_ID"].strip())
    if os.environ.get("TERJADWAL"):
        print("diposting:", posting_terjadwal() or "tidak ada")
        return
    history = load_json(DATA / "history.json", [])
    done = {h["id"]: h.get("status") for h in history}
    if os.environ.get("PUBLISH_ID"):  # manual run: post this video now, no button needed
        post_all(os.environ["PUBLISH_ID"].strip(), history, os.environ.get("ONLY_PLATFORM", "").strip() or None)
        return save_json(DATA / "history.json", history)
    if os.environ.get("ACTION") and os.environ.get("VIDEO_ID"):  # sent by the Cloudflare worker
        try:
            handle(os.environ["ACTION"].strip(), os.environ["VIDEO_ID"].strip(), history, done)
        except Exception as e:  # noqa: BLE001
            tg_say(f"⚠️ Ada masalah untuk video {os.environ['VIDEO_ID']}: {e}")
        return save_json(DATA / "history.json", history)

    # Fallback without the worker: read button presses by polling Telegram.
    chat = str(env("TELEGRAM_CHAT_ID"))
    try:
        updates = tg("getUpdates", timeout=0, allowed_updates=["callback_query"])
    except RuntimeError as e:
        print("Polling dilewati (tombol sudah ditangani Cloudflare worker):", e)
        return
    if not updates:
        print("Tidak ada tombol yang ditekan.")
        return
    for u in updates:
        cq = u.get("callback_query")
        if not cq or str(cq["message"]["chat"]["id"]) != chat:
            continue
        action, _, vid = cq.get("data", "").partition(":")
        for method, params in (("answerCallbackQuery", {"callback_query_id": cq["id"], "text": "Diproses…"}),
                               ("editMessageReplyMarkup", {"chat_id": chat, "message_id": cq["message"]["message_id"],
                                                           "reply_markup": {"inline_keyboard": []}})):
            try:
                tg(method, **params)
            except Exception:  # noqa: BLE001  (old presses expire; ignore)
                pass
        try:
            handle(action, vid, history, done)
        except Exception as e:  # noqa: BLE001
            tg_say(f"⚠️ Ada masalah untuk video {vid}: {e}")

    # confirm handled updates so they are not processed again
    tg("getUpdates", offset=updates[-1]["update_id"] + 1, timeout=0)
    save_json(DATA / "history.json", history)


if __name__ == "__main__":
    main()
