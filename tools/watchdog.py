#!/usr/bin/env python3
"""Autopilot watchdog (free, GitHub Actions). Runs ~09:50 / 14:50 / 20:50 and 23:30 IST.

For every slot today that is past its grace window it checks the receipts:
  YouTube   state/published.json[<slot>].yt
  Instagram manual_queue/state.json item planned=<slot> (ig / status posted), or
            state/used.json history 'manual-ig-fb:<slot>' with ig
A missing receipt is re-dispatched LIVE exactly once per slot and platform
(post.yml live=true slot=..., meta-post.yml dry_run=false seq=...). The marker in
state/watchdog.json makes a second retry impossible; the posting jobs themselves
also refuse to double-post (receipts, recent-title check, IG already_on_graph).
Still missing after the retry -> alert. It also reports duplicate posts (never
deletes), auth failures, a short queue (dispatches queue-refill.yml), a low line
bank and stale stats, all in ONE GitHub issue labeled 'autopilot-alert'.

  python3 tools/watchdog.py --dry-run        # read everything, change nothing
  python3 tools/watchdog.py                  # live (CI)
  python3 tools/watchdog.py --now 2026-12-04T23:30 --dry-run
"""
from __future__ import annotations

import argparse, hashlib, json, os, re, sys, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))

import autopilot_config as apc
from manual_queue import load_qstate, load_used, reserved_ids, scheduled_items, slots_for_day, IST, SLOTS

PUB = ROOT / "state" / "published.json"
WD = ROOT / "state" / "watchdog.json"
METRICS_DIR = ROOT / "plans" / "metrics"
CUTOVER = os.environ.get("META_CUTOVER") or "2026-11-30T20:00"


def parse_local(s: str) -> dt.datetime:
    d = dt.datetime.fromisoformat(s.replace("Z", "+00:00"))
    return d.replace(tzinfo=IST) if d.tzinfo is None else d.astimezone(IST)


def load_json(p: Path, default):
    return json.loads(p.read_text()) if p.exists() else default


def norm_line(s: str) -> str:
    first = (s or "").strip().splitlines()[0] if (s or "").strip() else ""
    return re.sub(r"[^a-z0-9 ]", "", first.lower().replace("’", "'")).strip()


def slot_status(key: str, qst: dict, used: dict, pubs: dict) -> dict:
    out = {}
    rec = pubs.get(key) or {}
    out["yt"] = {"ok": bool(rec.get("yt")), "id": rec.get("yt"), "item": rec.get("item")}
    if parse_local(key) < parse_local(CUTOVER):
        out["ig"] = {"ok": True, "note": "before cutover"}
        return out
    it = next((i for i in scheduled_items(qst) if i.get("planned") == key), None)
    hist = next((h for h in used.get("history", []) if h.get("slot") == f"manual-ig-fb:{key}" and h.get("ig")), None)
    if it is None:
        out["ig"] = {"ok": bool(hist), "seq": None, "url": (hist or {}).get("ig"), "note": "no queue item for this slot"}
    else:
        ok = bool(it.get("ig") or it.get("status") == "posted" or hist)
        out["ig"] = {"ok": ok, "seq": it.get("seq"), "qid": it.get("qid"), "url": it.get("ig") or (hist or {}).get("ig")}
    return out


def ig_duplicates(ack: set[str]) -> tuple[list[dict], str | None]:
    import requests
    tok = (os.environ.get("META_PAGE_TOKEN") or "").strip()
    uid = (os.environ.get("IG_USER_ID") or "").strip()
    if not tok or not uid:
        sec = ROOT / "secrets"
        if (sec / "meta_page_token.txt").exists():
            tok = (sec / "meta_page_token.txt").read_text().strip()
            uid = str(json.loads((sec / "meta_ids.json").read_text())["ig_user_id"])
    if not tok or not uid:
        return [], "no Meta token available to the watchdog"
    media, url, params = [], f"https://graph.facebook.com/v25.0/{uid}/media", {
        "fields": "id,caption,permalink,timestamp", "limit": 50, "access_token": tok}
    try:
        for _ in range(3):
            r = requests.get(url, params=params, timeout=30)
            if r.status_code >= 400:
                return [], f"Instagram Graph read failed ({r.status_code}): {re.sub(r'access_token=[^&]+', 'access_token=REDACTED', r.text[:200])}"
            j = r.json(); media += j.get("data") or []
            nxt = (j.get("paging") or {}).get("next")
            if not nxt:
                break
            url, params = nxt, None
    except Exception as e:
        return [], f"Instagram Graph read failed: {re.sub(r'access_token=[^&]+', 'access_token=REDACTED', str(e))[:200]}"
    groups: dict[str, list[dict]] = {}
    for m in media:
        k = norm_line(m.get("caption") or "")
        if len(k) >= 12:
            groups.setdefault(k, []).append(m)
    out = []
    for k, ms in groups.items():
        if len(ms) < 2:
            continue
        codes = [(m.get("permalink") or "").rstrip("/").split("/")[-1] for m in ms]
        if all(c in ack for c in codes):
            continue
        out.append({"platform": "ig", "line": (ms[0].get("caption") or "").splitlines()[0][:90],
                    "posts": [m.get("permalink") for m in ms]})
    return out, None


