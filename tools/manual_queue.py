#!/usr/bin/env python3
"""Pre-render a manual Instagram/Facebook post queue for browser posting.

Instagram and Facebook are posted by hand through the box browser while the
Meta Graph API is blocked. This tool prepares a week of media ahead of time
so each live post is just an upload + paste, not a render.

The week is a format experiment (voice reel, music-only reel, still reel,
carousel, quote image, hot take), spread across 09:00 / 14:00 / 20:00 IST
so time of day does not confound the results.

Usage:
  python3 tools/manual_queue.py fill [--n 9] [--min 6] [--start 2026-11-29]
      Pre-render the next N posts, following the format rotation. No-op if
      at least --min unposted items already exist. Fill a week with --n 21.
  python3 tools/manual_queue.py next
      Print JSON for the oldest unposted item (format + file paths in order).
      Exit 3 if the queue is empty.
  python3 tools/manual_queue.py done <seq> [--ig URL] [--fb URL] [--ig-id ID] [--fb-id ID]
      Mark a queue item posted, record the public URLs (and Graph media ids),
      keep the format, and sync the id into state/used.json.
  python3 tools/manual_queue.py week
      Print the planned schedule (date, slot, format, qid, status).
  python3 tools/manual_queue.py stats
      List posted items by format with ig/fb URLs, for the weekly review.
"""
from __future__ import annotations

import argparse, json, os, random, shutil, sys, datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import captions as capmod
# generate/audio pull in Pillow, numpy, Kokoro, etc. Import them lazily so the
# CI poster (and `done`) only need the stdlib + requests.

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SLOTS = ["09:00", "14:00", "20:00"]
START_DEFAULT = dt.date(2026, 11, 29)
SKIP_IDS = frozenset({"q019", "q002", "q075", "q011"})
QUEUE_DIR = ROOT / "manual_queue"
STATE_PATH = QUEUE_DIR / "state.json"
USED_PATH = ROOT / "state" / "used.json"
HANDLE = "@the.daily.demotivation"
CTA_LINK = capmod.CTA_LINK
IG_CAPTION_LIMIT = capmod.IG_CAPTION_LIMIT

# 7-day experiment cycle, 3 slots/day. Each format lands at different clock
# times and on different weekdays. fill() keeps cycling this for later weeks.
FORMAT_WEEK = [
    "music_reel", "quote", "voice_reel",       # Sun
    "still_reel", "music_reel", "carousel",    # Mon
    "quote", "carousel", "voice_reel",         # Tue
    "music_reel", "hot_take", "still_reel",    # Wed
    "carousel", "voice_reel", "quote",         # Thu
    "still_reel", "carousel", "hot_take",      # Fri
    "voice_reel", "still_reel", "music_reel",  # Sat
]
REEL_FORMATS = frozenset({"voice_reel", "music_reel", "still_reel"})
FORMATS = ("voice_reel", "music_reel", "still_reel", "carousel", "quote", "hot_take")


def load_qstate() -> dict:
    if STATE_PATH.exists():
        return json.loads(STATE_PATH.read_text())
    return {"start": START_DEFAULT.isoformat(), "slots": list(SLOTS), "next_seq": 1, "items": []}


def save_qstate(st: dict) -> None:
    QUEUE_DIR.mkdir(parents=True, exist_ok=True)
    tmp = STATE_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(st, indent=2) + "\n")
    tmp.replace(STATE_PATH)



def _generate():
    import generate as g
    return g


def _audio():
    import audio as A
    return A


def load_used() -> dict:
    if USED_PATH.exists():
        return json.loads(USED_PATH.read_text())
    return {"used": [], "history": []}


def save_used(used: dict) -> None:
    USED_PATH.parent.mkdir(parents=True, exist_ok=True)
    tmp = USED_PATH.with_suffix(".json.tmp")
    tmp.write_text(json.dumps(used, indent=1) + "\n")
    tmp.replace(USED_PATH)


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


def format_for(day: dt.date, slot: str, start: dt.date) -> str:
    return FORMAT_WEEK[(((day - start).days) % 7) * 3 + SLOTS.index(slot)]


def kind_of(fmt: str) -> str:
    if fmt in REEL_FORMATS:
        return "reel"
    return fmt  # carousel, quote, hot_take


