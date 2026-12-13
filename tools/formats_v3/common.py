"""Shared look, sound and render helpers for formats v3 (Daily Dose of Demotivation).
One visual system for every format: off-black + bone white + one muted brick accent, DM Serif Display for titles,
Inter for body, Space Mono only for 'document' textures, a small @the.daily.demotivation mark.
Video: frames drawn with Pillow, piped raw to ffmpeg (H.264, 30 fps). Audio: Kokoro voice (repo audio.py), Kevin MacLeod
music (CC BY 4.0, repo music/), original CC0 synth cues made here, mixed in numpy, two-pass loudnorm to -14 LUFS / -1.5 dBTP."""
import json, math, os, re, subprocess, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
OUT = os.environ.get("V3_OUT", os.path.join(ROOT, "out", "formats_v3"))
ASSET_CACHE = os.environ.get("V3_ASSETS", os.path.join(ROOT, "out", "formats_v3_assets"))
FPS = 30
REEL = (1080, 1920)
CAROUSEL = (1080, 1350)
# Reel safe area: keep text clear of the IG/YT top bar, right-hand buttons and bottom caption block.
SAFE = dict(left=96, right=1080 - 150, top=250, bottom=1920 - 430)
HANDLE = "@the.daily.demotivation"

INK = (20, 20, 19)          # off-black
INK2 = (32, 31, 29)
BONE = (236, 231, 222)      # bone white
DIM = (150, 145, 136)       # warm grey
ACCENT = (178, 58, 42)      # muted brick red, the only accent

def _f(*p): return os.path.join(*p)
FONT_FILES = {
    "serif": _f(ROOT, "fonts", "DMSerifDisplay-Regular.ttf"),
    "serif_i": _f(ROOT, "fonts", "DMSerifDisplay-Italic.ttf"),
    "sans": _f(HERE, "fonts", "Inter-Regular.ttf"),
    "sans_m": _f(HERE, "fonts", "Inter-Medium.ttf"),
    "sans_sb": _f(HERE, "fonts", "Inter-SemiBold.ttf"),
    "mono": _f(ROOT, "fonts", "SpaceMono-Regular.ttf"),
    "mono_b": _f(ROOT, "fonts", "SpaceMono-Bold.ttf"),
}
_FC = {}
def font(kind, size):
    k = (kind, size)
    if k not in _FC: _FC[k] = ImageFont.truetype(FONT_FILES[kind], size)
    return _FC[k]

# ---------------- easing ----------------
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def prog(t, t0, dur): return clamp((t - t0) / dur) if dur > 0 else float(t >= t0)
def ease_out(x): return 1 - (1 - x) ** 3
def ease_in_out(x): return 4 * x ** 3 if x < .5 else 1 - (-2 * x + 2) ** 3 / 2
def ease_out_back(x, s=1.4): x -= 1; return 1 + (s + 1) * x ** 3 + s * x ** 2

