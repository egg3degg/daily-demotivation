"""Formats v3 runtime: format rotation, content-bank picks, rendering and captions for both platforms.

Used by autopilot.py (YouTube, one slot per run) and tools/queue_refill.py (Instagram queue, pre-rendered).
  python tools/formats_v3/v3.py plan [days]          # print the YT + IG rotation from config v3.start
  python tools/formats_v3/v3.py render yt 2026-12-15T09:00 OUTDIR   # render one slot (no posting)

Rotation: FORMATS in a fixed cycle over consecutive 09/14/20 IST slots from config v3.start, with Instagram offset by
v3.ig_offset so the two platforms show different formats in the same slot. A cycle of 7 never repeats a format back to
back and gives every format 3 posts per platform within 21 slots.
Items: least-used item of that format on the platform; never the same item on both platforms within 3 days.
Fallback: if a stock asset can't be fetched (Commons down), the slot renders a code-drawn format instead of failing."""
from __future__ import annotations
import datetime as dt, json, os, re, shutil, sys, traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent; ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT))
import autopilot_config as apc

IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
SLOTS = ["09:00", "14:00", "20:00"]   # legacy index order (slot_index); scheduled slots per day: slots_on()

def slots_on(day, platform=None) -> list[str]:
    """Scheduled slots on a day: 09/14/20 IST through 25 Dec 2026, 09/20 IST from 26 Dec 2026;
    from 29 Dec 2026 IG 09:00 and YT 20:00 only."""
    return apc.slots_for_day(day, platform)
FORMATS = ["video_reel", "dictionary", "corporate_translator", "poster_carousel", "conspiracy_voice", "coded_animation", "chat_mockup"]
ASSET_FORMATS = {"video_reel", "poster_carousel", "conspiracy_voice"}
FALLBACKS = ["coded_animation", "corporate_translator", "chat_mockup"]
MUSIC = {  # rotated by item index; all Kevin MacLeod, CC BY 4.0 (credited in every caption)
    "video_reel": ["gymnopedie_no_1.mp3", "gymnopedie_no_3.mp3", "sad_trio.mp3"],
    "dictionary": ["gymnopedie_no_3.mp3", "airport_lounge.mp3"],
    "corporate_translator": ["local_forecast_elevator.mp3", "lobby_time.mp3"],
    "poster_carousel": ["impact_prelude.mp3", "gymnopedie_no_1.mp3"],
    "conspiracy_voice": ["epic_unease.mp3", "volatile_reaction.mp3"],
    "coded_animation": ["sad_trio.mp3", "lobby_time.mp3"],
    "chat_mockup": ["airport_lounge.mp3", "carefree.mp3"],
    "music_reel": ["gymnopedie_no_1.mp3", "sad_trio.mp3", "lobby_time.mp3"],
    "voice_reel": ["gymnopedie_no_3.mp3", "airport_lounge.mp3", "local_forecast_elevator.mp3"],
    "advent_door": ["gymnopedie_no_1.mp3"],
    "prebuilt": [""],
}
TAG = {"video_reel": "deadpan", "dictionary": "wordoftheday", "corporate_translator": "corporatelife", "poster_carousel": "officehumor",
       "conspiracy_voice": "deadpan", "coded_animation": "mondaymood", "chat_mockup": "relatable",
       "music_reel": "deadpan", "voice_reel": "deadpan", "advent_door": "christmas", "prebuilt": "officehumor"}
VISUAL_CREDIT = {
    "video_reel": "Footage: Wikimedia Commons (public domain / CC0).",
    "poster_carousel": "Photos: Unsplash and US public-domain images via Wikimedia Commons (CC0 / public domain).",
    "conspiracy_voice": "Photo: Unsplash via Wikimedia Commons (CC0).",
}
SERIES = {"dictionary": "The Demotivational Dictionary", "corporate_translator": "Corporate Translator",
          "conspiracy_voice": "They Don't Want You To Know", "coded_animation": "The System", "chat_mockup": "Texts From Future You"}


def cfg() -> dict:
    return apc.get("v3") or {}

