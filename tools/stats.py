#!/usr/bin/env python3
"""Daily stats + review + kill rule (free, GitHub Actions, ~23:00 IST).

  python3 tools/stats.py               # pull, write plans/metrics/<date>.json + plans/review_latest.md, apply kill rule
  python3 tools/stats.py --no-apply    # same, but never edits config or dispatches (used by dry runs)

Instagram: per-media Graph insights (views=plays, reach, likes, saves, shares,
follows, profile visits, avg watch time) + account followers.
YouTube: per-Short views/likes/comments (Data API) + subscribers. Average view
duration needs the yt-analytics.readonly scope; if the token lacks it the gap
is recorded in the review and everything else still runs.
Kill rule (config/autopilot.json -> kill_rule): uses the 24h snapshots in
plans/experiment_log_2026-12.json (refreshed here via tools/experiment_pull.py).
After >= min_n posts of a still-reel variant, a non-control variant whose median
plays < plays_ratio x the still-reel median, or whose median avg watch <
min_avg_watch_s, is dropped: its slots switch to control_seconds in the config,
the decision is logged, and queue-refill.yml re-renders the queued slots.
"""
from __future__ import annotations

import argparse, json, os, re, statistics, sys, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))

import requests
import autopilot_config as apc
import captions as capmod
from manual_queue import load_qstate, IST

METRICS_DIR = ROOT / "plans" / "metrics"
REVIEW = ROOT / "plans" / "review_latest.md"
WD = ROOT / "state" / "watchdog.json"
G = "https://graph.facebook.com/v25.0"


def now_ist() -> dt.datetime:
    return dt.datetime.now(IST)


def med(xs):
    xs = [x for x in xs if isinstance(x, (int, float))]
    return round(statistics.median(xs), 2) if xs else None


def redact(s: str) -> str:
    return re.sub(r"access_token=[^&\s\"']+", "access_token=REDACTED", str(s))


def meta_creds():
    tok = (os.environ.get("META_PAGE_TOKEN") or "").strip()
    uid = (os.environ.get("IG_USER_ID") or "").strip()
    sec = ROOT / "secrets"
    if not tok and (sec / "meta_page_token.txt").exists():
        tok = (sec / "meta_page_token.txt").read_text().strip()
    if not uid and (sec / "meta_ids.json").exists():
        uid = str(json.loads((sec / "meta_ids.json").read_text())["ig_user_id"])
    return tok, uid


def _get(url, params, tries=3):
    last = None
    for i in range(tries):
        try:
            return requests.get(url, params=params, timeout=60)
        except requests.RequestException as e:
            last = e
            import time; time.sleep(5 * (i + 1))
    raise last


HIGHWATER = METRICS_DIR / "plays_highwater.json"
LATEST = METRICS_DIR / "latest.json"
IG_MEDIA_FIELDS = "id,caption,permalink,timestamp,media_type,media_product_type"
# Account-level insight names to try. Denied metrics are dropped and noted; they must not fail the job.
IG_ACCOUNT_METRICS = [
    "profile_views", "website_clicks", "accounts_engaged", "reach",
    "follower_count", "total_interactions",
]


def load_highwater() -> dict:
    """Per-post max-seen plays, seeded from every daily metrics file so a downward IG revision cannot shrink history."""
    hw: dict = {}
    if HIGHWATER.exists():
        try:
            hw = json.loads(HIGHWATER.read_text()) or {}
        except json.JSONDecodeError:
            hw = {}
    for p in sorted(METRICS_DIR.glob("20*.json")):
        try:
            posts = (json.loads(p.read_text()).get("instagram") or {}).get("posts") or []
        except (json.JSONDecodeError, OSError):
            continue
        for post in posts:
            ig_id = str(post.get("ig_id") or "")
            if not ig_id:
                continue
            rec = hw.get(ig_id) or {}
            for key in ("plays", "plays_raw", "plays_max"):
                val = post.get(key)
                if isinstance(val, (int, float)):
                    rec["plays_max"] = max(int(rec.get("plays_max") or 0), int(val))
            rec["line"] = post.get("line") or rec.get("line")
            rec["permalink"] = post.get("permalink") or rec.get("permalink")
            rec["timestamp"] = post.get("timestamp") or rec.get("timestamp")
            rec["qid"] = post.get("qid") or rec.get("qid")
            hw[ig_id] = rec
    return hw