def yt_duplicates(ack: set[str]) -> tuple[list[dict], str | None]:
    import yt_rest
    if not yt_rest.have_creds():
        return [], "no YouTube credentials available to the watchdog"
    try:
        ups = yt_rest.uploads(50)
    except Exception as e:
        return [], f"YouTube read failed: {str(e)[:200]}"
    groups: dict[str, list[dict]] = {}
    for u in ups:
        k = norm_line(u["title"])
        if len(k) >= 12:
            groups.setdefault(k, []).append(u)
    out = []
    for k, us in groups.items():
        if len(us) >= 2 and not all(u["id"] in ack for u in us):
            out.append({"platform": "yt", "line": us[0]["title"][:90],
                        "posts": [f"https://youtube.com/shorts/{u['id']}" for u in us]})
    return out, None


def bank_free() -> int:
    bank = load_json(ROOT / "bank.json", {"quotes": []})
    res = reserved_ids(load_qstate(), load_used())
    return sum(1 for q in bank["quotes"] if q["id"] not in res)


def queue_days_left(qst: dict, now: dt.datetime) -> float:
    pend = [parse_local(i["planned"]) for i in scheduled_items(qst)
            if not (i.get("ig") or i.get("status") == "posted") and parse_local(i["planned"]) > now]
    if not pend:
        return 0.0
    return round((max(pend) - now).total_seconds() / 86400, 1)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry-run", action="store_true", help="read only: no dispatch, no issue, no state write")
    ap.add_argument("--now", help="pretend it is this IST time (testing)")
    a = ap.parse_args()
    cfg = apc.get("watchdog")
    if not cfg.get("enabled", True):
        print("watchdog disabled in config/autopilot.json"); return 0
    now = parse_local(a.now) if a.now else dt.datetime.now(IST)
    dry = a.dry_run
    import gh_api as GH
    qst, used, pubs = load_qstate(), load_used(), load_json(PUB, {})
    wd = load_json(WD, {"retries": {}, "dispatched": {}, "alert": {}})
    wd.setdefault("retries", {}); wd.setdefault("dispatched", {}); wd.setdefault("alert", {})
    grace = dt.timedelta(minutes=int(cfg.get("grace_minutes", 40)))
    problems, actions, notes = [], [], []

    def active(wf):
        try:
            return GH.runs_active(wf)
        except Exception as e:
            notes.append(f"could not list {wf} runs: {e}"); return None

    print(f"watchdog {now.isoformat(timespec='minutes')} IST ({'DRY-RUN' if dry else 'live'})")
    for s in slots_for_day(now.date()):
        key = f"{now.date().isoformat()}T{s}"
        if parse_local(key) + grace > now:
            continue
        st = slot_status(key, qst, used, pubs)
        for plat, wf in (("yt", "post.yml"), ("ig", "meta-post.yml")):
            if s not in apc.slots_for_day(now.date(), plat):
                continue   # from 29 Dec 2026: IG only at 09:00, YT only at 20:00
            if now.date() >= apc.ONE_SLOT_FROM:
                if plat == "yt":
                    _pin = ((apc.get("v3") or {}).get("yt_pinned_slots") or {}).get(key)
                    if not (_pin and _pin.get("format") == "prebuilt") and not st["yt"].get("ok"):
                        print(f"  {key} yt: intentional empty slot (no pinned episode)"); continue
                if plat == "ig" and st["ig"].get("seq") is None and not st["ig"].get("ok"):
                    print(f"  {key} ig: intentional empty slot (no strong post queued)"); continue
            info = st[plat]
            if info.get("ok"):
                print(f"  {key} {plat}: ok {info.get('id') or info.get('url') or info.get('note') or ''}")
                continue
            if plat == "ig" and info.get("seq") is None:
                problems.append(f"{key} Instagram: no queue item planned for this slot (queue empty?)"); continue
            mkey = f"{plat}:{key}"
            runs = active(wf)
            if runs is None:
                problems.append(f"{key} {plat}: missing, but the run list could not be read, so no retry was sent"); continue
            if runs:
                print(f"  {key} {plat}: MISSING but {wf} has {len(runs)} active run(s); checking again next time")
                notes.append(f"{key} {plat} missing while {wf} is running"); continue
            if mkey in wd["retries"]:
                problems.append(f"{key} {'YouTube' if plat == 'yt' else 'Instagram'}: still missing after the watchdog's one retry "
                                f"(retried {wd['retries'][mkey].get('at')}). Needs a look.")
                continue
            if not cfg.get("auto_retry", True):
                problems.append(f"{key} {plat}: missing (auto_retry is off)"); continue
            inputs = {"live": "true", "slot": key} if plat == "yt" else {"dry_run": "false", "seq": str(info["seq"])}
            print(f"  {key} {plat}: MISSING -> dispatch {wf} {inputs}{' (dry-run: not sent)' if dry else ''}")
            actions.append(f"re-dispatched {wf} {inputs} for {key}")
            if not dry:
                try:
                    GH.dispatch(wf, inputs)
                    wd["retries"][mkey] = {"at": now.isoformat(timespec="minutes"), "workflow": wf, "inputs": inputs}
                except Exception as e:
                    problems.append(f"{key} {plat}: missing and the retry dispatch failed: {e}")

    # duplicates (report only, never delete)
    ack = set(cfg.get("acknowledged_duplicates") or [])
    dups = []
    if cfg.get("check_duplicates", True):
        for fn in (ig_duplicates, yt_duplicates):
            d, err = fn(ack)
            dups += d
            if err:
                problems.append(err)
    for d in dups:
        problems.append(f"Duplicate {d['platform'].upper()} posts of \"{d['line']}\": " + ", ".join(d["posts"]) +
                        " (not deleted; add the ids to watchdog.acknowledged_duplicates once handled)")

    # queue + bank + stats freshness
    rcfg = apc.get("refill")
    days = queue_days_left(qst, now)
    free = bank_free()
    print(f"  queue: {days} day(s) of Instagram posts left; bank: {free} unused line(s)")
    if rcfg.get("enabled", True) and days < float(rcfg.get("min_days_left", 7)):
        dkey = f"queue-refill:{now.date().isoformat()}"
        if dkey not in wd["dispatched"]:
            actions.append(f"queue has {days} days left -> dispatch queue-refill.yml")
            if not dry:
                try:
                    GH.dispatch("queue-refill.yml", {"dry_run": "false"})
                    wd["dispatched"][dkey] = now.isoformat(timespec="minutes")
                except Exception as e:
                    problems.append(f"queue has {days} days left and queue-refill dispatch failed: {e}")
    if days < 2:
        problems.append(f"Instagram queue nearly empty ({days} days left)")
    if free < int(rcfg.get("bank_low_threshold", 20)):
        problems.append(f"Line bank is low: {free} unused lines (< {rcfg.get('bank_low_threshold', 20)}). New lines need writing.")
    mfiles = sorted(METRICS_DIR.glob("20*.json")) if METRICS_DIR.exists() else []
    if mfiles:
        age_h = (now.date() - dt.date.fromisoformat(mfiles[-1].stem)).days * 24
        if age_h > int(cfg.get("stats_stale_hours", 36)):
            problems.append(f"Stats are stale: latest plans/metrics file is {mfiles[-1].name}")

    # alert issue: comment only when the problem set changes
    fp = hashlib.sha1("\n".join(sorted(problems)).encode()).hexdigest()[:12] if problems else ""
    al = wd["alert"]
    print("  problems:" + ("".join(f"\n   - {p}" for p in problems) if problems else " none"))
    for n in notes:
        print(f"  note: {n}")
    if not dry:
        try:
            if problems:
                al["last_problem_at"] = now.isoformat(timespec="minutes")
                if fp != al.get("fingerprint"):
                    url = GH.raise_alert("Watchdog", problems + [f"(action) {x}" for x in actions], GH.run_url())
                    print(f"  alert issue: {url}")
                    al["fingerprint"] = fp
            else:
                al["fingerprint"] = ""
                last = al.get("last_problem_at")
                hrs = float(cfg.get("close_after_healthy_hours", 24))
                if GH.open_alert() and (not last or now - parse_local(last) >= dt.timedelta(hours=hrs)):
                    GH.close_alert(f"Healthy for {hrs:g}h+ (watchdog {now.isoformat(timespec='minutes')} IST). Closing.")
                    print("  closed the alert issue")
        except Exception as e:
            print(f"  alert issue update failed: {e}", file=sys.stderr)
        wd["last_run"] = {"at": now.isoformat(timespec="minutes"), "problems": problems, "actions": actions,
                          "queue_days_left": days, "bank_free": free}
        WD.parent.mkdir(parents=True, exist_ok=True)
        WD.write_text(json.dumps(wd, indent=2) + "\n")
    else:
        print("  actions (not taken, dry-run):" + ("".join(f"\n   - {x}" for x in actions) if actions else " none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
