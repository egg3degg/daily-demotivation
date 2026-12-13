"""Format 4, poster_carousel: fake classic motivational posters (black frame, photo, big serif title, small subtitle).
Slides 1-3 build earnest motivation; the last slide flips it. 1080x1350 PNGs."""
from PIL import Image, ImageDraw
from common import *

SLIDES = [("sunrise", "Ambition", "Every great climb starts before sunrise."),
          ("summit", "Perseverance", "The path is steep. Keep going."),
          ("climber", "Achievement", "And one day, you reach the top."),
          ("meeting", "Promotion", "Welcome to the top. There's a meeting at nine.")]
BLACK = (12, 12, 12)

HOOK = "POV: HR just put up the new office posters."

def poster(photo, title, sub, size=CAROUSEL, seed=0, hook=None):
    W, H = size; img = Image.new("RGBA", size, BLACK + (255,))
    box = (110, 110, W - 110, 830)
    ph = grade(cover(Image.open(photo), (box[2] - box[0], box[3] - box[1]), (0.5, 0.45)), sat=0.8, bright=0.95, warm=0.02)
    img.paste(ph, box[:2])
    d = ImageDraw.Draw(img)
    d.rectangle([box[0] - 10, box[1] - 10, box[2] + 9, box[3] + 9], outline=BONE + (255,), width=2)
    ft = font("serif", 112); t = spaced(title.upper()); tw = ft.getlength(t)
    while tw > W - 160: ft = font("serif", ft.size - 4); tw = ft.getlength(t)
    d.text(((W - tw) / 2, 900), t, font=ft, fill=BONE + (255,))
    fs = font("sans", 38)
    draw_lines(d, bwrap(curly(sub), fs, W - 260), fs, W / 2, 1060, (200, 195, 186, 255), 54)
    img = put(img, handle_layer(size, y=H - 74, fill=(110, 106, 99)))
    if hook:
        f = font("sans_m", 30); s = curly(hook); d = ImageDraw.Draw(img)
        d.text(((W - f.getlength(s)) / 2, 40), s, font=f, fill=DIM + (255,))
    return add_grain(img, grain_arr(size, 4, seed))

def carousel(slides=SLIDES, name="poster_carousel", hook=HOOK):
    A = assets([k for k, _, _ in slides]); paths = []
    for i, (k, title, sub) in enumerate(slides):
        p = out_path(name, f"slide_{i + 1}.png"); poster(A[k], title, sub, seed=i, hook=hook if i == 0 else None).save(p); paths.append(p)
    return paths

def reel(slides=SLIDES, name="poster_carousel", hook=HOOK, music="impact_prelude.mp3"):
    """YouTube version: quick cuts through the three earnest posters (hook on screen from frame one),
    the flip lands at ~2.6 s and holds, read by the System voice."""
    A = assets([k for k, _, _ in slides]); W, H = REEL
    posters = [poster(A[k], t, s, seed=i).convert("RGBA") for i, (k, t, s) in enumerate(slides)]
    hk, hb = hook_layer(hook)
    cuts = [0.0, 0.85, 1.7, 2.6]; seconds = 8.5
    vflip = voice(f"{slides[-1][1]}. {slides[-1][2]}", SYSTEM_VOICE)
    bg = Image.new("RGBA", REEL, BLACK + (255,)); hnd = handle_layer()
    def frame(t):
        i = max(j for j, c in enumerate(cuts) if t >= c)
        z = 1.0 + 0.04 * ease_out(prog(t, cuts[i], (cuts[i + 1] - cuts[i]) if i + 1 < len(cuts) else seconds - cuts[i]))
        pw, ph = int(1000 * z), int(1250 * z)
        im = posters[i].resize((pw, ph), Image.BICUBIC)
        img = bg.copy(); img.alpha_composite(im, ((W - pw) // 2, 440 + (1250 - ph) // 2))
        img = put(put(img, hk), hnd, 0.85)
        return img.convert("RGB")
    sil = tmp_mp4(); render(sil, seconds, frame)
    a = mix(seconds, voices=[(vflip, cuts[3] + 0.35)], music=music, music_db=-18, duck=[(cuts[3] - 0.05, cuts[3] + 1.5, -10)],
            cues=[(sfx("swish", i), c - 0.05, -15) for i, c in enumerate(cuts[1:3], 1)] + [(sfx("hit"), cuts[3] - 0.02, -5)])
    return mux(sil, a, out_path(name, f"{name}.mp4")), cuts[3]

if __name__ == "__main__":
    print(carousel())
