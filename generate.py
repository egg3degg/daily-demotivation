#!/usr/bin/env python3
"""Daily Dose of Demotivation - content generator (Pillow + ffmpeg, all free).

Usage:
  python3 generate.py quote    [--out DIR] [--id q001] [--no-track]
  python3 generate.py carousel [--out DIR] [--id c001]
  python3 generate.py reel     [--out DIR] [--id q003] [--seconds 9]
  python3 generate.py next --format quote|carousel|reel   # picks unused item, marks used
Each run writes media + caption.txt (caption, hashtags, YouTube title). 
Repeat tracking: state/used.json (items are never reused until the bank is exhausted).
"""
import argparse, json, os, random, subprocess, sys, textwrap, hashlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from datetime import datetime
import captions as capmod
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = os.path.dirname(os.path.abspath(__file__))
HANDLE = "@the.daily.demotivation"
BRAND = "DAILY DOSE OF DEMOTIVATION"
F_SERIF = os.path.join(ROOT, "fonts/DMSerifDisplay-Regular.ttf")
F_ITALIC = os.path.join(ROOT, "fonts/DMSerifDisplay-Italic.ttf")
F_MONO_B = os.path.join(ROOT, "fonts/SpaceMono-Bold.ttf")
F_MONO = os.path.join(ROOT, "fonts/SpaceMono-Regular.ttf")

# (bg_top, bg_bottom, text, accent)
THEMES = [
    ((22, 24, 28), (38, 41, 48), (240, 236, 226), (214, 168, 90)),   # charcoal + gold
    ((244, 239, 228), (226, 219, 203), (28, 28, 30), (176, 58, 46)), # paper + red
    ((18, 38, 36), (28, 58, 54), (233, 241, 236), (240, 190, 110)),  # deep teal
    ((52, 30, 44), (30, 18, 30), (245, 232, 236), (240, 140, 120)),  # plum
    ((30, 36, 60), (16, 20, 38), (232, 236, 248), (130, 180, 240)),  # midnight
]
# Hashtags and YouTube titles live in captions.py (5-tag IG cap; #Shorts only in the YT description).
HASHTAGS = "#demotivation #deadpan #relatable #adulting #reels"

def font(path, size): return ImageFont.truetype(path, size)

def gradient(w, h, top, bot):
    g = Image.new("RGB", (1, h))
    px = g.load()
    for y in range(h):
        t = y / (h - 1)
        px[0, y] = tuple(int(top[i] + (bot[i] - top[i]) * t) for i in range(3))
    return g.resize((w, h))

def grain(img, seed, amount=10):
    rnd = random.Random(seed)
    n = Image.effect_noise(img.size, amount).convert("RGB")
    return Image.blend(img, Image.composite(img, n, Image.new("L", img.size, 235)), 0.5)

def wrap_fit(draw, text, fpath, box_w, box_h, max_size=120, min_size=44, line_gap=1.18):
    for size in range(max_size, min_size - 1, -2):
        f = font(fpath, size)
        words, lines, cur = text.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if draw.textlength(t, font=f) <= box_w: cur = t
            else: lines.append(cur); cur = w
        lines.append(cur)
        lh = int(size * line_gap)
        if lh * len(lines) <= box_h and all(draw.textlength(l, font=f) <= box_w for l in lines):
            return f, lines, lh
    return f, lines, lh

def base(w, h, theme, seed):
    top, bot, txt, acc = theme
    img = gradient(w, h, top, bot)
    return grain(img, seed)

def chrome(img, theme, label=None, page=None):
    """Brand header, accent rule, handle footer."""
    d = ImageDraw.Draw(img); w, h = img.size; _, _, txt, acc = theme
    m = int(w * 0.09)
    d.text((m, int(h * 0.055)), label or BRAND, font=font(F_MONO_B, 26), fill=acc)
    d.rectangle([m, int(h * 0.055) + 52, m + 90, int(h * 0.055) + 56], fill=acc)
    ft = font(F_MONO, 30)
    d.text((m, h - int(h * 0.075)), HANDLE, font=ft, fill=txt)
    if page:
        s = f"{page[0]}/{page[1]}"
        d.text((w - m - d.textlength(s, font=ft), h - int(h * 0.075)), s, font=ft, fill=acc)