def parse_key(key: str) -> dt.datetime:
    return dt.datetime.fromisoformat(key).replace(tzinfo=IST)

def start_key() -> str:
    return cfg().get("start", "2026-12-14T20:00")

def enabled_for(key: str) -> bool:
    c = cfg()
    if not c.get("enabled") or key[11:16] not in slots_on(key[:10]): return False
    try: return parse_key(key) >= parse_key(start_key())
    except ValueError: return False

TWO_SLOT_FROM = dt.date(2026, 12, 26)

def slot_index(key: str) -> int:
    """Position of a slot in the rotation. Counts the legacy 09/14/20 grid until 25 Dec 2026 (unchanged history),
    then counts only the slots actually scheduled, so dropping 14:00 no longer freezes the rotation on the
    formats that sat on the 09:00/20:00 residues (the Jan 2-8 2027 all-corporate_translator refill bug)."""
    s = parse_key(start_key()); t = parse_key(key)
    if t.date() < TWO_SLOT_FROM:
        return (t.date() - s.date()).days * 3 + SLOTS.index(key[11:16]) - SLOTS.index(start_key()[11:16])
    idx = (TWO_SLOT_FROM - s.date()).days * 3 - SLOTS.index(start_key()[11:16])
    d = TWO_SLOT_FROM
    while d < t.date():
        idx += len(slots_on(d)); d += dt.timedelta(days=1)
    todays = slots_on(d)
    hhmm = key[11:16]
    idx += todays.index(hhmm) if hhmm in todays else sum(1 for x in todays if x < hhmm)
    return idx

def _formats_for(platform: str) -> list[str]:
    c = cfg()
    key = f"{platform}_formats"
    if key in c and c[key] is not None:
        return list(c[key])   # an explicit empty list means auto-rotation is discontinued
    return c.get("formats") or FORMATS

def format_for(platform: str, key: str) -> str:
    if platform == "yt":
        pin = (cfg().get("yt_pinned_slots") or {}).get(key)
        if pin and pin.get("format"):
            return pin["format"]
    fm = _formats_for(platform)
    if not fm:
        return ""   # no auto formats: rotation discontinued
    off = int(cfg().get("ig_offset", 3)) if platform == "ig" else 0
    return fm[(slot_index(key) + off) % len(fm)]

def _punch_word_of(text: str) -> str:
    import re as _re
    words = [w.strip(".,!?;:'\"“”‘’") for w in text.split() if len(w.strip(".,!?;:'\"“”‘’")) >= 4]
    return (words[-1] if words else "WAIT").upper() + "."

def bank(fmt: str) -> list[dict]:
    if fmt in ("music_reel", "voice_reel"):
        import captions as _cap
        qs = json.loads((ROOT / "bank.json").read_text()).get("quotes") or []
        out = []
        for q in qs:
            if not q.get("reel_ok", True) or q.get("held"):
                continue
            setup, punch = _cap.split_setup_punch(q["text"])
            out.append({
                "id": q["id"], "qid": q["id"], "theme": _cap.theme_tag(q["id"], q["text"], q),
                "setup": setup or q["text"], "punch": punch if setup else "",
                "full_text": q["text"], "punch_word": _punch_word_of(punch or q["text"]),
                "caption": _cap.footnote_for(q["id"], q["text"]) or q["text"],
            })
        return out
    return json.loads((HERE / "banks" / f"{fmt}.json").read_text())["items"]

def item_by_id(fmt: str, iid: str) -> dict:
    return next(x for x in bank(fmt) if x["id"] == iid)

# ---------- usage across both platforms ----------
def usage() -> list[dict]:
    """[{platform, key, format, item}] from YouTube receipts and the Instagram queue."""
    out = []
    pub = ROOT / "state" / "published.json"
    if pub.exists():
        for k, r in json.loads(pub.read_text()).items():
            if (r.get("v3") or {}).get("item"): out.append({"platform": "yt", "key": k, **r["v3"]})
    q = ROOT / "manual_queue" / "state.json"
    if q.exists():
        for it in json.loads(q.read_text()).get("items", []):
            if (it.get("v3") or {}).get("item"): out.append({"platform": "ig", "key": it.get("planned"), **it["v3"]})
    return out

