#!/usr/bin/env python3
"""GitHub Actions entry point for Instagram + Facebook posting.

  python3 tools/meta_ci.py --dry-run
      Authenticate (Graph preflight), resolve the next cutover item, create
      IG containers, and stop before media_publish / FB upload.

  python3 tools/meta_ci.py
      If a slot is due (09:00 / 14:00 / 20:00 IST, same-day catch-up only),
      publish it, retry once on failure, and mark the queue item done.

Items planned before META_CUTOVER (default 2026-11-30T20:00 IST) are never
posted by this job, so the existing Grok Bot routine can finish earlier slots.
The job is idempotent: a receipt in state.json, or a matching recent post on
IG/FB, skips the slot instead of double-posting.
"""
from __future__ import annotations

import argparse, json, os, sys, time, traceback, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import requests
from manual_queue import QUEUE_DIR, load_qstate, media_files, scheduled_items, IST
import meta_post as P

CUTOVER_DEFAULT = "2026-11-30T20:00"
RETRY_SLEEP_SEC = 25


def _now() -> dt.datetime:
    return dt.datetime.now(IST)


def parse_planned(s: str) -> dt.datetime:
    raw = (s or "").strip()
    if not raw:
        raise ValueError("empty planned timestamp")
    if raw.endswith("Z"):
        return dt.datetime.fromisoformat(raw.replace("Z", "+00:00")).astimezone(IST)
    parsed = dt.datetime.fromisoformat(raw)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=IST)
    return parsed.astimezone(IST)


def cutover_at() -> dt.datetime:
    return parse_planned(os.environ.get("META_CUTOVER") or CUTOVER_DEFAULT)


def is_posted(it: dict) -> bool:
    if it.get("status") == "posted":
        return True
    if it.get("ig") and (it.get("fb") or not P.FB_ENABLED):
        return True
    return False


def pending_after_cutover(qst: dict, cutover: dt.datetime) -> list[dict]:
    out = []
    for it in scheduled_items(qst):
        if it.get("bonus") or is_posted(it):
            continue
        try:
            planned = parse_planned(it["planned"])
        except ValueError:
            continue
        if planned >= cutover:
            out.append(it)
    return out


def due_today(qst: dict, now: dt.datetime, cutover: dt.datetime) -> list[dict]:
    due = []
    for it in pending_after_cutover(qst, cutover):
        planned = parse_planned(it["planned"])
        if planned.date() == now.date() and planned <= now:
            due.append(it)
    return due


def missed_yesterday(qst: dict, now: dt.datetime, cutover: dt.datetime) -> list[dict]:
    yday = now.date() - dt.timedelta(days=1)
    missed = []
    for it in pending_after_cutover(qst, cutover):
        planned = parse_planned(it["planned"])
        if planned.date() == yday:
            missed.append(it)
    return missed


def item_summary(it: dict) -> str:
    fmt = it.get("format") or it.get("kind") or "?"
    return f"seq {it.get('seq')} {it.get('qid')} {fmt} planned {it.get('planned')}"


def media_ok(it: dict) -> tuple[bool, str]:
    folder = QUEUE_DIR / it["folder"]
    files = media_files(it, folder)
    if not files:
        return False, f"no media files in {folder}"
    missing = [str(p) for p in files if not p.exists()]
    if missing:
        return False, f"missing media: {missing}"
    cap = folder / "caption.txt"
    if not cap.exists():
        return False, f"missing caption.txt in {folder}"
    return True, f"{len(files)} file(s) in {folder.name}"


def open_github_issue(title: str, body: str) -> str | None:
    repo = os.environ.get("GITHUB_REPOSITORY") or ""
    token = os.environ.get("GITHUB_TOKEN") or ""
    if not repo or not token:
        print("notice: no GITHUB_REPOSITORY/GITHUB_TOKEN; cannot open an issue", flush=True)
        return None
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    url = f"https://api.github.com/repos/{repo}/issues"
    try:
        existing = requests.get(url, params={"state": "open", "per_page": 50}, headers=headers, timeout=30)
        if existing.status_code < 400:
            for issue in existing.json() or []:
                if issue.get("title") == title:
                    print(f"issue already open: {issue.get('html_url')}", flush=True)
                    return issue.get("html_url")
        r = requests.post(url, headers=headers, json={"title": title, "body": body}, timeout=30)
        if r.status_code >= 400:
            print(P._redact(f"failed to open GitHub issue ({r.status_code}): {r.text[:300]}"), flush=True)
            return None
        html = r.json().get("html_url")
        print(f"opened issue: {html}", flush=True)
        return html
    except Exception as e:
        print(f"failed to open GitHub issue: {P._redact(str(e))}", flush=True)
        return None


