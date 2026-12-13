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

def carousel(slides=SLIDES, name="poster_carousel"):
    A = assets(); paths = []
    for i, (k, title, sub) in enumerate(slides):
        p = out_path(name, f"slide_{i + 1}.png"); poster(A[k], title, sub, seed=i, hook=HOOK if i == 0 else None).save(p); paths.append(p)
    return paths

if __name__ == "__main__":
    print(carousel())