def lines_used(platform: str) -> set[str]:
    """bank.json qids already posted or planned on this platform (video_reel reuses bank lines)."""
    ids = set()
    try:
        st = json.loads((ROOT / "state" / "used.json").read_text())
        for h in st.get("history", []):
            ig = str(h.get("slot", "")).startswith("manual")
            if (platform == "ig") == ig: ids.add(h.get("id"))
        if platform == "yt": ids |= {r.get("item") for r in json.loads((ROOT / "state" / "published.json").read_text()).values()}
    except Exception: pass
    if platform == "ig":
        try:
            for it in json.loads((ROOT / "manual_queue" / "state.json").read_text()).get("items", []):
                if it.get("status") == "posted" or it.get("ig"): ids.add(it.get("qid"))
        except Exception: pass
    return ids

def _recent_same_platform(uses: list[dict], platform: str, key: str, n: int = 1) -> set[str]:
    prev = sorted((u for u in uses if u["platform"] == platform and (u.get("key") or "") < key), key=lambda u: u.get("key") or "")
    return {u["item"] for u in prev[-n:]}

def pick_item(platform: str, fmt: str, key: str, extra: list[dict] = ()) -> dict:
    items = [x for x in bank(fmt) if not x.get("manual_only")]   # manual_only items (e.g. rerun tests) are placed by hand only
    uses = usage() + list(extra); t = parse_key(key)
    other = "ig" if platform == "yt" else "yt"
    def near_other(iid):
        for u in uses:
            if u["platform"] == other and (u["format"] == fmt or fmt in ("music_reel", "voice_reel", "video_reel")) and u["item"] == iid:
                try:
                    if abs(parse_key(u["key"]) - t) < dt.timedelta(days=3): return True
                except Exception: return True
        return False
    same = [u for u in uses if u["platform"] == platform and u["format"] == fmt and u.get("key") != key]
    used_here = {u["item"] for u in same}
    posted_lines = lines_used(platform) if fmt in ("video_reel", "music_reel", "voice_reel") else set()
    cand = [x for x in items if x["id"] not in used_here and not near_other(x["id"]) and x.get("qid") not in posted_lines]
    if not cand:   # bank exhausted on this platform: reuse the item whose nearest use on this platform is farthest
        # away in time from this slot (before or after), so a rerun never lands next to another airing of the same item.
        # The old rule sorted by the latest use key, which counted FUTURE planned uses as recent and kept
        # returning the same ct06/ct08 pair (Jan 2-8 2027 refill bug).
        def nearest_days(iid):
            ds = []
            for u in same:
                if u["item"] != iid: continue
                try: ds.append(abs((parse_key(u["key"]) - t).total_seconds()) / 86400)
                except Exception: pass
            return min(ds) if ds else 1e9
        pool = [x for x in items if not near_other(x["id"]) and x.get("qid") not in posted_lines]
        if not pool:   # everything is near the other platform: still avoid the most recent same-platform items
            pool = [x for x in items if x.get("qid") not in posted_lines] or items
        order = {x["id"]: i for i, x in enumerate(items)}
        pool = sorted(pool, key=lambda x: (-nearest_days(x["id"]), order[x["id"]]))
        prev_ids = _recent_same_platform(uses, platform, key, n=1)
        if len(pool) > 1 and pool[0]["id"] in prev_ids:
            pool = [x for x in pool if x["id"] not in prev_ids] + [x for x in pool if x["id"] in prev_ids]
        return pool[0]
    # theme mix: work humour ~ config theme_mix.work (25%). Over this platform's last 6 v3 posts, if work is already at or
    # above target, prefer a non-work item (corporate_translator is all work, so it always counts).
    target = float((apc.get("theme_mix") or {}).get("work", 0.25))
    prev = sorted((u for u in uses if u["platform"] == platform and (u.get("key") or "") < key), key=lambda u: u.get("key") or "")[-6:]
    def theme(u):
        try: return item_by_id(u["format"], u["item"]).get("theme")
        except StopIteration: return None
    share = sum(theme(u) == "work" for u in prev) / len(prev) if prev else 0.0
    if share >= target:
        cand = sorted(cand, key=lambda x: x.get("theme") == "work")   # stable: bank order within each group
    return cand[0]   # same-platform use only, so one platform's picks never reshuffle the other's

