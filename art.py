"""Background art for reels: theme-tagged, brand-styled (near-black + lime), fully procedural and free.

Two sources, same look:
  1. Procedural motion graphics (default, no keys, no network): one line-art motif per theme
     (spreadsheet grid, falling chart, spinning clock, starfield, draining battery, synthwave road,
     stuck loading bar, chat bubbles, dumbbell...), drawn in lime at low intensity with grain,
     vignette and a darkened text band, plus a tiny glitch on the punchline.
  2. Optional art library: drop images into art/<theme>/ (e.g. made later with Gemini). They are
     duotoned into the brand palette, slowly Ken-Burns zoomed and darkened, so they never look like
     random stock. If a theme folder is empty, the procedural motif is used.
"""
import math, os, random, glob, re
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageOps

ROOT = os.path.dirname(os.path.abspath(__file__))
ART_DIR = os.path.join(ROOT, "art")
BLACK = np.array([9, 10, 9], np.float32)
LIME = np.array([221, 228, 78], np.float32)   # logo lime
TEXT = (242, 240, 230)
ACCENT = (221, 228, 78)

# ---------- theme tagging ----------
RULES = [
    ("gym",     r"gym|hard work|grind|stronger|hustle|sweat|fit|workout|muscle|determination|effort"),
    ("money",   r"money|rent\b|landlord|inflation|billionaire|yacht|market|instal|emi\b|buy now|budget|expensive|trust fund|bill|receipt|free sample|salary|rich|broke|price|rupee|\bpay"),
    ("work",    r"corporate|circle back|quick call|networking|side hustle|overtime|paid leave|company|core values|feedback|opportunity|employer|retirement|hiring|rejection|form about|inbox|email|job|office|to-do|productiv|process|group project|plan your work|references|meeting|boss|calendar invite|document|deadline|career"),
    ("tech",    r"algorithm|influencer|online|chatbot|terms and conditions|link in bio|startup|password|news\b|wi-fi|wifi|phone|charger|tabs|battery|scroll|group chat|online|app\b|internet"),
    ("time",    r"monday|tuesday|friday|clock|late|yesterday|tomorrow|today|days|24 hours|after lunch|moment|9 pm|rehearsal"),
    ("sleep",   r"\bbed\b|nap|sleep|tired|wake|rise|recliner|comfort zone|lazy"),
    ("dreams",  r"dream|moon|sky|space|star|potential|aim high|gravity|limit|impossible|sunshine"),
    ("journey", r"journey|traffic|mile|step|wander|layover|shoes|chase|road|destination|lost"),
    ("love",    r"love|heart|date|crush|relationship|people|smile|echo|ex\b|single|valentine"),
]
THEMES = [r[0] for r in RULES] + ["general"]

def tag(item):
    if item.get("theme") in THEMES: return item["theme"]
    t = item["text"].lower()
    for name, rx in RULES:
        if re.search(rx, t): return name
    return "general"

# ---------- helpers ----------
def _lw(d, pts, w=2, fill=255): d.line(pts, fill=fill, width=w, joint="curve")

def _vignette(W, H):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((x - W / 2) / (W / 2)) ** 2 + ((y - H / 2) / (H / 2)) ** 2)
    return np.clip(1.0 - 0.55 * (r / 1.4) ** 2, 0.25, 1.0)

def _text_band(H, y0, y1, depth=0.38, feather=0.06):
    y = np.arange(H, dtype=np.float32) / H
    m = np.ones(H, np.float32)
    inside = np.clip(np.minimum((y - (y0 - feather)) / feather, ((y1 + feather) - y) / feather), 0, 1)
    return (1 - inside * (1 - depth))[:, None]

