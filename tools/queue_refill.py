#!/usr/bin/env python3
"""Keep the Instagram queue topped up and in line with config (free, GitHub Actions).

  python3 tools/queue_refill.py --plan            # show what would change; render nothing
  python3 tools/queue_refill.py                   # apply duration changes + fill if < min_days_left
  python3 tools/queue_refill.py --force           # fill to target_days even if not short
  python3 tools/queue_refill.py --test-render 1   # render N would-be items into a temp dir (CI smoke test; no state change)
  python3 tools/queue_refill.py --rebalance-themes [--plan]  # swap ~theme_mix of items due after swap_protect_hours\n  python3 tools/queue_refill.py --rebalance-themes --promote-yt-winners 5\n  python3 tools/queue_refill.py --rewrite-captions [--plan]  # refresh caption.txt on far-out unposted items
  python3 tools/queue_refill.py --v3-swap [--plan] [--jobs 6] [--archive DIR]  # re-render unposted items due after
                                                  # swap_protect_hours as formats v3 (old folders moved to DIR, not deleted)
With refill.format "v3" (config), fills render formats v3 (tools/formats_v3/v3.py rotation) and every normal run also
re-renders any far-out non-v3 item as v3 (protected slots inside swap_protect_hours are never touched).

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
   (philosophy ~20%, work ~25%; money 0 is a hard avoid). --rebalance-themes also
   swaps already-queued, unposted items due after swap_protect_hours (default 24h):
   every avoided-theme (money) line is replaced with a life/philosophy line, and
   --promote-yt-winners N places the top N YouTube lines (by views in
   plans/metrics/latest.json, skipping any already posted on Instagram) into those
   far-out slots first. Work lines are left alone when work is already at or above
   target. Length variants stay with the slot.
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


def latest_metrics_path() -> Path | None:
    latest = ROOT / "plans" / "metrics" / "latest.json"
    if latest.exists():
        return latest
    dated = sorted((ROOT / "plans" / "metrics").glob("20*.json"))
    return dated[-1] if dated else None


def yt_winner_quotes(n: int, qst: dict, bank: dict) -> list[dict]:
    """Top n YouTube Shorts by views from latest metrics, skipping lines already posted on IG."""
    if n <= 0:
        return []
    path = latest_metrics_path()
    if path is None:
        return []
    try:
        data = json.loads(path.read_text())
    except (json.JSONDecodeError, OSError):
        return []
    shorts = sorted((data.get("youtube") or {}).get("shorts") or [],
                    key=lambda v: v.get("views") or 0, reverse=True)
    quotes = {q["id"]: q for q in bank["quotes"]}
    posted_ig = {it["qid"] for it in qst["items"] if it.get("ig") or it.get("status") == "posted"}
    # used.json history may also record an IG permalink for a bonus/manual post.
    try:
        used = MQ.load_used()
        for h in used.get("history") or []:
            if h.get("ig") and h.get("id"):
                posted_ig.add(h["id"])
    except Exception:
        pass
    out, seen = [], set()
    # Only the top N Shorts are candidates; already-on-IG lines are skipped, not replaced with #N+1.
    for v in shorts[:n]:
        qid = v.get("qid")
        if not qid:
            title = (v.get("title") or "").split("#")[0].strip().rstrip(".")
            qid = next((q["id"] for q in bank["quotes"]
                        if title and (title in q["text"] or q["text"].rstrip(".") in title)), None)
        if not qid or qid in posted_ig or qid in seen or qid not in quotes:
            continue
        out.append(quotes[qid])
        seen.add(qid)
    return out


def life_philosophy_pool(bank: dict, taken: set[str], blocked: dict[str, str]) -> list[dict]:
    """Unused life/philosophy lines, philosophy first, that are not gate-blocked."""
    import theme_mix as tm
    by_theme = {"philosophy": [], "life": []}
    for q in bank["quotes"]:
        if q["id"] in taken or q["id"] in blocked:
            continue
        th = tm.theme_of(q)
        if th in by_theme:
            by_theme[th].append(q)
    return by_theme["philosophy"] + by_theme["life"]


def credit_for(it: dict) -> str | None:
    """Recover the CC music credit for a queued item so caption rewrites stay licensed."""
    try:
        import audio as A
        lib = A.library()
        track = (it.get("audio") or {}).get("track")
        file = (it.get("audio") or {}).get("file")
        for t in lib:
            if track and t.get("title") == track:
                return t.get("credit")
            if file and t.get("file") == file:
                return t.get("credit")
    except Exception:
        pass
    cap = MQ.QUEUE_DIR / it["folder"] / "caption.txt"
    if cap.exists():
        for line in cap.read_text().splitlines():
            if line.startswith("Music:"):
                return line[len("Music:"):].strip()
    return None


# ---------- formats v3 ----------
def _v3():
    sys.path.insert(0, str(ROOT / "tools" / "formats_v3"))
    import v3
    return v3

def _v3_render_job(args):
    key, fmt, item_id, outdir, nb = args
    try:
        return _v3().render_slot("ig", key, outdir, fmt=fmt, item_id=item_id, neighbours=nb)
    except Exception as e:
        import traceback; traceback.print_exc()
        return {"error": f"{type(e).__name__}: {e}"}

def _duration(p: Path):
    import subprocess
    try:
        return round(float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)],
                                          capture_output=True, text=True).stdout.strip()), 1)
    except Exception:
        return None

def v3_record(seq: int, key: str, r: dict, folder: Path) -> dict:
    files = [Path(f).name for f in r["files"]]
    secs = _duration(folder / "reel.mp4") if r["kind"] == "reel" else None
    fmt = "v3_" + r["format"]
    rec = {"seq": seq, "qid": r["qid"], "format": fmt, "kind": r["kind"], "folder": folder.name, "planned": key,
           "status": "queued", "ig": None, "fb": None, "posted_at": None, "text": r["text"],
           "caption_chars": len(r["ig_caption"]), "files": files,
           "v3": {"format": r["format"], "item": r["item"]},
           "audio": ({"mode": "v3", "file": r["music"]["file"], "track": r["music"]["track"], "sfx": [], "voice": "narrator", "seconds": secs}
                     if r["kind"] == "reel" else None)}
    if r.get("fallback_from"): rec["v3"]["fallback_from"] = r["fallback_from"]
    rec["experiment"] = capmod.experiment_record(key, fmt, r["qid"], r["text"], seconds=secs)
    if r.get("theme"): rec["experiment"]["theme"] = r["theme"]
    if r.get("hook_variant"): rec["experiment"]["variant"] = r["hook_variant"]
    (folder / "caption.txt").write_text(r["ig_caption"] + "\n")
    (folder / "meta.json").write_text(json.dumps({**rec, "credit": r["music"]["credit"] if r["kind"] == "reel" else None, "yt_title": r["yt_title"]}, indent=2) + "\n")
    return rec

def v3_plan_slots(qst: dict, targets: list[tuple[int | None, str]]) -> list[tuple]:
    """[(seq or None, key)] -> [(seq, key, fmt, item_id, neighbours, line)] with picks made in order."""
    v3 = _v3(); out = []
    extra = v3.simulate_yt(max((k for _, k in targets), default="")) if targets else []   # keep the platforms apart
    for seq, key in targets:
        fmt = v3.format_for("ig", key); it = v3.pick_item("ig", fmt, key, extra)
        extra.append({"platform": "ig", "key": key, "format": fmt, "item": it["id"]})
        out.append((seq, key, fmt, it["id"], v3.neighbours("ig", key), v3.main_line(fmt, it)))
    return out

def v3_render_many(plan: list[tuple], workdir: Path, jobs: int) -> list[dict]:
    args = [(key, fmt, iid, str(workdir / f"{i:03d}_{fmt}"), nb) for i, (seq, key, fmt, iid, nb, _) in enumerate(plan)]
    if jobs > 1 and len(args) > 1:
        from concurrent.futures import ProcessPoolExecutor
        # one process per render (video_reel holds ~4 GB of frames); a crashed worker fails only its own item
        with ProcessPoolExecutor(max_workers=jobs, max_tasks_per_child=1) as ex:
            futs = [ex.submit(_v3_render_job, x) for x in args]
            out = []
            for f in futs:
                try: out.append(f.result())
                except Exception as e: out.append({"error": f"{type(e).__name__}: {e}"})
            return out
    return [_v3_render_job(x) for x in args]

def v3_swap(qst: dict, now: dt.datetime, cfg: dict, plan_only: bool, jobs: int = 1, archive: str | None = None) -> int:
    v3 = _v3()
    cut = now + dt.timedelta(hours=float(cfg.get("swap_protect_hours", 24)))
    targets = []
    for it in MQ.scheduled_items(qst):
        if is_posted(it) or it.get("v3"):
            continue
        try:
            due = parse_local(it["planned"])
        except ValueError:
            continue
        if due > cut and v3.enabled_for(it["planned"]):
            targets.append(it)
    plan = v3_plan_slots(qst, [(it["seq"], it["planned"]) for it in targets])
    print(f"v3 swap: {len(plan)} unposted item(s) due after {cut:%Y-%m-%d %H:%M} IST")
    for (seq, key, fmt, iid, _, line), it in zip(plan, targets):
        print(f"  {'would swap' if plan_only else 'swap'} seq {seq} {key} {it.get('format')} {it['qid']} -> v3 {fmt} {iid}: {line[:70]}")
    if plan_only or not plan:
        return 0
    work = Path(tempfile.mkdtemp(prefix="v3swap_", dir=str(ROOT / "out") if (ROOT / "out").exists() else None))
    results = v3_render_many(plan, work, jobs)
    arch = Path(archive) if archive else None
    n = 0
    for (seq, key, fmt, iid, _, _), it, r in zip(plan, targets, results):
        if r.get("error"):
            print(f"  ERROR seq {seq} {key} {fmt} {iid}: {r['error']} (left as it was)", file=sys.stderr); continue
        live = next(x for x in qst["items"] if x["seq"] == seq)
        old = MQ.QUEUE_DIR / live["folder"]
        if old.exists():
            if arch:
                arch.mkdir(parents=True, exist_ok=True); shutil.move(str(old), str(arch / old.name))
            else:
                shutil.rmtree(old)   # CI: the old media are rebuildable from bank.json; locally pass --archive
        folder = MQ.QUEUE_DIR / f"{seq:03d}_{r['qid']}"
        if folder.exists():
            shutil.rmtree(folder)
        shutil.move(str(Path(r["files"][0]).parent), str(folder))
        rec = v3_record(seq, key, r, folder)
        rec["replaced"] = {"qid": live["qid"], "format": live.get("format"), "folder": live["folder"]}
        qst["items"][qst["items"].index(live)] = rec
        MQ.save_qstate(qst); n += 1
        print(f"  swapped seq {seq} {key} -> {folder.name} ({rec['format']}, {rec['kind']}, {(rec.get('audio') or {}).get('seconds')}s)")
    shutil.rmtree(work, ignore_errors=True)
    print(f"v3 swap: {n} item(s) re-rendered")
    return n


def rewrite_item_caption(qst: dict, it: dict) -> bool:
    """Rewrite caption.txt (and caption_chars) in place; do not re-encode the video."""
    folder = MQ.QUEUE_DIR / it["folder"]
    if not folder.exists() or it.get("v3"):   # v3 captions come from the content banks
        return False
    cap = MQ.build_caption(it.get("format") or "still_reel", it.get("text") or "",
                           credit_for(it), qid=it.get("qid"))
    old = (folder / "caption.txt").read_text() if (folder / "caption.txt").exists() else ""
    if old.strip() == cap.strip():
        return False
    (folder / "caption.txt").write_text(cap + "\n")
    it["caption_chars"] = len(cap)
    # persist experiment caption label
    if it.get("experiment"):
        it["experiment"] = dict(it["experiment"])
    qst["items"][qst["items"].index(it)] = it
    return True


def rebalance_plan(qst: dict, bank: dict, reserved: set[str], blocked: dict[str, str],
                   now: dt.datetime, cfg: dict, promote_n: int = 0) -> list[tuple[dict, dict]]:
    """Pairs of (existing item, replacement quote) to move the future queue toward theme_mix.

    Avoided themes (target 0, e.g. money) on slots due after swap_protect_hours are
    always replaced with life/philosophy lines. promote_n YouTube winners (not already
    on Instagram) fill those slots first, even if they already appear in used.json from
    a YouTube upload.
    """
    import theme_mix as tm
    if not cfg.get("apply_theme_mix", True) and not promote_n:
        return []
    tgts = tm.targets()
    protect = now + dt.timedelta(hours=float(cfg.get("swap_protect_hours", 24)))
    future = future_items(qst, now)
    if not future:
        return []
    swappable = [it for it in future if parse_local(it["planned"]) > protect]
    swappable.sort(key=lambda it: it["planned"])
    counts = theme_counts(future)
    n = len(future)
    queued_ids = {it.get("qid") for it in qst["items"]}
    # Reserved includes used.json (YouTube-only ids). Avoided-theme replacements
    # normally come from unused bank lines; YT winners are an explicit exception.
    taken_unused = set(reserved) | set(blocked)
    pairs: list[tuple[dict, dict]] = []

    promote = [q for q in yt_winner_quotes(promote_n, qst, bank) if q["id"] not in queued_ids]
    avoid = tm.avoided()
    donors_avoid = [it for it in swappable if tm.theme_of(it) in avoid]
    replacements = list(promote)
    pool = life_philosophy_pool(bank, taken_unused | {q["id"] for q in replacements}, blocked)
    for q in pool:
        if len(replacements) >= len(donors_avoid):
            break
        replacements.append(q)
    if len(replacements) < len(donors_avoid):
        print(f"warning: only {len(replacements)} life/philosophy replacements for "
              f"{len(donors_avoid)} avoided-theme slot(s)")
    for it, q in zip(donors_avoid, replacements):
        taken_unused.add(q["id"])
        pairs.append((it, q))

    if not tgts:
        return pairs

    def already(seq: int) -> bool:
        return seq in {a["seq"] for a, _ in pairs}

    for theme, tgt in tgts.items():
        if tgt <= 0:
            continue
        want = int(round(tgt * n))
        have = counts.get(theme, 0) + sum(1 for _, q in pairs if tm.theme_of(q) == theme)
        have -= sum(1 for a, _ in pairs if tm.theme_of(a) == theme)
        need = max(0, want - have)
        if need <= 0:
            continue
        pool = [q for q in bank["quotes"] if q["id"] not in taken_unused and tm.theme_of(q) == theme]

        def can_donate(it: dict) -> bool:
            if already(it["seq"]):
                return False
            src = tm.theme_of(it)
            if src == theme or src in avoid:
                return False
            src_tgt = tgts.get(src)
            src_have = counts.get(src, 0) - sum(1 for a, _ in pairs if tm.theme_of(a) == src)
            src_have += sum(1 for _, q in pairs if tm.theme_of(q) == src)
            # Never take a targeted theme below its floor (keeps work at ~25%).
            if src_tgt is not None and src_tgt > 0 and src_have - 1 < int(round(src_tgt * n)):
                return False
            return True

        # Prefer untargeted themes (life/tech) so work is left alone when it is on target.
        preferred = [it for it in swappable if can_donate(it) and tm.theme_of(it) not in tgts]
        fallback = [it for it in swappable if can_donate(it) and it not in preferred]
        donors = preferred or fallback
        k = min(need, len(pool), len(donors))
        for i in spread_indices(len(donors), k):
            it = donors[i]
            if not can_donate(it) or not pool:
                it = next((d for d in donors if can_donate(d)), None)
                if it is None or not pool:
                    break
            q = pool.pop(0)
            taken_unused.add(q["id"])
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
    ap.add_argument("--promote-yt-winners", type=int, default=0, metavar="N",
                    help="with --rebalance-themes, place the top N YouTube lines (not already on IG) into far-out slots")
    ap.add_argument("--rewrite-captions", action="store_true",
                    help="rewrite caption.txt on unposted items due after swap_protect_hours")
    ap.add_argument("--v3-swap", action="store_true", help="re-render unposted items due after swap_protect_hours as formats v3")
    ap.add_argument("--jobs", type=int, default=int(os.environ.get("V3_JOBS", "2")), help="parallel v3 renders")
    ap.add_argument("--archive", help="move replaced item folders here instead of removing them")
    a = ap.parse_args()
    cfg = apc.get("refill")
    if not cfg.get("enabled", True):
        print("refill disabled in config"); return 0
    now = dt.datetime.now(IST)
    qst, used = MQ.load_qstate(), MQ.load_used()
    bank = json.load(open(ROOT / "bank.json"))
    changed = False
    fmt = cfg.get("format", "still_reel")
    if a.v3_swap:
        n = v3_swap(qst, now, cfg, a.plan, a.jobs, a.archive)
        if n and os.environ.get("GITHUB_OUTPUT"):
            open(os.environ["GITHUB_OUTPUT"], "a").write("changed=1\n")
        return 0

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

    swaps = rebalance_plan({**qst, "items": [x for x in qst["items"] if not x.get("v3")]}, bank, reserved, blocked, now, cfg,
                           promote_n=a.promote_yt_winners) if a.rebalance_themes else []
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
        if fmt == "v3":
            v3_swap(qst, now, cfg, True)
            if not _v3()._formats_for("ig"):
                print(f"  v3 IG rotation is empty (auto formats discontinued): would not fill {need} slot(s)")
            else:
                for seq, key, f3, iid, _, line in v3_plan_slots(qst, [(None, f"{d.isoformat()}T{s}") for d, s, _f in MQ.next_slots(qst, need, start)]):
                    print(f"  would add {key} v3 {f3} {iid}: {line[:70]}")
        for day, slot, _f in ([] if fmt == "v3" else MQ.next_slots(qst, need, start)):
            key = f"{day.isoformat()}T{slot}"
            item = pick_next(fmt, bank, res, key, future, set(reserved)|set(blocked)); res.add(item["id"])
            cap = capmod.ig_caption(item["text"], qid=item["id"])
            print(f"  would add {key} {fmt} {item['id']} {capmod.still_seconds_for_slot(slot)}s: {item['text'][:70]}")
        if a.rewrite_captions:
            protect_cap = now + dt.timedelta(hours=float(cfg.get("swap_protect_hours", 24)))
            ncap = 0
            for it in MQ.scheduled_items(qst):
                if is_posted(it):
                    continue
                try:
                    due = parse_local(it["planned"])
                except ValueError:
                    continue
                if due <= protect_cap:
                    continue
                ncap += 1
            print(f"caption rewrites: {ncap} far-out unposted item(s) would get the current template")
        print(f"bank after: {len(free_now) - need} unused (alert below {cfg.get('bank_low_threshold', 20)})")
        print("plan only: nothing rendered or written")
        return 0

    if a.test_render:
        tmp = Path(tempfile.mkdtemp(prefix="refill_test_"))
        res = set(reserved) | set(blocked)
        start = dt.date.fromisoformat(qst.get("start") or MQ.START_DEFAULT.isoformat())
        if fmt == "v3":
            slots = [(None, f"{d.isoformat()}T{s}") for d, s, _f in MQ.next_slots(qst, a.test_render, start)]
            if not slots:   # queue is full: test-render the next swap-eligible slot's format instead
                slots = [(None, (now + dt.timedelta(days=2)).strftime("%Y-%m-%dT09:00"))]
            for (seq, key, f3, iid, nb, line), r in zip(p := v3_plan_slots(qst, slots), v3_render_many(p, tmp, 1)):
                if r.get("error"): print(f"test-render v3 {key} {f3} {iid} FAILED: {r['error']}"); return 1
                f0 = Path(r["files"][0])
                print(f"test-render v3 {key} {r['format']} {r['item']} -> {[Path(x).name for x in r['files']]} {f0.stat().st_size} bytes"
                      f"{', ' + str(_duration(f0)) + 's' if f0.suffix == '.mp4' else ''}: {line[:70]}")
                print("---- caption ----\n" + r["ig_caption"] + "\n-----------------")
            shutil.rmtree(tmp, ignore_errors=True); print("test render only: queue state untouched"); return 0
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

    if fmt == "v3":
        if v3_swap(qst, now, cfg, False, a.jobs):
            changed = True
        if need and not _v3()._formats_for("ig"):
            print(f"v3 IG rotation is empty (auto formats discontinued): not filling {need} slot(s); empty slots stay empty")
            need = 0
        if need:
            start = dt.date.fromisoformat(qst.get("start") or MQ.START_DEFAULT.isoformat())
            slots = [(None, f"{d.isoformat()}T{s}") for d, s, _f in MQ.next_slots(qst, need, start)]
            plan3 = v3_plan_slots(qst, slots); tmp3 = Path(tempfile.mkdtemp(prefix="v3fill_"))
            for (_, key, f3, iid, _, line), r in zip(plan3, v3_render_many(plan3, tmp3, a.jobs)):
                if r.get("error"):
                    print(f"ERROR v3 fill {key} {f3} {iid}: {r['error']}", file=sys.stderr); break
                seq = qst["next_seq"]; folder = MQ.QUEUE_DIR / f"{seq:03d}_{r['qid']}"
                if folder.exists(): shutil.rmtree(folder)
                shutil.move(str(Path(r["files"][0]).parent), str(folder))
                rec = v3_record(seq, key, r, folder); qst["items"].append(rec); qst["next_seq"] = seq + 1
                MQ.save_qstate(qst); changed = True
                print(f"render {seq:03d} {key} v3 {r['format']} {r['item']}: {line[:60]}", flush=True)
            shutil.rmtree(tmp3, ignore_errors=True)
        need = 0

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

    if a.rewrite_captions:
        protect_cap = now + dt.timedelta(hours=float(cfg.get("swap_protect_hours", 24)))
        ncap = 0
        for it in list(MQ.scheduled_items(qst)):
            if is_posted(it):
                continue
            try:
                due = parse_local(it["planned"])
            except ValueError:
                continue
            if due <= protect_cap:
                continue
            live = next(x for x in qst["items"] if x["seq"] == it["seq"])
            if rewrite_item_caption(qst, live):
                ncap += 1
                changed = True
        if ncap:
            MQ.save_qstate(qst)
        print(f"caption rewrites: {ncap} far-out item(s) updated")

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
