"""Two 1080x1920 promo reels for 'Your 2026, Unwrapped', in the formats v3 look
(off-black, bone, brick accent, DM Serif Display / Inter / Space Mono, frame-one hook pill, handle).
Screens are real captures of the toy (promo/capture.py). NOT added to any posting queue."""
import os, sys
PROMO_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "/workspace/demotivation/tools/formats_v3")
from common import *  # noqa
from PIL import Image, ImageDraw, ImageFilter

FRAMES = os.path.join(PROMO_DIR, "frames")
OUTD = PROMO_DIR

def load(n): return Image.open(os.path.join(FRAMES, n + ".png")).convert("RGB")

def phone(img, h):
    """screen capture -> rounded 'phone' with a thin bone outline"""
    w = int(round(img.width * h / img.height))
    im = img.resize((w, h), Image.LANCZOS).convert("RGBA")
    r = int(h * 0.045)
    mask = Image.new("L", (w, h), 0); ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
    im.putalpha(mask)
    d = ImageDraw.Draw(im); d.rounded_rectangle([1, 1, w - 2, h - 2], radius=r, outline=BONE + (70,), width=3)
    # soft shadow
    sh = Image.new("RGBA", (w + 80, h + 80), (0, 0, 0, 0))
    ImageDraw.Draw(sh).rounded_rectangle([40, 50, 40 + w, 50 + h], radius=r, fill=(0, 0, 0, 170))
    sh = sh.filter(ImageFilter.GaussianBlur(22))
    return im, sh

PH_H = 1130
PH_Y = 432

def place(base, img, h=PH_H, y=PH_Y, dx=0, alpha=1.0, scale=1.0):
    im, sh = phone(img, int(h * scale))
    x = (1080 - im.width) // 2 + int(dx)
    base.alpha_composite(sh, (x - 40, y - 40))
    if alpha < 1: im = fade(im, alpha)
    base.alpha_composite(im, (x, y))
    return base

def background():
    bg = Image.new("RGBA", REEL, INK + (255,))
    return put(bg, vignette(REEL, 0.35))

def caption_layer(text, y=330 - 60):
    L = layer(); d = ImageDraw.Draw(L); f = font("serif_i", 60)
    lines = bwrap(text, f, 880); draw_lines(d, lines, f, 540, y, BONE + (255,), 70)
    return L

def end_card(t, t0, line2):
    """last beat: brand end card"""
    L = layer(); d = ImageDraw.Draw(L)
    f1 = font("serif", 104)
    a = ease_out(prog(t, t0, 0.4))
    draw_lines(d, ["Your 2026,"], f1, 540, 720, BONE + (255,), 112)
    draw_lines(d, ["Unwrapped."], font("serif_i", 104), 540, 832, ACCENT + (255,), 112)
    f2 = font("sans", 44); draw_lines(d, [line2], f2, 540, 990, DIM + (255,), 56)
    d.rectangle([480, 1100, 600, 1108], fill=ACCENT + (255,))
    f3 = font("mono_b", 40); s = HANDLE; d.text(((1080 - f3.getlength(s)) / 2, 1140), s, font=f3, fill=BONE + (255,))
    return fade(L, a)

def timeline_frame(t, shots, bg, hook):
    """shots: list of (start, name or image, transition) ; transition 'slide' or 'fade' or 'cut'"""
    img = bg.copy()
    cur = None
    for i, (st, name, tr) in enumerate(shots):
        if t >= st: cur = i
    st, name, tr = shots[cur]
    nxt_img = load(name) if isinstance(name, str) else name
    D = 0.32
    if cur > 0 and t < st + D and tr != "cut":
        p = ease_in_out((t - st) / D)
        prev = shots[cur - 1][1]; prev_img = load(prev) if isinstance(prev, str) else prev
        if tr == "slide":
            place(img, prev_img, dx=-p * 700, alpha=1 - p * 0.6)
            place(img, nxt_img, dx=(1 - p) * 700, alpha=0.4 + p * 0.6)
        else:
            place(img, prev_img, alpha=1 - p)
            place(img, nxt_img, alpha=p)
    else:
        # gentle settle-in scale on first shot
        place(img, nxt_img)
    img = put(img, hook)
    img = put(img, handle_layer(y=1600))
    return img

def build(name, seconds, shots, hook_text, end_t, end_line, music, cues):
    bg = background()
    hook, _ = hook_layer(hook_text)
    tmp = os.path.join(OUTD, name + "_silent.mp4")
    w = Writer(tmp)
    for i in range(int(round(seconds * FPS))):
        t = i / FPS
        if t < end_t:
            fr = timeline_frame(t, shots, bg, hook)
        else:
            fr = bg.copy()
            # share image shrinks away into end card
            p = ease_in_out(prog(t, end_t, 0.35))
            last = shots[-1][1]; last_img = load(last) if isinstance(last, str) else last
            if p < 1: place(fr, last_img, alpha=1 - p, scale=1 - 0.08 * p)
            fr = put(fr, end_card(t, end_t + 0.15, end_line))
            fr = put(fr, hook, 1 - p)
        w.add(fr)
    w.close()
    audio = mix(seconds, music=music, music_db=-19, cues=cues)
    out = os.path.join(OUTD, name + ".mp4")
    mux(tmp, audio, out)
    return out

swish, click, key, hit = sfx("swish"), sfx("click"), sfx("key"), sfx("hit")

# ---------- reel 1: the whole flow ----------
r1 = [(0.0, "intro_0", "cut"), (1.0, "intro_1", "fade"), (1.5, "intro_2", "fade"), (1.9, "intro_3", "fade"),
      (2.3, "intro_4", "fade"), (2.7, "intro_5", "fade"), (3.4, "card_0", "fade"), (4.4, "card_1", "slide"),
      (5.4, "card_2", "slide"), (6.4, "card_3", "slide"), (7.4, "card_4", "slide"), (8.4, "card_5", "slide"),
      (9.5, "share", "fade")]
cues1 = [(click, 1.5, -8), (click, 1.9, -8), (click, 2.3, -8), (click, 2.7, -8), (click, 3.3, -6)]
cues1 += [(swish, s - 0.05, -9) for s in (4.4, 5.4, 6.4, 7.4, 8.4)]
cues1 += [(hit, 9.55, -6), (hit, 10.3, -4)]
o1 = build("unwrapped_promo_1_flow", 12.0, r1, "POV: it's December and someone made you a year in review.", 10.3,
           "Free. No sign-up. All stats made up.", "local_forecast_elevator.mp3", cues1)

# ---------- reel 2: the 2027 forecast + demotivate me ----------
typed = [(6.0 + n * 0.09, f"type_{n:02d}", "cut") for n in range(1, 14)]
r2 = [(0.0, "b_card_0", "cut"), (1.2, "b_card_2", "slide"), (2.4, "b_card_4", "slide"), (3.6, "b_card_5", "slide"),
      (5.2, "type_01", "fade")] + typed[1:] + [(7.6, "dm_out", "fade"), (9.2, "b_share", "fade")]
cues2 = [(swish, s - 0.05, -9) for s in (1.2, 2.4, 3.6)]
cues2 += [(key, 6.0 + n * 0.09, -10) for n in range(0, 13)]
cues2 += [(click, 7.55, -6), (hit, 7.75, -5), (hit, 9.25, -6), (hit, 10.2, -4)]
o2 = build("unwrapped_promo_2_demotivate", 11.8, r2, "POV: you typed your 2027 goal into a website.", 10.2,
           "Type a goal. Get talked out of it. Kindly.", "fluffing_a_duck.mp3", cues2)

for o in (o1, o2): print(probe(o))
