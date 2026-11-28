#!/usr/bin/env python3
"""Brand assets from the logo (brand/_logo_src.png): avatar, YouTube banner, Facebook cover, YouTube watermark, circle-crop previews."""
import os, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); B = os.path.join(ROOT, "brand")
SRC = Image.open(os.path.join(B, "_logo_src.png")).convert("RGB")
BG = (20, 26, 19); LIME = (221, 228, 78); WHITE = (241, 242, 230); DIM = (158, 166, 128)
ANTON = "/usr/share/fonts/truetype/sand-box/google/Anton/Anton-Regular.ttf"
MONO_B = os.path.join(ROOT, "fonts/SpaceMono-Bold.ttf"); MONO = os.path.join(ROOT, "fonts/SpaceMono-Regular.ttf")
TAG = "Lower your expectations. Daily."
F = lambda p, s: ImageFont.truetype(p, s)

def layer(box, scale, pad=6):
    """Crop part of the logo, upscale, key it off the background -> crisp RGBA."""
    x0, y0, x1, y1 = box; c = SRC.crop((x0 - pad, y0 - pad, x1 + pad, y1 + pad))
    c = c.resize((int(c.width * scale), int(c.height * scale)), Image.LANCZOS).filter(ImageFilter.UnsharpMask(2, 80, 2))
    a = np.asarray(c, np.float32); bg = np.array(BG, np.float32)
    d = np.abs(a - bg).max(2); alpha = np.clip((d - 35) / 70, 0, 1)
    alpha = alpha * alpha * (3 - 2 * alpha)                     # smoothstep: crisp but anti-aliased edge
    col = bg + (a - bg) / np.maximum(alpha[..., None], 0.35)    # un-mix from the background
    out = np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)
    return Image.fromarray(out, "RGBA")

ARROW = (346, 221, 677, 426); DAILY = (227, 484, 798, 536); OFDEMO = (114, 569, 909, 685); WORD = (114, 484, 909, 685)

def canvas(w, h, motif=True, seed=3):
    im = Image.new("RGB", (w, h), BG)
    if motif:   # faint falling-chart grid, same language as the reels
        d = ImageDraw.Draw(im); s = max(40, w // 40)
        for x in range(0, w, s): d.line([(x, 0), (x, h)], fill=(27, 34, 25), width=1)
        for y in range(0, h, s): d.line([(0, y), (w, y)], fill=(27, 34, 25), width=1)
        rng = np.random.default_rng(seed); pts = []; y = h * .25
        for i in range(41):
            x = w * i / 40; y += h * .012 + rng.normal(0, h * .02); pts.append((x, min(h * .95, y)))
        d.line(pts, fill=(40, 48, 27), width=max(3, w // 500), joint="curve")
    n = np.asarray(im, np.float32) + np.random.default_rng(seed).normal(0, 3, (h, w, 1))
    return Image.fromarray(np.clip(n, 0, 255).astype(np.uint8))

def paste_c(im, lay, cx, cy): im.paste(lay, (int(cx - lay.width / 2), int(cy - lay.height / 2)), lay)

def text_c(d, cx, y, s, font, fill):
    w = d.textlength(s, font=font); d.text((cx - w / 2, y), s, font=font, fill=fill)

def circle_preview(path, out, sizes=(320, 110, 40)):
    im = Image.open(path).convert("RGB"); row = Image.new("RGB", (sum(sizes) + 40 * (len(sizes) + 1), max(sizes) + 80), (255, 255, 255)); x = 40
    for s in sizes:
        t = im.resize((s, s), Image.LANCZOS); m = Image.new("L", (s * 4, s * 4), 0); ImageDraw.Draw(m).ellipse([0, 0, s * 4, s * 4], fill=255)
        row.paste(t, (x, 40), m.resize((s, s), Image.LANCZOS)); x += s + 40
    row.save(out)

def avatar():
    im = canvas(1080, 1080, motif=False)
    a = layer(ARROW, 2.15); paste_c(im, a, 540, 540 - 10)   # mark fills ~66% width: safe inside the circle crop
    im.save(os.path.join(B, "avatar_1080.png")); circle_preview(os.path.join(B, "avatar_1080.png"), os.path.join(B, "preview_avatar_circle.png"))

def yt_banner():
    W, H = 2560, 1440; im = canvas(W, H); d = ImageDraw.Draw(im)
    sx0, sy0, sw, sh = (W - 1546) // 2, (H - 423) // 2, 1546, 423
    arrow = layer(ARROW, 1.05); word = layer(WORD, 1.02)
    gap = 60; total = arrow.width + gap + word.width; x = (W - total) // 2
    im.paste(arrow, (x, sy0 + 18 + (word.height - arrow.height) // 2), arrow); im.paste(word, (x + arrow.width + gap, sy0 + 18), word)
    f1 = F(MONO_B, 44); f2 = F(MONO, 30)
    text_c(d, W / 2, sy0 + 18 + word.height + 36, TAG, f1, LIME)
    text_c(d, W / 2, sy0 + 18 + word.height + 104, "New Shorts at 10 AM & 7 PM IST  ·  @thedailydemotivation", f2, DIM)
    im.save(os.path.join(B, "yt_banner_2560x1440.png"))
    g = im.copy(); gd = ImageDraw.Draw(g)   # guide overlay: TV / desktop / mobile safe areas
    gd.rectangle([sx0, sy0, sx0 + sw, sy0 + sh], outline=(255, 60, 60), width=4); gd.rectangle([0, (H - 423) // 2, W, (H + 423) // 2], outline=(80, 160, 255), width=3)
    g.resize((1280, 720)).save(os.path.join(B, "preview_yt_banner_safe_area.png"))
    return (sx0, sy0, sw, sh)

def fb_cover():
    W, H = 1640, 856; im = canvas(W, H, seed=5); d = ImageDraw.Draw(im)
    arrow = layer(ARROW, .84); word = layer(WORD, .82)
    y = 160; paste_c(im, arrow, W / 2, y + arrow.height / 2); y += arrow.height + 30
    paste_c(im, word, W / 2, y + word.height / 2); y += word.height + 34
    text_c(d, W / 2, y, TAG, F(MONO_B, 40), LIME)
    text_c(d, W / 2, y + 62, "@the.daily.demotivation  ·  twice a day, unfortunately", F(MONO, 26), DIM)
    im.save(os.path.join(B, "fb_cover_1640x856.png"))
    g = im.copy(); gd = ImageDraw.Draw(g)
    gd.rectangle([0, 116, W, H - 116], outline=(80, 160, 255), width=3)          # desktop shows ~1640x624
    mw = int(H * 640 / 360); gd.rectangle([(W - mw) // 2, 0, (W + mw) // 2, H], outline=(255, 60, 60), width=3)  # mobile ~16:9 centre
    g.resize((820, 428)).save(os.path.join(B, "preview_fb_cover_crops.png"))

def watermark():
    a = layer(ARROW, .9); s = max(a.width, a.height) + 40
    c = Image.new("RGBA", (s, s), (0, 0, 0, 0)); c.paste(a, ((s - a.width) // 2, (s - a.height) // 2), a)
    c.resize((150, 150), Image.LANCZOS).save(os.path.join(B, "yt_watermark_150.png"))

if __name__ == "__main__":
    avatar(); print("safe area", yt_banner()); fb_cover(); watermark(); print("ok")