def auth_preflight() -> dict:
    sec = P.load_secrets()
    # Page token's /me is the Page; also run the usual page + IG preflight.
    me = P._ok(
        requests.get(
            f"{P.M.G}/me",
            params={"fields": "id,name", "access_token": sec["token"]},
            timeout=30,
        ),
        "Graph /me",
    )
    pf = P.preflight(sec)
    pf["me_id"] = me.get("id")
    pf["me_name"] = me.get("name")
    print(
        f"auth: /me id={me.get('id')} name={me.get('name')} | "
        f"Page '{pf.get('page_name')}' ({pf.get('page_id')}) | "
        f"IG @{pf.get('ig_username')} ({pf.get('ig_id')}) | "
        f"publish quota {pf.get('quota_usage')}/{pf.get('quota_total')} "
        f"(remaining {pf.get('quota_remaining')})",
        flush=True,
    )
    return pf


def post_with_retry(seq: int, dry: bool) -> dict:
    last_err: Exception | None = None
    for attempt in (1, 2):
        try:
            print(f"attempt {attempt}/2 for seq {seq} ({'dry-run' if dry else 'live'})", flush=True)
            return P.run(seq, dry=dry, do_ig=True, do_fb=P.FB_ENABLED)
        except Exception as e:
            last_err = e
            print(f"attempt {attempt}/2 failed: {P._redact(str(e))}", flush=True)
            if attempt == 1:
                time.sleep(RETRY_SLEEP_SEC)
    assert last_err is not None
    raise last_err


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="authenticate and resolve; create IG containers but do not publish")
    ap.add_argument("--seq", type=int, default=0, help="optional explicit sequence number (still respects cutover unless --force)")
    ap.add_argument("--force", action="store_true", help="allow a --seq before the cutover (debug only; still will not double-post)")
    args = ap.parse_args()

    now = _now()
    cutover = cutover_at()
    qst = load_qstate()
    print(f"now {now.isoformat(timespec='seconds')} IST | cutover {cutover.isoformat(timespec='minutes')}", flush=True)

    missed = missed_yesterday(qst, now, cutover)
    if missed and not args.dry_run:
        lines = "\n".join(f"- {item_summary(it)}" for it in missed)
        open_github_issue(
            f"Missed IG/FB slot: {missed[0]['planned']} {missed[0]['qid']}",
            "A same-day catch-up window closed without a receipt.\n\n"
            f"{lines}\n\nThe job will still post today's due slot, if any.",
        )

    if args.seq:
        rec = next((it for it in qst["items"] if it["seq"] == args.seq), None)
        if rec is None:
            print(f"ERROR no queue item with seq {args.seq}", file=sys.stderr)
            return 1
        planned = parse_planned(rec["planned"])
        if planned < cutover and not args.force:
            print(f"refusing seq {args.seq}: planned {rec['planned']} is before cutover {cutover.isoformat(timespec='minutes')}", flush=True)
            return 1
        target = rec
        reason = "explicit --seq"
    else:
        due = due_today(qst, now, cutover)
        if due:
            target = due[0]
            reason = "due today (earliest unposted slot)"
        elif args.dry_run:
            pending = pending_after_cutover(qst, cutover)
            if not pending:
                print("queue is empty after cutover; auth-only", flush=True)
                auth_preflight()
                print(json.dumps({"dry_run": True, "resolved": None, "reason": "queue_empty"}, indent=2))
                return 0
            target = pending[0]
            reason = "dry-run: next item at or after cutover (slot not due yet)"
        else:
            pending = pending_after_cutover(qst, cutover)
            nxt = pending[0]["planned"] if pending else None
            print(f"no IG/FB slot due (next after cutover: {nxt or 'none'})", flush=True)
            print(json.dumps({"dry_run": False, "resolved": None, "next": nxt, "now": now.isoformat(timespec="seconds")}, indent=2))
            return 0

    print(f"resolved: {item_summary(target)} ({reason})", flush=True)
    ok, detail = media_ok(target)
    print(f"media: {detail}", flush=True)
    if not ok:
        msg = f"media missing for {item_summary(target)}: {detail}"
        print("ERROR " + msg, file=sys.stderr)
        if not args.dry_run:
            open_github_issue(
                f"IG/FB post failed: {target.get('planned')} seq {target.get('seq')} {target.get('qid')}",
                msg + "\n\nThe queue-media branch may be stale. Run tools/publish_queue_media.sh and re-run.",
            )
        return 1

    try:
        auth_preflight()
        result = post_with_retry(int(target["seq"]), dry=args.dry_run)
    except Exception as e:
        err = P._redact(str(e))
        print("ERROR " + err, file=sys.stderr)
        traceback.print_exc()
        if not args.dry_run:
            open_github_issue(
                f"IG/FB post failed: {target.get('planned')} seq {target.get('seq')} {target.get('qid')}",
                f"The GitHub Actions poster failed after one retry.\n\n"
                f"{item_summary(target)}\n\n```\n{err}\n```\n",
            )
        return 1

    # Never dump secrets; result has no token. Hosted litterbox URLs are public media.
    print(json.dumps({k: v for k, v in result.items() if k != "hosted"}, indent=2, default=str))
    if result.get("hosted"):
        print(f"(hosted {len(result['hosted'])} temporary media URL(s); omitted from JSON)", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
