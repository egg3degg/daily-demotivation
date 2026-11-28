#!/usr/bin/env python3
"""Pre-render a manual Instagram/Facebook post queue for browser posting.

Instagram and Facebook are posted by hand through the box browser while the
Meta Graph API is blocked. This tool prepares a week of media ahead of time
so each live post is just an upload + paste, not a render.

Usage:
  python3 tools/manual_queue.py fill [--n 9] [--min 6] [--start 2026-11-29]
      Pre-render the next N posts. No-op if at least --min unposted items
      already exist. Defaults (--min 6 --n 9) are the mid-week safety net;
      fill a week with:  python3 tools/manual_queue.py fill --n 21
  python3 tools/manual_queue.py next
      Print JSON for the oldest unposted item. Exit 3 if the queue is empty.
  python3 tools/manual_queue.py done <seq> [--ig URL] [--fb URL]
      Mark a queue item posted, record the public URLs, and sync the quote
      into state/used.json so it is not used again on IG/FB (and so YouTube
      will not pick the same line the same day once this post is done).
  python3 tools/manual_queue.py week
      Print the planned schedule (date, slot 09/14/20 IST, qid, type, status).
"""
from __future__ import annotations

import argparse, json, os, random, shutil, sys, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import generate as g
import audio as A

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SLOTS = ["09:00", "14:00", "20:00"]
START_DEFAULT = dt.date(2026, 11, 29)
# First posts already live (or reserved): launch reel, planned then swapped
# first quote, the quote that actually went up, and q011.
SKIP_IDS = frozenset({"q019", "q002", "q075", "q011"})
QUEUE_DIR = ROOT / "manual_queue"
STATE_PATH = QUEUE_DIR / "state.json"
CTA_FOLLOW = f"Follow {g.HANDLE} for your daily dose of demotivation. 🫠"
CTA_LINK = "Link in bio."
IG_CAPTION_LIMIT = 2200


def load_qstate() -> dict:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text())
    return {"start": START_DEFAULT.isoformat(), "slots": list(SLOTS), "next_seq": 1, "items": []}


def save_qstate(st: dict) -> None:
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STATE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(st, indent=2) + "\n")
    tmp.replace(STATE_PATH)


def published_ids() -> set[str]:
    ids = set()
    pub = ROOT / "state" / "published.json"
    if pub.exists():
        for rec in json.loads(pub.read_text()).values():
            if rec.get("item"):
                ids.add(rec["item"])
    return ids


def reserved_ids(qst: dict, used: dict) -> set[str]:
    ids = set(used.get("used", [])) | SKIP_IDS | published_ids()
    for it in qst["items"]:
        ids.add(it["qid"])
    return ids


def kind_for(day: dt.date, slot: str, start: dt.date) -> str:
    """2 reels : 1 quote each day; the quote slot rotates 14:00 → 20:00 → 09:00."""
    quote_slot = SLOTS[(((day - start).days) + 1) % 3]
    return "quote" if slot == quote_slot else "reel"


def next_slots(qst: dict, n: int, start: dt.date):
    """Yield the next n (day, slot, kind) after the last planned item, or from start."""
    if qst["items"]:
        last = dt.datetime.fromisoformat(qst["items"][-1]["planned"])
        day, slot = last.date(), last.strftime("%H:%M")
        si = SLOTS.index(slot) + 1
        if si >= len(SLOTS):
            day = day + dt.timedelta(days=1)
            si = 0
    else:
        day, si = start, 0
    for _ in range(n):
        slot = SLOTS[si]
        yield day, slot, kind_for(day, slot, start)
        si += 1
        if si >= len(SLOTS):
            day = day + dt.timedelta(days=1)
            si = 0


def pick_item(kind: str, bank: dict, reserved: set[str], key: str) -> dict:
    quotes = bank["quotes"]
    if kind == "reel":
        pool = [q for q in quotes if g.reel_ok(q) and q["id"] not in reserved]
    else:
        free = [q for q in quotes if q["id"] not in reserved]
        # Prefer longer lines for stills so short, reel-friendly lines stay available.
        pool = [q for q in free if not g.reel_ok(q)] or free
    if not pool:
        sys.exit(f"bank exhausted for kind={kind}; run refill.py or lower --n")
    return random.Random(key).choice(sorted(pool, key=lambda x: x["id"]))


