#!/usr/bin/env python3
"""Record still-reel experiment variants and pull IG insights at 24h / 72h.

  python3 tools/experiment_pull.py --seed     # rebuild planned rows from the queue
  python3 tools/experiment_pull.py            # fetch due 24h/72h snapshots
  python3 tools/experiment_pull.py --dry-run  # show what would be fetched, no writes

Uses META_PAGE_TOKEN (and optional IG_USER_ID) from the environment, or the
local secrets/ files if present. If no token is available, the log is still
updated with a note and no request is made. Tokens are never printed.
"""
from __future__ import annotations

import argparse, json, os, sys, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import captions as capmod
from manual_queue import load_qstate, IST

LOG_JSON = ROOT / "plans" / "experiment_log_2026-12.json"
LOG_MD = ROOT / "plans" / "experiment_log_2026-12.md"
PROTECTED_SEQS = {15}  # 2026-12-03T20:00, left untouched for the live run


def _now() -> dt.datetime:
    return dt.datetime.now(IST)


def parse_ts(s: str | None) -> dt.datetime | None:
    if not s:
        return None
    raw = s.strip()
    if raw.endswith("Z"):
        return dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(IST)
    parsed = dt.datetime.fromisoformat(raw)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=IST)
    return parsed.astimezone(IST)


def load_log() -> dict:
    if LOG_JSON.exists():
        return json.loads(LOG_JSON.read_text())
    return {
        "experiment": "still-duration-A",
        "started": "2026-12-03",
        "rules": {
            "A0-7s": "20:00 IST control, 7 seconds",
            "A1-5s": "09:00 IST, 5 seconds",
            "A2-9s": "14:00 IST, 9 seconds",
            "holdout-voice": "existing voice-reel holdouts, caption only",
            "untouched-live-slot": "seq 15, 2026-12-03T20:00, not rewritten",
            "min_n": 6,
            "kill": "after n>=6, median plays < half still-reel median, or median avg watch < 3.0s",
            "measure": "24h and 72h: plays, avg watch, shares, profile visits, follows, reach, likes",
        },
        "token_note": None,
        "posts": [],
    }


def save_log(log: dict) -> None:
    LOG_JSON.parent.mkdir(parents=True, exist_ok=True)
    tmp = LOG_JSON.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(log, indent=2) + "\n")
    tmp.replace(LOG_JSON)
    LOG_MD.write_text(render_md(log))