def scheduled_items(qst: dict) -> list:
    """Queue items that belong to the 09/14/20 IST schedule (exclude bonus/test posts)."""
    return [it for it in qst["items"] if not it.get("bonus")]


def slots_for_day(day) -> list:
    """Scheduled clock slots for a day: 09/14/20 IST through 25 Dec 2026, 09/20 IST from 26 Dec 2026."""
    import autopilot_config as apc
    return apc.slots_for_day(day, "ig")


def next_slots(qst: dict, n: int, start: dt.date):
    """Yield the next n (day, slot, format) after the last planned item, or from start.
    Follows the slot calendar (2 slots/day from 26 Dec 2026)."""
    sched = scheduled_items(qst)
    if sched:
        last = max(dt.datetime.fromisoformat(it["planned"]) for it in sched)
        day, slot = last.date(), last.strftime("%H:%M")
        todays = slots_for_day(day)
        later = [i for i, x in enumerate(todays) if x > slot]
        if slot in todays and todays.index(slot) + 1 < len(todays):
            si = todays.index(slot) + 1
        elif later:
            si = later[0]
        else:
            day = day + dt.timedelta(days=1)
            si = 0
    else:
        day, si = start, 0
    for _ in range(n):
        todays = slots_for_day(day)
        slot = todays[si]
        yield day, slot, format_for(day, slot, start)
        si += 1
        if si >= len(todays):
            day = day + dt.timedelta(days=1)
            si = 0


def pick_item(fmt: str, bank: dict, reserved: set[str], key: str, scheduled: list | None = None) -> dict:
    """Pick an unused bank item for fmt. Quote/reel formats follow config theme_mix."""
    import theme_mix as tm
    g = _generate()
    if fmt == "carousel":
        pool = [c for c in bank["carousels"] if c["id"] not in reserved]
        if not pool:
            sys.exit("bank exhausted for carousels; run refill.py or lower --n")
        return random.Random(key).choice(sorted(pool, key=lambda x: x["id"]))
    if fmt == "hot_take":
        takes = bank.get("hot_takes") or []
        pool = [h for h in takes if h["id"] not in reserved]
        if not pool:
            # fall back to unused punchy quotes
            pool = [q for q in bank["quotes"] if q["id"] not in reserved and g.reel_ok(q)]
        if not pool:
            sys.exit("bank exhausted for hot takes")
        return random.Random(key).choice(sorted(pool, key=lambda x: x["id"]))
    quotes = bank["quotes"]
    if fmt in ("voice_reel", "music_reel"):
        pool = [q for q in quotes if g.reel_ok(q) and q["id"] not in reserved]
        prefer_long = False
    else:  # still_reel or quote: all unused quotes; theme mix may pick philosophy (reel_ok true)
        pool = [q for q in quotes if q["id"] not in reserved]
        prefer_long = True
    # 13 Dec: never refill the IG queue with bank lines marked "held" while other lines exist.
    pool = [q for q in pool if not q.get("held")] or pool
    if not pool:
        sys.exit(f"bank exhausted for format={fmt}; run refill.py or lower --n")
    return tm.pick(pool, key, scheduled or [], prefer_not_reel_ok=prefer_long)


def build_caption(fmt: str, text: str, credit: str | None = None, qid: str | None = None) -> str:
    """IG caption: line, optional short punch, short CTA, 2–3 hashtags. No follow-beg, no #shorts, no questions."""
    try:
        return capmod.ig_caption(text, qid=qid, credit=credit, is_reel=(fmt in REEL_FORMATS))
    except ValueError as e:
        sys.exit(str(e))


def audio_plan(fmt: str, key: str, used: dict, qst: dict) -> dict | None:
    A = _audio()
    if fmt not in REEL_FORMATS:
        return None
    rnd = random.Random("audio" + key)
    hist = list(used.get("reel_audio", []))
    for it in qst["items"]:
        if it.get("audio"):
            hist.append(it["audio"])
    mode = "voice_music" if fmt == "voice_reel" else "music_only"
    return {
        "mode": mode,
        "voice": A.pick_voice(rnd) if fmt == "voice_reel" else None,
        "track": A.pick_track(rnd, mode, [h.get("file") for h in hist[-6:]]),
        "sfx_recent": [x for h in hist[-3:] for x in h.get("sfx", [])],
    }