# ---------- motifs: draw(d, w, h, t, T, punch, rnd) on an L canvas (half-res) ----------
def m_work(d, w, h, t, T, P, r):
    cw, ch = 54, 26; off = int(t * 14) % ch
    for i in range(-1, h // ch + 2):
        y = i * ch - off; _lw(d, [(0, y), (w, y)], 1, 70)
    for x in range(0, w, cw): _lw(d, [(x, 0), (x, h)], 1, 70)
    rr = random.Random(int(t * 2))
    for _ in range(7):
        x = rr.randrange(0, w // cw) * cw; y = rr.randrange(0, h // ch + 1) * ch - off
        d.rectangle([x + 4, y + 6, x + cw - 4, y + ch - 6], fill=110)
    # envelope with unread count, top-right
    ex, ey = w - 150, 58
    d.rectangle([ex, ey, ex + 90, ey + 58], outline=230, width=3); _lw(d, [(ex, ey), (ex + 45, ey + 32), (ex + 90, ey)], 3, 230)
    n = 9990 + int(t * 1.3); d.text((ex - 6, ey + 66), f"{n:,} unread", fill=230)
    if (t * 2) % 1 < .5: d.rectangle([40, h - 120, 52, h - 96], fill=230)  # blinking cursor

def m_money(d, w, h, t, T, P, r):
    pts, k = [], min(1, t / (T * .8))
    for i in range(41):
        x = 30 + (w - 60) * i / 40
        y = h * .80 - (h * .5) * (1 - i / 40) ** 1.6 + 18 * math.sin(i * 1.7)
        if i / 40 <= k: pts.append((x, y))
    if len(pts) > 1: _lw(d, pts, 4, 240)
    for i in range(5): _lw(d, [(30, h * (.3 + .12 * i)), (w - 30, h * (.3 + .12 * i))], 1, 60)
    for j in range(9):
        x = (j * 67 + 23) % (w - 40) + 20; y = ((t * (60 + j * 9) + j * 131) % (h + 80)) - 40
        d.ellipse([x - 13, y - 13, x + 13, y + 13], outline=170, width=2); d.text((x - 4, y - 7), "Rs" if j % 3 else "$", fill=170)

def m_time(d, w, h, t, T, P, r):
    cx, cy, R = w / 2, h * .5, w * .36
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=150, width=3)
    for i in range(12):
        a = i / 12 * 2 * math.pi; _lw(d, [(cx + R * .86 * math.sin(a), cy - R * .86 * math.cos(a)), (cx + R * .97 * math.sin(a), cy - R * .97 * math.cos(a))], 3, 150)
    for sp, L, wd in ((0.8, .5, 5), (9.0, .78, 3)):
        a = t * sp; _lw(d, [(cx, cy), (cx + R * L * math.sin(a), cy - R * L * math.cos(a))], wd, 230)
    # calendar strip on top, MON crossed out
    for i, dname in enumerate(["MON", "TUE", "WED", "THU", "FRI"]):
        x = 30 + i * ((w - 60) / 5); y = h * .86; d.rectangle([x, y, x + 86, y + 60], outline=150, width=2); d.text((x + 32, y + 22), dname, fill=220)
        if i == 0: _lw(d, [(x, y), (x + 86, y + 60)], 3, 255); _lw(d, [(x + 86, y), (x, y + 60)], 3, 255)

def m_dreams(d, w, h, t, T, P, r):
    rr = random.Random(7)
    for i in range(140):
        x = (rr.random() * w + t * (4 + i % 5)) % w; y = rr.random() * h
        b = int(90 + 120 * (0.5 + 0.5 * math.sin(t * 2 + i))); s = 1 + (i % 7 == 0)
        d.ellipse([x - s, y - s, x + s, y + s], fill=b)
    mx, my, R = w * .74, h * .16, 52
    d.ellipse([mx - R, my - R, mx + R, my + R], fill=210); d.ellipse([mx - R + 22, my - R - 8, mx + R + 22, my + R - 8], fill=0)
    if t > P - 0.6:  # a star falls at the punchline
        k = min(1, (t - P + 0.6) / 1.2); x, y = w * (.2 + .5 * k), h * (.1 + .55 * k ** 1.6)
        _lw(d, [(x - 40, y - 24), (x, y)], 3, 255)

def m_sleep(d, w, h, t, T, P, r):
    bx, by, bw, bh = w / 2 - 90, h * .80, 180, 80
    d.rectangle([bx, by, bx + bw, by + bh], outline=220, width=4); d.rectangle([bx + bw, by + 26, bx + bw + 12, by + bh - 26], fill=220)
    lvl = max(0.02, 0.35 * (1 - t / T)); d.rectangle([bx + 8, by + 8, bx + 8 + (bw - 16) * lvl, by + bh - 8], fill=255)
    d.text((bx + 60, by + bh + 14), f"{max(1, int(lvl * 100))}%", fill=220)
    for i in range(4):
        k = ((t * .25 + i * .25) % 1); s = 18 + 22 * k
        x = w * .68 + 40 * math.sin(k * 6 + i); y = h * .30 - k * h * .18
        v = int(255 * math.sin(k * math.pi))
        _lw(d, [(x, y), (x + s, y), (x, y + s), (x + s, y + s)], 3, v)

def m_journey(d, w, h, t, T, P, r):
    hy = h * .62; vx = w / 2
    _lw(d, [(0, hy), (w, hy)], 2, 200)
    for i in range(-8, 9): _lw(d, [(vx + i * 12, hy), (vx + i * 140, h)], 1, 110)
    for j in range(10):
        k = ((j / 10) + t * .18) % 1; y = hy + (h - hy) * k ** 2.2; _lw(d, [(0, y), (w, y)], 1, int(60 + 140 * k))
    cx = w * .5 + 6 * math.sin(t * 3); d.rectangle([cx - 26, h * .88, cx + 26, h * .91], outline=255, width=3)  # the car, going nowhere
    d.text((40, h * .94), f"ETA: {12 + int(t * 7)} min (recalculating)", fill=220)

def m_tech(d, w, h, t, T, P, r):
    cx, cy = w / 2, h * .17
    for i in range(3):
        on = (int(t * 2.5) + i) % 4 != 0; R = 28 + i * 28
        d.arc([cx - R, cy - R, cx + R, cy + R], 225, 315, fill=230 if on else 50, width=6)
    d.ellipse([cx - 7, cy - 7, cx + 7, cy + 7], fill=230)
    bx, by, bw = 60, h * .86, w - 120; k = min(.99, (t / T) * 1.6)
    d.rectangle([bx, by, bx + bw, by + 26], outline=220, width=3); d.rectangle([bx + 5, by + 5, bx + 5 + (bw - 10) * k, by + 21], fill=230)
    d.text((bx, by + 36), f"loading motivation... {int(k * 100)}%", fill=210)

def m_gym(d, w, h, t, T, P, r):
    cx, cy = w / 2, h * .16 + 10 * math.sin(t * 2.2)
    _lw(d, [(cx - 110, cy), (cx + 110, cy)], 8, 230)
    for s in (-1, 1):
        for k, hh in ((80, 70), (98, 50)): d.rectangle([cx + s * k - 8, cy - hh / 2, cx + s * k + 8, cy + hh / 2], fill=230)
    bx, by, bw = 60, h * .86, w - 120; k = max(.05, .7 - .65 * t / T)  # progress goes backwards
    d.rectangle([bx, by, bx + bw, by + 26], outline=220, width=3); d.rectangle([bx + 5, by + 5, bx + 5 + (bw - 10) * k, by + 21], fill=230)
    d.text((bx, by + 36), f"gains: {int(k * 100)}%", fill=210)

def m_love(d, w, h, t, T, P, r):
    for i in range(4):
        appear = .8 + i * 1.3
        if t < appear: break
        a = min(1, (t - appear) / .3); right = i % 2; bw = 150 + 40 * (i % 3)
        x = w - 50 - bw if right else 50; y = h * .76 + i * 0 - (len([1 for j in range(4) if t > .8 + j * 1.3]) - 1 - i) * 62
        if y < h * .72: continue
        d.rounded_rectangle([x, y, x + bw, y + 46], radius=20, outline=int(220 * a), width=3)
        for k in range(3): d.ellipse([x + 24 + k * 22, y + 19, x + 32 + k * 22, y + 27], fill=int(200 * a))
    cx, cy, s = w / 2, h * .15, 38 + 3 * math.sin(t * 5)
    pts = [(cx + s * 16 * math.sin(a) ** 3 / 16, cy - s * (13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a)) / 16) for a in np.linspace(0, 2 * math.pi, 60)]
    _lw(d, pts, 4, 230)
    if t > P: _lw(d, [(cx, cy - s * .3), (cx - 10, cy + s * .1), (cx + 8, cy + s * .4), (cx, cy + s * .9)], 4, 0)  # crack

