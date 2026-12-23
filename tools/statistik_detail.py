"""One-off read-only dump of per-video stats (YouTube + retention curve, Instagram reels, Facebook reels).
Prints JSON to stdout. Changes nothing, sends nothing. Used once to compare 10-scene videos (Dec 2026)."""
import datetime as dt
import json
import os
import sys

import requests

from pipeline.analisis import YT, YTA, GRAPH, _detik, _yt_get, yt_token
from pipeline.common import load_config

SINCE = "2026-12-14"
out = {"catatan": []}


def log(m):
    out["catatan"].append(str(m)[:300])


def youtube():
    token = yt_token(log)
    key = os.environ.get("YT_API_KEY")
    handle = (load_config().get("sosmed", {}).get("youtube", {}).get("handle") or "").lstrip("@")
    r = _yt_get("channels", {"part": "contentDetails", "forHandle": handle}, token, key)
    up = r.json()["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    r = _yt_get("playlistItems", {"part": "contentDetails", "playlistId": up, "maxResults": 50}, token, key)
    ids = [i["contentDetails"]["videoId"] for i in r.json().get("items", [])]
    r = _yt_get("videos", {"part": "snippet,statistics,contentDetails", "id": ",".join(ids)}, token, key)
    vids = {}
    for v in r.json().get("items", []):
        s = v.get("statistics", {})
        vids[v["id"]] = {"judul": v["snippet"]["title"], "terbit": v["snippet"]["publishedAt"],
                         "durasi": _detik(v["contentDetails"].get("duration")),
                         "views": int(s.get("viewCount", 0)), "likes": int(s.get("likeCount", 0)),
                         "komentar": int(s.get("commentCount", 0))}
    if not token:
        log("YT token kosong")
        return vids
    H = {"Authorization": f"Bearer {token}"}
    akhir = (dt.date.today() + dt.timedelta(days=1)).isoformat()
    for metrics in ("views,engagedViews,averageViewDuration,averageViewPercentage,subscribersGained,shares,likes",
                    "views,averageViewDuration,averageViewPercentage,subscribersGained,shares,likes"):
        r = requests.get(YTA, headers=H, timeout=60, params={"ids": "channel==MINE", "startDate": "2026-01-01",
                         "endDate": akhir, "dimensions": "video", "sort": "-views", "maxResults": 200, "metrics": metrics})
        if r.ok:
            cols = [c["name"] for c in r.json()["columnHeaders"]]
            for row in r.json().get("rows", []):
                d = dict(zip(cols, row))
                if d["video"] in vids:
                    vids[d["video"]]["analytics"] = {k: v for k, v in d.items() if k != "video"}
            break
        log(f"YTA {metrics[:20]} {r.status_code} {r.text[:150]}")
    for vid, v in vids.items():
        if v["terbit"][:10] < SINCE:
            continue
        r = requests.get(YTA, headers=H, timeout=60, params={"ids": "channel==MINE", "startDate": "2026-01-01",
                         "endDate": akhir, "dimensions": "elapsedVideoTimeRatio", "filters": f"video=={vid}",
                         "metrics": "audienceWatchRatio,relativeRetentionPerformance"})
        if r.ok:
            v["retensi_kurva"] = [[round(a, 2), round(b, 3), round(c, 3)] for a, b, c in r.json().get("rows", [])]
        else:
            log(f"kurva {vid} {r.status_code} {r.text[:150]}")
        r = requests.get(YTA, headers=H, timeout=60, params={"ids": "channel==MINE", "startDate": "2026-12-01",
                         "endDate": akhir, "dimensions": "day", "filters": f"video=={vid}", "sort": "day",
                         "metrics": "views,averageViewPercentage"})
        if r.ok:
            v["per_hari"] = r.json().get("rows", [])
        for dim in ("insightTrafficSourceType",):
            r = requests.get(YTA, headers=H, timeout=60, params={"ids": "channel==MINE", "startDate": "2026-01-01",
                             "endDate": akhir, "dimensions": dim, "filters": f"video=={vid}", "metrics": "views"})
            if r.ok:
                v["sumber_trafik"] = r.json().get("rows", [])
    return vids


def instagram():
    ig, token = os.environ.get("IG_USER_ID", "").strip(), os.environ.get("FB_PAGE_TOKEN", "").strip()
    r = requests.get(f"{GRAPH}/{ig}/media", timeout=60, params={
        "fields": "id,caption,timestamp,like_count,comments_count,media_product_type", "limit": 40, "access_token": token})
    if not r.ok:
        log(f"IG media {r.status_code} {r.text[:150]}")
        return []
    hasil = []
    for m in r.json().get("data", []):
        if m.get("timestamp", "")[:10] < SINCE:
            continue
        d = {"judul": (m.get("caption") or "").split("\n")[0][:90], "waktu": m.get("timestamp"),
             "jenis": m.get("media_product_type"), "likes": m.get("like_count"), "komentar": m.get("comments_count")}
        for met in ("views", "reach", "saved", "shares", "total_interactions", "ig_reels_avg_watch_time",
                    "ig_reels_video_view_total_time"):
            q = requests.get(f"{GRAPH}/{m['id']}/insights", timeout=60, params={"metric": met, "access_token": token})
            if q.ok and q.json().get("data"):
                d[met] = (q.json()["data"][0].get("values") or [{}])[0].get("value")
        hasil.append(d)
    return hasil


def facebook():
    page, token = os.environ.get("FB_PAGE_ID", "").strip(), os.environ.get("FB_PAGE_TOKEN", "").strip()
    r = requests.get(f"{GRAPH}/{page}/video_reels", timeout=60, params={
        "fields": "id,description,created_time,length", "limit": 40, "access_token": token})
    if not r.ok:
        log(f"FB reels {r.status_code} {r.text[:150]}")
        return []
    hasil = []
    for v in r.json().get("data", []):
        if v.get("created_time", "")[:10] < SINCE:
            continue
        d = {"judul": (v.get("description") or "").split("\n")[0][:90], "waktu": v.get("created_time"),
             "durasi": v.get("length")}
        for met in ("blue_reels_play_count", "fb_reels_total_plays", "post_impressions_unique",
                    "post_video_avg_time_watched", "post_video_view_time", "post_video_followers",
                    "post_video_retention_graph"):
            q = requests.get(f"{GRAPH}/{v['id']}/video_insights", timeout=60, params={"metric": met, "access_token": token})
            if q.ok and q.json().get("data"):
                d[met] = (q.json()["data"][0].get("values") or [{}])[0].get("value")
        hasil.append(d)
    return hasil


for nama, f in (("youtube", youtube), ("instagram", instagram), ("facebook", facebook)):
    try:
        out[nama] = f()
    except Exception as e:  # keep going with the other platforms
        log(f"{nama} gagal: {type(e).__name__} {str(e)[:150]}")
json.dump(out, sys.stdout, ensure_ascii=False)