def tidy_media(folder: Path, fmt: str, item: dict, files: list[str]) -> list[str]:
    """Normalise output names: reel.mp4, quote.jpg, hot_take.jpg, slide1.jpg..."""
    names = []
    if fmt == "carousel":
        for i, src in enumerate(files, 1):
            dest = folder / f"slide{i}.jpg"
            sp = Path(src)
            if sp.resolve() != dest.resolve():
                if dest.exists():
                    dest.unlink()
                sp.rename(dest)
            names.append(dest.name)
    elif fmt in REEL_FORMATS:
        dest = folder / "reel.mp4"
        sp = Path(files[0])
        if sp.resolve() != dest.resolve():
            if dest.exists():
                dest.unlink()
            sp.rename(dest)
        names.append(dest.name)
    elif fmt == "hot_take":
        dest = folder / "hot_take.jpg"
        sp = Path(files[0])
        if sp.resolve() != dest.resolve():
            if dest.exists():
                dest.unlink()
            sp.rename(dest)
        names.append(dest.name)
    else:
        dest = folder / "quote.jpg"
        sp = Path(files[0])
        if sp.resolve() != dest.resolve():
            if dest.exists():
                dest.unlink()
            sp.rename(dest)
        names.append(dest.name)
    leftover = folder / f"{item['id']}_reel_audio.json"
    gen_cap = folder / f"{item['id']}_{fmt}_caption.txt"
    # generate.py uses render kind in the caption filename
    for pat in (f"{item['id']}_*_caption.txt", f"{item['id']}_reel_audio.json"):
        for pth in folder.glob(pat.split("/")[-1] if "/" not in pat else pat):
            pass
    for pth in folder.iterdir():
        if pth.name.endswith("_caption.txt") or pth.name.endswith("_reel_audio.json"):
            # audio json is handled by caller; leave it to be read then deleted
            if pth.name.endswith("_caption.txt"):
                pth.unlink()
    return names


def render_item(fmt: str, item: dict, folder: Path, plan: dict | None) -> dict:
    g = _generate()
    A = _audio()
    folder.mkdir(parents=True, exist_ok=True)
    render_kind = {"voice_reel": "reel", "music_reel": "reel", "still_reel": "still_reel",
                   "carousel": "carousel", "quote": "quote", "hot_take": "hot_take"}[fmt]
    payload = dict(item)
    if fmt == "carousel":
        payload["append_cta"] = True
    files = g.run(render_kind, payload, str(folder), track=False, plan=plan, append_cta=(fmt == "carousel"))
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
                audio_meta["file"] = track.get("file") or audio_meta.get("file")
        if not credit and audio_meta.get("file"):
            # still_reel stores file on the meta already
            lib = {t["file"]: t for t in A.library()}
            track = lib.get(audio_meta["file"])
            if track:
                credit = track["credit"]
    names = tidy_media(folder, fmt, item, files)
    text = item.get("text") or item.get("title") or (item.get("slides") or [""])[0]
    if fmt == "carousel":
        slides = list(item["slides"])
        if slides[-1].strip().lower().rstrip(".") != "link in bio":
            slides = slides + ["Link in bio."]
        text = item["title"] + "\n" + "\n".join(slides)
    cap = build_caption(fmt, text, credit, qid=item.get("id"))
    (folder / "caption.txt").write_text(cap + "\n")
    return {"media": names, "caption": cap, "audio": audio_meta, "credit": credit}


def media_files(it: dict, folder: Path) -> list[Path]:
    fmt = it.get("format") or ("music_reel" if (it.get("audio") or {}).get("mode") == "music_only"
                               else "voice_reel" if it.get("kind") == "reel" else it.get("kind") or "quote")
    if fmt == "carousel" or it.get("kind") == "carousel":   # v3_poster_carousel on Instagram is kind carousel
        return sorted(folder.glob("slide*.jpg"), key=lambda p: int("".join(c for c in p.stem if c.isdigit()) or "0"))
    if fmt in REEL_FORMATS or it.get("kind") == "reel":
        p = folder / "reel.mp4"
        return [p] if p.exists() else []
    if fmt == "hot_take":
        p = folder / "hot_take.jpg"
        return [p] if p.exists() else list(folder.glob("*.jpg"))
    p = folder / "quote.jpg"
    return [p] if p.exists() else []