# ---------- copy helpers ----------
def number(fmt: str, item: dict) -> int:
    return [x["id"] for x in bank(fmt)].index(item["id"]) + 1

def music_for(fmt: str, item: dict) -> str:
    m = MUSIC[fmt]; return m[(number(fmt, item) - 1) % len(m)]

def credit_for(music_file: str) -> tuple[str, str]:
    if not music_file:
        return "", ""
    lib = json.loads((ROOT / "music" / "library.json").read_text())
    t = next(x for x in lib if os.path.basename(x["file"]) == music_file)
    return t["title"], t["credit"]

def main_line(fmt: str, it: dict) -> str:
    if fmt == "video_reel": return f"{it['setup']} {it['punch']}"
    if fmt == "dictionary": return f"{it['word'][0].upper() + it['word'][1:]} ({it['pos']}): {it['defn']}"
    if fmt == "corporate_translator": return f"\u201c{it['msgs'][0][3]}\u201d = {it['msgs'][0][4]}"
    if fmt == "poster_carousel": return f"{it['slides'][-1][1]}: {it['slides'][-1][2]}"
    if fmt == "conspiracy_voice": return f"They don't want you to know: {it['voice']}"
    if fmt == "coded_animation": return it["title"] if it["type"] == "pie" else f"{it['label']}\u2026 {it['title']}."
    if fmt == "chat_mockup": return "Texts From Future You: " + next(t[1:] for _, t in it["thread"] if t.startswith("*"))
    if fmt in ("music_reel", "voice_reel"): return it.get("full_text") or f"{it['setup']} {it['punch']}".strip()
    if fmt == "advent_door": return f"Door {it['door']}: {it['line']}"
    if fmt == "prebuilt": return it["title"]
    return ""

def yt_title(fmt: str, it: dict) -> str:
    s = main_line(fmt, it).replace("\u201c", "'").replace("\u201d", "'")
    return (s if len(s) <= 90 else s[:87].rsplit(" ", 1)[0] + "\u2026") + " #Shorts"

def captions(fmt: str, it: dict, music_file: str | None, slot_key: str | None = None) -> tuple[str, str]:
    """(instagram, youtube). A second deadpan line, no CTA; <= 3 IG hashtags; music credit (CC BY) always; visual credit where used."""
    line = it["caption"].strip()
    assert not re.search(r"\b(follow (us|me|for)|tag (someone|a friend)|comment below|link in bio|share this|subscribe to)\b", line, re.I), line
    core = [t for t in (apc.get("captions", "ig_tag_core") or ["demotivation", "relatable"])][:2]
    tag_extra = it.get("tag") or TAG[fmt]
    tags = list(dict.fromkeys(core + [tag_extra]))[: int(apc.get("captions", "ig_max_hashtags") or 3)]
    credits = ([f"Music: {credit_for(music_file)[1]}"] if music_file else []) + ([VISUAL_CREDIT[fmt]] if fmt in VISUAL_CREDIT else [])
    import captions as _cap
    rp = it.get("reply_prompt") or (_cap.reply_prompt_for(slot_key) if (slot_key and fmt != "advent_door") else "")
    ig_parts = [line] + ([rp] if rp else []) + [" ".join("#" + t for t in tags), "\n".join(credits)]
    ig = "\n\n".join(p for p in ig_parts if p)
    yt = "\n\n".join(p for p in [main_line(fmt, it), line, "#Shorts #demotivation #" + tag_extra, "\n".join(credits)] if p)
    return ig, yt

# ---------- render ----------
def _jpg(png: str, out: Path) -> str:
    from PIL import Image
    Image.open(png).convert("RGB").save(out, quality=92); return str(out)