# ---------------- text ----------------
def wrap(text, fnt, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if fnt.getlength(t) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    if cur: lines.append(cur)
    return lines

def bwrap(text, fnt, maxw):
    """balanced wrap: same line count as greedy wrap, but evens out the line lengths (no orphans)"""
    lines = wrap(text, fnt, maxw); n = len(lines)
    if n < 2: return lines
    words = text.split(); best = None
    def rec(i, k):
        if k == 1: yield [" ".join(words[i:])]; return
        for j in range(i + 1, len(words) - k + 2):
            for rest in rec(j, k - 1): yield [" ".join(words[i:j])] + rest
    for cand in rec(0, n):
        w = max(fnt.getlength(l) for l in cand)
        if w <= maxw and (best is None or w < best[0]): best = (w, cand)
    return best[1] if best else lines

def spaced(text, n=0.18):
    """letter-spaced caps label as a string with thin spaces"""
    return "\u2009".join(text) if n else text

def text_size(lines, fnt, lead):
    h = sum(lead for _ in lines)
    return max(fnt.getlength(l) for l in lines), h

def draw_lines(d, lines, fnt, x, y, fill, lead, align="center", width=None):
    """x is the centre for align=center, the left edge otherwise. Returns bottom y."""
    for l in lines:
        w = fnt.getlength(l)
        xx = x - w / 2 if align == "center" else (x + width - w if align == "right" else x)
        d.text((xx, y), l, font=fnt, fill=fill)
        y += lead
    return y

def layer(size=REEL): return Image.new("RGBA", size, (0, 0, 0, 0))

def fade(img, o):
    """copy of an RGBA layer at opacity o"""
    if o >= 0.999: return img
    out = img.copy(); a = out.getchannel("A").point(lambda v: int(v * o)); out.putalpha(a); return out

def put(base, lay, o=1.0, dy=0, dx=0):
    """alpha-composite lay onto RGBA base at opacity o with an offset"""
    if o <= 0.003: return base
    l = fade(lay, o)
    if dx or dy:
        c = Image.new("RGBA", base.size, (0, 0, 0, 0)); c.paste(l, (int(round(dx)), int(round(dy))), l); l = c
    return Image.alpha_composite(base, l)

def handle_layer(size=REEL, y=None, fill=DIM, dark=True):
    L = layer(size); d = ImageDraw.Draw(L); f = font("sans_m", 30 if size == REEL else 28)
    y = y if y is not None else (SAFE["bottom"] - 10 if size == REEL else size[1] - 78)
    w = f.getlength(HANDLE); d.text(((size[0] - w) / 2, y), HANDLE, font=f, fill=fill + (230,))
    return L

def label_layer(text, y, size=REEL, fill=DIM, px=26, kind="sans_sb"):
    L = layer(size); d = ImageDraw.Draw(L); f = font(kind, px); s = spaced(text.upper())
    d.text(((size[0] - f.getlength(s)) / 2, y), s, font=f, fill=fill + (255,)); return L

def grain(size, amount=9, seed=0):
    rng = np.random.default_rng(seed)
    n = rng.normal(0, amount, (size[1] // 2, size[0] // 2)).astype(np.int16)
    g = Image.fromarray(np.clip(128 + n, 0, 255).astype(np.uint8), "L").resize(size)
    return g

def vignette(size, strength=0.55):
    w, h = size; y, x = np.ogrid[0:h, 0:w]
    r = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
    a = np.clip((r - 0.35) / 0.65, 0, 1) ** 1.6 * strength
    return Image.fromarray(np.dstack([np.zeros((h, w, 3), np.uint8), (a * 255).astype(np.uint8)]), "RGBA")

def scrim(size, y0, y1, alpha=0.55):
    """soft dark band behind text so it reads on footage"""
    w, h = size; a = np.zeros((h, w), np.float32)
    ys = np.arange(h)[:, None]; mid, half = (y0 + y1) / 2, (y1 - y0) / 2
    a[:] = np.clip(1 - (np.abs(ys - mid) - half * 0.6) / (half * 0.8 + 1), 0, 1) * alpha
    return Image.fromarray(np.dstack([np.full((h, w, 3), INK, np.uint8), (a * 255).astype(np.uint8)]), "RGBA")

def cover(img, size, focus=(0.5, 0.5)):
    """crop-to-fill like CSS object-fit: cover"""
    W, H = size; w, h = img.size; s = max(W / w, H / h)
    nw, nh = w * s, h * s; x0 = (nw - W) * focus[0]; y0 = (nh - H) * focus[1]
    return img.resize((W, H), Image.LANCZOS, box=(x0 / s, y0 / s, (x0 + W) / s, (y0 + H) / s))

def grade(img, sat=0.55, bright=0.82, warm=0.04):
    a = np.asarray(img.convert("RGB")).astype(np.float32) / 255
    l = a @ np.array([0.299, 0.587, 0.114], np.float32)
    a = l[..., None] + (a - l[..., None]) * sat
    a = a * bright; a[..., 0] *= 1 + warm; a[..., 2] *= 1 - warm
    a = 0.04 + a * 0.94   # lifted blacks
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

# ---------------- video writer ----------------
class Writer:
    def __init__(self, path, size=REEL, fps=FPS):
        self.size = size; self.path = path
        self.p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}",
                                   "-r", str(fps), "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p",
                                   "-movflags", "+faststart", path], stdin=subprocess.PIPE)
    def add(self, img): self.p.stdin.write(img.convert("RGB").tobytes())
    def close(self):
        self.p.stdin.close(); self.p.wait()
        if self.p.returncode: raise RuntimeError("ffmpeg encode failed")

def render(path, seconds, frame_fn, size=REEL):
    w = Writer(path, size)
    for i in range(int(round(seconds * FPS))): w.add(frame_fn(i / FPS))
    w.close(); return path

# ---------------- audio ----------------
SR = 44100
def load_audio(path, seconds=None):
    cmd = ["ffmpeg", "-loglevel", "error", "-i", path] + (["-t", str(seconds)] if seconds else []) + ["-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]
    return np.frombuffer(subprocess.run(cmd, capture_output=True, check=True).stdout, np.float32).copy()

def db(x): return 10 ** (x / 20)

def _env(n, a=0.002, d=0.3):
    t = np.arange(n) / SR; return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)