def save_highwater(hw: dict) -> None:
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    HIGHWATER.write_text(json.dumps(hw, indent=1) + "\n")


def apply_highwater(posts: list[dict], hw: dict) -> dict:
    for p in posts:
        ig_id = str(p.get("ig_id") or "")
        if not ig_id:
            continue
        rec = hw.get(ig_id) or {}
        raw = p.get("plays")
        if isinstance(raw, (int, float)):
            rec["plays_max"] = max(int(rec.get("plays_max") or 0), int(raw))
        rec["line"] = p.get("line") or rec.get("line")
        rec["permalink"] = p.get("permalink") or rec.get("permalink")
        rec["timestamp"] = p.get("timestamp") or rec.get("timestamp")
        rec["qid"] = p.get("qid") or rec.get("qid")
        hw[ig_id] = rec
        p["plays_raw"] = raw
        p["plays_max"] = rec.get("plays_max")
    return hw


def carry_missing_posts(posts: list[dict], hw: dict, gaps: list[str]) -> list[dict]:
    """Keep previously seen posts that this fetch missed, so a short media page cannot shrink totals."""
    seen = {str(p.get("ig_id")) for p in posts if p.get("ig_id")}
    carried = 0
    for ig_id, rec in hw.items():
        if ig_id in seen:
            continue
        if not rec.get("permalink") and rec.get("plays_max") is None:
            continue
        posts.append({
            "ig_id": ig_id, "permalink": rec.get("permalink"), "timestamp": rec.get("timestamp"),
            "type": "carried", "line": rec.get("line") or "", "qid": rec.get("qid"),
            "plays": rec.get("plays_max"), "plays_raw": None, "plays_max": rec.get("plays_max"),
            "carried": True,
        })
        carried += 1
    if carried:
        gaps.append(f"Instagram media list missed {carried} previously seen post(s); totals include their max-seen plays")
    return posts


def fetch_all_ig_media(uid: str, tok: str, gaps: list[str]) -> list[dict]:
    """Page the IG user media edge until it is exhausted (no small page cap)."""
    media, seen = [], set()
    url = f"{G}/{uid}/media"
    params = {"fields": IG_MEDIA_FIELDS, "limit": 100, "access_token": tok}
    for _ in range(50):
        r = _get(url, params)
        if r.status_code >= 400:
            gaps.append(f"Instagram media list failed: {redact(r.text[:200])}")
            break
        j = r.json()
        batch = j.get("data") or []
        for m in batch:
            mid = str(m.get("id") or "")
            if mid and mid not in seen:
                seen.add(mid)
                media.append(m)
        paging = j.get("paging") or {}
        nxt = paging.get("next")
        after = (paging.get("cursors") or {}).get("after")
        if nxt:
            url, params = nxt, None
        elif after:
            url = f"{G}/{uid}/media"
            params = {"fields": IG_MEDIA_FIELDS, "limit": 100, "access_token": tok, "after": after}
        else:
            break
        if not batch:
            break
    return media


