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
    media, url, params = [], f"{G}/{uid}/media", {"fields": "id,caption,permalink,timestamp,media_type,media_product_type",
                                                    "limit": 50, "access_token": tok}
    for _ in range(6):
        r = _get(url, params)
        if r.status_code >= 400:
            gaps.append(f"Instagram media list failed: {redact(r.text[:200])}"); break
        j = r.json(); media += j.get("data") or []
        url, params = (j.get("paging") or {}).get("next"), None
        if not url:
            break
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
    return {"username": acct.get("username"), "followers": acct.get("followers_count"),
            "media_count": acct.get("media_count"), "posts": posts}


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
    an, err = yt_rest.analytics_avg_view((today - dt.timedelta(days=60)).isoformat(), today.isoformat())
    if err:
        gaps.append("YouTube average view duration unavailable (token lacks the yt-analytics.readonly scope or the "
                    f"Analytics API is off): {err[:120]}")
    vids = []
    for vid, s in stats.items():
        slot, item = slot_by_vid.get(vid, (None, None))
        vids.append({"id": vid, "url": f"https://youtube.com/shorts/{vid}", "title": s["title"], "published": s["published"],
                     "views": s["views"], "likes": s["likes"], "comments": s["comments"], "privacy": s["privacy"],
                     "slot": slot, "qid": item, **(an.get(vid) or {})})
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
    ig_total = sum(p.get("plays") or 0 for p in ig_posts)
    pig_total = sum(p.get("plays") or 0 for p in pig.get("posts") or []) if pig else None
    yt_total = sum(v.get("views") or 0 for v in yt.get("shorts") or [])
    pyt_total = sum(v.get("views") or 0 for v in pyt.get("shorts") or []) if pyt else None
    L += ["## Headline", "",
          f"- Instagram @{ig.get('username') or '?'}: **{fmt_n(ig.get('followers'))} followers**{delta(ig.get('followers'), pig.get('followers'))}, "
          f"{len(ig_posts)} posts, {ig_total} total plays{delta(ig_total, pig_total)}",
          f"- YouTube: **{fmt_n(yt.get('subscribers'))} subscribers**{delta(yt.get('subscribers'), pyt.get('subscribers'))}, "
          f"{len(yt.get('shorts') or [])} Shorts, {yt_total} total views{delta(yt_total, pyt_total)}", ""]
    aged = [p for p in ig_posts if p.get("timestamp") and
            now - dt.datetime.fromisoformat(p["timestamp"].replace("+0000", "+00:00")).astimezone(IST) >= dt.timedelta(hours=24)]
    def ig_row(p):
        return (f"| [{p['line'][:60]}]({p.get('permalink')}) | {p.get('format') or p.get('type') or ''} | {p.get('variant') or ''} | "
                f"{fmt_n(p.get('plays'))} | {fmt_n(p.get('avg_watch_s'))} | {fmt_n(p.get('shares'))} | {fmt_n(p.get('saves'))} | {fmt_n(p.get('follows'))} |")
    hdr = ["| post | format | variant | plays | avg watch s | shares | saves | follows |", "|---|---|---|---|---|---|---|---|"]
    ranked = sorted((p for p in aged if p.get("plays") is not None), key=lambda p: p["plays"], reverse=True)
    L += [f"## Instagram top {top_n} (posts older than 24h)", ""] + hdr + [ig_row(p) for p in ranked[:top_n]] + [""]
    L += [f"## Instagram bottom {top_n} (posts older than 24h)", ""] + hdr + [ig_row(p) for p in ranked[-top_n:][::-1]] + [""]
    shorts = sorted(yt.get("shorts") or [], key=lambda v: v.get("views") or 0, reverse=True)
    if shorts:
        L += [f"## YouTube top / bottom {top_n}", "", "| Short | views | likes | avg view s |", "|---|---|---|---|"]
        for v in shorts[:top_n] + ([{"title": "…", "url": "", "views": None, "likes": None}] if len(shorts) > 2 * top_n else []) + shorts[-top_n:]:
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
    (METRICS_DIR / f"{today.isoformat()}.json").write_text(json.dumps(data, indent=1) + "\n")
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