def item_text(item: dict) -> str:
    return item.get("text") or item.get("title") or ""


def cmd_fill(args) -> int:
    g = _generate()
    start = dt.date.fromisoformat(args.start) if args.start else START_DEFAULT
    qst = load_qstate()
    unposted = [it for it in scheduled_items(qst) if it.get("status") != "posted"]
    if len(unposted) >= args.min:
        print(f"no-op: {len(unposted)} unposted item(s) already queued (>= --min {args.min})")
        return 0
    used = g.load_state()
    bank = g.load_bank()
    reserved = reserved_ids(qst, used)
    added = []
    for day, slot, fmt in next_slots(qst, args.n, start):
        if getattr(args, "only", None):
            fmt = args.only   # e.g. still_reel: the format that performs best on IG
        key = f"{day.isoformat()}T{slot}"
        item = pick_item(fmt, bank, reserved, key, scheduled=qst["items"] + added)
        reserved.add(item["id"])
        seq = qst["next_seq"]
        folder_name = f"{seq:03d}_{item['id']}"
        folder = QUEUE_DIR / folder_name
        if folder.exists():
            shutil.rmtree(folder)
        plan = audio_plan(fmt, key, used, {**qst, "items": qst["items"] + added})
        if fmt == "still_reel":
            plan = dict(plan or {})
            plan["seconds"] = capmod.still_seconds_for_slot(slot)
        preview = item_text(item).replace("\n", " ")[:60]
        print(f"render {seq:03d} {key} {fmt:11} {item['id']}  {preview}", flush=True)
        rendered = render_item(fmt, item, folder, plan)
        rec = make_record(seq, item, fmt, folder_name, key, rendered)
        write_meta(folder, rec, rendered)
        added.append(rec)
        qst["items"].append(rec)
        qst["next_seq"] = seq + 1
        save_qstate(qst)
    print(f"filled {len(added)} item(s); {sum(1 for it in qst['items'] if it.get('status') != 'posted')} unposted")
    return 0


def cmd_restill(args) -> int:
    """Re-render queued (unposted) non-still items in place as still reels with fresh bank lines."""
    g = _generate()
    qst = load_qstate()
    used = g.load_state()
    bank = g.load_bank()
    reserved = reserved_ids(qst, used)
    for raw in args.seqs:
        seq = int(raw)
        rec = next((it for it in qst["items"] if it["seq"] == seq), None)
        if rec is None or rec.get("status") == "posted":
            sys.exit(f"seq {seq}: missing or already posted")
        fmt = "still_reel"
        key = rec["planned"]
        item = pick_item(fmt, bank, reserved, key, scheduled=qst["items"])
        reserved.add(item["id"])
        folder_name = f"{seq:03d}_{item['id']}"
        folder = QUEUE_DIR / folder_name
        old = QUEUE_DIR / rec["folder"]
        plan = audio_plan(fmt, key, used, qst)
        print(f"restill {seq:03d} {key} {rec['qid']} ({rec.get('format')}) -> {item['id']} {item_text(item)[:60]}", flush=True)
        rendered = render_item(fmt, item, folder, plan)
        new = make_record(seq, item, fmt, folder_name, key, rendered)
        write_meta(folder, new, rendered)
        if old.exists() and old != folder:
            shutil.rmtree(old)
        qst["items"][qst["items"].index(rec)] = new
        save_qstate(qst)
    return 0


