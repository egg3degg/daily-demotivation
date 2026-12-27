#!/usr/bin/env python3
"""Fully automatic YouTube Shorts posting, no previews or holds. Run by GitHub Actions at 09:00 / 14:00 / 20:00 IST.
Each slot is a reel (Shorts need video). Instagram and Facebook are posted from tools/manual_queue.py while Meta is blocked.
  python3 autopilot.py                 # DRY-RUN: pick + render today's due slot, print what WOULD post (default, safe)
  python3 autopilot.py --live          # really post (needs secrets; platforms with missing secrets are skipped)
  python3 autopilot.py --slot 2026-11-29T09:00 [--live]   # force a slot
  python3 autopilot.py --plan 14       # print the next N days' format rotation (no rendering)
  python3 autopilot.py --slot 2026-11-28T21:50 --kind reel --item q019 --audio '{"mode":"voice_music","voice":"narrator","track":"Sad Trio","sfx":["tick","record_scratch"]}' --live
                                       # one-off launch post with a fixed item and audio plan
YOUTUBE ONLY: Instagram and Facebook are owned by tools/meta_ci.py (meta-post.yml). This script never posts to Meta.
Idempotent: per-slot receipts in state/published.json are written to disk BEFORE the upload (item) and IMMEDIATELY after it
(video id), and tools/save_state.py commits them with retries, so a retry never uploads the same slot or quote twice. As a last
guard, the channel's recent uploads are checked for the same title before any upload.
Secrets come ONLY from env: YT_CLIENT_ID YT_CLIENT_SECRET YT_REFRESH_TOKEN | GEMINI_API_KEY (refill only)."""
import argparse, json, os, random, sys, datetime as dt, traceback
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
import generate as g
import captions as capmod
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SLOTS = ["09:00", "14:00", "20:00"]; EPOCH = dt.date(2026, 11, 29)
# 24 Dec 2026: 2 slots/day (09:00, 20:00 IST) from 26 Dec 2026; 14:00 stays only through 25 Dec 2026.
def slots_for_day(day): return apc.slots_for_day(day, "yt")
PUB = os.path.join(ROOT, "state", "published.json")

def kind_for(day, slot):
    """YouTube slots are always reels (Shorts need video)."""
    return "reel"

# Even mix of voice+music, music-only, and 7s still reels, rotated so each clock time gets all three.
import autopilot_config as apc
YT_FORMATS = tuple(apc.get("yt_format_rotation"))   # tunable in config/autopilot.json

def yt_format(day, slot):
    return YT_FORMATS[(((day - EPOCH).days + SLOTS.index(slot)) % len(YT_FORMATS))]

def due_slot(now, window_min=None):
    """Latest slot that has started today. GitHub's scheduler drops and delays
    cron runs by hours (29 Nov: 09:00 and 14:00 runs never fired, the 14:00
    retry arrived at 17:46), so a slot stays due until the next slot starts
    (20:00 until midnight). Receipts in state/published.json stop doubles; a
    slot that is overtaken by the next one is skipped, never posted twice."""
    due = None
    for s in slots_for_day(now.date()):
        h, m = map(int, s.split(":"))
        t = dt.datetime.combine(now.date(), dt.time(h, m), IST)
        if t <= now and (window_min is None or now < t + dt.timedelta(minutes=window_min)): due = (now.date(), s)
    return due

def reserved_ids():
    """Quote ids already planned in the IG/FB queue: never pick them for YouTube (that made the same line post twice)."""
    p = os.path.join(ROOT, "manual_queue", "state.json")
    try: return {it["qid"] for it in json.load(open(p)).get("items", []) if it.get("qid")}
    except Exception: return set()

# 13 Dec owner-proxy decision: the never-on-both-platforms rule is relaxed ONLY for the new
# master-craft lines. YouTube may use one that is queued (or posted) on Instagram if that
# Instagram slot is at least CROSS_PLATFORM_GAP_DAYS away from the YouTube slot, either way.
MASTER_CRAFT_IDS = frozenset(f"q{n}" for n in range(188, 211))
CROSS_PLATFORM_GAP_DAYS = 3

def ig_slot_times() -> dict:
    """qid -> Instagram planned datetime (IST) for every manual-queue item."""
    p = os.path.join(ROOT, "manual_queue", "state.json")
    out = {}
    try:
        for it in json.load(open(p)).get("items", []):
            if it.get("qid") and it.get("planned"):
                try:
                    t = dt.datetime.fromisoformat(it["planned"])
                except ValueError:
                    continue   # bonus items carry a non-date label such as "bonus-test"
                out[it["qid"]] = t.replace(tzinfo=IST) if t.tzinfo is None else t.astimezone(IST)
    except Exception:
        pass
    return out