def _lp(x, k):  # crude one-pole low-pass, k in (0,1]
    y = np.empty_like(x); acc = 0.0
    for i in range(len(x)): acc += k * (x[i] - acc); y[i] = acc
    return y

def sfx(name, seed=1):
    """Original CC0 cues synthesised here (no samples)."""
    rng = np.random.default_rng(seed)
    if name == "hit":      # soft felt thump for a punchline
        n = int(SR * 0.9); t = np.arange(n) / SR
        f = 62 + 40 * np.exp(-t / 0.05)
        body = np.sin(2 * np.pi * np.cumsum(f) / SR) * _env(n, 0.003, 0.28)
        click = _lp(rng.normal(0, 1, n).astype(np.float32), 0.25) * _env(n, 0.0005, 0.012) * 0.5
        return (body * 0.9 + click).astype(np.float32)
    if name == "click":    # mouse click
        n = int(SR * 0.06); x = rng.normal(0, 1, n) * _env(n, 0.0003, 0.006)
        x = x - _lp(x.astype(np.float32), 0.2); return (x * 0.7).astype(np.float32)
    if name == "key":      # single keyboard tick
        n = int(SR * 0.05); x = rng.normal(0, 1, n) * _env(n, 0.0003, 0.008)
        x = _lp(x.astype(np.float32), 0.5) - _lp(x.astype(np.float32), 0.05)
        return (x * 0.8 + np.sin(2 * np.pi * 1800 * np.arange(n) / SR) * _env(n, 0.0003, 0.004) * 0.15).astype(np.float32)
    if name == "buzz":     # polite error buzz (two soft detuned squares)
        n = int(SR * 0.42); t = np.arange(n) / SR
        x = np.sign(np.sin(2 * np.pi * 110 * t)) + np.sign(np.sin(2 * np.pi * 111.5 * t))
        x = _lp(x.astype(np.float32) * 0.25, 0.08) * np.minimum(1, t / 0.01) * np.clip((0.42 - t) / 0.06, 0, 1)
        return (x * 1.2).astype(np.float32)
    if name == "swish":    # page / card slide
        n = int(SR * 0.35); t = np.arange(n) / SR
        x = rng.normal(0, 1, n).astype(np.float32); k = 0.02 + 0.25 * np.sin(np.pi * t / 0.35)
        y = np.empty_like(x); acc = 0.0
        for i in range(n): acc += k[i] * (x[i] - acc); y[i] = acc
        return (y * np.sin(np.pi * t / 0.35) ** 2 * 0.9).astype(np.float32)
    if name == "pin":      # push-pin into cork
        n = int(SR * 0.12); t = np.arange(n) / SR
        return ((np.sin(2 * np.pi * 380 * t) * 0.6 + rng.normal(0, 0.3, n)) * _env(n, 0.0005, 0.02)).astype(np.float32)
    if name == "drone":    # low unease bed, 12 s
        n = int(SR * 12); t = np.arange(n) / SR
        x = sum(np.sin(2 * np.pi * f * t + p) for f, p in ((55, 0), (55.4, 1), (82.4, 2), (110.7, .5))) / 4
        return (x * (0.7 + 0.3 * np.sin(2 * np.pi * 0.11 * t)) * 0.5).astype(np.float32)
    raise KeyError(name)

def repo_sfx(name):
    """repo sfx/*.wav (CC0, tools/build_sfx.py)"""
    return load_audio(os.path.join(ROOT, "sfx", name + ".wav"))

# Voice: Kokoro via the repo's audio.py voices (Apache-2.0 model, CPU).
def voice(text, voice_key="narrator", speed=None):
    import audio as A
    v = A.VOICES[voice_key]; k = A._kokoro(); style = A._style(k, v["mix"])
    a, sr = k.create(text, voice=style, speed=speed or v["speed"], lang=v["lang"])
    a = np.asarray(a, np.float32)
    nz = np.nonzero(np.abs(a) > 0.01)[0]
    if len(nz): a = a[max(0, nz[0] - int(sr * .02)): nz[-1] + int(sr * .08)]
    x = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a).astype(np.float32)
    if v.get("pitch"):
        pass
    return x

def dur(x): return len(x) / SR

def music_file(name): return os.path.join(ROOT, "music", name)