def pull_ig_account_insights(uid: str, tok: str, gaps: list[str]) -> dict:
    """Best-effort account-level profile visits / follows. A denied metric is noted, not a crash."""
    remaining = list(IG_ACCOUNT_METRICS)
    out: dict = {}
    denied: list[str] = []
    # Prefer the last 7 days of daily values; some metrics want metric_type=total_value.
    attempts = [
        lambda metrics: {"metric": ",".join(metrics), "period": "day", "access_token": tok},
        lambda metrics: {"metric": ",".join(metrics), "period": "day", "metric_type": "total_value", "access_token": tok},
    ]
    while remaining:
        progressed = False
        r = None
        for make in attempts:
            r = _get(f"{G}/{uid}/insights", make(remaining))
            if r.status_code < 400:
                break
        if r is None or r.status_code >= 400:
            body = r.text if r is not None else ""
            msg = redact(body[:240])
            # If Graph lists allowed values, keep only the intersection.
            # Do not treat names in that allow-list as "mentioned, so drop them".
            dropped = []
            low = body.lower()
            if "must be one of the following values" in low:
                allowed = {x.strip().strip(".") for x in body.split("values:")[-1].replace(".", ",").split(",") if x.strip()}
                # Graph allow-lists are short tokens; ignore prose.
                allowed = {x for x in allowed if re.match(r"^[a-z][a-z0-9_]+$", x)}
                if allowed:
                    dropped = [m for m in remaining if m not in allowed]
                    remaining = [m for m in remaining if m in allowed]
            if not dropped:
                # Fall back: drop one invalid metric that is not merely cited in the allow-list.
                for m in list(remaining):
                    if m in body and "must be one of the following values" not in low:
                        dropped = [m]; remaining.remove(m); break
            if not dropped or not remaining:
                denied.extend(dropped or remaining)
                if not out:
                    gaps.append("Instagram account-level insights not available "
                                f"(token or metric denied): {msg}")
                break
            denied.extend(dropped)
            progressed = True
            continue
        for row in (r.json().get("data") or []):
            name = row.get("name")
            values = row.get("values") or []
            total = row.get("total_value") or {}
            if isinstance(total, dict) and isinstance(total.get("value"), (int, float)):
                out[name] = int(total["value"])
            elif values:
                nums = [v.get("value") for v in values if isinstance(v.get("value"), (int, float))]
                out[name] = int(sum(nums))
                if nums:
                    out[f"{name}_latest"] = int(nums[-1])
            if name in remaining:
                remaining.remove(name)
                progressed = True
        if not progressed:
            break
    if denied and out:
        gaps.append("Instagram account-level insights: denied " + ", ".join(denied)
                    + "; recorded " + ", ".join(sorted(out)))
    elif not out and not any("account-level insights" in g for g in gaps):
        gaps.append("Instagram account-level profile visits/follows were not returned; per-post follows/visits are still shown when the media insights allow them")
    return out


def pull_ig(gaps: list[str]) -> dict:
    tok, uid = meta_creds()
    if not tok or not uid:
        gaps.append("Instagram: no Meta token/IG id in env or secrets/; IG metrics skipped")
        return {}
    import meta_insights as I
    acct = _get(f"{G}/{uid}", {"fields": "username,followers_count,media_count", "access_token": tok})
    if acct.status_code >= 400:
        gaps.append(f"Instagram account read failed: {redact(acct.text[:200])}")
        return {}
    acct = acct.json()
    media = fetch_all_ig_media(uid, tok, gaps)
    fetched = len(media)
    media_count = acct.get("media_count")
    if isinstance(media_count, int) and fetched < media_count:
        # Stories and some hidden/archived items count toward media_count but are not on /media.
        stories_n = None
        sr = _get(f"{G}/{uid}/stories", {"fields": "id", "limit": 100, "access_token": tok})
        if sr.status_code < 400:
            stories_n = len((sr.json().get("data") or []))
        note = f"Instagram /media returned {fetched} items; account media_count is {media_count}"
        if stories_n is not None:
            note += f" ({stories_n} open stor" + ("y" if stories_n == 1 else "ies") + " not included in /media)"
        else:
            note += " (the gap is often stories or archived items; /stories could not be read)"
        gaps.append(note)
    account_insights = pull_ig_account_insights(uid, tok, gaps)
    by_ig = {str(it.get("ig_id")): it for it in load_qstate()["items"] if it.get("ig_id")}
    posts = []
    for m in media:
        try:
            raw = I.fetch_insights(m["id"], I.IG_METRICS, tok, f"IG insights {m['id']}")
        except Exception as e:
            raw = {"error": redact(str(e))[:200]}
        q = by_ig.get(str(m["id"])) or {}
        exp = q.get("experiment") or {}
        watch = raw.get("ig_reels_avg_watch_time")
        posts.append({
            "ig_id": m["id"], "permalink": m.get("permalink"), "timestamp": m.get("timestamp"),
            "type": m.get("media_product_type") or m.get("media_type"),
            "line": ((m.get("caption") or "").strip().splitlines() or [""])[0][:120],
            "seq": q.get("seq"), "qid": q.get("qid"), "format": q.get("format"), "planned": q.get("planned"),
            "variant": exp.get("variant"), "seconds": exp.get("seconds"),
            "theme": exp.get("theme") or capmod.theme_tag(q.get("qid"), ((m.get("caption") or "").strip().splitlines() or [""])[0]),
            "plays": raw.get("views") if raw.get("views") is not None else raw.get("plays"),
            "reach": raw.get("reach"), "likes": raw.get("likes"), "comments": raw.get("comments"),
            "saves": raw.get("saved"), "shares": raw.get("shares"), "follows": raw.get("follows"),
            "profile_visits": raw.get("profile_visits"),
            "avg_watch_s": round(watch / 1000.0, 2) if isinstance(watch, (int, float)) else None,
            "error": raw.get("error"),
        })
    hw = apply_highwater(posts, load_highwater())
    posts = carry_missing_posts(posts, hw, gaps)
    hw = apply_highwater(posts, hw)
    save_highwater(hw)
    return {"username": acct.get("username"), "followers": acct.get("followers_count"),
            "media_count": acct.get("media_count"), "posts_fetched": fetched,
            "account_insights": account_insights, "posts": posts}


