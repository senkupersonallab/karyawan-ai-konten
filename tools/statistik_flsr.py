"""Read-only FLSR statistics (Follow, Like, Share, Retention) for Tau Dikit videos.

Only GET requests (plus the OAuth token refresh). Nothing is posted, changed or committed.
The result is encrypted with tools/data/flsr_pub.pem and saved as hasil.enc / kunci.enc for a workflow artifact,
because the repository and its logs are public.
"""
import datetime as dt
import json
import os
import subprocess

import requests

YT = "https://www.googleapis.com/youtube/v3"
YTA = "https://youtubeanalytics.googleapis.com/v2/reports"
GRAPH = "https://graph.facebook.com/v24.0"
MULAI = "2026-12-14"
HARI_INI = dt.date.today().isoformat()
catatan = []


def log(s):
    catatan.append(s)
    print(s[:300])


def yt_token():
    r = requests.post("https://oauth2.googleapis.com/token", timeout=60, data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"})
    if not r.ok:
        log(f"token YouTube gagal {r.status_code}")
        return None
    log(f"izin token: {r.json().get('scope')}")
    return r.json()["access_token"]


def yta(token, **params):
    r = requests.get(YTA, timeout=60, headers={"Authorization": f"Bearer {token}"},
                     params={"ids": "channel==MINE", "startDate": MULAI, "endDate": HARI_INI, **params})
    if not r.ok:
        log(f"analytics {params.get('dimensions')} {params.get('filters', '')[:40]} gagal {r.status_code}: {r.text[:200]}")
        return []
    cols = [c["name"] for c in r.json().get("columnHeaders", [])]
    return [dict(zip(cols, row)) for row in r.json().get("rows", [])]


def youtube(ids, token):
    out = {}
    key = os.environ.get("YT_API_KEY")
    yt = [v["yt"] for v in ids.values() if v.get("yt")]
    for i in range(0, len(yt), 50):
        p = {"part": "statistics,contentDetails,snippet", "id": ",".join(yt[i:i + 50])}
        r = (requests.get(f"{YT}/videos", params={**p, "key": key}, timeout=60) if key else
             requests.get(f"{YT}/videos", params=p, headers={"Authorization": f"Bearer {token}"}, timeout=60))
        if not r.ok:
            log(f"videos.list gagal {r.status_code}")
            continue
        for v in r.json().get("items", []):
            s = v.get("statistics", {})
            out[v["id"]] = {"judul": v["snippet"]["title"], "terbit": v["snippet"]["publishedAt"],
                            "durasi": v["contentDetails"].get("duration"), "views_publik": int(s.get("viewCount", 0)),
                            "likes_publik": int(s.get("likeCount", 0)), "komentar_publik": int(s.get("commentCount", 0))}
    if not token:
        return out, {}
    for i in range(0, len(yt), 40):
        for d in yta(token, dimensions="video", filters="video==" + ",".join(yt[i:i + 40]), maxResults=200,
                     metrics="views,likes,dislikes,comments,shares,subscribersGained,subscribersLost,"
                             "averageViewDuration,averageViewPercentage"):
            out.setdefault(d["video"], {}).update({k: v for k, v in d.items() if k != "video"})
    for v in yt:
        kurva = yta(token, dimensions="elapsedVideoTimeRatio", filters=f"video=={v}",
                    metrics="audienceWatchRatio,relativeRetentionPerformance")
        if kurva:
            out.setdefault(v, {})["kurva"] = [[round(k["elapsedVideoTimeRatio"], 2), round(k["audienceWatchRatio"], 3),
                                               round(k["relativeRetentionPerformance"], 3)] for k in kurva]
        sumber = yta(token, dimensions="insightTrafficSourceType", filters=f"video=={v}", metrics="views")
        if sumber:
            out.setdefault(v, {})["sumber"] = {s["insightTrafficSourceType"]: s["views"] for s in sumber}
    harian = yta(token, dimensions="day", metrics="views,subscribersGained,subscribersLost,likes,shares", sort="day")
    return out, {"harian": harian}


def graph(path, **params):
    r = requests.get(f"{GRAPH}/{path}", timeout=60, params={**params, "access_token": os.environ["FB_PAGE_TOKEN"].strip()})
    try:
        j = r.json()
    except ValueError:
        j = {}
    if not r.ok:
        return None, f"{r.status_code} {json.dumps(j.get('error', {}).get('message', ''))[:150]}"
    return j, None


IG_METRIK = ["views", "reach", "likes", "comments", "shares", "saved", "total_interactions",
             "ig_reels_avg_watch_time", "ig_reels_video_view_total_time", "follows", "profile_visits"]


def instagram(ids):
    ig = os.environ["IG_USER_ID"].strip()
    akun, err = graph(ig, fields="followers_count,media_count,username")
    if err:
        log(f"IG akun: {err}")
    media, after = [], None
    while len(media) < 120:
        j, err = graph(f"{ig}/media", fields="id,shortcode,permalink,timestamp,like_count,comments_count,media_product_type",
                       limit=50, **({"after": after} if after else {}))
        if err:
            log(f"IG media: {err}")
            break
        media += j.get("data", [])
        after = j.get("paging", {}).get("cursors", {}).get("after")
        if not j.get("paging", {}).get("next"):
            break
    mau = {v["ig"] for v in ids.values() if v.get("ig")}
    out = {}
    for m in media:
        sc = m.get("shortcode") or (m.get("permalink") or "").rstrip("/").split("/")[-1]
        if sc not in mau:
            continue
        d = {"timestamp": m.get("timestamp"), "likes": m.get("like_count"), "komentar": m.get("comments_count")}
        for met in IG_METRIK:
            j, err = graph(f"{m['id']}/insights", metric=met)
            if err:
                d[f"gagal_{met}"] = err[:60]
            else:
                for x in j.get("data", []):
                    d[x["name"]] = (x.get("values") or [{}])[0].get("value", x.get("total_value", {}).get("value"))
        out[sc] = d
    harian = {}
    for met in ["follows_and_unfollows", "follower_count", "reach", "views"]:
        j, err = graph(f"{ig}/insights", metric=met, period="day", metric_type="total_value" if met != "follower_count" else None,
                       since=MULAI, until=HARI_INI)
        harian[met] = j.get("data") if j else err
    return out, {"akun": akun, "harian": harian}


FB_METRIK = ["blue_reels_play_count", "fb_reels_total_plays", "post_impressions_unique", "post_video_avg_time_watched",
             "post_video_followers", "post_video_social_actions", "post_video_view_time", "post_video_retention_graph"]


def facebook(ids):
    page = os.environ["FB_PAGE_ID"].strip()
    halaman, err = graph(page, fields="followers_count,fan_count")
    if err:
        log(f"FB halaman: {err}")
    out = {}
    for vid, v in ids.items():
        if not v.get("fb"):
            continue
        d = {}
        j, err = graph(v["fb"], fields="created_time,length,post_id,likes.summary(true).limit(0),comments.summary(true).limit(0)")
        if err:
            d["gagal_info"] = err[:80]
        else:
            d.update({"created_time": j.get("created_time"), "length": j.get("length"), "post_id": j.get("post_id"),
                      "likes": j.get("likes", {}).get("summary", {}).get("total_count"),
                      "komentar": j.get("comments", {}).get("summary", {}).get("total_count")})
        for met in FB_METRIK:
            j, err = graph(f"{v['fb']}/video_insights", metric=met)
            if err:
                d[f"gagal_{met}"] = err[:60]
            else:
                for x in j.get("data", []):
                    d[x["name"]] = (x.get("values") or [{}])[0].get("value")
        if d.get("post_id"):
            j, err = graph(d["post_id"], fields="shares")
            d["shares"] = (j or {}).get("shares", {}).get("count") if not err else f"gagal {err[:40]}"
        out[vid] = d
    return out, {"halaman": halaman}


def main():
    ids = json.load(open("tools/data/flsr_ids.json"))
    token = yt_token()
    hasil = {"dibaca": dt.datetime.now(dt.timezone.utc).isoformat(), "ids": ids}
    for nama, fn in [("youtube", lambda: youtube(ids, token)), ("instagram", lambda: instagram(ids)),
                     ("facebook", lambda: facebook(ids))]:
        try:
            hasil[nama], hasil[nama + "_akun"] = fn()
            log(f"{nama}: {len(hasil[nama])} video")
        except Exception as e:  # keep the other sources
            log(f"{nama} error: {type(e).__name__}")
    hasil["catatan"] = catatan
    json.dump(hasil, open("/tmp/hasil.json", "w"), ensure_ascii=False)
    kunci = os.urandom(32).hex()
    open("/tmp/k.txt", "w").write(kunci)
    subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-in", "/tmp/hasil.json", "-out", "hasil.enc",
                    "-pass", "file:/tmp/k.txt"], check=True)
    subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", "tools/data/flsr_pub.pem", "-in", "/tmp/k.txt",
                    "-out", "kunci.enc"], check=True)
    os.remove("/tmp/hasil.json")
    os.remove("/tmp/k.txt")


if __name__ == "__main__":
    main()