def _hook_style_for(key: str | None) -> tuple[str, str]:
    ab = cfg().get("hook_ab") or {}
    styles = ab.get("styles") or ["A", "B"]
    names = ab.get("variant_names") or {"A": "hook-A-punch", "B": "hook-B-kinetic"}
    idx = slot_index(key) if key else 0
    st = styles[idx % len(styles)]
    return st, names.get(st, f"hook-{st}")

def _render(platform: str, fmt: str, it: dict, outdir: Path, key: str | None = None) -> dict:
    import common
    common.OUT = str(outdir); outdir.mkdir(parents=True, exist_ok=True)
    music = music_for(fmt, it); n = number(fmt, it); kind = "reel"; files = []
    name = fmt
    if fmt == "video_reel":
        import video_reel as M
        p, tp = M.build(dict(it, music=music), name)
    elif fmt == "dictionary":
        import dictionary as M
        p, tp = M.reel(dict(it, no=n, music=music), name)
    elif fmt == "corporate_translator":
        import corporate_translator as M
        p, tp, _ = M.reel(it["msgs"][:3], name, hook=it["hook"], series=f"{SERIES[fmt]} #{n:02d}", music=music)
    elif fmt == "poster_carousel":
        import poster_carousel as M
        if platform == "ig":
            pngs = M.carousel(it["slides"], name, hook=it["hook"]); kind = "carousel"; tp = None
            files = [_jpg(s, outdir / f"slide_{i + 1}.jpg") for i, s in enumerate(pngs)]
            for s in pngs: os.remove(s)
            p = None
        else:
            p, tp = M.reel(it["slides"], name, hook=it["hook"], music=music)
    elif fmt == "conspiracy_voice":
        import conspiracy_voice as M
        p, tp = M.reel(dict(it, hook="They don't want you to know this.", music=music, file_no=f"{n:04d}"), name)
    elif fmt == "coded_animation":
        import coded_animation as M
        c = dict(it, music=music, series=f"{SERIES[fmt]} \u00b7 Log #{n:02d}")
        p, tp = (M.weekend_pie if it["type"] == "pie" else M.motivation_loading)(c, name)
    elif fmt == "chat_mockup":
        import chat_mockup as M
        p, tp, _ = M.reel(name, hook=it["hook"], series=f"{SERIES[fmt]} #{n:02d}", thread=it["thread"], music=music)
    elif fmt in ("music_reel", "voice_reel"):
        import hook_reel as M
        st, vname = _hook_style_for(key)
        p, tp = M.build(dict(it, music=music, voice_mode="music_only" if fmt == "music_reel" else "voice"), name, style=st)
    elif fmt == "advent_door":
        import advent_door as M
        p, tp = M.build(dict(it, music=music), name)
    elif fmt == "prebuilt":
        import subprocess
        qf = it["queue_folder"]
        dst = outdir / "reel.mp4"
        local = ROOT / "manual_queue" / qf / "reel.mp4"
        if local.exists():
            shutil.copy2(local, dst)
        else:
            subprocess.run(["git", "-C", str(ROOT), "fetch", "origin", "queue-media", "--depth=1"], check=True)
            raw = subprocess.check_output(["git", "-C", str(ROOT), "show", f"origin/queue-media:manual_queue/{qf}/reel.mp4"])
            dst.write_bytes(raw)
        p = None; tp = None; files = [str(dst)]
    else:
        raise KeyError(fmt)
    if p:
        dst = outdir / "reel.mp4"; shutil.move(p, dst); files = [str(dst)]
        for d in outdir.iterdir():
            if d.is_dir(): shutil.rmtree(d, ignore_errors=True)
    ig, yt = captions(fmt, it, None if kind == "carousel" else music, slot_key=key)   # a silent carousel credits only its photos
    title, credit = credit_for(music)
    return {"format": fmt, "item": it["id"], "qid": it.get("qid") or f"v3-{it['id']}", "kind": kind, "files": files,
            "ig_caption": ig, "yt_caption": yt, "yt_title": yt_title(fmt, it), "text": main_line(fmt, it),
            "music": {"file": f"music/{music}" if music else "", "track": title, "credit": credit}, "punch_s": tp, "theme": it.get("theme"),
            **({"hook_variant": _hook_style_for(key)[1]} if fmt in ("music_reel", "voice_reel") else {})}

