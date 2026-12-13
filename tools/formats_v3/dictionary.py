"""Format 2, dictionary: 'The Demotivational Dictionary'. Bone-paper dictionary entry with an honest definition.
Outputs a 6-8 s reel with voice (word -> definition as a separate punch beat) and a single 1080x1350 image."""
import numpy as np
from PIL import Image, ImageDraw
from common import *

ENTRY = dict(hook="POV: it's due tomorrow and you just opened the file.", word="deadline", pron="\\\u02c8ded-\u02ccl\u012bn\\", pos="noun",
             defn="The exact moment the work begins.",
             see="See also: tonight, \u201cquick extension?\u201d, 3 a.m.", no=1, music="gymnopedie_no_3.mp3")
SECONDS = 8.2
INKT = (34, 32, 30); GREY = (118, 112, 104)

def paper(size, seed=3):
    base = Image.new("RGB", size, BONE).convert("RGBA")
    base = Image.alpha_composite(base, vignette(size, 0.18))
    return add_grain(base, grain_arr(size, 5, seed)).convert("RGBA")

def layers(e, size, top):
    W = size[0]; x = 110; L = {}
    l = layer(size); d = ImageDraw.Draw(l); f = font("sans_sb", 25)
    s = spaced(f"THE DEMOTIVATIONAL DICTIONARY   \u00b7   No. {e['no']}".upper())
    d.text((x, top), s, font=f, fill=ACCENT + (255,)); d.rectangle([x, top + 52, W - x, top + 54], fill=INKT + (90,)); L["label"] = l
    l = layer(size); d = ImageDraw.Draw(l); fw = font("serif", 172)
    d.text((x - 6, top + 150), e["word"], font=fw, fill=INKT + (255,))
    fp = font("sans", 44); fpos = font("serif_i", 54); y = top + 380
    d.text((x, y + 6), e["pron"], font=fp, fill=GREY + (255,))
    d.text((x + fp.getlength(e["pron"]) + 28, y - 4), e["pos"], font=fpos, fill=ACCENT + (255,)); L["head"] = l
    l = layer(size); d = ImageDraw.Draw(l); fn = font("serif", 64); fd = font("sans_m", 62); y = top + 520
    d.text((x, y - 6), "1", font=fn, fill=ACCENT + (255,))
    y2 = draw_lines(d, bwrap(e["defn"], fd, W - 2 * x - 70), fd, x + 70, y, INKT + (255,), 80, align="left"); L["def"] = l
    l = layer(size); d = ImageDraw.Draw(l); fs = font("sans", 40)
    d.rectangle([x, y2 + 50, x + 60, y2 + 53], fill=ACCENT + (255,))
    draw_lines(d, wrap(e["see"], fs, W - 2 * x), fs, x, y2 + 86, GREY + (255,), 56, align="left"); L["see"] = l
    return L

def still_paper(e=ENTRY, name="dictionary"):
    size = CAROUSEL; img = paper(size); L = layers(e, size, 250)
    for k in ("label", "head", "def", "see"): img = put(img, L[k])
    img = put(img, handle_layer(size, fill=GREY))
    p = out_path(name, f"{name}_1080x1350.png"); img.convert("RGB").save(p); return p

def still(e=ENTRY, name="dictionary"):
    """research: stage the entry as a familiar object -> generic social-post card"""
    fb = font("sans", 50)
    lines = [(curly(e["hook"]), font("sans_m", 46), DIM), ("", fb, BONE), (e["word"], font("serif", 96), BONE),
             (f"{e['pron']}   {e['pos']}", font("serif_i", 44), ACCENT), ("", fb, BONE)] +             [(l, fb, BONE) for l in bwrap("1. " + e["defn"], fb, 760)]
    img = post_card(lines)
    p = out_path(name, f"{name}_1080x1350.png"); img.convert("RGB").save(p); return p

def reel(e=ENTRY, name="dictionary"):
    bg = paper(REEL); L = layers(e, REEL, 560); hnd = handle_layer(fill=GREY)
    hk, _ = hook_layer(e["hook"])
    v1 = voice(f"{e['word'].capitalize()}. {e['pos'].capitalize()}.", SYSTEM_VOICE); v2 = voice(e["defn"], SYSTEM_VOICE)
    t1 = 0.3; t_def = max(1.5, t1 + dur(v1) + 0.45); t_see = t_def + 0.1 + dur(v2) + 0.6
    def frame(t):
        img = bg
        img = put(img, hk); img = put(img, L["label"])
        img = put(img, L["head"])   # entry visible on frame one
        o = ease_out(prog(t, t_def, 0.3)); img = put(img, L["def"], o, dy=(1 - o) * 16)
        o = ease_out(prog(t, t_see, 0.4)); img = put(img, L["see"], o)
        return put(img, hnd, ease_out(prog(t, t_see, 0.6))).convert("RGB")
    sil = tmp_mp4(); render(sil, SECONDS, frame)
    a = mix(SECONDS, voices=[(v1, t1), (v2, t_def + 0.1)], music=e["music"], music_db=-19, duck=[(t_def - .05, t_def + 1.2, -9)],
            cues=[(sfx("hit"), t_def - 0.02, -5), (sfx("swish", 4), t_see - 0.1, -16)])
    return mux(sil, a, out_path(name, f"{name}.mp4")), t_def

if __name__ == "__main__":
    print(still()); p, tp = reel(); print(p, "punch at", round(tp, 2), probe(p))