def cross_platform_ok(qid: str, slot_t, ig_times: dict) -> bool:
    if qid not in MASTER_CRAFT_IDS:
        return False
    ig_t = ig_times.get(qid)
    if ig_t is None:
        return True
    return abs(slot_t - ig_t) >= dt.timedelta(days=CROSS_PLATFORM_GAP_DAYS)

def pick(kind, key, bank, state):
    """Pick a YouTube line. IG queue ids stay reserved so the same line is never on both.
    Theme mix is applied against already-used YouTube quotes (IG has its own mix)."""
    import theme_mix as tm
    used = set(state["used"]) | reserved_ids()
    pool = bank["carousels"] if kind == "carousel" else [q for q in bank["quotes"] if kind == "quote" or g.reel_ok(q)]
    free = [x for x in pool if x["id"] not in used]
    try:
        slot_t = dt.datetime.fromisoformat(key).replace(tzinfo=IST)
    except (ValueError, AttributeError):
        slot_t = None
    far = slot_t is not None and slot_t > dt.datetime.now(IST) + dt.timedelta(hours=float(apc.get("refill").get("swap_protect_hours", 24)))
    yt_done = {h.get("id") for h in state.get("history", []) if not str(h.get("slot", "")).startswith("manual")}
    if far:
        # Let YouTube use master-craft lines that are only blocked by the Instagram queue,
        # when the Instagram slot is >= 3 days from this YouTube slot. Lines already posted on
        # YouTube (history) or picked earlier in this run/simulation (state["used"]) stay blocked.
        ig_times = ig_slot_times()
        blocked_hard = set(state["used"]) | yt_done
        freed = [x for x in pool if x["id"] not in blocked_hard and x["id"] in used
                 and cross_platform_ok(x["id"], slot_t, ig_times)]
        free = free + freed
    # 13 Dec master-craft swap: bank lines marked "held" (old worn cliche-twist and abstract philosophy
    # lines) are not picked for YouTube slots more than swap_protect_hours (24h) ahead. Slots inside
    # that window keep their original pick. Falls back to held lines only if nothing else is left.
    held = {x["id"] for x in pool if x.get("held")}
    if held and far:
        free = [x for x in free if x["id"] not in held] or free
    # Prefer new master-craft lines over old non-held lines for YouTube slots > swap_protect_hours out.
    if far:
        new_lines = [x for x in free if x["id"] in MASTER_CRAFT_IDS]
        if new_lines:
            free = new_lines
    if not free:
        print(f"WARN pool '{kind}' exhausted - recycling. Run refill.py / add quotes.", file=sys.stderr)
        ids = {x["id"] for x in pool}; state["used"] = [u for u in state["used"] if u not in ids]; free = pool
    if kind == "carousel":
        return random.Random(key).choice(sorted(free, key=lambda x: x["id"]))
    by_id = {q["id"]: q for q in bank["quotes"]}
    scheduled = [by_id[u] for u in state["used"] if u in by_id]
    return tm.pick(free, key, scheduled)