def yt_format_of(key: str, rec: dict) -> str:
    """Format of a YouTube receipt: v3 receipts carry it; older slots follow the old voice/music/still rotation."""
    if rec.get("format"):
        return "v3_" + rec["format"] if rec.get("v3") else rec["format"]
    try:
        d, s = key.split("T"); fm = apc.get("yt_format_rotation") or ["voice_reel", "music_reel", "still_reel"]
        if s not in ("09:00", "14:00", "20:00"): return "voice_reel"
        return fm[((dt.date.fromisoformat(d) - dt.date(2026, 11, 29)).days + ["09:00", "14:00", "20:00"].index(s)) % len(fm)]
    except Exception:
        return "untracked"


def pull_yt(gaps: list[str], today: dt.date) -> dict:
    import yt_rest
    if not yt_rest.have_creds():
        gaps.append("YouTube: no credentials in env; YT metrics skipped")
        return {}
    try:
        ups = yt_rest.uploads(200)
        stats = yt_rest.video_stats([u["id"] for u in ups if u.get("id")])
        ch = yt_rest.channel_stats()
    except Exception as e:
        gaps.append(f"YouTube read failed: {str(e)[:200]}")
        return {}
    pubs = json.loads((ROOT / "state" / "published.json").read_text())
    slot_by_vid = {r.get("yt"): (k, r.get("item")) for k, r in pubs.items() if r.get("yt")}
    fmt_by_vid = {r.get("yt"): yt_format_of(k, r) for k, r in pubs.items() if r.get("yt")}
    an, err = yt_rest.analytics_avg_view((today - dt.timedelta(days=60)).isoformat(), today.isoformat())
    if err:
        gaps.append("YouTube average view duration unavailable (token lacks the yt-analytics.readonly scope or the "
                    f"Analytics API is off): {' '.join(err.split())[:160]}")
    vids = []
    for vid, s in stats.items():
        slot, item = slot_by_vid.get(vid, (None, None))
        vids.append({"id": vid, "url": f"https://youtube.com/shorts/{vid}", "title": s["title"], "published": s["published"],
                     "views": s["views"], "likes": s["likes"], "comments": s["comments"], "privacy": s["privacy"],
                     "slot": slot, "qid": item, "format": fmt_by_vid.get(vid, "untracked"), **(an.get(vid) or {})})
    return {"subscribers": ch.get("subscribers"), "channel_views": ch.get("views"), "videos": ch.get("videos"), "shorts": vids}


def still_variants() -> dict:
    return {v: int(k) for k, v in apc.get("still_variant_names").items()}


def evaluate_kill(log: dict) -> tuple[list[dict], list[dict]]:
    """Returns (variant_rows, kills)."""
    kr = apc.get("kill_rule")
    names = still_variants()
    control = apc.get("still_variant_names").get(str(apc.get("control_seconds")))
    window = kr.get("window", "h24")
    snaps = []
    for p in log.get("posts") or []:
        s = p.get(window) or {}
        if p.get("variant") in names and p.get("status") == "posted" and s and not s.get("error") and s.get("plays") is not None:
            snaps.append((p["variant"], s))
    overall = med([s["plays"] for _, s in snaps])
    killed = {k.get("variant") for k in kr.get("killed") or []}
    rows, kills = [], []
    for v in sorted(names, key=lambda x: names[x]):
        ss = [s for vv, s in snaps if vv == v]
        mp, mw = med([s.get("plays") for s in ss]), med([s.get("avg_watch_s") for s in ss])
        row = {"variant": v, "seconds": names[v], "n": len(ss), "median_plays": mp, "median_avg_watch_s": mw,
               "median_shares": med([s.get("shares") for s in ss]), "still_median_plays": overall,
               "status": "killed" if v in killed else ("control" if v == control else "active")}
        if len(ss) < int(kr.get("min_n", 6)) and row["status"] == "active":
            row["status"] = f"collecting ({len(ss)}/{kr.get('min_n', 6)})"
        rows.append(row)
        if v == control or v in killed or len(ss) < int(kr.get("min_n", 6)) or not kr.get("enabled", True):
            continue
        reasons = []
        if overall is not None and mp is not None and mp < float(kr.get("plays_ratio", 0.5)) * overall:
            reasons.append(f"median plays {mp} < {kr.get('plays_ratio', 0.5)} x still-reel median {overall}")
        if mw is not None and mw < float(kr.get("min_avg_watch_s", 3.0)):
            reasons.append(f"median avg watch {mw}s < {kr.get('min_avg_watch_s', 3.0)}s")
        if reasons:
            kills.append({**row, "reasons": reasons})
    return rows, kills