def build_caption(kind: str, text: str, credit: str | None = None) -> str:
    tags = g.HASHTAGS + (" #shorts" if kind == "reel" else "")
    cap = f"{text.strip()}\n\n{CTA_FOLLOW}\n{CTA_LINK}\n\n{tags}"
    if credit:
        cap += f"\n\nMusic: {credit}"
    if len(cap) > IG_CAPTION_LIMIT:
        sys.exit(f"caption is {len(cap)} chars, over Instagram's {IG_CAPTION_LIMIT} limit")
    return cap


def audio_plan(key: str, used: dict, qst: dict) -> dict:
    rnd = random.Random("audio" + key)
    hist = list(used.get("reel_audio", []))
    for it in qst["items"]:
        if it.get("audio"):
            hist.append(it["audio"])
    mode = A.pick_mode(rnd, [h.get("mode") for h in hist if h.get("mode")])
    return {
        "mode": mode,
        "voice": A.pick_voice(rnd),
        "track": A.pick_track(rnd, mode, [h.get("file") for h in hist[-6:]]),
        "sfx_recent": [x for h in hist[-3:] for x in h.get("sfx", [])],
    }


def render_item(kind: str, item: dict, folder: Path, plan: dict | None) -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    files = g.run(kind, item, str(folder), track=False, plan=plan)
    src = Path(files[0])
    dest_name = "reel.mp4" if kind == "reel" else "quote.jpg"
    dest = folder / dest_name
    if src.resolve() != dest.resolve():
        if dest.exists():
            dest.unlink()
        src.rename(dest)
    credit = None
    audio_meta = None
    leftover = folder / f"{item['id']}_reel_audio.json"
    if leftover.exists():
        audio_meta = json.loads(leftover.read_text())
        leftover.unlink()
        if audio_meta.get("track"):
            lib = {t["title"]: t for t in A.library()}
            track = lib.get(audio_meta["track"])
            if track:
                credit = track["credit"]
                audio_meta["file"] = track["file"]
    gen_cap = folder / f"{item['id']}_{kind}_caption.txt"
    if gen_cap.exists():
        gen_cap.unlink()
    cap = build_caption(kind, item["text"], credit)
    (folder / "caption.txt").write_text(cap + "\n")
    return {"media": dest_name, "caption": cap, "audio": audio_meta, "credit": credit}