def cmd_rerender(args) -> int:
    """Re-render queued still reels in place (same line, same track, new duration / typography / caption).

    Voice holdouts get a caption-only rewrite. Listed --skip seqs are left
    completely untouched (used to protect a live slot).
    """
    g = _generate()
    qst = load_qstate()
    bank = g.load_bank()
    quotes = {q["id"]: q for q in bank["quotes"]}
    skip = {int(s) for s in (args.skip or [])}
    n_video = n_caption = n_skip = 0
    for rec in qst["items"]:
        if rec.get("status") == "posted" or rec.get("bonus"):
            continue
        seq = int(rec["seq"])
        if seq in skip:
            print(f"skip {seq:03d} {rec.get('planned')} {rec.get('qid')} (protected)", flush=True)
            n_skip += 1
            continue
        fmt = rec.get("format") or rec.get("kind")
        folder = QUEUE_DIR / rec["folder"]
        item = quotes.get(rec["qid"])
        if item is None:
            item = {"id": rec["qid"], "text": rec.get("text") or ""}
        if fmt == "voice_reel":
            credit = None
            if rec.get("audio") and rec["audio"].get("file"):
                A = _audio()
                lib = {t["file"]: t for t in A.library()}
                tr = lib.get(rec["audio"]["file"])
                if tr:
                    credit = tr["credit"]
            cap = build_caption(fmt, item_text(item), credit, qid=item["id"])
            (folder / "caption.txt").write_text(cap + "\n")
            rec["caption_chars"] = len(cap)
            rec["experiment"] = capmod.experiment_record(
                rec["planned"], fmt, rec["qid"], rec.get("text") or "",
                seconds=(rec.get("audio") or {}).get("seconds"),
            )
            write_meta(folder, rec, {"credit": credit, "audio": rec.get("audio"), "caption": cap})
            print(f"caption {seq:03d} {rec['planned']} {rec['qid']} voice holdout", flush=True)
            n_caption += 1
            save_qstate(qst)
            continue
        if fmt != "still_reel":
            print(f"skip {seq:03d} {rec.get('qid')} format={fmt} (not a still reel)", flush=True)
            n_skip += 1
            continue
        slot = capmod.slot_of(rec["planned"])
        seconds = capmod.still_seconds_for_slot(slot)
        plan = None
        if rec.get("audio"):
            plan = {
                "mode": "music_only",
                "track": rec["audio"].get("track") or rec["audio"].get("file"),
                "seconds": seconds,
            }
        else:
            plan = {"mode": "music_only", "seconds": seconds}
        print(f"rerender {seq:03d} {rec['planned']} {rec['qid']} {seconds}s {capmod.still_variant_for_slot(slot)}", flush=True)
        rendered = render_item(fmt, item, folder, plan)
        new = make_record(seq, item, fmt, rec["folder"], rec["planned"], rendered)
        write_meta(folder, new, rendered)
        qst["items"][qst["items"].index(rec)] = new
        n_video += 1
        save_qstate(qst)
    print(f"rerendered {n_video} still reel(s); captions-only {n_caption}; skipped {n_skip}")
    return 0


def make_record(seq: int, item: dict, fmt: str, folder_name: str, key: str, rendered: dict) -> dict:
    rec = {
        "seq": seq,
        "qid": item["id"],
        "format": fmt,
        "kind": kind_of(fmt),
        "folder": folder_name,
        "planned": key,
        "status": "queued",
        "ig": None,
        "fb": None,
        "posted_at": None,
        "text": item_text(item),
        "caption_chars": len(rendered["caption"]),
        "files": rendered["media"],
    }
    if item.get("title"):
        rec["title"] = item["title"]
    if item.get("slides"):
        rec["slides"] = item["slides"]
    if rendered["audio"]:
        rec["audio"] = {
            "mode": rendered["audio"].get("mode"),
            "file": rendered["audio"].get("file"),
            "track": rendered["audio"].get("track"),
            "sfx": rendered["audio"].get("sfx") or [],
            "voice": rendered["audio"].get("voice"),
            "seconds": rendered["audio"].get("seconds"),
        }
    rec["experiment"] = capmod.experiment_record(
        key, fmt, item["id"], rec["text"],
        seconds=(rec.get("audio") or {}).get("seconds"),
    )
    return rec


def write_meta(folder: Path, rec: dict, rendered: dict) -> None:
    meta = {**rec, "credit": rendered.get("credit"), "audio_full": rendered.get("audio")}
    (folder / "meta.json").write_text(json.dumps(meta, indent=2) + "\n")


