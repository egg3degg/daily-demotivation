"""Format 3, corporate_translator: 'Corporate Translator' series, staged as a generic team-chat mock-up
(no real brand marks). A colleague's message appears, then 'Translated by The System' decodes it (Orwell-style doublespeak).
Reel: one beat per message, soft hit on every reveal, bright voice reads the message, the System voice translates.
Carousel: cover + one message per slide."""
from PIL import Image, ImageDraw
from common import *

HOOK = "POV: your manager is typing\u2026"
SERIES = "Corporate Translator #01"
MSGS = [("Priya", "PS", "9:02 AM", "We're like a family here.", "Nobody leaves at six."),
        ("Dev", "DK", "6:47 PM", "Quick call?", "There goes your evening."),
        ("Priya", "PS", "6:48 PM", "Let's take this offline.", "Let's never speak of this again."),
        ("HR", "HR", "Mon 9:00 AM", "Exciting opportunity for growth!", "Same salary. More work.")]
AV = {"PS": (92, 88, 83), "DK": (120, 92, 70), "HR": (70, 84, 92)}
AVP = [(92, 88, 83), (120, 92, 70), (70, 84, 92), (96, 78, 92), (78, 96, 80)]
MUSIC = "local_forecast_elevator.mp3"

def window(size, y0, y1, title="# team-updates"):
    L = layer(size); d = ImageDraw.Draw(L); W = size[0]
    d.rounded_rectangle([60, y0, W - 60, y1], radius=30, fill=INK2 + (255,), outline=(62, 60, 56, 255), width=2)
    d.text((104, y0 + 34), title, font=font("sans_sb", 36), fill=BONE + (255,))
    s = "4 members"; f = font("sans", 28); d.text((W - 104 - f.getlength(s), y0 + 40), s, font=f, fill=DIM + (255,))
    d.rectangle([62, y0 + 100, W - 62, y0 + 101], fill=(62, 60, 56, 255))
    return L

def message(size, y, m):
    """-> (msg_layer, translation_layer, bottom_y)"""
    name, ini, tm, say, mean = m; W = size[0]; x = 196
    a = layer(size); d = ImageDraw.Draw(a)
    avatar(d, (104, y), 34, ini, AV.get(ini, AVP[sum(map(ord, ini)) % len(AVP)]) + (255,), BONE + (255,), square=True)
    fn = font("sans_sb", 34); d.text((x, y - 2), name, font=fn, fill=BONE + (255,))
    d.text((x + fn.getlength(name) + 18, y + 4), tm, font=font("sans", 28), fill=DIM + (255,))
    fb = font("sans", 44); yy = draw_lines(d, bwrap(curly(say), fb, W - x - 110), fb, x, y + 48, BONE + (255,), 58, align="left")
    b = layer(size); d = ImageDraw.Draw(b); fm = font("sans_m", 44); fl = font("sans_sb", 22)
    lines = bwrap(curly(mean), fm, W - x - 150); h = 48 + 58 * len(lines) + 14
    d.rounded_rectangle([x, yy + 14, W - 100, yy + 14 + h], radius=10, fill=(26, 25, 24, 255))
    d.rectangle([x, yy + 14, x + 6, yy + 14 + h], fill=ACCENT + (255,))
    d.text((x + 28, yy + 30), spaced("TRANSLATED BY THE SYSTEM"), font=fl, fill=ACCENT + (255,))
    draw_lines(d, lines, fm, x + 28, yy + 64, BONE + (255,), 58, align="left")
    return a, b, yy + 14 + h

def reel(msgs=MSGS[:3], name="corporate_translator", hook=HOOK, series=SERIES, music=MUSIC):
    hk, hb = hook_layer(hook); ser = series_layer(series, hb + 26)
    wy0 = hb + 90; win = window(REEL, wy0, SAFE["bottom"] - 40)
    base = put(put(put(Image.new("RGBA", REEL, INK + (255,)), vignette(REEL, 0.3)), win), ser)
    base = add_grain(put(base, hk), grain_arr(REEL, 4)).convert("RGBA")
    beats, y, t = [], wy0 + 140, 0.0
    for m in msgs:
        a, b, y2 = message(REEL, y, m); vs, vm = voice(m[3], "receptionist"), voice(m[4], SYSTEM_VOICE)
        tm = max(t + 0.8, t + 0.12 + dur(vs) + 0.25)
        beats.append(dict(t=t, tm=tm, a=a, b=b, vs=vs, vm=vm)); t = tm + 0.08 + dur(vm) + 0.55; y = y2 + 44
    seconds = round(t + 1.0, 2); hnd = handle_layer(y=SAFE["bottom"])
    def frame(t):
        img = base
        for bt in beats:
            o = 1.0 if bt["t"] <= 0 else ease_out(prog(t, bt["t"], 0.2)); img = put(img, bt["a"], o, dy=(1 - o) * 16)
            o = ease_out(prog(t, bt["tm"], 0.22)); img = put(img, bt["b"], o, dy=(1 - o) * 12)
        return put(img, hnd, 0.9).convert("RGB")
    sil = tmp_mp4(); render(sil, seconds, frame)
    voices, cues, duck = [], [], []
    for i, b in enumerate(beats):
        voices += [(b["vs"], b["t"] + 0.12), (b["vm"], b["tm"] + 0.08)]
        cues += [(sfx("click", i), b["t"], -14), (sfx("hit", i), b["tm"] - 0.02, -6)]
        duck += [(b["tm"] - 0.05, b["tm"] + 0.9, -8)]
    a = mix(seconds, voices=voices, music=music, music_db=-19, duck=duck, cues=cues)
    return mux(sil, a, out_path(name, f"{name}.mp4")), beats[0]["tm"], seconds

def carousel(msgs=MSGS, name="corporate_translator", hook=HOOK, series=SERIES):
    size = CAROUSEL; paths = []
    img = Image.new("RGBA", size, INK + (255,)); l = layer(size); d = ImageDraw.Draw(l)
    ft = font("serif", 128); fs = font("sans", 44)
    y = draw_lines(d, ["Corporate", "Translator"], ft, 100, 380, BONE + (255,), 138, align="left")
    d.rectangle([100, y + 30, 180, y + 34], fill=ACCENT + (255,))
    draw_lines(d, ["What they say.", "What they mean."], fs, 100, y + 80, DIM + (255,), 60, align="left")
    ff = font("sans_sb", 28); d.text((100, size[1] - 200), spaced("VOL. 1   \u00b7   SWIPE \u2192", 1), font=ff, fill=ACCENT + (255,))
    hk, _ = hook_layer(hook, size, y=120)
    img = put(put(put(img, l), hk), handle_layer(size)); p = out_path(name, "carousel", "slide_1.png"); img.convert("RGB").save(p); paths.append(p)
    for i, m in enumerate(msgs):
        img = Image.new("RGBA", size, INK + (255,)); img = put(img, series_layer(series, 90, size))
        a, b, y2 = message(size, 0, m); h = y2 + 140
        y0 = (size[1] - h) / 2 - 10; img = put(img, window(size, y0, y0 + h))
        a, b, _ = message(size, y0 + 140, m); img = put(put(put(img, a), b), handle_layer(size))
        p = out_path(name, "carousel", f"slide_{i + 2}.png"); add_grain(img, grain_arr(size, 4, i)).save(p); paths.append(p)
    return paths

if __name__ == "__main__":
    print(carousel()); p, tp, s = reel(); print(p, "first reveal at", round(tp, 2), probe(p))