def platforms(kind):
    """YouTube only. Instagram/Facebook are posted by tools/meta_ci.py, never from here."""
    e = os.environ
    yt = kind == "reel" and all(e.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    return ["yt"] if yt else []

def post_all(kind, item, files, cap, yt_title, key, rec, live, persist=lambda: None):
    errs = []
    def step(name, fn):
        if name in rec: return
        try:
            rec[name] = fn()
            persist()   # video id hits disk before anything else can fail
        except Exception as ex: errs.append(f"{name}: {type(ex).__name__}: {str(ex)[:300]}"); print("ERROR", errs[-1], file=sys.stderr)
    plan = platforms(kind)
    print(f"[{key}] {kind} {item['id']} -> {plan or 'NO PLATFORMS (YouTube secrets missing or not a reel)'}")
    if not live: print("   DRY-RUN: files", [os.path.basename(f) for f in files]); return errs
    if "yt" in plan:
        import yt_upload
        def yt():
            dup = yt_upload.find_recent_upload(yt_title)
            if dup:
                print(f"   YOUTUBE: already uploaded as https://youtube.com/shorts/{dup} (same title in recent uploads); not uploading again"); return dup
            vid, privacy = yt_upload.upload_short(files[0], yt_title, cap)
            print(f"   YOUTUBE: https://youtube.com/shorts/{vid} privacy={privacy}"); return vid
        step("yt", yt)
    return errs

def _v3_on(key):
    sys.path.insert(0, os.path.join(ROOT, "tools", "formats_v3")); import v3
    return v3.enabled_for(key)

def run_v3(a, key, pubs, rec, state):
    """Formats v3 (config v3.enabled, slots from v3.start): rotate the seven v3 formats and render one mp4 per slot.
    The format and bank item are pinned in the receipt before upload, so a retry re-renders the same post."""
    sys.path.insert(0, os.path.join(ROOT, "tools", "formats_v3")); import v3
    pin = rec.get("v3") or {}
    outdir = os.path.join(a.out, key.replace(":", ""))
    r = v3.render_slot("yt", key, outdir, fmt=pin.get("format"), item_id=pin.get("item"), neighbours=v3.neighbours("yt", key))
    print(f"[{key}] v3 format: {r['format']}{' (fallback from ' + r['fallback_from'] + ')' if r.get('fallback_from') else ''}; "
          f"item {r['item']} ({r['qid']}); music: {r['music']['track']}; punch at {r['punch_s'] and round(r['punch_s'], 1)}s")
    print(f"   title: {r['yt_title']}")
    def persist():
        if not a.live: return
        rec.update({"item": r["qid"], "kind": "reel", "format": r["format"], "v3": {"format": r["format"], "item": r["item"]}})
        pubs[key] = rec; os.makedirs(os.path.dirname(PUB), exist_ok=True)
        tmp = PUB + ".tmp"; json.dump(pubs, open(tmp, "w"), indent=1); os.replace(tmp, PUB)
    persist()
    errs = post_all("reel", {"id": r["qid"]}, r["files"], r["yt_caption"], r["yt_title"], key, rec, a.live, persist)
    if a.live:
        rec["done"] = not errs; persist()
        if r["qid"] not in state["used"]:
            state["used"].append(r["qid"])
            state["history"].append({"id": r["qid"], "kind": "reel", "slot": key, "format": "v3_" + r["format"], "v3_item": r["item"]})
            state.setdefault("reel_audio", []).append({"slot": key, "mode": "v3", "file": r["music"]["file"], "sfx": []})
            g.save_state(state)
    if errs: sys.exit(1)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--live", action="store_true"); ap.add_argument("--slot"); ap.add_argument("--plan", type=int)
    ap.add_argument("--out", default=os.path.join(ROOT, "out")); ap.add_argument("--silent", action="store_true", help="force music-only reels")
    ap.add_argument("--kind", choices=["quote", "carousel", "reel"]); ap.add_argument("--item"); ap.add_argument("--audio", help="JSON audio plan override")
    a = ap.parse_args(); bank = g.load_bank(); state = g.load_state()
    if a.plan:
        sys.path.insert(0, os.path.join(ROOT, "tools", "formats_v3")); import v3
        st = {"used": list(state["used"])}; today = max(EPOCH, dt.datetime.now(IST).date())
        for d in range(a.plan):
            day = today + dt.timedelta(days=d); row = []
            for s in slots_for_day(day):
                if v3.enabled_for(f"{day}T{s}"):
                    f = v3.format_for("yt", f"{day}T{s}"); row.append(f"{s} v3:{f:20}"); continue
                k = kind_for(day, s); fmt = yt_format(day, s); it = pick(k, f"{day}T{s}", bank, st); st["used"].append(it["id"])
                row.append(f"{s} {fmt:11} {it['id']} {(it.get('text') or it['title'])[:50]}")
            print(day.strftime("%a %Y-%m-%d"), " | ".join(row))
        return
    if a.slot:
        d, s = a.slot.split("T"); day = dt.date.fromisoformat(d); slot = s
        if s not in slots_for_day(day) and not a.kind: sys.exit("custom slot times need --kind")
    else:
        ds = due_slot(dt.datetime.now(IST))
        if not ds: print("no slot due now"); return
        day, slot = ds
    key = f"{day}T{slot}"; pubs = json.load(open(PUB)) if os.path.exists(PUB) else {}
    rec = pubs.get(key, {})
    # From 29 Dec 2026 YouTube posts only pinned prebuilt episodes (20:00 IST). An unpinned YT slot is an
    # intentional empty slot: never auto-generate a discontinued filler format there.
    if day >= apc.ONE_SLOT_FROM and not a.kind:
        _pin = ((apc.get("v3") or {}).get("yt_pinned_slots") or {}).get(key)
        if not (_pin and _pin.get("format") == "prebuilt"):
            print(f"[{key}] YouTube: no pinned episode for this slot (intentional empty slot) - nothing posted"); return
    kind = a.kind or kind_for(day, slot)
    if rec.get("done"): print(f"[{key}] already done"); return
    if not (a.kind or a.item or a.audio or a.silent) and ("v3" in rec or ("item" not in rec and slot in slots_for_day(day) and _v3_on(key))):
        if a.live and not platforms("reel"):
            print(f"[{key}] v3: no YouTube platform configured (secrets missing) - skipped"); return
        return run_v3(a, key, pubs, rec, state)
    if a.live and not platforms(kind):
        print(f"[{key}] {kind}: no YouTube platform configured (secrets missing or not a reel) - skipped, quote not used up"); return
    if a.item: item = next(x for x in (bank["carousels"] if kind == "carousel" else bank["quotes"]) if x["id"] == a.item)
    elif "item" not in rec: item = pick(kind, key, bank, state)
    else: item = next(x for x in (bank["carousels"] if kind == "carousel" else bank["quotes"]) if x["id"] == rec["item"])
    outdir = os.path.join(a.out, key.replace(":", ""))
    plan = None
    render_kind = kind
    if kind == "reel":
        import audio as A
        rnd = random.Random("audio" + key); hist = state.setdefault("reel_audio", [])
        fmt = "music_reel" if a.silent else yt_format(day, slot) if slot in SLOTS else "voice_reel"
        if a.audio:
            o = json.loads(a.audio)
            if o.get("mode") == "music_only": fmt = "music_reel"
            elif o.get("mode") == "still_reel" or o.get("format") == "still_reel": fmt = "still_reel"
            elif o.get("mode") in ("voice_music", "voice_only"): fmt = "voice_reel"
        if fmt == "still_reel":
            mode = "music_only"; render_kind = "still_reel"
        elif fmt == "music_reel":
            mode = "music_only"
        else:
            mode = "voice_music"; fmt = "voice_reel"
        plan = {"mode": mode, "voice": A.pick_voice(rnd), "track": A.pick_track(rnd, mode, [h.get("file") for h in hist[-6:]]),
                "sfx_recent": [x for h in hist[-3:] for x in h.get("sfx", [])]}
        if a.audio:
            o = json.loads(a.audio); L = {t["title"]: t for t in A.library()}
            plan.update({k: v for k, v in o.items() if k in ("mode", "voice", "sfx", "art")}); mode = plan["mode"]
            if o.get("track"): plan["track"] = L[o["track"]]
        if fmt == "still_reel" and slot in SLOTS:
            plan["seconds"] = capmod.still_seconds_for_slot(slot)
        extra = f", {plan['seconds']}s {capmod.still_variant_for_slot(slot)}" if fmt == "still_reel" and plan.get("seconds") else ""
        print(f"   format: {fmt}; audio: {mode}, voice={plan['voice'] if 'voice' in mode else '-'}, music={plan['track']['title'] if mode != 'voice_only' else '-'}{extra}")
    files = g.run(render_kind, item, outdir, track=False, plan=plan)
    if plan:
        meta_p = os.path.join(outdir, f"{item['id']}_reel_audio.json")
        if os.path.exists(meta_p):
            meta = json.load(open(meta_p)); plan["sfx_used"] = meta.get("sfx", [])
            art = meta.get("art") or {}   # still reels (music_only) write no 'art' block
            print(f"   art: {art.get('theme', 'n/a')} ({art.get('source', 'n/a')}), sfx: {meta.get('sfx') or 'none'}")
    cap_txt = open(os.path.join(outdir, f"{item['id']}_{render_kind}_caption.txt")).read()
    yt_title = cap_txt.split("\n")[0].replace("YOUTUBE_TITLE: ", ""); cap = cap_txt.split("CAPTION:\n", 1)[1].strip()
    def persist():
        if not a.live: return
        rec["item"] = item["id"]; rec["kind"] = kind
        pubs[key] = rec; os.makedirs(os.path.dirname(PUB), exist_ok=True)
        tmp = PUB + ".tmp"; json.dump(pubs, open(tmp, "w"), indent=1); os.replace(tmp, PUB)
    persist()   # pin the item to this slot before uploading, so a retry reuses it
    errs = post_all(kind, item, files, cap, yt_title, key, rec, a.live, persist)
    if a.live:
        rec["item"] = item["id"]; rec["kind"] = kind; rec["done"] = not errs
        pubs[key] = rec; os.makedirs(os.path.dirname(PUB), exist_ok=True); json.dump(pubs, open(PUB, "w"), indent=1)
        if item["id"] not in state["used"]:
            state["used"].append(item["id"]); state["history"].append({"id": item["id"], "kind": kind, "slot": key})
            if plan: state.setdefault("reel_audio", []).append({"slot": key, "mode": plan["mode"], "file": plan["track"]["file"] if plan["mode"] != "voice_only" else None, "sfx": plan.get("sfx_used", [])})
            g.save_state(state)
    if errs: sys.exit(1)

if __name__ == "__main__": main()