def smooth_gain(n, regions, base_db, atk=0.06, rel=0.35):
    """regions: [(t0, t1, extra_db)] -> per-sample gain (linear), smoothed"""
    g = np.full(n, base_db, np.float32)
    for t0, t1, e in regions: g[int(t0 * SR): int(t1 * SR)] = np.minimum(g[int(t0 * SR): int(t1 * SR)], base_db + e)
    step = 200; gs = g[::step].copy(); out = np.empty_like(gs); acc = gs[0]
    ka, kr = 1 - math.exp(-step / (atk * SR)), 1 - math.exp(-step / (rel * SR))
    for i, v in enumerate(gs): acc += (ka if v < acc else kr) * (v - acc); out[i] = acc
    return db(np.repeat(out, step)[:n])

def mix(seconds, voices=(), music=None, music_db=-20, duck=(), cues=(), voice_db=0, voice_duck_db=-7, fx=None):
    """voices: [(array, start_s)]; cues: [(array, start_s, gain_db)]; duck: [(t0, t1, extra_db)] for the music.
    Music is auto-ducked under the voice too. Returns mono float32."""
    n = int(seconds * SR); out = np.zeros(n, np.float32); vo = np.zeros(n, np.float32)
    for a, st in voices:
        i = int(st * SR); a = a[: max(0, n - i)]; vo[i: i + len(a)] += a * db(voice_db)
    if fx: vo = fx(vo)
    if music:
        m = load_audio(music_file(music))
        while len(m) < n: m = np.concatenate([m, m])
        m = m[:n].copy()
        regs = list(duck) + [(st - 0.05, st + dur(a) + 0.1, voice_duck_db) for a, st in voices]
        m *= smooth_gain(n, regs, music_db)
        fi, fo = int(0.4 * SR), int(1.3 * SR)
        m[:fi] *= np.linspace(0, 1, fi); m[-fo:] *= np.linspace(1, 0, fo)
        out += m
    for a, st, g in cues:
        i = int(st * SR)
        if i >= n: continue
        a = a[: n - i]; out[i: i + len(a)] += a * db(g)
    out += vo
    fo = int(0.25 * SR); out[-fo:] *= np.linspace(1, 0, fo)
    return out

def write_wav(path, x):
    import wave
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(x / max(1e-6, np.max(np.abs(x))) * 0.7, -1, 1) * 32767).astype("<i2").tobytes())

def _lufs(path, af=None):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path] + ["-af", "aresample=48000,aformat=channel_layouts=stereo," + (af + "," if af else "") + "ebur128=peak=true"] + ["-f", "null", "-"],
                       capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])

def _tp(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    tp = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r); return float(tp[-1]) if tp else -99.0

def mux(silent_mp4, mono, out_mp4, target=-14.0, max_tp=-2.0):
    """Gain to target LUFS, then a brickwall limiter at -2.6 dBFS; corrective passes by hand (loudnorm's linear mode
    falls back to dynamic on short clips and lands ~2 LU low). After the AAC encode the true peak is measured and, if it
    is above max_tp (harsh synth cues overshoot between samples), gain and ceiling come down and it is re-encoded."""
    wav = out_mp4 + ".mix.wav"; write_wav(wav, mono)
    g = target - _lufs(wav); lim = -2.6
    for _ in range(3):
        af = f"volume={g:.2f}dB,alimiter=limit={db(lim):.4f}:attack=3:release=60:level=false"
        err = target - _lufs(wav, af)
        if abs(err) < 0.25: break
        g += err
    for _ in range(4):
        af = f"volume={g:.2f}dB,alimiter=limit={db(lim):.4f}:attack=1:release=60:level=false"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent_mp4, "-i", wav, "-filter_complex",
                        f"[1:a]aresample=48000,{af},aformat=channel_layouts=stereo[a]", "-map", "0:v", "-map", "[a]",
                        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out_mp4], check=True)
        over = _tp(out_mp4) - max_tp
        if over <= -0.1: break
        lim -= over + 0.3; g -= (over + 0.3) / 2
    os.remove(wav); os.remove(silent_mp4)
    return out_mp4

def probe(path):
    j = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,width,height",
                                   "-of", "json", path], capture_output=True, text=True).stdout)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = re.findall(r"I:\s+(-?[\d.]+) LUFS", r); TP = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", r)
    v = [s for s in j["streams"] if s["codec_type"] == "video"][0]
    return {"file": os.path.basename(path), "duration": round(float(j["format"]["duration"]), 2), "size": f'{v["width"]}x{v["height"]}',
            "audio": any(s["codec_type"] == "audio" for s in j["streams"]), "lufs": float(I[-1]) if I else None,
            "true_peak": float(TP[-1]) if TP else None}

