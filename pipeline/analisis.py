"""Weekly content analyst: read Tau Dikit's own statistics, let Gemini summarise what works, save data/pola.json.

Sources (each optional, a failing source is skipped):
- YouTube Data API: views/likes/comments/duration of every public Short. Needs YT_API_KEY (free key from Google Cloud,
  same project as the upload app), or a YT_REFRESH_TOKEN that also has the youtube.readonly scope.
- YouTube Analytics API: average view % and duration per video. Only when YT_REFRESH_TOKEN also has the
  yt-analytics.readonly scope; otherwise skipped.
- Instagram Graph API: likes/comments of recent posts with the existing FB_PAGE_TOKEN + IG_USER_ID; views/reach only
  when the token has instagram_manage_insights.
TikTok has no free API for this, so it is not read here.

data/pola.json is read by pipeline/ide.py, so /ide (and the morning ideas) follow the latest pattern.
If no source returns data, the old pola.json is kept.
"""
import datetime as dt
import json
import os
import re

import requests

from .common import DATA, env, gemini_json, load_config, load_json, save_json, tg

WIB = dt.timezone(dt.timedelta(hours=7))
YT = "https://www.googleapis.com/youtube/v3"
YTA = "https://youtubeanalytics.googleapis.com/v2/reports"
GRAPH = "https://graph.facebook.com/v24.0"


def _detik(iso):
    """ISO 8601 duration (PT1M18S) -> seconds."""
    m = re.fullmatch(r"P(?:\d+D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    return (int(m[1] or 0) * 3600 + int(m[2] or 0) * 60 + int(m[3] or 0)) if m else None


def yt_token(log=print):
    if not os.environ.get("YT_REFRESH_TOKEN"):
        return None
    r = requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
        "client_id": env("YT_CLIENT_ID"), "client_secret": env("YT_CLIENT_SECRET"),
        "refresh_token": env("YT_REFRESH_TOKEN"), "grant_type": "refresh_token"})
    if not r.ok:
        log(f"YouTube token gagal: {r.status_code} {r.text[:200]}")
        return None
    return r.json()["access_token"]


def _yt_get(path, params, token, key):
    """GET the Data API with the API key if there is one, else with the OAuth token."""
    if key:
        return requests.get(f"{YT}/{path}", params={**params, "key": key}, timeout=60)
    return requests.get(f"{YT}/{path}", params=params, headers={"Authorization": f"Bearer {token}"}, timeout=60)


def youtube(token, log=print):
    key = env("YT_API_KEY", required=False)
    if not key and not token:
        log("YouTube dilewati: YT_API_KEY belum diisi")
        return []
    handle = (load_config().get("sosmed", {}).get("youtube", {}).get("handle") or "").lstrip("@")
    r = _yt_get("channels", {"part": "contentDetails", "forHandle": handle}, token, key)
    if not r.ok or not r.json().get("items"):
        log(f"YouTube channel tidak terbaca ({r.status_code}): {r.text[:200]}"
            + ("" if key else " (refresh token belum punya izin youtube.readonly; isi YT_API_KEY)"))
        return []
    uploads = r.json()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    ids, page = [], None
    while len(ids) < 100:
        r = _yt_get("playlistItems", {"part": "contentDetails", "playlistId": uploads, "maxResults": 50,
                                      **({"pageToken": page} if page else {})}, token, key)
        if not r.ok:
            log(f"YouTube daftar video gagal ({r.status_code})")
            break
        ids += [i["contentDetails"]["videoId"] for i in r.json().get("items", [])]
        page = r.json().get("nextPageToken")
        if not page:
            break
    now = dt.datetime.now(dt.timezone.utc)
    out = {}
    for i in range(0, len(ids), 50):
        r = _yt_get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(ids[i:i + 50])}, token, key)
        for v in r.json().get("items", []) if r.ok else []:
            s, terbit = v.get("statistics", {}), v["snippet"]["publishedAt"]
            out[v["id"]] = {
                "judul": v["snippet"]["title"],
                "umur_hari": (now - dt.datetime.fromisoformat(terbit.replace("Z", "+00:00"))).days,
                "durasi_detik": _detik(v["contentDetails"].get("duration")),
                "views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                "komentar": int(s.get("commentCount", 0)),
            }
    if token and out:  # retention, only if the refresh token has yt-analytics.readonly
        akhir = dt.date.today()
        r = requests.get(YTA, timeout=60, headers={"Authorization": f"Bearer {token}"}, params={
            "ids": "channel==MINE", "startDate": (akhir - dt.timedelta(days=365)).isoformat(),
            "endDate": akhir.isoformat(), "dimensions": "video", "sort": "-views", "maxResults": 200,
            "metrics": "views,averageViewDuration,averageViewPercentage,shares,subscribersGained"})
        if r.ok:
            cols = [c["name"] for c in r.json().get("columnHeaders", [])]
            for row in r.json().get("rows", []):
                d = dict(zip(cols, row))
                if d["video"] in out:
                    out[d["video"]].update({"rata_detik_ditonton": round(d["averageViewDuration"]),
                                            "rata_persen_ditonton": round(d["averageViewPercentage"], 1),
                                            "share": d["shares"], "subscriber_baru": d["subscribersGained"]})
        else:
            log(f"YouTube Analytics dilewati ({r.status_code}): refresh token belum punya izin yt-analytics.readonly")
    log(f"YouTube: {len(out)} video")
    return sorted(out.values(), key=lambda v: -v["views"])