def render_slot(platform: str, key: str, outdir, fmt: str | None = None, item_id: str | None = None, extra=(), neighbours=()) -> dict:
    """Render the v3 post for a slot. Falls back to a code-drawn format if stock assets can't be fetched."""
    outdir = Path(outdir)
    if platform == "yt" and not fmt and not item_id:
        pin = (cfg().get("yt_pinned_slots") or {}).get(key)
        if pin:
            fmt, item_id = pin.get("format"), pin.get("item")
    fmt = fmt or format_for(platform, key)
    it = item_by_id(fmt, item_id) if item_id else pick_item(platform, fmt, key, extra)
    try:
        r = _render(platform, fmt, it, outdir, key=key)
    except Exception as e:
        if fmt not in ASSET_FORMATS: raise
        print(f"WARN v3 {fmt} failed ({type(e).__name__}: {str(e)[:200]}); falling back to a coded format", file=sys.stderr)
        traceback.print_exc()
        fb = next(f for f in FALLBACKS if f not in neighbours and f != fmt)
        shutil.rmtree(outdir, ignore_errors=True)
        it = pick_item(platform, fb, key, extra)
        r = _render(platform, fb, it, outdir, key=key); r["fallback_from"] = fmt
    return r

def simulate_yt(until_key: str, extra: list | None = None) -> list[dict]:
    """Predicted YouTube picks for future v3 slots (no receipt yet) up to until_key, so Instagram plans avoid them."""
    extra = list(extra or []); out = []
    pub = ROOT / "state" / "published.json"; done = set(json.loads(pub.read_text())) if pub.exists() else set()
    now = dt.datetime.now(IST); s = max(parse_key(start_key()), now - dt.timedelta(hours=8))
    d = s.date()
    while True:
        for sl in slots_on(d, "yt"):
            key = f"{d.isoformat()}T{sl}"
            if key > until_key: return out
            if parse_key(key) < parse_key(start_key()) or key in done or parse_key(key) < now - dt.timedelta(hours=8): continue
            pin = (cfg().get("yt_pinned_slots") or {}).get(key)
            f = (pin or {}).get("format") or format_for("yt", key)
            it = item_by_id(f, pin["item"]) if (pin and pin.get("item")) else pick_item("yt", f, key, extra + out)
            out.append({"platform": "yt", "key": key, "format": f, "item": it["id"]})
        d += dt.timedelta(days=1)

def neighbours(platform: str, key: str) -> list[str]:
    i = slot_index(key); fm = _formats_for(platform); off = int(cfg().get("ig_offset", 3)) if platform == "ig" else 0
    if not fm:
        return ["", ""]
    return [fm[(i - 1 + off) % len(fm)], fm[(i + 1 + off) % len(fm)]]

def plan(days: int = 7, start: str | None = None) -> list[tuple]:
    s = parse_key(start or start_key()); rows = []; extra = []
    for d in range(days):
        for sl in slots_on(s.date() + dt.timedelta(days=d)):
            key = f"{(s.date() + dt.timedelta(days=d)).isoformat()}T{sl}"
            if parse_key(key) < s: continue
            for plat in ("yt", "ig"):
                f = format_for(plat, key); it = pick_item(plat, f, key, extra)
                extra.append({"platform": plat, "key": key, "format": f, "item": it["id"]})
                rows.append((key, plat, f, it["id"], main_line(f, it)))
    return rows

if __name__ == "__main__":
    a = sys.argv[1:]
    if a and a[0] == "plan":
        for r in plan(int(a[1]) if len(a) > 1 else 7): print(" | ".join(str(x) for x in r))
    elif a and a[0] == "render":
        r = render_slot(a[1], a[2], a[3]); print(json.dumps({k: v for k, v in r.items() if k not in ("ig_caption", "yt_caption")}, indent=1)); print(r["ig_caption"]); print("----"); print(r["yt_caption"])
