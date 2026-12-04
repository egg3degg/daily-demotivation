#!/usr/bin/env python3
"""Keep the Instagram queue topped up and in line with config (free, GitHub Actions).

  python3 tools/queue_refill.py --plan            # show what would change; render nothing
  python3 tools/queue_refill.py                   # apply duration changes + fill if < min_days_left
  python3 tools/queue_refill.py --force           # fill to target_days even if not short
  python3 tools/queue_refill.py --test-render 1   # render N would-be items into a temp dir (CI smoke test; no state change)

1. Duration changes: an unposted still reel whose length no longer matches
   config still_seconds_by_slot (e.g. after the kill rule) is re-rendered in place
   with the same line and track. Items due within protect_hours are left alone.
2. Fill: when fewer than min_days_left days are queued, new still reels are
   rendered up to target_days, from UNUSED bank ids only (never used.json,
   published.json, queued or skipped ids), skipping lines that the dedupe gate or
   the famous-line gate flag. Captions come from captions.ig_caption (line +
   footnote second punch + 'Link in bio.' + 5 hashtags, no #shorts, no follow-beg).
3. Bank low (< bank_low_threshold unused lines) -> alert issue so new lines get written.
Writes GITHUB_OUTPUT changed=1 when manual_queue changed (the workflow then
publishes queue-media and saves manual_queue/state.json with save_state.py)."""
from __future__ import annotations

import argparse, json, os, shutil, sys, tempfile, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "tools"))

import autopilot_config as apc
import captions as capmod
import manual_queue as MQ
from manual_queue import IST


def parse_local(s: str) -> dt.datetime:
    d = dt.datetime.fromisoformat(s)
    return d.replace(tzinfo=IST) if d.tzinfo is None else d.astimezone(IST)


def is_posted(it: dict) -> bool:
    return bool(it.get("ig") or it.get("status") == "posted")


