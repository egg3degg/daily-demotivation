#!/usr/bin/env python3
"""Keep the Instagram queue topped up and in line with config (free, GitHub Actions).

  python3 tools/queue_refill.py --plan            # show what would change; render nothing
  python3 tools/queue_refill.py                   # apply duration changes + fill if < min_days_left
  python3 tools/queue_refill.py --force           # fill to target_days even if not short
  python3 tools/queue_refill.py --test-render 1   # render N would-be items into a temp dir (CI smoke test; no state change)
  python3 tools/queue_refill.py --rebalance-themes [--plan]  # swap ~theme_mix of items due after swap_protect_hours

1. Duration changes: an unposted still reel whose length no longer matches
   config still_seconds_by_slot (e.g. after the kill rule) is re-rendered in place
   with the same line and track. Items due within protect_hours are left alone.
2. Fill: when fewer than min_days_left days are queued, new still reels are
   rendered up to target_days, from UNUSED bank ids only (never used.json,
   published.json, queued or skipped ids), skipping lines that the dedupe gate or
   the famous-line gate flag. Captions come from captions.ig_caption (line +
   footnote second punch + 'Link in bio.' + 5 hashtags, no #shorts, no follow-beg).
3. Bank low (< bank_low_threshold unused lines) -> alert issue so new lines get written.
4. Theme mix: new fills pick unused bank lines to approach config theme_mix
   (philosophy ~20%, work ~25%). --rebalance-themes also swaps already-queued,
   unposted items due after swap_protect_hours (default 24h). Work lines are
   left alone when work is already at or above target. Length variants stay
   with the slot.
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



def _quotes(bank: dict) -> dict[str, dict]:
    return {q["id"]: q for q in bank["quotes"]}


def future_items(qst: dict, now: dt.datetime) -> list[dict]:
    return [it for it in MQ.scheduled_items(qst) if not is_posted(it) and parse_local(it["planned"]) > now]


def theme_counts(items: list[dict]) -> dict[str, int]:
    import theme_mix as tm
    out: dict[str, int] = {}
    for it in items:
        th = tm.theme_of(it)
        out[th] = out.get(th, 0) + 1
    return out


def spread_indices(n: int, k: int) -> list[int]:
    """k evenly spaced indices in range(n), used to avoid clustering swaps."""
    if k <= 0 or n <= 0:
        return []
    k = min(k, n)
    if k == 1:
        return [n // 2]
    return [round(i * (n - 1) / (k - 1)) for i in range(k)]


def scheduled_for_pick(future: list[dict], res: set[str], bank: dict, skip: set[str]) -> list[dict]:
    """Already-queued future items plus newly picked bank ids (for theme mix)."""
    quotes = _quotes(bank)
    sched = list(future)
    seen = {(it.get("id") or it.get("qid")) for it in sched}
    for i in res:
        if i in seen or i in skip or i not in quotes:
            continue
        sched.append(quotes[i])
        seen.add(i)
    return sched


def pick_next(fmt: str, bank: dict, res: set[str], key: str, future: list[dict], skip: set[str]) -> dict:
    sched = scheduled_for_pick(future, res, bank, skip)
    return MQ.pick_item(fmt, bank, res, key, scheduled=sched)


def rebalance_plan(qst: dict, bank: dict, reserved: set[str], blocked: dict[str, str],
                   now: dt.datetime, cfg: dict) -> list[tuple[dict, dict]]:
    """Pairs of (existing item, replacement quote) to move the future queue toward theme_mix."""
    import theme_mix as tm
    if not cfg.get("apply_theme_mix", True):
        return []
    tgts = tm.targets()
    if not tgts:
        return []
    protect = now + dt.timedelta(hours=float(cfg.get("swap_protect_hours", 24)))
    future = future_items(qst, now)
    if not future:
        return []
    swappable = [it for it in future if parse_local(it["planned"]) > protect]
    counts = theme_counts(future)
    n = len(future)
    taken = set(reserved) | set(blocked)
    pairs: list[tuple[dict, dict]] = []
    for theme, tgt in tgts.items():
        want = int(round(tgt * n))
        have = counts.get(theme, 0)
        need = max(0, want - have)
        if need <= 0:
            continue
        pool = [q for q in bank["quotes"] if q["id"] not in taken and tm.theme_of(q) == theme]

        def can_donate(it: dict) -> bool:
            if it["seq"] in {a["seq"] for a, _ in pairs}:
                return False
            src = tm.theme_of(it)
            if src == theme:
                return False
            src_tgt = tgts.get(src)
            src_have = counts.get(src, 0) - sum(1 for a, _ in pairs if tm.theme_of(a) == src)
            # Never take a targeted theme below its floor (keeps work at ~25%).
            if src_tgt is not None and src_have - 1 < int(round(src_tgt * n)):
                return False
            return True

        # Prefer untargeted themes (life/money/tech) so work is left alone when it is on target.
        preferred = [it for it in swappable if can_donate(it) and tm.theme_of(it) not in tgts]
        fallback = [it for it in swappable if can_donate(it) and it not in preferred]
        donors = preferred or fallback
        k = min(need, len(pool), len(donors))
        for i in spread_indices(len(donors), k):
            it = donors[i]
            if not can_donate(it) or not pool:
                # index may collide after a prior pick; take the next still-legal donor
                it = next((d for d in donors if can_donate(d)), None)
                if it is None or not pool:
                    break
            q = pool.pop(0)
            taken.add(q["id"])
            pairs.append((it, q))
    return pairs


def render_swap(qst: dict, it: dict, item: dict) -> dict:
    """Re-render a queued item in place with a new line; keep the slot's still-reel length test."""
    slot = capmod.slot_of(it["planned"])
    # Theme swaps join the still-reel length test (09:00=5s, 14:00=9s, 20:00=7s),
    # even if the slot was previously a leftover voice/music reel.
    fmt = "still_reel"
    want = capmod.still_seconds_for_slot(slot)
    folder_name = f"{it['seq']:03d}_{item['id']}"
    folder = MQ.QUEUE_DIR / folder_name
    old = MQ.QUEUE_DIR / it["folder"]
    plan = {"mode": "music_only", "track": (it.get("audio") or {}).get("track") or (it.get("audio") or {}).get("file"), "seconds": want}
    if fmt != "still_reel":
        used = MQ.load_used()
        plan = dict(MQ.audio_plan(fmt, it["planned"], used, qst) or {})
        if want:
            plan["seconds"] = want
    if folder.exists() and folder != old:
        shutil.rmtree(folder)
    rendered = MQ.render_item(fmt, item, folder, plan)
    rec = MQ.make_record(it["seq"], item, fmt, folder_name, it["planned"], rendered)
    MQ.write_meta(folder, rec, rendered)
    if old.exists() and old != folder:
        shutil.rmtree(old)
    qst["items"][qst["items"].index(it)] = rec
    MQ.save_qstate(qst)
    return rec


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
    ap.add_argument("--rebalance-themes", action="store_true",
                    help="swap queued items due after swap_protect_hours to approach theme_mix")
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

    swaps = rebalance_plan(qst, bank, reserved, blocked, now, cfg) if a.rebalance_themes else []
    future = future_items(qst, now)
    mix_now = theme_counts(future)
    raw_mix = {k: v for k, v in (apc.get("theme_mix") or {}).items() if not str(k).startswith("_")}
    print(f"theme mix now: {mix_now} over {len(future)} future item(s); targets {raw_mix}")
    print(f"theme swaps: {len(swaps)}")
    for it, q in swaps:
        print(f"  would swap seq {it['seq']} {it['planned']} {it['qid']} -> {q['id']}: {q['text'][:70]}")

    if a.plan:
        res = set(reserved) | set(blocked)
        start = dt.date.fromisoformat(qst.get("start") or MQ.START_DEFAULT.isoformat())
        for day, slot, _f in MQ.next_slots(qst, need, start):
            key = f"{day.isoformat()}T{slot}"
            item = pick_next(fmt, bank, res, key, future, set(reserved)|set(blocked)); res.add(item["id"])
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
            item = pick_next(fmt, bank, res, key, future, set(reserved)|set(blocked)); res.add(item["id"])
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

    if swaps:
        for it, q in swaps:
            # re-read the live record in case a duration re-render just replaced it
            live = next(x for x in qst["items"] if x["seq"] == it["seq"])
            rec = render_swap(qst, live, q)
            changed = True
            print(f"swapped seq {rec['seq']} {rec['planned']} {it['qid']} -> {rec['qid']} "
                  f"{(rec.get('audio') or {}).get('seconds')}s {rec['experiment']['variant']}: {rec['text'][:60]}")
        future = future_items(qst, now)

    if need:
        res = set(reserved) | set(blocked)
        start = dt.date.fromisoformat(qst.get("start") or MQ.START_DEFAULT.isoformat())
        added = []
        for day, slot, _f in list(MQ.next_slots(qst, need, start)):
            key = f"{day.isoformat()}T{slot}"
            item = pick_next(fmt, bank, res, key, future, set(reserved)|set(blocked)); res.add(item["id"])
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