def apply_kills(kills: list[dict], log: dict, now: dt.datetime) -> list[str]:
    if not kills:
        return []
    raw = apc.load_raw()
    secs = dict(raw.get("still_seconds_by_slot") or apc.get("still_seconds_by_slot"))
    ctrl = int(apc.get("control_seconds"))
    kr = raw.setdefault("kill_rule", {})
    kr.setdefault("killed", [])
    msgs = []
    for k in kills:
        slots = [s for s, v in secs.items() if int(v) == int(k["seconds"])]
        for s in slots:
            secs[s] = ctrl
        rec = {"variant": k["variant"], "at": now.isoformat(timespec="minutes"), "n": k["n"],
               "median_plays": k["median_plays"], "still_median_plays": k["still_median_plays"],
               "median_avg_watch_s": k["median_avg_watch_s"], "reasons": k["reasons"], "slots_switched_to_control": slots}
        kr["killed"].append(rec)
        text = (f"Dropped {k['variant']} ({k['seconds']}s) after n={k['n']}: " + "; ".join(k["reasons"]) +
                f". Slots {', '.join(slots) or '-'} switched to control {ctrl}s for future queue items and YouTube.")
        log.setdefault("decisions", []).append({"at": now.isoformat(timespec="minutes"), "text": text, "data": rec})
        msgs.append(text)
    raw["still_seconds_by_slot"] = secs
    apc.save_raw(raw)
    return msgs


def fmt_n(x):
    return "—" if x is None else (f"{x:g}" if isinstance(x, (int, float)) else str(x))