def cmd_next(args) -> int:
    qst = load_qstate()
    pending = [it for it in scheduled_items(qst) if it.get("status") != "posted"]
    if not pending:
        print("queue is empty", file=sys.stderr)
        return 3
    it = pending[0]
    folder = QUEUE_DIR / it["folder"]
    files = [str(p) for p in media_files(it, folder)]
    cap_path = folder / "caption.txt"
    fmt = it.get("format") or it.get("kind")
    if str(fmt).startswith("v3_"):   # formats v3: posted by kind (reel.mp4 or slide_N.jpg)
        fmt = "carousel" if it.get("kind") == "carousel" else "voice_reel"
    out = {
        "seq": it["seq"],
        "qid": it["qid"],
        "format": fmt,
        "type": it.get("kind") or kind_of(fmt),
        "planned": it["planned"],
        "slot": it["planned"].split("T", 1)[1],
        "folder": str(folder),
        "files": files,
        "media": files[0] if len(files) == 1 else files,
        "caption_path": str(cap_path),
        "caption": cap_path.read_text() if cap_path.exists() else "",
        "caption_chars": it.get("caption_chars") or (len(cap_path.read_text()) if cap_path.exists() else 0),
        "text": it.get("text"),
        "audio": it.get("audio"),
    }
    if fmt == "carousel":
        out["upload_hint"] = "Instagram web: Create → Post, then multi-select slide1.jpg… in one file picker (in order). Do not add slides one at a time. Facebook: photo post, attach the slides in the same order."
    elif fmt in REEL_FORMATS:
        out["upload_hint"] = "Instagram: create a Reel (not a photo) and upload reel.mp4. Audio is already mixed; do not add in-app music. Facebook: Reel, same file."
    elif fmt == "hot_take":
        out["upload_hint"] = "Instagram: single photo post (4:5). Facebook: photo post."
    else:
        out["upload_hint"] = "Instagram: single photo post (4:5). Sharing to Stories will crop; reels/still reels are already 9:16."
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
    if getattr(args, "ig_id", None):
        rec["ig_id"] = args.ig_id
    if getattr(args, "fb_id", None):
        rec["fb_id"] = args.fb_id
    rec["posted_at"] = dt.datetime.now(IST).isoformat(timespec="seconds")
    rec["format"] = rec.get("format") or rec.get("kind")
    save_qstate(qst)
    used = load_used()
    if rec["qid"] not in used.setdefault("used", []):
        used["used"].append(rec["qid"])
    used.setdefault("history", []).append({
        "id": rec["qid"],
        "kind": rec.get("kind"),
        "format": rec.get("format"),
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
            "format": rec.get("format"),
        })
    save_used(used)
    meta_path = QUEUE_DIR / rec["folder"] / "meta.json"
    if meta_path.exists():
        meta = json.loads(meta_path.read_text())
        meta.update({k: rec[k] for k in ("status", "ig", "fb", "ig_id", "fb_id", "posted_at", "format") if k in rec})
        meta_path.write_text(json.dumps(meta, indent=2) + "\n")
    keys = ("seq", "qid", "format", "kind", "planned", "status", "ig", "fb", "ig_id", "fb_id", "posted_at")
    print(json.dumps({k: rec.get(k) for k in keys}, indent=2))
    return 0


def cmd_week(args) -> int:
    qst = load_qstate()
    if not qst["items"]:
        print("queue is empty — run:  python3 tools/manual_queue.py fill --n 21")
        return 0
    print("# Daily Dose of Demotivation — IG/FB format experiment (Asia/Calcutta)")
    print(f"{'date':<22} {'slot':<6} {'format':<12} {'qid':<6} {'status':<8} text")
    for it in scheduled_items(qst):
        day, slot = it["planned"].split("T")
        d = dt.date.fromisoformat(day)
        label = d.strftime("%a %Y-%m-%d")
        text = (it.get("text") or it.get("title") or "")[:44]
        fmt = it.get("format") or it.get("kind") or "?"
        print(f"{label:<22} {slot:<6} {fmt:<12} {it['qid']:<6} {it.get('status','?'):<8} {text}")
    sched = scheduled_items(qst)
    queued = sum(1 for it in sched if it.get("status") != "posted")
    posted = sum(1 for it in sched if it.get("status") == "posted")
    counts = {}
    for it in sched:
        counts[it.get("format") or it.get("kind") or "?"] = counts.get(it.get("format") or it.get("kind") or "?", 0) + 1
    print(f"# {len(sched)} planned, {queued} unposted, {posted} posted  |  " +
          "  ".join(f"{k}={v}" for k, v in counts.items()))
    bonus = [it for it in qst["items"] if it.get("bonus")]
    if bonus:
        print("# bonus / test posts (not part of the weekly experiment)")
        for it in bonus:
            text = (it.get("text") or "")[:44]
            print(f"{'bonus':<22} {'test':<6} {(it.get('format') or '?'):<12} {it['qid']:<6} {it.get('status','?'):<8} {text}")
    return 0