def cmd_fill(args) -> int:
    start = dt.date.fromisoformat(args.start) if args.start else START_DEFAULT
    qst = load_qstate()
    unposted = [it for it in qst["items"] if it.get("status") != "posted"]
    if len(unposted) >= args.min:
        print(f"no-op: {len(unposted)} unposted item(s) already queued (>= --min {args.min})")
        return 0
    used = g.load_state()
    bank = g.load_bank()
    reserved = reserved_ids(qst, used)
    added = []
    for day, slot, kind in next_slots(qst, args.n, start):
        key = f"{day.isoformat()}T{slot}"
        item = pick_item(kind, bank, reserved, key)
        reserved.add(item["id"])
        seq = qst["next_seq"]
        folder_name = f"{seq:03d}_{item['id']}"
        folder = QUEUE_DIR / folder_name
        if folder.exists():
            shutil.rmtree(folder)
        plan = audio_plan(key, used, {**qst, "items": qst["items"] + added}) if kind == "reel" else None
        print(f"render {seq:03d} {key} {kind:5} {item['id']}  {item['text'][:60]}", flush=True)
        rendered = render_item(kind, item, folder, plan)
        rec = {
            "seq": seq,
            "qid": item["id"],
            "kind": kind,
            "folder": folder_name,
            "planned": key,
            "status": "queued",
            "ig": None,
            "fb": None,
            "posted_at": None,
            "text": item["text"],
            "caption_chars": len(rendered["caption"]),
        }
        if rendered["audio"]:
            rec["audio"] = {
                "mode": rendered["audio"].get("mode"),
                "file": rendered["audio"].get("file"),
                "track": rendered["audio"].get("track"),
                "sfx": rendered["audio"].get("sfx") or [],
                "voice": rendered["audio"].get("voice"),
                "seconds": rendered["audio"].get("seconds"),
            }
        meta = {
            **rec,
            "media": rendered["media"],
            "credit": rendered["credit"],
            "audio_full": rendered["audio"],
        }
        (folder / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")
        added.append(rec)
        qst["items"].append(rec)
        qst["next_seq"] = seq + 1
        save_qstate(qst)  # persist after each render so a crash keeps earlier work
    print(f"filled {len(added)} item(s); {sum(1 for it in qst['items'] if it.get('status') != 'posted')} unposted")
    return 0


def cmd_next(args) -> int:
    qst = load_qstate()
    pending = [it for it in qst["items"] if it.get("status") != "posted"]
    if not pending:
        print("queue is empty", file=sys.stderr)
        return 3
    it = pending[0]
    folder = QUEUE_DIR / it["folder"]
    media_name = "reel.mp4" if it["kind"] == "reel" else "quote.jpg"
    media = folder / media_name
    cap_path = folder / "caption.txt"
    out = {
        "seq": it["seq"],
        "qid": it["qid"],
        "type": it["kind"],
        "planned": it["planned"],
        "slot": it["planned"].split("T", 1)[1],
        "folder": str(folder),
        "media": str(media),
        "caption_path": str(cap_path),
        "caption": cap_path.read_text() if cap_path.exists() else "",
        "caption_chars": it.get("caption_chars") or (len(cap_path.read_text()) if cap_path.exists() else 0),
        "text": it.get("text"),
        "audio": it.get("audio"),
    }
    json.dump(out, sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


def cmd_done(args) -> int:
    qst = load_qstate()
    try:
        seq = int(str(args.seq).lstrip("0") or "0")
    except ValueError:
        sys.exit(f"bad seq: {args.seq}")
    rec = next((it for it in qst["items"] if it["seq"] == seq), None)
    if rec is None:
        sys.exit(f"no queue item with seq {seq}")
    rec["status"] = "posted"
    rec["ig"] = args.ig or rec.get("ig")
    rec["fb"] = args.fb or rec.get("fb")
    rec["posted_at"] = dt.datetime.now(IST).isoformat(timespec="seconds")
    save_qstate(qst)
    used = g.load_state()
    if rec["qid"] not in used.setdefault("used", []):
        used["used"].append(rec["qid"])
    used.setdefault("history", []).append({
        "id": rec["qid"],
        "kind": rec["kind"],
        "slot": f"manual-ig-fb:{rec['planned']}",
        "ig": rec.get("ig"),
        "fb": rec.get("fb"),
    })
    if rec.get("audio"):
        used.setdefault("reel_audio", []).append({
            "slot": f"manual-ig-fb:{rec['planned']}",
            "mode": rec["audio"].get("mode"),
            "file": rec["audio"].get("file"),
            "sfx": rec["audio"].get("sfx") or [],
        })
    g.save_state(used)
    meta_path = QUEUE_DIR / rec["folder"] / "meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text())
        meta.update({k: rec[k] for k in ("status", "ig", "fb", "posted_at")})
        meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    print(json.dumps({k: rec[k] for k in ("seq", "qid", "kind", "planned", "status", "ig", "fb", "posted_at")}, indent=2))
    return 0


def cmd_week(args) -> int:
    qst = load_qstate()
    if not qst["items"]:
        print("queue is empty — run:  python3 tools/manual_queue.py fill --n 21")
        return 0
    print("# Daily Dose of Demotivation — IG/FB manual queue (Asia/Calcutta)")
    print(f"{'date':<22} {'slot':<6} {'type':<6} {'qid':<6} {'status':<8} text")
    for it in qst["items"]:
        day, slot = it["planned"].split("T")
        d = dt.date.fromisoformat(day)
        label = d.strftime("%a %Y-%m-%d")
        text = (it.get("text") or "")[:48]
        print(f"{label:<22} {slot:<6} {it['kind']:<6} {it['qid']:<6} {it.get('status','?'):<8} {text}")
    queued = sum(1 for it in qst["items"] if it.get("status") != "posted")
    posted = sum(1 for it in qst["items"] if it.get("status") == "posted")
    print(f"# {len(qst['items'])} planned, {queued} unposted, {posted} posted")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_fill = sub.add_parser("fill", help="pre-render the next N posts")
    p_fill.add_argument("--n", type=int, default=9, help="how many new items to render (default 9)")
    p_fill.add_argument("--min", type=int, default=6, help="no-op if at least this many are already unposted (default 6)")
    p_fill.add_argument("--start", default=START_DEFAULT.isoformat(), help="first planned day (default 2026-11-29)")
    p_fill.set_defaults(func=cmd_fill)

    p_next = sub.add_parser("next", help="print JSON for the oldest unposted item")
    p_next.set_defaults(func=cmd_next)

    p_done = sub.add_parser("done", help="mark a seq as posted and record URLs")
    p_done.add_argument("seq")
    p_done.add_argument("--ig", default=None, help="Instagram post URL")
    p_done.add_argument("--fb", default=None, help="Facebook post URL")
    p_done.set_defaults(func=cmd_done)

    p_week = sub.add_parser("week", help="print the planned schedule")
    p_week.set_defaults(func=cmd_week)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