def render_review(now, data, prev, variant_rows, decisions, gaps) -> str:
    ig, yt = data.get("instagram") or {}, data.get("youtube") or {}
    cfg = apc.load()
    top_n = int(cfg["stats"].get("top_n", 5))
    L = [f"# Autopilot review — {now.strftime('%a %d %b %Y, %H:%M')} IST", "",
         "Generated by `tools/stats.py` (stats.yml). Read this at each check-in; improve things by editing "
         "`config/autopilot.json` and committing (see `plans/AUTOPILOT.md`).", ""]
    pig, pyt = (prev or {}).get("instagram") or {}, (prev or {}).get("youtube") or {}
    def delta(a, b):
        return f" ({'+' if (a or 0) - (b or 0) >= 0 else ''}{(a or 0) - (b or 0)} since {prev.get('date')})" if prev and a is not None and b is not None else ""
    ig_posts = ig.get("posts") or []
    ig_total_raw = sum(p.get("plays_raw") if p.get("plays_raw") is not None else (p.get("plays") or 0) for p in ig_posts if not p.get("carried"))
    ig_total_max = sum((p.get("plays_max") if p.get("plays_max") is not None else p.get("plays")) or 0 for p in ig_posts)
    pig_posts = pig.get("posts") or [] if pig else []
    pig_total_max = sum((p.get("plays_max") if p.get("plays_max") is not None else p.get("plays")) or 0 for p in pig_posts) if pig else None
    yt_total = sum(v.get("views") or 0 for v in yt.get("shorts") or [])
    pyt_total = sum(v.get("views") or 0 for v in pyt.get("shorts") or []) if pyt else None
    n_posts = len([p for p in ig_posts if not p.get("carried")])
    n_carried = sum(1 for p in ig_posts if p.get("carried"))
    post_bit = f"{n_posts} posts"
    if ig.get("media_count") is not None:
        post_bit += f" (account media_count {ig.get('media_count')}"
        if ig.get("posts_fetched") is not None:
            post_bit += f", fetched {ig.get('posts_fetched')}"
        post_bit += ")"
    if n_carried:
        post_bit += f", plus {n_carried} carried from earlier fetches"
    ai = ig.get("account_insights") or {}
    visits = ai.get("profile_views") if ai.get("profile_views") is not None else ai.get("profile_visits")
    follows_acct = ai.get("follows") if ai.get("follows") is not None else ai.get("follower_count")
    extra = []
    if visits is not None:
        extra.append(f"{visits} profile visits (account, period sum)")
    if follows_acct is not None and "follows" in ai:
        extra.append(f"{follows_acct} follows (account, period sum)")
    extra_bit = (", " + ", ".join(extra)) if extra else ""
    L += ["## Headline", "",
          f"- Instagram @{ig.get('username') or '?'}: **{fmt_n(ig.get('followers'))} followers**{delta(ig.get('followers'), pig.get('followers'))}, "
          f"{post_bit}, {ig_total_max} total plays (max-seen; raw {ig_total_raw}){delta(ig_total_max, pig_total_max)}{extra_bit}",
          f"- YouTube: **{fmt_n(yt.get('subscribers'))} subscribers**{delta(yt.get('subscribers'), pyt.get('subscribers'))}, "
          f"{len(yt.get('shorts') or [])} Shorts, {yt_total} total views{delta(yt_total, pyt_total)}", ""]
    aged = [p for p in ig_posts if p.get("timestamp") and
            now - dt.datetime.fromisoformat(p["timestamp"].replace("+0000", "+00:00")).astimezone(IST) >= dt.timedelta(hours=24)]
    def ig_row(p):
        plays = p.get("plays")
        pmax = p.get("plays_max")
        plays_s = fmt_n(plays)
        if pmax is not None and plays is not None and pmax != plays:
            plays_s = f"{fmt_n(plays)} (max {fmt_n(pmax)})"
        elif plays is None and pmax is not None:
            plays_s = f"max {fmt_n(pmax)}"
        return (f"| [{p['line'][:60]}]({p.get('permalink')}) | {p.get('format') or p.get('type') or ''} | {p.get('variant') or ''} | "
                f"{plays_s} | {fmt_n(p.get('avg_watch_s'))} | {fmt_n(p.get('shares'))} | {fmt_n(p.get('saves'))} | {fmt_n(p.get('follows'))} |")
    hdr = ["| post | format | variant | plays | avg watch s | shares | saves | follows |", "|---|---|---|---|---|---|---|---|"]
    ranked = sorted((p for p in aged if p.get("plays") is not None), key=lambda p: p["plays"], reverse=True)
    L += [f"## Instagram top {top_n} (posts older than 24h)", ""] + hdr + [ig_row(p) for p in ranked[:top_n]] + [""]
    L += [f"## Instagram bottom {top_n} (posts older than 24h)", ""] + hdr + [ig_row(p) for p in ranked[-top_n:][::-1]] + [""]
    shorts = sorted(yt.get("shorts") or [], key=lambda v: v.get("views") or 0, reverse=True)
    if shorts:
        L += [f"## YouTube top / bottom {top_n}", "", "| Short | views | likes | avg view s |", "|---|---|---|---|"]
        pick = shorts if len(shorts) <= 2 * top_n else shorts[:top_n] + shorts[-top_n:]
        for v in pick:
            L.append(f"| [{(v.get('title') or '')[:60]}]({v.get('url')}) | {fmt_n(v.get('views'))} | {fmt_n(v.get('likes'))} | {fmt_n(v.get('avg_view_s'))} |")
        L.append("")
    L += ["## Still-reel length test (24h snapshots)", "",
          "| variant | sec | n | median plays | median avg watch s | median shares | still-reel median plays | status |",
          "|---|---|---|---|---|---|---|---|"]
    for r in variant_rows:
        L.append(f"| {r['variant']} | {r['seconds']} | {r['n']} | {fmt_n(r['median_plays'])} | {fmt_n(r['median_avg_watch_s'])} | "
                 f"{fmt_n(r['median_shares'])} | {fmt_n(r['still_median_plays'])} | {r['status']} |")
    kr = cfg["kill_rule"]
    L += ["", f"Kill rule: after n ≥ {kr['min_n']}, drop a non-control variant if median plays < {kr['plays_ratio']} × still-reel median "
          f"or median avg watch < {kr['min_avg_watch_s']}s. Current slot lengths: "
          + ", ".join(f"{s}={v}s" for s, v in cfg["still_seconds_by_slot"].items()) + ".", ""]
    for d in decisions:
        L.append(f"- **Decision:** {d}")
    def by(key):
        groups = {}
        for p in aged:
            groups.setdefault(p.get(key) or "untracked", []).append(p)
        return sorted(((k, len(v), med([x.get("plays") for x in v]), med([x.get("avg_watch_s") for x in v])) for k, v in groups.items()),
                      key=lambda t: -(t[2] or 0))
    ytg = {}
    for v in yt.get("shorts") or []:
        ytg.setdefault(v.get("format") or "untracked", []).append(v.get("views"))
    L += ["", "## YouTube views by format", "", "| format | n | median views | total views |", "|---|---|---|---|"]
    L += [f"| {k} | {len(v)} | {fmt_n(med(v))} | {fmt_n(sum(x or 0 for x in v))} |"
          for k, v in sorted(ytg.items(), key=lambda kv: -(med(kv[1]) or 0))] or ["| (no data) | | | |"]
    for key, title in (("format", "format"), ("theme", "theme")):
        L += ["", f"## Instagram median plays by {title}", "", f"| {title} | n | median plays | median avg watch s |", "|---|---|---|---|"]
        L += [f"| {k} | {n} | {fmt_n(mp)} | {fmt_n(mw)} |" for k, n, mp, mw in by(key)]
    wd = json.loads(WD.read_text()) if WD.exists() else {}
    lr = wd.get("last_run") or {}
    L += ["", "## Alerts and gaps", ""]
    L += [f"- Watchdog ({lr.get('at', 'not run yet')}): " + ("; ".join(lr.get("problems") or []) or "no problems")]
    if lr:
        L += [f"- Queue: {lr.get('queue_days_left')} days of Instagram posts left; bank: {lr.get('bank_free')} unused lines"]
    L += [f"- Gap: {g}" for g in gaps] or ["- No data gaps"]
    L += ["", "## Knobs (config/autopilot.json)", "", "```json",
          json.dumps({k: cfg[k] for k in ("still_seconds_by_slot", "yt_format_rotation")}, indent=1), "```", ""]
    return "\n".join(L)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-apply", action="store_true", help="never change config or dispatch (dry runs)")
    a = ap.parse_args()
    if not apc.get("stats", "enabled", default=True):
        print("stats disabled in config"); return 0
    now = now_ist(); today = now.date()
    gaps: list[str] = []
    data = {"date": today.isoformat(), "generated_at": now.isoformat(timespec="minutes")}
    try:
        data["instagram"] = pull_ig(gaps)
    except Exception as e:
        gaps.append(f"Instagram pull crashed: {redact(str(e))[:200]}")
    try:
        data["youtube"] = pull_yt(gaps, today)
    except Exception as e:
        gaps.append(f"YouTube pull crashed: {str(e)[:200]}")
    data["gaps"] = gaps
    import experiment_pull as E
    log = E.seed_from_queue(E.load_log())
    try:
        log = E.fetch_due(log, dry=False)
    except Exception as e:
        gaps.append(f"experiment 24h/72h pull failed: {redact(str(e))[:200]}")
    rows, kills = evaluate_kill(log)
    decisions, applied = [], False
    if kills and apc.get("kill_rule", "auto_apply", default=True) and not a.no_apply:
        decisions = apply_kills(kills, log, now); applied = bool(decisions)
    elif kills:
        decisions = [f"(not applied: {'--no-apply' if a.no_apply else 'auto_apply is off'}) would drop {k['variant']}: "
                     + "; ".join(k["reasons"]) for k in kills]
    data["variants"] = rows
    data["decisions"] = decisions
    METRICS_DIR.mkdir(parents=True, exist_ok=True)
    prevs = sorted(p for p in METRICS_DIR.glob("*.json") if p.stem < today.isoformat())
    prev = json.loads(prevs[-1].read_text()) if prevs else None
    payload = json.dumps(data, indent=1) + "\n"
    (METRICS_DIR / f"{today.isoformat()}.json").write_text(payload)
    LATEST.write_text(payload)
    E.save_log(log)
    review = render_review(now, data, prev, rows, decisions, gaps)
    REVIEW.write_text(review)
    print(review)
    # queue-refill.yml is dispatched by stats.yml after the config commit is pushed (config_changed=1).
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write(f"config_changed={'1' if applied else '0'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