def cmd_stats(args) -> int:
    qst = load_qstate()
    print("# Format experiment — posted items (fill in reach / watches / saves at weekly review)")
    print(f"{'format':<12} {'seq':<4} {'qid':<6} {'planned':<16} {'ig':<40} fb")
    any_posted = False
    by = {f: [] for f in FORMATS}
    for it in qst["items"]:
        fmt = it.get("format") or it.get("kind") or "unknown"
        by.setdefault(fmt, []).append(it)
    for fmt in list(FORMATS) + [k for k in by if k not in FORMATS]:
        items = by.get(fmt) or []
        posted = [it for it in items if it.get("status") == "posted"]
        queued = [it for it in items if it.get("status") != "posted"]
        print(f"\n{fmt}: {len(posted)} posted, {len(queued)} queued")
        for it in posted:
            any_posted = True
            line = f"  {it['seq']:03d}  {it['qid']:<6}  {it['planned']:<16}  ig={it.get('ig') or '—'}  fb={it.get('fb') or '—'}"
            ins = it.get("insights") or {}
            bits = []
            for plat in ("ig", "fb"):
                d = ins.get(plat) or {}
                if not isinstance(d, dict) or d.get("error"):
                    continue
                parts = []
                for k in ("reach", "plays", "likes", "saves", "shares"):
                    if d.get(k) is not None:
                        parts.append(f"{k}={d[k]}")
                if parts:
                    bits.append(plat + " " + " ".join(parts))
            if bits:
                line += "  |  " + "  ".join(bits)
            elif ins.get("fetched_at"):
                line += "  |  insights fetched, no numbers yet"
            print(line)
        if not posted and queued:
            print(f"  (none posted yet; {len(queued)} waiting, first at {queued[0]['planned']})")
    if not any_posted:
        print("\n# No posts marked done yet. After each upload:  python3 tools/manual_queue.py done <seq> --ig URL --fb URL")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_fill = sub.add_parser("fill", help="pre-render the next N posts (keeps the format rotation)")
    p_fill.add_argument("--n", type=int, default=9, help="how many new items to render (default 9)")
    p_fill.add_argument("--min", type=int, default=6, help="no-op if at least this many are already unposted (default 6)")
    p_fill.add_argument("--start", default=START_DEFAULT.isoformat(), help="first planned day (default 2026-11-29)")
    p_fill.add_argument("--only", choices=list(FORMATS), default=None, help="use this format for every new item (overrides the weekly rotation)")
    p_fill.set_defaults(func=cmd_fill)

    p_restill = sub.add_parser("restill", help="re-render queued items (by seq) in place as still reels")
    p_restill.add_argument("seqs", nargs="+")
    p_restill.set_defaults(func=cmd_restill)

    p_rerender = sub.add_parser("rerender", help="re-render queued still reels in place (same line; new duration/caption)")
    p_rerender.add_argument("--skip", nargs="*", default=[], help="seq numbers to leave untouched")
    p_rerender.set_defaults(func=cmd_rerender)

    p_next = sub.add_parser("next", help="print JSON for the oldest unposted item")
    p_next.set_defaults(func=cmd_next)

    p_done = sub.add_parser("done", help="mark a seq as posted and record URLs")
    p_done.add_argument("seq")
    p_done.add_argument("--ig", default=None, help="Instagram post URL")
    p_done.add_argument("--fb", default=None, help="Facebook post URL")
    p_done.add_argument("--ig-id", default=None, dest="ig_id", help="Instagram Graph media id (for insights)")
    p_done.add_argument("--fb-id", default=None, dest="fb_id", help="Facebook Graph post/video id (for insights)")
    p_done.set_defaults(func=cmd_done)

    p_week = sub.add_parser("week", help="print the planned schedule")
    p_week.set_defaults(func=cmd_week)

    p_stats = sub.add_parser("stats", help="posted items by format, with ig/fb URLs")
    p_stats.set_defaults(func=cmd_stats)

    args = ap.parse_args()
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
