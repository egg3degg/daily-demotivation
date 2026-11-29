#!/usr/bin/env python3
"""Fully automatic YouTube Shorts posting, no previews or holds. Run by GitHub Actions at 09:00 / 14:00 / 20:00 IST.
Each slot is a reel (Shorts need video). Instagram and Facebook are posted from tools/manual_queue.py while Meta is blocked.
  python3 autopilot.py                 # DRY-RUN: pick + render today's due slot, print what WOULD post (default, safe)
  python3 autopilot.py --live          # really post (needs secrets; platforms with missing secrets are skipped)
  python3 autopilot.py --slot 2026-11-29T09:00 [--live]   # force a slot
  python3 autopilot.py --plan 14       # print the next N days' format rotation (no rendering)
  python3 autopilot.py --slot 2026-11-28T21:50 --kind reel --item q019 --audio '{"mode":"voice_music","voice":"narrator","track":"Sad Trio","sfx":["tick","record_scratch"]}' --live
                                       # one-off launch post with a fixed item and audio plan
While Meta secrets are missing, only YouTube posts (reel slots); quote/carousel slots are skipped without using up the quote.
Idempotent: per-slot, per-platform receipts in state/published.json, so retries (extra cron runs) never double-post.
Secrets come ONLY from env: META_PAGE_TOKEN IG_USER_ID FB_PAGE_ID | YT_CLIENT_ID YT_CLIENT_SECRET YT_REFRESH_TOKEN | GEMINI_API_KEY (refill only)."""
import argparse, json, os, random, sys, datetime as dt, traceback
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
import generate as g
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SLOTS = ["09:00", "14:00", "20:00"]; EPOCH = dt.date(2026, 11, 29)
PUB = os.path.join(ROOT, "state", "published.json")

def kind_for(day, slot):
    """YouTube slots are always reels (Shorts need video)."""
    return "reel"

# Even mix of voice+music, music-only, and 7s still reels, rotated so each clock time gets all three.
YT_FORMATS = ("voice_reel", "music_reel", "still_reel")

def yt_format(day, slot):
    return YT_FORMATS[(((day - EPOCH).days + SLOTS.index(slot)) % len(YT_FORMATS))]

def due_slot(now, window_min=None):
    """Latest slot that has started today. GitHub's scheduler drops and delays
    cron runs by hours (29 Nov: 09:00 and 14:00 runs never fired, the 14:00
    retry arrived at 17:46), so a slot stays due until the next slot starts
    (20:00 until midnight). Receipts in state/published.json stop doubles; a
    slot that is overtaken by the next one is skipped, never posted twice."""
    due = None
    for s in SLOTS:
        h, m = map(int, s.split(":"))
        t = dt.datetime.combine(now.date(), dt.time(h, m), IST)
        if t <= now and (window_min is None or now < t + dt.timedelta(minutes=window_min)): due = (now.date(), s)
    return due

def pick(kind, key, bank, state):
    used = set(state["used"])
    pool = bank["carousels"] if kind == "carousel" else [q for q in bank["quotes"] if kind == "quote" or g.reel_ok(q)]
    free = [x for x in pool if x["id"] not in used]
    if not free:
        print(f"WARN pool '{kind}' exhausted - recycling. Run refill.py / add quotes.", file=sys.stderr)
        ids = {x["id"] for x in pool}; state["used"] = [u for u in state["used"] if u not in ids]; free = pool
    return random.Random(key).choice(sorted(free, key=lambda x: x["id"]))

def platforms(kind):
    e = os.environ
    ig = all(e.get(k) for k in ("META_PAGE_TOKEN", "IG_USER_ID")); fb = all(e.get(k) for k in ("META_PAGE_TOKEN", "FB_PAGE_ID"))
    yt = kind == "reel" and all(e.get(k) for k in ("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN"))
    return [n for n, ok in (("ig", ig), ("fb", fb), ("yt", yt)) if ok]

