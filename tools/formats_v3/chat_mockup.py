"""Format 7 (cheap extra), chat_mockup: 'Texts From Future You'. A generic phone-chat mock-up (no app branding):
the viewer's own message, typing dots, then deadpan replies. Philosophy/resolution lines staged as a familiar object.
Future You is voiced by the recurring System voice."""
import numpy as np
from PIL import Image, ImageDraw
from common import *

HOOK = "POV: you text your future self about New Year's resolutions."
SERIES = "Texts From Future You #01"
CONTACT = ("Future You", "FY")
# (sender, text, time_shown). 'fy' replies get typing dots first. Punch lines marked with *.
THREAD = [("me", "Big plans for 2027. New year, new me.", 0.0),
          ("fy", "I've seen 2027.", 1.35),
          ("fy", "*Same you. Better excuses.", 2.6),
          ("me", "What about the gym?", 4.9),
          ("fy", "You'll pay for it.", 6.3),
          ("fy", "*Annually.", 7.5)]
MUSIC = "airport_lounge.mp3"
FB = 46; PAD = 28; MAXW = 720; GAP = 14

def pop(seed=0):
    n = int(SR * 0.09); t = np.arange(n) / SR; f = 980 - 3200 * t
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t / 0.025) * 0.5).astype(np.float32)

def bubble(who, text, size=REEL):
    f = font("sans", FB); lines = bwrap(curly(text), f, MAXW - 2 * PAD)
    w = max(f.getlength(l) for l in lines) + 2 * PAD; h = len(lines) * int(FB * 1.3) + 2 * PAD - 8
    b = Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0)); d = ImageDraw.Draw(b)
    fill, fg = ((BONE, INK) if who == "me" else (INK2, BONE))
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=30, fill=fill + (255,))
    draw_lines(d, lines, f, PAD, PAD - 6, fg + (255,), int(FB * 1.3), align="left")
    return b

def timed(thread):
    """[(sender, text)] -> [(sender, text, t)]: replies after typing dots, punch lines get an extra beat."""
    out, t = [], 0.0
    for i, (who, text) in enumerate(thread):
        if i: t += 1.25 if who == "fy" else 1.9
        if i and text.startswith("*") and thread[i - 1][1].startswith("*"): t += 0.4
        out.append((who, text, round(t, 2)))
    return out

def reel(name="chat_mockup", hook=HOOK, series=SERIES, thread=None, music=MUSIC):
    THREAD = timed(thread) if thread else globals()["THREAD"]
    hk, hb = hook_layer(hook); ser = series_layer(series, hb + 26)
    W = REEL[0]; top = hb + 80
    base = Image.new("RGBA", REEL, INK + (255,)); d = ImageDraw.Draw(base)
    d.rectangle([0, top, W, top + 120], fill=INK2 + (255,))
    d.text((60, top + 22), "\u2039", font=font("sans", 64), fill=BONE + (255,))
    avatar(d, (120, top + 24), 36, CONTACT[1], ACCENT + (255,), BONE + (255,))
    d.text((210, top + 22), CONTACT[0], font=font("sans_sb", 38), fill=BONE + (255,))
    base = put(put(base, hk), ser)
    st_on = layer(); ImageDraw.Draw(st_on).text((210, top + 70), "online", font=font("sans", 28), fill=DIM + (255,))
    st_ty = layer(); ImageDraw.Draw(st_ty).text((210, top + 70), "typing\u2026", font=font("sans", 28), fill=ACCENT + (255,))
    dl = layer(); f = font("sans", 26); s = "Today 11:58 PM"; ImageDraw.Draw(dl).text(((W - f.getlength(s)) / 2, top + 150), s, font=f, fill=DIM + (255,))
    base = put(base, dl)
    y = top + 200; items = []
    for who, text, t in THREAD:
        punch = text.startswith("*"); text = text.lstrip("*"); b = bubble(who, text)
        x = W - 60 - b.width if who == "me" else 60
        items.append(dict(who=who, text=text, t=t, b=b, x=x, y=y, punch=punch)); y += b.height + GAP
    assert y < SAFE["bottom"], y
    seconds = THREAD[-1][2] + 2.4; gn = grain_arr(REEL, 4); hnd = handle_layer(y=SAFE["bottom"] + 10)
    def typing_at(t):
        for it in items:
            if it["who"] == "fy" and it["t"] - 0.75 <= t < it["t"]: return it
    def frame(t):
        img = base
        ty = typing_at(t); img = put(img, st_ty if ty else st_on)
        for it in items:
            if t < it["t"]: continue
            k = 1.0 if it["t"] <= 0 else prog(t, it["t"], 0.22); s = 0.88 + 0.12 * ease_out_back(k); b = it["b"]
            if s < 0.999:
                b = b.resize((max(1, int(b.width * s)), max(1, int(b.height * s))), Image.BICUBIC)
            L = layer(); ox = it["x"] + (it["b"].width - b.width) * (1 if it["who"] == "me" else 0); oy = it["y"] + (it["b"].height - b.height)
            L.paste(b, (int(ox), int(oy)), b); img = put(img, L, ease_out(k))
        if ty:
            L = layer(); d = ImageDraw.Draw(L); d.rounded_rectangle([60, ty["y"], 60 + 150, ty["y"] + 84], radius=30, fill=INK2 + (255,))
            for j in range(3):
                a = 0.35 + 0.65 * (0.5 + 0.5 * math.sin(2 * math.pi * (t * 2.2 - j * 0.22)))
                d.ellipse([92 + j * 34, ty["y"] + 32, 112 + j * 34, ty["y"] + 52], fill=DIM + (int(255 * a),))
            img = Image.alpha_composite(img, L)
        return add_grain(put(img, hnd, 0.9), gn)
    sil = tmp_mp4(); render(sil, seconds, frame)
    voices, cues, duck = [], [], []
    for i, it in enumerate(items):
        if it["who"] == "fy":
            voices.append((voice(it["text"], SYSTEM_VOICE), it["t"] + 0.12)); cues.append((pop(i), it["t"], -12))
            if it["punch"]: cues.append((sfx("hit", i), it["t"] - 0.02, -6)); duck.append((it["t"], it["t"] + 1.0, -8))
        else:
            cues += [(sfx("key", 10 * i + j), max(0, it["t"] - 0.55 + j * 0.09), -16) for j in range(5) if it["t"] - 0.55 + j * 0.09 >= 0]
            cues.append((sfx("swish", i), it["t"], -18))
    a = mix(seconds, voices=voices, music=music, music_db=-20, duck=duck, cues=cues)
    return mux(sil, a, out_path(name, f"{name}.mp4")), items[2]["t"], seconds

if __name__ == "__main__":
    p, tp, s = reel(); print(p, "punch at", tp, probe(p))