def instagram(log=print):
    ig, token = os.environ.get("IG_USER_ID"), os.environ.get("FB_PAGE_TOKEN")
    if not ig or not token:
        log("Instagram dilewati: IG_USER_ID/FB_PAGE_TOKEN kosong")
        return []
    r = requests.get(f"{GRAPH}/{ig.strip()}/media", timeout=60, params={
        "fields": "id,caption,timestamp,like_count,comments_count,media_product_type", "limit": 30,
        "access_token": token.strip()})
    if not r.ok:
        log(f"Instagram gagal ({r.status_code}): {r.text[:200]}")
        return []
    out, insight_ok = [], True
    for m in r.json().get("data", []):
        d = {"judul": (m.get("caption") or "").split("\n")[0][:100], "tanggal": m.get("timestamp", "")[:10],
             "jenis": m.get("media_product_type"), "likes": m.get("like_count"), "komentar": m.get("comments_count")}
        if insight_ok:
            q = requests.get(f"{GRAPH}/{m['id']}/insights", timeout=60, params={
                "metric": "views,reach,saved,shares", "access_token": token.strip()})
            if q.ok:
                d.update({x["name"]: (x.get("values") or [{}])[0].get("value") for x in q.json().get("data", [])})
            else:  # missing instagram_manage_insights: don't try again for every post
                insight_ok = False
                log(f"Instagram insights dilewati ({q.status_code}): token belum punya izin instagram_manage_insights")
        out.append(d)
    log(f"Instagram: {len(out)} postingan")
    return out


PROMPT = """Kamu analis konten untuk akun video pendek edukasi "Tau Dikit" (fakta unik, sejarah, sains; penonton
Indonesia; video ~75 detik (14-15 Desember 2026 sempat ~55 detik), diposting ke YouTube Shorts, Instagram Reels, TikTok). Hari ini {tanggal}.

STATISTIK YOUTUBE SHORTS (semua video publik, umur_hari = sejak terbit; rata_persen_ditonton = retensi bila ada):
{youtube}

STATISTIK INSTAGRAM (postingan terbaru; views/reach hanya bila tersedia):
{instagram}

POLA MINGGU LALU (boleh dipertahankan bila data baru tidak membantahnya; data baru selalu menang):
{lama}

Tugas: temukan pola TOPIK dan SUDUT yang membuat video ramai vs sepi, supaya pemilih ide berikutnya bisa
memakainya. Bandingkan video dengan umur yang mirip (video berumur < 2 hari belum adil dinilai). Bila ada data
retensi, perhatikan juga: video yang ditonton lebih lama biasanya diberi penonton lebih banyak oleh algoritme.
Jangan mengarang angka; sebut hanya yang ada di data. Kalau datanya terlalu sedikit untuk yakin, katakan.

Balas HANYA JSON:
{{"ringkasan": "2-3 kalimat untuk pemilik akun, bahasa santai",
  "laku": ["pola topik/sudut yang ramai, dengan 1-2 judul contoh"],
  "kurang": ["pola topik/sudut yang sepi, dengan 1-2 judul contoh"],
  "retensi": "1 kalimat soal berapa lama video ditonton, atau kosong bila tidak ada data",
  "arahan_ide": ["3-6 aturan singkat dan tegas untuk memilih ide video berikutnya"],
  "contoh_laku": ["judul singkat"], "contoh_kurang": ["judul singkat"]}}"""


def analisis(log=print):
    token = yt_token(log)
    yt, ig = youtube(token, log), instagram(log)
    if not yt and not ig:
        raise RuntimeError("Tidak ada statistik yang terbaca (YouTube dan Instagram kosong)")
    lama = load_json(DATA / "pola.json", {})
    d = gemini_json(PROMPT.format(
        tanggal=dt.datetime.now(WIB).date().strftime("%d %B %Y"),
        youtube=json.dumps(yt, ensure_ascii=False) if yt else "(tidak tersedia)",
        instagram=json.dumps(ig, ensure_ascii=False) if ig else "(tidak tersedia)",
        lama=json.dumps({k: lama.get(k) for k in ("laku", "kurang", "arahan_ide")}, ensure_ascii=False)
        if lama else "(belum ada)"), temperature=0.3)
    if not d.get("arahan_ide"):
        raise RuntimeError(f"Gemini tidak memberi arahan ide: {str(d)[:300]}")
    sumber = ([f"YouTube {len(yt)} video"] if yt else []) + ([f"Instagram {len(ig)} postingan"] if ig else [])
    return {"tanggal": dt.datetime.now(WIB).date().isoformat(), "sumber": ", ".join(sumber), **d}


def kirim(p):
    def daftar(xs):
        return "\n".join(f"• {x}" for x in xs or []) or "• -"
    teks = (f"📊 Analisis mingguan Tau Dikit ({p['tanggal']})\nData: {p['sumber']}\n\n{p.get('ringkasan', '')}\n\n"
            f"✅ Yang ramai:\n{daftar(p.get('laku'))}\n\n⚠️ Yang sepi:\n{daftar(p.get('kurang'))}\n\n"
            + (f"⏱️ {p['retensi']}\n\n" if p.get("retensi") else "")
            + "Ide dari /ide mulai sekarang mengikuti pola ini.")
    tg("sendMessage", chat_id=env("TELEGRAM_CHAT_ID"), text=teks[:4000])


def main():
    p = analisis()
    save_json(DATA / "pola.json", p)
    print(json.dumps(p, ensure_ascii=False, indent=1))
    kirim(p)


if __name__ == "__main__":
    main()