def render_md(log: dict) -> str:
    lines = [
        "# Experiment log — December 2026",
        "",
        "Still-reel duration A/B (one variable): **09:00 IST = 5s (A1)**, **14:00 IST = 9s (A2)**, **20:00 IST = 7s (A0 control)**.",
        "Captions are C1 (line + short second punchline + link + 5 hashtags). Punchline is on screen from frame 1.",
        "Seq 15 (3 Dec 20:00 IST) was left untouched so it would not race the live post.",
        "",
        "Measure at 24h and 72h: plays, average watch, shares, profile visits, follows, reach, likes.",
        "Kill rule: after ≥6 posts, a variant's median plays are below half the still-reel median, or median average watch is under 3.0s.",
        "",
    ]
    if log.get("token_note"):
        lines += [f"**Token note:** {log['token_note']}", ""]
    lines += [
        "| seq | planned (IST) | id | variant | sec | theme | 24h plays / watch / shares / visits | 72h plays / watch / shares / visits |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for p in log.get("posts") or []:
        def cell(snap):
            if not snap:
                return "—"
            if snap.get("error"):
                return f"error: {snap['error']}"
            watch = snap.get("avg_watch_s")
            watch_s = f"{watch:.1f}s" if isinstance(watch, (int, float)) else "—"
            return (
                f"{snap.get('plays') if snap.get('plays') is not None else '—'} / "
                f"{watch_s} / "
                f"{snap.get('shares') if snap.get('shares') is not None else '—'} / "
                f"{snap.get('profile_visits') if snap.get('profile_visits') is not None else '—'}"
            )
        lines.append(
            f"| {p['seq']} | {p.get('planned')} | {p.get('qid')} | {p.get('variant')} | "
            f"{p.get('seconds') if p.get('seconds') is not None else '—'} | {p.get('theme')} | "
            f"{cell(p.get('h24'))} | {cell(p.get('h72'))} |"
        )
    notes = log.get("notes") or []
    if notes:
        lines += ["", "## Notes", ""]
        for n in notes:
            lines.append(f"- {n.get('at')}: {n.get('text')}")
    decisions = log.get("decisions") or []
    if decisions:
        lines += ["", "## Decisions (automatic kill rule, tools/stats.py)", ""]
        for d in decisions:
            lines.append(f"- {d.get('at')}: {d.get('text')}")
    lines += [
        "",
        "Source of truth: `plans/experiment_log_2026-12.json`. Refresh with `python3 tools/experiment_pull.py`.",
        "",
    ]
    return "\n".join(lines)


def seed_from_queue(log: dict) -> dict:
    qst = load_qstate()
    by_seq = {int(p["seq"]): p for p in log.get("posts") or []}
    posts = []
    for it in qst["items"]:
        if it.get("bonus"):
            continue
        seq = int(it["seq"])
        # This log is the 3-18 Dec duration experiment, starting at seq 15.
        if seq < 15:
            continue
        existing = by_seq.get(seq) or {}
        exp = it.get("experiment") or {}
        if seq in PROTECTED_SEQS:
            variant = "untouched-live-slot"
            seconds = (it.get("audio") or {}).get("seconds") or 7
        elif exp:
            variant = exp.get("variant") or "unknown"
            seconds = exp.get("seconds")
        elif it.get("format") == "still_reel" and it.get("status") == "posted":
            variant = "pre-experiment"
            seconds = (it.get("audio") or {}).get("seconds")
        else:
            variant = (exp.get("variant") if exp else None) or "unknown"
            seconds = (it.get("audio") or {}).get("seconds")
        row = {
            "seq": seq,
            "qid": it.get("qid"),
            "planned": it.get("planned"),
            "format": it.get("format"),
            "status": it.get("status"),
            "posted_at": it.get("posted_at"),
            "ig_id": it.get("ig_id"),
            "variant": variant,
            "seconds": seconds,
            "theme": exp.get("theme") or capmod.theme_tag(it.get("qid"), it.get("text") or ""),
            "text": it.get("text"),
            "h24": existing.get("h24"),
            "h72": existing.get("h72"),
        }
        posts.append(row)
    posts.sort(key=lambda r: r["seq"])
    log["posts"] = posts
    return log


def resolve_token() -> tuple[str | None, str]:
    tok = (os.environ.get("META_PAGE_TOKEN") or "").strip()
    if tok:
        return tok, "env META_PAGE_TOKEN"
    secrets = ROOT / "secrets" / "meta_page_token.txt"
    if secrets.exists():
        tok = secrets.read_text().strip()
        if tok:
            return tok, "local secrets/meta_page_token.txt"
    return None, "no Meta token in the environment or secrets/"


def ig_snapshot(raw: dict) -> dict:
    import meta_insights as I
    summary = I.summarise_ig(raw)
    watch_ms = raw.get("ig_reels_avg_watch_time")
    watch_s = (watch_ms / 1000.0) if isinstance(watch_ms, (int, float)) else None
    return {
        "plays": summary.get("plays"),
        "reach": summary.get("reach"),
        "likes": summary.get("likes"),
        "shares": summary.get("shares"),
        "saves": summary.get("saves"),
        "avg_watch_s": watch_s,
        "follows": raw.get("follows"),
        "profile_visits": raw.get("profile_visits"),
        "fetched_at": _now().isoformat(timespec="seconds"),
    }


def due_windows(posted_at: str | None, now: dt.datetime) -> list[str]:
    ts = parse_ts(posted_at)
    if not ts:
        return []
    age = now - ts
    due = []
    if age >= dt.timedelta(hours=24):
        due.append("h24")
    if age >= dt.timedelta(hours=72):
        due.append("h72")
    return due


def fetch_due(log: dict, dry: bool) -> dict:
    tok, source = resolve_token()
    now = _now()
    if not tok:
        note = (
            f"No Meta token ({source}). 24h/72h snapshots were not pulled. "
            "Re-run with META_PAGE_TOKEN set, or from a machine that has secrets/meta_page_token.txt."
        )
        log["token_note"] = note
        print(note, file=sys.stderr)
        return log
    log["token_note"] = f"Token available via {source}. Values are never logged."
    import meta_insights as I
    qst = load_qstate()
    id_by_seq = {int(it["seq"]): it for it in qst["items"]}
    for row in log["posts"]:
        it = id_by_seq.get(int(row["seq"])) or {}
        row["status"] = it.get("status") or row.get("status")
        row["posted_at"] = it.get("posted_at") or row.get("posted_at")
        row["ig_id"] = it.get("ig_id") or row.get("ig_id")
        if row.get("status") != "posted":
            continue
        for window in due_windows(row.get("posted_at"), now):
            if row.get(window) and not row[window].get("error"):
                continue
            ig_id = row.get("ig_id")
            print(f"{window} seq {row['seq']} {row.get('qid')} ig_id={ig_id or 'MISSING'}", flush=True)
            if dry:
                continue
            if not ig_id:
                row[window] = {"error": "no ig_id stored yet", "fetched_at": now.isoformat(timespec="seconds")}
                continue
            try:
                raw = I.fetch_insights(ig_id, I.IG_METRICS, tok, f"IG insights {ig_id}")
                row[window] = ig_snapshot(raw)
            except Exception as e:
                row[window] = {
                    "error": I._redact(str(e))[:300],
                    "fetched_at": now.isoformat(timespec="seconds"),
                }
    return log


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--seed", action="store_true", help="rebuild planned rows from manual_queue/state.json")
    ap.add_argument("--dry-run", action="store_true", help="resolve token and list due snapshots, do not fetch or write")
    args = ap.parse_args()
    log = load_log()
    if args.seed or not log.get("posts"):
        log = seed_from_queue(log)
    if args.seed and args.dry_run:
        print(json.dumps({"n": len(log["posts"]), "dry_run": True}, indent=2))
        return 0
    if not args.seed:
        log = seed_from_queue(log)
        log = fetch_due(log, dry=args.dry_run)
    if args.dry_run and not args.seed:
        print("dry-run: log not written")
        return 0
    save_log(log)
    print(f"wrote {LOG_JSON} and {LOG_MD} ({len(log['posts'])} posts)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