def out_path(*p):
    path = os.path.join(OUT, *p); os.makedirs(os.path.dirname(path), exist_ok=True); return path

def tmp_mp4(): return tempfile.mktemp(suffix=".mp4", dir=OUT)

def assets(keys=None):
    from fetch_assets import fetch
    return fetch(ASSET_CACHE, keys)

def grain_arr(size, amount=7, seed=0):
    """static film grain as an int16 offset array (added per frame)"""
    return (np.asarray(grain(size, amount, seed), np.int16) - 128)[..., None]

def add_grain(img, g):
    a = np.asarray(img.convert("RGB"), np.int16) + g
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def curly(s):
    """typographic apostrophes for display (voice keeps the plain text)"""
    return s.replace("'", "’")


# ---------------- research-driven pieces (plans/competitor_research_2026-12-13.md) ----------------
SYSTEM_VOICE = "narrator"   # the recurring deadpan 'System' voice used across every format

def hook_layer(text, size=REEL, y=None):
    """Frame-one situation/POV line (bone on an ink pill), always visible from t=0."""
    L = layer(size); d = ImageDraw.Draw(L); f = font("sans_sb", 44 if size == REEL else 38)
    y = SAFE["top"] if (y is None and size == REEL) else (y if y is not None else 44)
    lines = bwrap(curly(text), f, size[0] - 220); lead = int(f.size * 1.3)
    w = max(f.getlength(l) for l in lines); h = lead * len(lines)
    x0 = (size[0] - w) / 2 - 30
    d.rounded_rectangle([x0, y, x0 + w + 60, y + h + 34], radius=22, fill=(12, 12, 12, 215), outline=BONE + (60,), width=2)
    draw_lines(d, lines, f, size[0] / 2, y + 14, BONE + (255,), lead)
    return L, y + h + 34

def series_layer(text, y, size=REEL, fill=ACCENT):
    return label_layer(text, y, size=size, fill=fill, px=24)

def avatar(d, xy, r, initials, fill, fg, square=False):
    x, y = xy
    if square: d.rounded_rectangle([x, y, x + 2 * r, y + 2 * r], radius=int(r * 0.45), fill=fill)
    else: d.ellipse([x, y, x + 2 * r, y + 2 * r], fill=fill)
    f = font("sans_sb", int(r * 0.8)); w = f.getlength(initials)
    d.text((x + r - w / 2, y + r - f.size * 0.62), initials, font=f, fill=fg)

def post_card(lines, size=CAROUSEL, name="Daily Demotivation", handle=HANDLE, stamp="11:58 PM \u00b7 Dec 13, 2026", body_font=None, top=None):
    """Generic social-post card (no platform logos or icons): avatar, name, handle, body, timestamp."""
    W, H = size; img = Image.new("RGBA", size, INK + (255,)); d = ImageDraw.Draw(img)
    fb = body_font or font("sans", 54); x0, x1 = 80, W - 80
    body = []
    for part in lines:
        if isinstance(part, tuple): body.append(part)
        else: body += [(l, fb, BONE) for l in bwrap(curly(part), fb, x1 - x0 - 100)] + [("", fb, BONE)]
    if body and body[-1][0] == "": body.pop()
    bh = sum(int(f.size * 1.32) for _, f, _ in body)
    ch = 150 + bh + 110; y0 = top if top is not None else (H - ch) / 2
    d.rounded_rectangle([x0, y0, x1, y0 + ch], radius=36, fill=INK2 + (255,), outline=(60, 58, 55, 255), width=2)
    avatar(d, (x0 + 50, y0 + 46), 40, "D", ACCENT + (255,), BONE + (255,))
    d.text((x0 + 150, y0 + 48), name, font=font("sans_sb", 38), fill=BONE + (255,))
    d.text((x0 + 150, y0 + 94), handle, font=font("sans", 32), fill=DIM + (255,))
    y = y0 + 168
    for t, f, c in body:
        d.text((x0 + 50, y), t, font=f, fill=c + (255,)); y += int(f.size * 1.32)
    d.text((x0 + 50, y + 34), stamp, font=font("sans", 30), fill=DIM + (255,))
    return img

def save_caption(name, caption, hashtags=()):
    """Caption = a second deadpan line. No CTA, no 'follow', at most 3 hashtags."""
    assert len(hashtags) <= 3 and not re.search(r"\b(follow|tag|comment|link in bio|share)\b", caption, re.I)
    p = out_path(name, "caption.txt")
    open(p, "w").write(caption + ("\n\n" + " ".join(hashtags) if hashtags else "") + "\n"); return p