def post_all(kind, item, files, cap, yt_title, key, rec, live):
    e = os.environ; errs = []
    def step(name, fn):
        if name in rec: return
        try: rec[name] = fn()
        except Exception as ex: errs.append(f"{name}: {type(ex).__name__}: {str(ex)[:300]}"); print("ERROR", errs[-1], file=sys.stderr)
    plan = platforms(kind); ig_ok, fb_ok, yt_ok = "ig" in plan, "fb" in plan, "yt" in plan
    print(f"[{key}] {kind} {item['id']} -> {plan or 'NO PLATFORMS (secrets missing)'}")
    if not live: print("   DRY-RUN: files", [os.path.basename(f) for f in files]); return errs
    import meta_pub as M
    tok = e.get("META_PAGE_TOKEN")
    if ig_ok:
        if kind == "reel": step("ig", lambda: M.ig_reel(files[0], cap, e["IG_USER_ID"], tok))
        else:
            import media_branch
            urls = media_branch.publish(files, key.replace(":", ""), ROOT) if "ig" not in rec else []
            step("ig", lambda: M.ig_image(urls[0], cap, e["IG_USER_ID"], tok) if kind == "quote" else M.ig_carousel(urls, cap, e["IG_USER_ID"], tok))
    if fb_ok: step("fb", lambda: M.fb_reel(files[0], cap, e["FB_PAGE_ID"], tok) if kind == "reel" else M.fb_photos(files, cap, e["FB_PAGE_ID"], tok))
    if yt_ok:
        import yt_upload
        def yt():
            vid, privacy = yt_upload.upload_short(files[0], yt_title, cap)
            print(f"   YOUTUBE: https://youtube.com/shorts/{vid} privacy={privacy}"); return vid
        step("yt", yt)
    return errs

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--live", action="store_true"); ap.add_argument("--slot"); ap.add_argument("--plan", type=int)
    ap.add_argument("--out", default=os.path.join(ROOT, "out")); ap.add_argument("--silent", action="store_true", help="force music-only reels")
    ap.add_argument("--kind", choices=["quote", "carousel", "reel"]); ap.add_argument("--item"); ap.add_argument("--audio", help="JSON audio plan override")
    a = ap.parse_args(); bank = g.load_bank(); state = g.load_state()
    if a.plan:
        st = {"used": list(state["used"])}; today = max(EPOCH, dt.datetime.now(IST).date())
        for d in range(a.plan):
            day = today + dt.timedelta(days=d); row = []
            for s in SLOTS:
                k = kind_for(day, s); fmt = yt_format(day, s); it = pick(k, f"{day}T{s}", bank, st); st["used"].append(it["id"])
                row.append(f"{s} {fmt:11} {it['id']} {(it.get('text') or it['title'])[:50]}")
            print(day.strftime("%a %Y-%m-%d"), " | ".join(row))
        return
    if a.slot:
        d, s = a.slot.split("T"); day = dt.date.fromisoformat(d); slot = s
        if s not in SLOTS and not a.kind: sys.exit("custom slot times need --kind")
    else:
        ds = due_slot(dt.datetime.now(IST))
        if not ds: print("no slot due now"); return
        day, slot = ds
    key = f"{day}T{slot}"; pubs = json.load(open(PUB)) if os.path.exists(PUB) else {}
    rec = pubs.get(key, {})
    kind = a.kind or kind_for(day, slot)
    if rec.get("done"): print(f"[{key}] already done"); return
    if a.live and not platforms(kind):
        print(f"[{key}] {kind}: no platform configured for this format yet (Meta secrets missing) - skipped, quote not used up"); return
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
        print(f"   format: {fmt}; audio: {mode}, voice={plan['voice'] if 'voice' in mode else '-'}, music={plan['track']['title'] if mode != 'voice_only' else '-'}")
    files = g.run(render_kind, item, outdir, track=False, plan=plan)
    if plan:
        meta_p = os.path.join(outdir, f"{item['id']}_reel_audio.json")
        if os.path.exists(meta_p):
            meta = json.load(open(meta_p)); plan["sfx_used"] = meta.get("sfx", [])
            print(f"   art: {meta['art']['theme']} ({meta['art']['source']}), sfx: {meta.get('sfx') or 'none'}")
    cap_txt = open(os.path.join(outdir, f"{item['id']}_{kind}_caption.txt")).read()
    yt_title = cap_txt.split("\n")[0].replace("YOUTUBE_TITLE: ", ""); cap = cap_txt.split("CAPTION:\n", 1)[1].strip()
    errs = post_all(kind, item, files, cap, yt_title, key, rec, a.live)
    if a.live:
        rec["item"] = item["id"]; rec["kind"] = kind; rec["done"] = not errs
        pubs[key] = rec; os.makedirs(os.path.dirname(PUB), exist_ok=True); json.dump(pubs, open(PUB, "w"), indent=1)
        if item["id"] not in state["used"]:
            state["used"].append(item["id"]); state["history"].append({"id": item["id"], "kind": kind, "slot": key})
            if plan: state.setdefault("reel_audio", []).append({"slot": key, "mode": plan["mode"], "file": plan["track"]["file"] if plan["mode"] != "voice_only" else None, "sfx": plan.get("sfx_used", [])})
            g.save_state(state)
    if errs: sys.exit(1)

if __name__ == "__main__": main()