def blocked_ids(bank: dict, reserved: set[str], qst: dict, used: dict) -> dict[str, str]:
    """Free bank lines that the near-duplicate / famous-line gates reject."""
    import dedupe, voice_check
    quotes = {q["id"]: q for q in bank["quotes"]}
    taken = [quotes[i]["text"] for i in reserved if i in quotes] + [it.get("text") or "" for it in qst["items"]]
    out = {}
    for q in bank["quotes"]:
        if q["id"] in reserved:
            continue
        d, m, why = dedupe.check(q["text"], [t for t in taken if t and t != q["text"]])
        if d:
            out[q["id"]] = f"near-dup of '{m[:50]}' ({why})"; continue
        d, m, why = voice_check.too_famous(q["text"])
        if d:
            out[q["id"]] = f"too close to famous '{m[:50]}' ({why})"
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--plan", action="store_true", help="dry run: print the plan, render nothing, write nothing")
    ap.add_argument("--force", action="store_true", help="fill to target_days even if the queue is not short")
    ap.add_argument("--test-render", type=int, default=0, help="render N planned items into a temp dir, no state change")
    a = ap.parse_args()
    cfg = apc.get("refill")
    if not cfg.get("enabled", True):
        print("refill disabled in config"); return 0
    now = dt.datetime.now(IST)
    qst, used = MQ.load_qstate(), MQ.load_used()
    bank = json.load(open(ROOT / "bank.json"))
    changed = False
    fmt = cfg.get("format", "still_reel")

    # 1. duration changes
    protect = now + dt.timedelta(hours=float(cfg.get("protect_hours", 3)))
    rerender = []
    if cfg.get("apply_duration_changes", True):
        for it in MQ.scheduled_items(qst):
            if is_posted(it) or it.get("format") != "still_reel" or parse_local(it["planned"]) <= protect:
                continue
            want = capmod.still_seconds_for_slot(capmod.slot_of(it["planned"]))
            have = (it.get("audio") or {}).get("seconds")
            if have is not None and int(have) != int(want):
                rerender.append((it, want))
    print(f"duration changes: {len(rerender)} queued still reel(s) to re-render")
    for it, want in rerender:
        print(f"  seq {it['seq']} {it['planned']} {it['qid']}: {it['audio'].get('seconds')}s -> {want}s")

    # 2. fill
    sched = MQ.scheduled_items(qst)
    future = [it for it in sched if not is_posted(it) and parse_local(it["planned"]) > now]
    last = max((parse_local(it["planned"]) for it in sched), default=now)
    days_left = round((last - now).total_seconds() / 86400, 1) if future else 0.0
    need = 0
    if days_left < float(cfg.get("min_days_left", 7)) or a.force:
        target_end = now + dt.timedelta(days=float(cfg.get("target_days", 14)))
        start = dt.date.fromisoformat(qst.get("start") or MQ.START_DEFAULT.isoformat())
        for day, slot, _f in MQ.next_slots(qst, 200, start):
            if parse_local(f"{day.isoformat()}T{slot}") > target_end:
                break
            need += 1
    reserved = MQ.reserved_ids(qst, used)
    blocked = blocked_ids(bank, reserved, qst, used)
    free_now = [q for q in bank["quotes"] if q["id"] not in reserved]
    print(f"queue: {len(future)} future item(s), {days_left} day(s) left; will add {need}")
    print(f"bank: {len(free_now)} unused quote(s), {len(blocked)} blocked by gates")
    for qid, why in sorted(blocked.items()):
        print(f"  gate blocks {qid}: {why}")

    if a.plan:
        res = set(reserved) | set(blocked)
        start = dt.date.fromisoformat(qst.get("start") or MQ.START_DEFAULT.isoformat())
        for day, slot, _f in MQ.next_slots(qst, need, start):
            key = f"{day.isoformat()}T{slot}"
            item = MQ.pick_item(fmt, bank, res, key); res.add(item["id"])
            cap = capmod.ig_caption(item["text"], qid=item["id"])
            print(f"  would add {key} {fmt} {item['id']} {capmod.still_seconds_for_slot(slot)}s: {item['text'][:70]}")
        print(f"bank after: {len(free_now) - need} unused (alert below {cfg.get('bank_low_threshold', 20)})")
        print("plan only: nothing rendered or written")
        return 0

    if a.test_render:
        tmp = Path(tempfile.mkdtemp(prefix="refill_test_"))
        res = set(reserved) | set(blocked)
        start = dt.date.fromisoformat(qst.get("start") or MQ.START_DEFAULT.isoformat())
        for day, slot, _f in MQ.next_slots(qst, a.test_render, start):
            key = f"{day.isoformat()}T{slot}"
            item = MQ.pick_item(fmt, bank, res, key); res.add(item["id"])
            plan = dict(MQ.audio_plan(fmt, key, used, qst) or {}); plan["seconds"] = capmod.still_seconds_for_slot(slot)
            rendered = MQ.render_item(fmt, item, tmp / f"test_{item['id']}", plan)
            rec = MQ.make_record(0, item, fmt, f"test_{item['id']}", key, rendered)
            mp4 = tmp / f"test_{item['id']}" / "reel.mp4"
            print(f"test-render {key} {item['id']} -> {mp4.name} {mp4.stat().st_size} bytes, {rec['audio']['seconds']}s, variant {rec['experiment']['variant']}")
            print("---- caption ----\n" + rendered["caption"] + "\n-----------------")
        shutil.rmtree(tmp, ignore_errors=True)
        print("test render only: queue state untouched")
        return 0

    quotes = {q["id"]: q for q in bank["quotes"]}
    for it, want in rerender:
        item = quotes.get(it["qid"]) or {"id": it["qid"], "text": it.get("text") or ""}
        folder = MQ.QUEUE_DIR / it["folder"]
        plan = {"mode": "music_only", "track": (it.get("audio") or {}).get("track") or (it.get("audio") or {}).get("file"), "seconds": want}
        rendered = MQ.render_item("still_reel", item, folder, plan)
        new = MQ.make_record(it["seq"], item, "still_reel", it["folder"], it["planned"], rendered)
        MQ.write_meta(folder, new, rendered)
        qst["items"][qst["items"].index(it)] = new
        MQ.save_qstate(qst); changed = True
        print(f"re-rendered seq {it['seq']} at {want}s ({new['experiment']['variant']})")

    if need:
        res = set(reserved) | set(blocked)
        start = dt.date.fromisoformat(qst.get("start") or MQ.START_DEFAULT.isoformat())
        added = []
        for day, slot, _f in list(MQ.next_slots(qst, need, start)):
            key = f"{day.isoformat()}T{slot}"
            item = MQ.pick_item(fmt, bank, res, key); res.add(item["id"])
            seq = qst["next_seq"]; folder_name = f"{seq:03d}_{item['id']}"
            folder = MQ.QUEUE_DIR / folder_name
            if folder.exists():
                shutil.rmtree(folder)
            plan = dict(MQ.audio_plan(fmt, key, used, {**qst, "items": qst["items"]}) or {})
            if fmt == "still_reel":
                plan["seconds"] = capmod.still_seconds_for_slot(slot)
            print(f"render {seq:03d} {key} {fmt} {item['id']}  {item['text'][:60]}", flush=True)
            rendered = MQ.render_item(fmt, item, folder, plan)
            rec = MQ.make_record(seq, item, fmt, folder_name, key, rendered)
            MQ.write_meta(folder, rec, rendered)
            qst["items"].append(rec); qst["next_seq"] = seq + 1
            MQ.save_qstate(qst); changed = True; added.append(rec)
        print(f"added {len(added)} item(s); queue now ends {qst['items'][-1]['planned']}")

    free_after = sum(1 for q in bank["quotes"] if q["id"] not in MQ.reserved_ids(qst, used))
    low = int(cfg.get("bank_low_threshold", 20))
    print(f"bank after: {free_after} unused line(s)")
    if free_after < low:
        try:
            import gh_api as GH
            url = GH.raise_alert("Queue refill", [f"Line bank is low: {free_after} unused lines left (threshold {low}). "
                                                  "New lines need writing (bank.json) before the queue can be refilled again."], GH.run_url())
            print(f"alert: {url}")
        except Exception as e:
            print(f"bank-low alert failed: {e}", file=sys.stderr)
    if os.environ.get("GITHUB_OUTPUT"):
        with open(os.environ["GITHUB_OUTPUT"], "a") as fh:
            fh.write(f"changed={'1' if changed else '0'}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
