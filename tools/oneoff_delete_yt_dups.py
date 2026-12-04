#!/usr/bin/env python3
"""One-off: delete only the verified lower-view YouTube Shorts duplicates.

Refuses any id not in DELETE_ALLOWLIST. Confirms each video's title and channel
before calling videos.delete. Never prints tokens. Remove this script after use.
"""
from __future__ import annotations

import json, os, sys, requests

CHANNEL = "UCZoeHFfTtc_xcLTl-ljNfXQ"

# Highest-view copy in each set — never delete these.
KEEPERS = {
    "7w4KXgq7mZ0": "'Let's circle back' is corporate for 'let's never speak of this again'.",
    "tIQGfKmfg6A": "Chase your passion. Wear comfortable shoes. You won't catch it.",
    "U3CIL5mloC4": "Retirement is when you finally have time and your knees file a complaint.",
    "alS-Y1jI5l8": "Happiness is a choice. So is the free sample, but it's not the same.",
}

# Lower-view copies only. Title must start with the expected line.
DELETE_ALLOWLIST = {
    "cb3Tm3GAGF8": "'Let's circle back' is corporate for 'let's never speak of this again'.",
    "sKf-HttFe3c": "'Let's circle back' is corporate for 'let's never speak of this again'.",
    "OsMe6H0QTDg": "Chase your passion. Wear comfortable shoes. You won't catch it.",
    "HojACt1Zz_4": "Retirement is when you finally have time and your knees file a complaint.",
    "PLO1zrJR3zI": "Happiness is a choice. So is the free sample, but it's not the same.",
}


def redact(s: str) -> str:
    for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"):
        v = os.environ.get(k) or ""
        if v:
            s = s.replace(v, "REDACTED")
    return s


def token() -> str:
    r = requests.post("https://oauth2.googleapis.com/token", data={
        "client_id": os.environ["YT_CLIENT_ID"],
        "client_secret": os.environ["YT_CLIENT_SECRET"],
        "refresh_token": os.environ["YT_REFRESH_TOKEN"],
        "grant_type": "refresh_token",
    }, timeout=30)
    if r.status_code >= 400:
        raise SystemExit(f"token refresh failed ({r.status_code}): {redact(r.text)[:200]}")
    return r.json()["access_token"]


def scopes(access: str) -> str:
    r = requests.get("https://www.googleapis.com/oauth2/v3/tokeninfo",
                     params={"access_token": access}, timeout=30)
    if r.status_code >= 400:
        return f"tokeninfo failed ({r.status_code}): {redact(r.text)[:200]}"
    return r.json().get("scope") or ""


def main() -> int:
    if not all(os.environ.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")):
        print("missing YT credentials in env", file=sys.stderr)
        return 1
    access = token()
    sc = scopes(access)
    print("token scopes:", sc)
    headers = {"Authorization": f"Bearer {access}"}
    overlap = set(DELETE_ALLOWLIST) & set(KEEPERS)
    if overlap:
        print("FATAL: allowlist overlaps keepers", overlap, file=sys.stderr)
        return 2

    results = []
    for vid, line in DELETE_ALLOWLIST.items():
        if vid in KEEPERS:
            print(f"REFUSING {vid}: keeper")
            results.append({"id": vid, "status": "refused_keeper"})
            continue
        r = requests.get("https://www.googleapis.com/youtube/v3/videos",
                         params={"part": "snippet,status,statistics", "id": vid},
                         headers=headers, timeout=30)
        if r.status_code >= 400:
            print(f"GET {vid} failed ({r.status_code}): {redact(r.text)[:400]}")
            results.append({"id": vid, "status": f"get_{r.status_code}", "body": redact(r.text)[:400]})
            continue
        items = r.json().get("items") or []
        if not items:
            print(f"GET {vid}: not found (already gone?)")
            results.append({"id": vid, "status": "not_found"})
            continue
        sn = items[0].get("snippet") or {}
        title = sn.get("title") or ""
        ch = sn.get("channelId")
        views = (items[0].get("statistics") or {}).get("viewCount")
        print(f"GET {vid} ch={ch} views={views} title={title!r}")
        if ch != CHANNEL:
            print(f"REFUSING {vid}: wrong channel {ch}")
            results.append({"id": vid, "status": "wrong_channel", "channel": ch})
            continue
        if not title.startswith(line):
            print(f"REFUSING {vid}: title mismatch")
            results.append({"id": vid, "status": "title_mismatch", "title": title})
            continue
        d = requests.delete("https://www.googleapis.com/youtube/v3/videos",
                            params={"id": vid}, headers=headers, timeout=30)
        body = redact(d.text)[:500]
        print(f"DELETE {vid} -> {d.status_code} {body}")
        results.append({"id": vid, "status": d.status_code, "body": body, "views": views, "title": title})

    print("=== keepers still present? ===")
    ids = ",".join(KEEPERS)
    r = requests.get("https://www.googleapis.com/youtube/v3/videos",
                     params={"part": "snippet,statistics", "id": ids},
                     headers=headers, timeout=30)
    if r.status_code >= 400:
        print(f"keeper check failed ({r.status_code}): {redact(r.text)[:300]}")
    else:
        found = {v["id"]: v for v in (r.json().get("items") or [])}
        for kid, line in KEEPERS.items():
            v = found.get(kid)
            if not v:
                print(f"WARNING keeper missing: {kid}")
            else:
                st = v.get("statistics") or {}
                print(f"KEEPER {kid} views={st.get('viewCount')} title={(v.get('snippet') or {}).get('title')!r}")

    print("RESULTS", json.dumps(results))
    # non-zero if any delete was 403/4xx (except 404 not_found)
    bad = [x for x in results if x.get("status") not in (204, 200, "not_found") and x.get("status") != 204]
    # 204 no content is success for videos.delete
    failed = []
    for x in results:
        st = x.get("status")
        if st in (200, 204, "not_found"):
            continue
        failed.append(x)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