def draw_text_block(img, text, theme, fpath=F_SERIF, region=None, max_size=118, anchor_center=True, alpha_lines=None):
    d = ImageDraw.Draw(img); w, h = img.size; _, _, txt, acc = theme
    m = int(w * 0.09)
    x0, y0, x1, y1 = region or (m, int(h * 0.15), w - m, int(h * 0.86))
    f, lines, lh = wrap_fit(d, text, fpath, x1 - x0, y1 - y0, max_size=max_size)
    total = lh * len(lines)
    y = y0 + ((y1 - y0 - total) // 2 if anchor_center else 0)
    for i, l in enumerate(lines):
        d.text((x0, y + i * lh), l, font=f, fill=txt)
    return d

def caption_for(kind, text, title=None, qid=None, credit=None):
    """YouTube title is the raw line; #Shorts belongs in the description only."""
    return capmod.caption_for(kind, text, title=title, qid=qid, credit=credit)

# ---------- formats ----------
def make_quote(item, outdir, seed=None):
    W, H = 1080, 1350
    seed = seed if seed is not None else int(hashlib.md5(item["id"].encode()).hexdigest(), 16)
    theme = THEMES[seed % len(THEMES)]
    img = base(W, H, theme, seed)
    # oversized decorative quote mark
    d = ImageDraw.Draw(img)
    d.text((int(W * .06), int(H * .08)), "\u201c", font=font(F_SERIF, 420), fill=tuple(int(c * .35 + theme[1][i] * .65) for i, c in enumerate(theme[3])))
    chrome(img, theme)
    draw_text_block(img, item["text"], theme, region=(int(W * .09), int(H * .22), int(W * .91), int(H * .84)), max_size=104)
    path = os.path.join(outdir, f"{item['id']}_quote.jpg"); img.convert("RGB").save(path, quality=92, subsampling=0)
    cap, yt = caption_for("quote", item["text"], qid=item.get("id"))
    return [path], cap, yt

def make_carousel(item, outdir, seed=None, append_cta=False):
    W, H = 1080, 1350
    seed = seed if seed is not None else int(hashlib.md5(item["id"].encode()).hexdigest(), 16)
    theme = THEMES[seed % len(THEMES)]
    slides = list(item["slides"])
    if append_cta and (not slides or slides[-1].strip().lower().rstrip(".") != "link in bio"):
        slides.append("Link in bio.")
    n = len(slides); paths = []
    for i, s in enumerate(slides, 1):
        img = base(W, H, theme, seed + i)
        chrome(img, theme, page=(i, n))
        d = ImageDraw.Draw(img)
        if i == 1:   # cover: bigger title, 'swipe' hint
            draw_text_block(img, s, theme, region=(int(W*.09), int(H*.2), int(W*.91), int(H*.78)), max_size=130)
            d.text((int(W*.09), int(H*.82)), "SWIPE  \u2192", font=font(F_MONO_B, 34), fill=theme[3])
        else:
            last = (i == n)
            draw_text_block(img, s, theme, fpath=F_ITALIC if last else F_SERIF,
                            region=(int(W*.09), int(H*.2), int(W*.91), int(H*.8)), max_size=110)
        p = os.path.join(outdir, f"{item['id']}_slide{i}.jpg"); img.convert("RGB").save(p, quality=92, subsampling=0); paths.append(p)
    text = item["title"] + ": " + " / ".join(slides[1:])
    cap, yt = caption_for("carousel", slides[0] + " (swipe)\n" + "\n".join(slides[1:]), item["title"])
    return paths, cap, yt

def ease(t): t = max(0, min(1, t)); return 1 - (1 - t) ** 3

def reel_ok(item): return len(item["text"]) <= 80

def make_reel(item, outdir, seed=None, seconds=9, fps=30, voice=True, plan=None):
    """9:16 reel with an audio plan: {"mode": voice_music|music_only|voice_only|silent, "voice": key, "track": library entry}.
    Voice modes: words appear and highlight as they are spoken (phrase-timed, deadpan pauses). Music-only: words land on the beat,
    with an extra beat of silence before the punchline. Mix: ducking + loudnorm -14 LUFS (audio.py)."""
    import audio as A
    W, H = 1080, 1920
    seed = seed if seed is not None else int(hashlib.md5(item["id"].encode()).hexdigest(), 16)
    import art as ART
    txt, acc, bot = ART.TEXT, ART.ACCENT, (12, 12, 12)   # reels use the brand look: near-black + lime
    m = int(W * .09)
    rnd = random.Random(seed)
    if plan is None:
        mode = "voice_music" if voice else "music_only"
        plan = {"mode": mode, "voice": A.pick_voice(rnd), "track": A.pick_track(rnd, mode)}
    mode = plan["mode"]; track = plan.get("track") if mode in ("voice_music", "music_only") else None
    timings, vpath, used_voice, lead = None, None, None, 0.55
    if mode in ("voice_music", "voice_only"):
        try:
            timings, speech_end, vpath, used_voice = A.synth_any(item["text"], plan.get("voice", "narrator"), os.path.join(outdir, f"{item['id']}_voice"))
            seconds = int(min(plan.get("max_seconds", 13), max(plan.get("min_seconds", 8), round(lead + speech_end + 2.4 + 0.49))))
        except Exception as e:
            print("WARN no voice available, switching to music-only:", e, file=sys.stderr)
            mode = "music_only"; track = track or A.pick_track(rnd, "music_only")
    tmp = Image.new("RGB", (W, H)); td = ImageDraw.Draw(tmp)
    f, lines, lh = wrap_fit(td, item["text"], F_SERIF, W - 2 * m, int(H * .50), max_size=104, min_size=52)
    total = lh * len(lines); y0 = int(H * .22) + (int(H * .50) - total) // 2
    pos = []
    for li, line in enumerate(lines):
        x = m
        for w in line.split():
            pos.append((w, x, y0 + li * lh)); x += td.textlength(w + " ", font=f)
    n = len(pos)
    if timings and len(timings) >= n * 0.7:
        starts = [lead + timings[min(i, len(timings) - 1)][1] for i in range(n)]
        ends = [lead + timings[min(i, len(timings) - 1)][2] for i in range(n)]
    elif mode == "music_only" and track:
        period = 60.0 / track["bpm"]; step = period
        while n * step > 6.5 and step > 0.25: step /= 2
        while n * step < 3.0: step *= 2
        punch = len(A.phrases(item["text"])[-1].split()) if len(A.phrases(item["text"])) > 1 else 0
        grid = A.beat_times({"bpm": 60.0 / step, "first_beat": track["first_beat"]}, 0.45, 60)
        starts, gi = [], 0
        for i in range(n):
            if punch and i == n - punch: gi += max(1, int(round(period / step)))   # deadpan beat before the punchline
            starts.append(grid[gi]); gi += 1
        ends = [s_ + step for s_ in starts]
        seconds = int(min(12, max(8, round(starts[-1] + 2.9))))
    else:
        r0, r1 = 0.6, seconds - 2.4
        starts = [r0 + (r1 - r0) * i / max(1, n) for i in range(n)]; ends = [x + .45 for x in starts]
    n_frames = seconds * fps
    ph = A.phrases(item["text"]); punch = len(ph[-1].split()) if len(ph) > 1 else 0
    punch_t = starts[n - punch] if punch and n - punch > 0 else starts[-1]
    scene = ART.Scene(item, seed, W, H, seconds, punch=punch_t, text_band=(y0 / H - .035, (y0 + total) / H + .035), source=plan.get("art", "auto"))
    sfx_mode = plan.get("sfx", "auto"); cues, cut = [], None
    if sfx_mode != "none" and os.path.isdir(A.SFX_DIR):
        cues, cut = A.plan_sfx(random.Random(seed ^ 0x5F), scene.theme, mode, starts[0], punch_t, ends[-1], seconds,
                               plan.get("sfx_recent", ()), force=sfx_mode if isinstance(sfx_mode, list) else None)
    if cut: cut = (cut, ends[-1] + 0.6)
    spath = A.render_sfx(cues, seconds, os.path.join(outdir, f"{item['id']}_sfx.wav")) if cues else None
    out = os.path.join(outdir, f"{item['id']}_reel.mp4")
    vin = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    cmd = A.mix_cmd(vin, seconds, voice_path=vpath, voice_delay=lead, music=track, sfx_path=spath, music_cut_at=cut) if mode != "silent" else A.mix_cmd(vin, seconds)
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20", "-movflags", "+faststart", "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-t", str(seconds), out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    hi = tuple(int(c) for c in acc); spoken = timings is not None
    for fr in range(n_frames):
        t = fr / fps
        img = Image.fromarray(scene.frame(t))
        d = ImageDraw.Draw(img)
        d.text((m, int(H * .10)), BRAND, font=font(F_MONO_B, 30), fill=acc)
        d.rectangle([m, int(H * .10) + 58, m + 100, int(H * .10) + 62], fill=acc)
        d.rectangle([0, H - 10, int(W * fr / n_frames), H], fill=acc)
        for i, (w, x, y) in enumerate(pos):
            a = ease((t - starts[i]) / (0.3 if spoken else 0.12))
            if a <= 0: continue
            target = hi if (starts[i] <= t < ends[i]) else txt
            col = tuple(int(bgc + (tc - bgc) * a) for bgc, tc in zip(bot, target))
            d.text((x, y + int((1 - a) * (24 if spoken else 14))), w, font=f, fill=col)
        a2 = ease((t - (seconds - 2.0)) / 0.5)
        if a2 > 0:
            col = tuple(int(bgc + (tc - bgc) * a2) for bgc, tc in zip(bot, txt))
            ft = font(F_MONO_B, 40)
            d.text(((W - d.textlength(HANDLE, font=ft)) // 2, int(H * .80)), HANDLE, font=ft, fill=col)
        ff.stdin.write(img.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise RuntimeError("ffmpeg failed")
    for pth in (vpath, spath):
        if pth and os.path.exists(pth): os.remove(pth)
    cap, yt = caption_for("reel", item["text"], qid=item.get("id"), credit=(track["credit"] if track else None))
    meta = {"mode": mode, "voice": used_voice, "track": track["title"] if track else None, "seconds": seconds,
            "art": {"theme": scene.theme, "source": scene.source}, "sfx": [c[0] for c in cues]}
    json.dump(meta, open(os.path.join(outdir, f"{item['id']}_reel_audio.json"), "w"))
    return [out], cap, yt


def draw_setup_punch(img, setup, punch, theme, region, max_setup=96, max_punch=110):
    """Draw setup and punch as two blocks, both fully visible (no delayed reveal)."""
    d = ImageDraw.Draw(img)
    _, _, txt, acc = theme
    x0, y0, x1, y1 = region
    gap = 28
    box_w, box_h = x1 - x0, y1 - y0
    # Leave room for both blocks and the gap; punch gets a little more height.
    setup_h = int(box_h * 0.40)
    punch_h = box_h - setup_h - gap
    fs, setup_lines, lhs = wrap_fit(d, setup, F_SERIF, box_w, setup_h, max_size=max_setup, min_size=40)
    fp, punch_lines, lhp = wrap_fit(d, punch, F_ITALIC, box_w, punch_h, max_size=max_punch, min_size=44)
    total = lhs * len(setup_lines) + gap + lhp * len(punch_lines)
    y = y0 + max(0, (box_h - total) // 2)
    for i, l in enumerate(setup_lines):
        d.text((x0, y + i * lhs), l, font=fs, fill=txt)
    y_rule = y + lhs * len(setup_lines) + gap // 2
    d.rectangle([x0, y_rule, x0 + 80, y_rule + 3], fill=acc)
    yp = y + lhs * len(setup_lines) + gap
    for i, l in enumerate(punch_lines):
        d.text((x0, yp + i * lhp), l, font=fp, fill=txt)


def compose_quote_card(item, W, H, seed):
    """Brand quote card at any size (4:5 feed or 9:16 still-reel frame).

    The full joke, including the punchline, is on screen from frame 1 so muted
    autoplay can read it in the first 1-2 seconds. When the line has a clear
    setup/twist, the punch sits on its own italic line; nothing is delayed.
    """
    theme = THEMES[seed % len(THEMES)]
    img = base(W, H, theme, seed)
    d = ImageDraw.Draw(img)
    d.text((int(W * .06), int(H * .08)), "\u201c", font=font(F_SERIF, 420 if H <= 1350 else 480), fill=tuple(int(c * .35 + theme[1][i] * .65) for i, c in enumerate(theme[3])))
    chrome(img, theme)
    top = int(H * .22) if H <= 1350 else int(H * .20)
    bot = int(H * .84) if H <= 1350 else int(H * .82)
    region = (int(W * .09), top, int(W * .91), bot)
    setup, punch = capmod.split_setup_punch(item["text"])
    if setup:
        draw_setup_punch(img, setup, punch, theme, region,
                         max_setup=92 if H <= 1350 else 100,
                         max_punch=104 if H <= 1350 else 114)
    else:
        draw_text_block(img, item["text"], theme, region=region, max_size=104 if H <= 1350 else 110)
    return img, theme

def make_still_reel(item, outdir, seed=None, seconds=7, fps=30, plan=None):
    """7-second 9:16 still of a quote card, slow Ken Burns, licence-safe music bed. Gives quote posts a soundtrack."""
    import audio as A
    W, H = 1080, 1920
    seed = seed if seed is not None else int(hashlib.md5(item["id"].encode()).hexdigest(), 16)
    rnd = random.Random(seed)
    if plan is None:
        plan = {"mode": "music_only", "track": A.pick_track(rnd, "music_only")}
    track = plan.get("track")
    if isinstance(track, str):
        track = next(t for t in A.library() if t["title"] == track or t["file"] == track)
    if track is None:
        track = A.pick_track(rnd, "music_only")
    img, theme = compose_quote_card(item, W, H, seed)
    acc = theme[3]
    n_frames = int(seconds * fps)
    out = os.path.join(outdir, f"{item['id']}_reel.mp4")
    vin = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-"]
    cmd = A.mix_cmd(vin, seconds, music=track)
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-preset", "medium", "-crf", "20", "-movflags", "+faststart",
            "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-t", str(seconds), out]
    ff = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for fr in range(n_frames):
        z = 1.0 + 0.045 * (fr / max(1, n_frames - 1))
        nw, nh = (int(W * z) // 2) * 2, (int(H * z) // 2) * 2
        zoomed = img.resize((nw, nh), Image.Resampling.LANCZOS)
        x, y = (nw - W) // 2, (nh - H) // 2
        frame = zoomed.crop((x, y, x + W, y + H))
        d = ImageDraw.Draw(frame)
        d.rectangle([0, H - 10, int(W * (fr + 1) / n_frames), H], fill=acc)
        ff.stdin.write(frame.tobytes())
    ff.stdin.close(); ff.wait()
    if ff.returncode: raise RuntimeError("ffmpeg failed")
    cap, yt = caption_for("still_reel", item["text"], qid=item.get("id"), credit=track["credit"])
    meta = {"mode": "music_only", "voice": None, "track": track["title"], "seconds": seconds, "file": track["file"]}
    json.dump(meta, open(os.path.join(outdir, f"{item['id']}_reel_audio.json"), "w"))
    return [out], cap, yt

def make_hot_take(item, outdir, seed=None):
    """4:5 typographic 'hot take' slide — same brand fonts, no giant quotation mark, a HOT TAKE kicker."""
    W, H = 1080, 1350
    seed = seed if seed is not None else int(hashlib.md5(item["id"].encode()).hexdigest(), 16)
    theme = THEMES[seed % len(THEMES)]
    img = base(W, H, theme, seed)
    d = ImageDraw.Draw(img)
    _, _, txt, acc = theme
    m = int(W * 0.09)
    kicker = font(F_MONO_B, 34)
    d.text((m, int(H * 0.10)), "HOT TAKE", font=kicker, fill=acc)
    d.rectangle([m, int(H * 0.10) + 52, m + 160, int(H * 0.10) + 58], fill=acc)
    draw_text_block(img, item["text"], theme, region=(m, int(H * 0.22), W - m, int(H * 0.82)), max_size=120)
    ft = font(F_MONO, 30)
    d.text((m, H - int(H * 0.075)), HANDLE, font=ft, fill=txt)
    path = os.path.join(outdir, f"{item['id']}_hot_take.jpg")
    img.convert("RGB").save(path, quality=92, subsampling=0)
    cap, yt = caption_for("hot_take", item["text"], qid=item.get("id"))
    return [path], cap, yt

# ---------- bank / state ----------
def load_bank(): return json.load(open(os.path.join(ROOT, "bank.json")))
def state_path(): return os.path.join(ROOT, "state", "used.json")
def load_state():
    p = state_path()
    return json.load(open(p)) if os.path.exists(p) else {"used": [], "history": []}
def save_state(s): json.dump(s, open(state_path(), "w"), indent=1)

def pick_next(kind, bank, state):
    pool = bank["carousels"] if kind == "carousel" else (
        [q for q in bank["quotes"] if reel_ok(q)] if kind == "reel" else bank["quotes"])
    used = set(state["used"])
    # a quote used in any format counts as used (no repeats across formats)
    free = [x for x in pool if x["id"] not in used]
    if not free:   # bank exhausted for this pool: reset only this pool
        state["used"] = [u for u in state["used"] if u not in {x["id"] for x in pool}]
        free = pool
        print("WARN: pool exhausted, recycling. Add more quotes to bank.json!", file=sys.stderr)
    return random.Random().choice(free)

def run(kind, item, outdir, track, seconds=9, voice=True, plan=None, append_cta=False):
    os.makedirs(outdir, exist_ok=True)
    if kind == "quote":
        files, cap, yt = make_quote(item, outdir)
    elif kind == "carousel":
        files, cap, yt = make_carousel(item, outdir, append_cta=append_cta or item.get("append_cta"))
    elif kind == "still_reel":
        still_secs = (plan or {}).get("seconds", 7)
        files, cap, yt = make_still_reel(item, outdir, plan=plan, seconds=int(still_secs))
    elif kind == "hot_take":
        files, cap, yt = make_hot_take(item, outdir)
    else:
        files, cap, yt = make_reel(item, outdir, seconds=seconds, voice=voice, plan=plan)
    with open(os.path.join(outdir, f"{item['id']}_{kind}_caption.txt"), "w") as f:
        f.write(f"YOUTUBE_TITLE: {yt}\n\nCAPTION:\n{cap}\n")
    if track:
        s = load_state(); s["used"].append(item["id"])
        s["history"].append({"id": item["id"], "kind": kind, "at": datetime.now().isoformat(timespec="seconds"), "files": [os.path.basename(x) for x in files]})
        save_state(s)
    print("\n".join(files))
    return files

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["quote", "carousel", "reel", "next"])
    ap.add_argument("--format", choices=["quote", "carousel", "reel"])
    ap.add_argument("--id"); ap.add_argument("--out", default=os.path.join(ROOT, "out"))
    ap.add_argument("--seconds", type=int, default=9)
    ap.add_argument("--no-track", action="store_true"); ap.add_argument("--silent", action="store_true", help="reel without voiceover")
    a = ap.parse_args()
    bank = load_bank(); state = load_state()
    kind = a.format if a.cmd == "next" else a.cmd
    if kind is None: ap.error("--format required for 'next'")
    if a.id:
        pool = bank["carousels"] if kind == "carousel" else bank["quotes"]
        item = next(x for x in pool if x["id"] == a.id)
    else:
        item = pick_next(kind, bank, state)
    run(kind, item, a.out, track=not a.no_track and a.cmd == "next" or (not a.no_track and not a.id), seconds=a.seconds, voice=not a.silent)

if __name__ == "__main__":
    main()