def m_general(d, w, h, t, T, P, r):
    cx, cy = w / 2, h * .5
    for i in range(6):
        R = ((t * 30 + i * 90) % 540); d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=int(150 * (1 - R / 540)), width=2)
    sx, sy = w / 2, h * .85
    for i in range(12):
        a = i / 12 * 2 * math.pi + int(t * 12) / 12 * 2 * math.pi
        v = int(60 + 190 * (i / 11)); _lw(d, [(sx + 14 * math.cos(a), sy + 14 * math.sin(a)), (sx + 28 * math.cos(a), sy + 28 * math.sin(a))], 4, v)

MOTIFS = {"work": m_work, "money": m_money, "time": m_time, "dreams": m_dreams, "sleep": m_sleep,
          "journey": m_journey, "tech": m_tech, "gym": m_gym, "love": m_love, "general": m_general}

def library_images(theme):
    fs = []
    for ext in ("jpg", "jpeg", "png", "webp"): fs += glob.glob(os.path.join(ART_DIR, theme, f"*.{ext}"))
    return sorted(fs)

class Scene:
    """frame(t) -> RGB uint8 array (H, W, 3). text_band = (y0, y1) as fractions of H to darken for readability."""
    def __init__(self, item, seed, W=1080, H=1920, seconds=9, punch=None, text_band=(0.2, 0.74), source="auto"):
        self.W, self.H, self.T = W, H, seconds; self.P = punch if punch is not None else seconds * .6
        self.theme = tag(item); self.rnd = random.Random(seed); self.motif = MOTIFS[self.theme]
        self.vig = _vignette(W, H)[..., None]; self.band = _text_band(H, *text_band)[..., None]
        g = np.linspace(0, 1, H, dtype=np.float32)[:, None, None]
        self.base = (BLACK * (1 - g * .3) + np.array([18, 22, 14], np.float32) * g * .3) * np.ones((1, W, 1), np.float32)
        nr = np.random.default_rng(seed % 2**32)
        self.grain = [nr.normal(0, 7, (H // 2, W // 2, 1)).astype(np.float32).repeat(2, 0).repeat(2, 1) for _ in range(4)]
        imgs = library_images(self.theme) if source in ("auto", "library") else []
        self.source = "library" if imgs else "procedural"
        self.photo = None
        if imgs:
            pick = self.rnd.choice(imgs); self.photo_name = os.path.relpath(pick, ROOT)
            im = ImageOps.exif_transpose(Image.open(pick)).convert("L")
            im = ImageOps.fit(im, (int(W * 1.1), int(H * 1.1)), Image.LANCZOS)
            im = ImageOps.autocontrast(im, cutoff=1)
            self.photo = im

    def frame(self, t):
        W, H = self.W, self.H
        if self.photo is not None:   # duotone (black -> lime) + slow Ken Burns
            z = 1.1 - 0.08 * (t / self.T); cw, ch = int(W * z), int(H * z)
            ox = (self.photo.width - cw) // 2; oy = int((self.photo.height - ch) * (0.35 + 0.3 * t / self.T))
            layer = np.asarray(self.photo.crop((ox, oy, ox + cw, oy + ch)).resize((W, H), Image.BILINEAR), np.float32)[..., None] / 255.0
            strength = 0.55
        else:
            w, h = W // 2, H // 2; c = Image.new("L", (w, h), 0); d = ImageDraw.Draw(c)
            self.motif(d, w, h, t, self.T, self.P, self.rnd)
            glow = c.filter(ImageFilter.GaussianBlur(6))
            c = Image.blend(c, glow, .35).resize((W, H), Image.BILINEAR)
            layer = np.asarray(c, np.float32)[..., None] / 255.0; strength = 0.55
        img = self.base + (LIME - self.base) * layer * strength
        img = img * self.vig * self.band + self.grain[int(t * 12) % 4]
        if 0 <= t - self.P < 0.12:   # 3-frame glitch on the punchline
            sh = 14; img[:, sh:, 0] = img[:, :-sh, 0]; y = int(H * .15)
            img[y:y + 90] = np.roll(img[y:y + 90], 40, axis=1)
        return np.clip(img, 0, 255).astype(np.uint8)
