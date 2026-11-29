#!/usr/bin/env python3
"""Fetch Instagram and Facebook per-post insights for posted queue items.

  python3 tools/meta_insights.py           # all posted items
  python3 tools/meta_insights.py --seq 1   # one item

Writes reach / plays (views) / likes / saves / shares into each item's
`insights` field in manual_queue/state.json, which `manual_queue.py stats` reads.
Secrets stay in secrets/ and are never printed.
"""
from __future__ import annotations

import argparse, json, re, sys, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
import requests
import meta_pub as M
from manual_queue import load_qstate, save_qstate, IST, FORMATS

SECRETS = ROOT / "secrets"

# Valid values from Graph v25 (plays is not a metric; use views). Mixed-type
# batches can 400, so fetch_insights drops rejected names and retries.
IG_METRICS = [
    "reach", "views", "likes", "comments", "shares", "saved",
    "total_interactions", "ig_reels_avg_watch_time", "ig_reels_video_view_total_time",
    "follows", "profile_visits", "total_views",
]
# Graph v25 dropped post_impressions*/post_engaged_users (they 400 or return
# nothing). Page-post metrics live on the "<page>_<post>" id; reel plays live
# on the video's /video_insights edge.
FB_METRICS = [
    "post_media_view", "post_total_media_view_unique", "post_video_views",
    "post_clicks", "post_reactions_by_type_total",
]
FB_VIDEO_METRICS = ["fb_reels_total_plays", "blue_reels_play_count", "post_video_avg_time_watched"]


def _redact(text: str) -> str:
    return re.sub(r"access_token=[^&\s\"']+", "access_token=REDACTED", text)


def load_secrets() -> dict:
    ids = json.loads((SECRETS / "meta_ids.json").read_text())
    tok = (SECRETS / "meta_page_token.txt").read_text().strip()
    return {"token": tok, "page_id": str(ids["page_id"]), "ig_user_id": str(ids["ig_user_id"])}


def _get(url, params, what):
    r = requests.get(url, params=params, timeout=45)
    if r.status_code >= 400:
        raise RuntimeError(_redact(f"{what} failed ({r.status_code}): {r.text[:400]}"))
    return r.json()


def fetch_insights(object_id: str, metrics: list[str], tok: str, what: str) -> dict:
    remaining = list(metrics)
    out = {}
    while remaining:
        try:
            j = _get(f"{M.G}/{object_id}/insights", {"metric": ",".join(remaining), "access_token": tok}, what)
        except RuntimeError as e:
            msg = str(e)
            dropped = False
            # If the API lists allowed values, keep only the intersection.
            if "must be one of the following values" in msg.lower():
                allowed = {x.strip().strip(".") for x in msg.split("values:")[-1].replace(".", ",").split(",") if x.strip()}
                new = [m for m in remaining if m in allowed]
                if new != remaining:
                    remaining = new
                    dropped = True
            if not dropped:
                for m in list(remaining):
                    if m in msg:
                        remaining.remove(m)
                        dropped = True
                        break
            if not dropped:
                if "not exist" in msg.lower() or "does not support" in msg.lower() or "invalid parameter" in msg.lower() or "(#100)" in msg:
                    return out
                raise
            if not remaining:
                return out
            continue
        for row in j.get("data") or []:
            name = row.get("name")
            values = row.get("values") or []
            val = values[-1]["value"] if values else None
            out[name] = val
        break
    return out


def summarise_ig(raw: dict) -> dict:
    plays = raw.get("views")
    if plays is None:
        plays = raw.get("plays")
    return {
        "reach": raw.get("reach"),
        "plays": plays,
        "likes": raw.get("likes"),
        "saves": raw.get("saved"),
        "shares": raw.get("shares"),
        "comments": raw.get("comments"),
        "raw": raw,
    }


def fb_post_id(fb_id: str, page_id: str, tok: str) -> tuple[str, bool]:
    """Return (page-post id, is_video) for a stored fb_id (video id or post id)."""
    if "_" in fb_id:
        return fb_id, False
    try:
        j = _get(f"{M.G}/{fb_id}", {"fields": "post_id", "access_token": tok}, f"FB video {fb_id}")
        if j.get("post_id"):
            return f"{page_id}_{j['post_id']}", True
    except RuntimeError:
        pass
    return f"{page_id}_{fb_id}", False


def fetch_fb(fb_id: str, page_id: str, tok: str) -> dict:
    pid, is_video = fb_post_id(fb_id, page_id, tok)
    raw = fetch_insights(pid, FB_METRICS, tok, f"FB insights {pid}")
    if is_video:
        for m in FB_VIDEO_METRICS:
            try:
                j = _get(f"{M.G}/{fb_id}/video_insights", {"metric": m, "access_token": tok}, f"FB video insights {fb_id}")
                for row in j.get("data") or []:
                    vals = row.get("values") or []
                    raw[row.get("name")] = vals[-1]["value"] if vals else None
            except RuntimeError:
                pass
    return raw


def _first(*vals):
    for v in vals:
        if v is not None:
            return v
    return None


def summarise_fb(raw: dict) -> dict:
    rx = raw.get("post_reactions_by_type_total")
    return {
        "reach": raw.get("post_total_media_view_unique"),
        "plays": _first(raw.get("fb_reels_total_plays"), raw.get("post_media_view"), raw.get("post_video_views")),
        "likes": sum(rx.values()) if isinstance(rx, dict) else None,
        "saves": None,
        "shares": None,
        "raw": raw,
    }


def run(only_seq: int | None) -> dict:
    sec = load_secrets()
    tok = sec["token"]
    qst = load_qstate()
    now = dt.datetime.now(IST).isoformat(timespec="seconds")
    report = []
    for it in qst["items"]:
        if it.get("status") != "posted":
            continue
        if only_seq is not None and it["seq"] != only_seq:
            continue
        ig_id, fb_id = it.get("ig_id"), it.get("fb_id")
        bundle = {"seq": it["seq"], "qid": it["qid"], "format": it.get("format"), "fetched_at": now}
        if ig_id:
            raw = fetch_insights(ig_id, IG_METRICS, tok, f"IG insights {ig_id}")
            bundle["ig"] = summarise_ig(raw)
        elif it.get("ig"):
            bundle["ig"] = {"error": "no ig_id stored; republish with meta_post.py or add --ig-id"}
        if fb_id:
            raw = fetch_fb(str(fb_id), sec["page_id"], tok)
            bundle["fb"] = summarise_fb(raw)
        elif it.get("fb"):
            bundle["fb"] = {"error": "no fb_id stored; republish with meta_post.py or add --fb-id"}
        it["insights"] = bundle
        report.append(bundle)
        print(f"{it['seq']:03d} {it.get('format')} {it['qid']}: {json.dumps({k: bundle[k] for k in bundle if k in ('ig','fb')}, default=str)}", flush=True)
    save_qstate(qst)
    return {"fetched_at": now, "n": len(report), "items": report}


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seq", help="only this queue seq")
    args = ap.parse_args()
    only = int(str(args.seq).lstrip("0") or "0") if args.seq else None
    try:
        result = run(only)
    except Exception as e:
        print("ERROR", _redact(str(e)), file=sys.stderr)
        return 1
    print(json.dumps({"fetched_at": result["fetched_at"], "n": result["n"], "items": result["items"]}, indent=2, default=str))
    return 0


if __name__ == "__main__":
    sys.exit(main())
