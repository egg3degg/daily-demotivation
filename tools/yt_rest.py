"""Read-only YouTube helpers over plain REST (requests only, no google client libs).

Uses the same YT_CLIENT_ID / YT_CLIENT_SECRET / YT_REFRESH_TOKEN as the uploader.
Never prints tokens."""
from __future__ import annotations

import os
import requests

CHANNEL = os.environ.get("YT_EXPECTED_CHANNEL_ID", "UCZoeHFfTtc_xcLTl-ljNfXQ")
API = "https://www.googleapis.com/youtube/v3"
_TOKEN: str | None = None


def have_creds() -> bool:
    return all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))


def token() -> str:
    global _TOKEN
    if _TOKEN:
        return _TOKEN
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"], "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"], "grant_type": "refresh_token"}, timeout=30)
    if r.status_code >= 400:
        raise RuntimeError(f"YouTube token refresh failed ({r.status_code}): {r.text[:200]}")
    j = r.json()
    _TOKEN = j["access_token"]
    return _TOKEN


def get(path: str, params: dict, base: str = API) -> dict:
    r = requests.get(f"{base}/{path}", params=params, headers={"Authorization": f"Bearer {token()}"}, timeout=30)
    if r.status_code >= 400:
        raise RuntimeError(f"YouTube {path} failed ({r.status_code}): {r.text[:300]}")
    return r.json()


def uploads(limit: int = 50) -> list[dict]:
    """Recent uploads: [{id, title, published}] newest first."""
    out, page = [], None
    while len(out) < limit:
        p = {"part": "snippet,contentDetails", "playlistId": "UU" + CHANNEL[2:], "maxResults": 50}
        if page:
            p["pageToken"] = page
        j = get("playlistItems", p)
        for it in j.get("items") or []:
            sn = it.get("snippet") or {}
            out.append({"id": (it.get("contentDetails") or {}).get("videoId"), "title": sn.get("title") or "",
                        "published": (it.get("contentDetails") or {}).get("videoPublishedAt") or sn.get("publishedAt")})
        page = j.get("nextPageToken")
        if not page:
            break
    return out[:limit]


def video_stats(ids: list[str]) -> dict:
    out = {}
    for i in range(0, len(ids), 50):
        j = get("videos", {"part": "statistics,contentDetails,snippet,status", "id": ",".join(ids[i:i + 50])})
        for v in j.get("items") or []:
            st = v.get("statistics") or {}
            out[v["id"]] = {"views": int(st.get("viewCount", 0)), "likes": int(st.get("likeCount", 0)) if "likeCount" in st else None,
                            "comments": int(st.get("commentCount", 0)) if "commentCount" in st else None,
                            "title": (v.get("snippet") or {}).get("title"),
                            "published": (v.get("snippet") or {}).get("publishedAt"),
                            "privacy": (v.get("status") or {}).get("privacyStatus")}
    return out


def channel_stats() -> dict:
    j = get("channels", {"part": "statistics", "id": CHANNEL})
    st = ((j.get("items") or [{}])[0]).get("statistics") or {}
    return {"subscribers": int(st["subscriberCount"]) if "subscriberCount" in st else None,
            "views": int(st.get("viewCount", 0)), "videos": int(st.get("videoCount", 0))}


def analytics_avg_view(start: str, end: str) -> tuple[dict, str | None]:
    """Per-video averageViewDuration via YouTube Analytics. Needs yt-analytics.readonly scope;
    returns ({}, reason) when the token lacks it."""
    try:
        j = get("reports", {"ids": "channel==MINE", "startDate": start, "endDate": end,
                            "metrics": "views,averageViewDuration,averageViewPercentage",
                            "dimensions": "video", "sort": "-views", "maxResults": 200},
                base="https://youtubeanalytics.googleapis.com/v2")
    except Exception as e:
        return {}, str(e)[:200]
    out = {}
    for row in j.get("rows") or []:
        out[row[0]] = {"an_views": row[1], "avg_view_s": row[2], "avg_view_pct": row[3]}
    return out, None
