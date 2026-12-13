"""Format 5, conspiracy_voice: 'They don't want you to know' series. Deadpan hushed narrator, slow zoom on a mundane
object/room, redacted-document reveal and a red string between two pinned notes. No real theories, people or groups."""
import re
import numpy as np
from PIL import Image, ImageDraw
from common import *

COPY = dict(pov="POV: the invite said 15 minutes.", hook="They don't want you to know this.", doc=["The [quick] sync", "was never [quick]."],
            voice="The quick sync was never quick.", notes=("INVITE: 15 min", "ENDED: 1 h 10 min"),
            photo="meeting_quiet", music="epic_unease.mp3", file_no="0417")
SECONDS = 9.6

def doc_layers(lines, size=REEL, y0=900):
    """paper card with mono text (wrapped); returns (card, bars) where bars cover the [bracketed] words"""
    W = size[0]; x0, x1 = 130, W - 130; maxw = x1 - x0 - 80
    toks = []   # (text, redacted) word tokens, with a line break marker between memo lines
    for ln in lines:
        for part in re.split(r"(\[[^\]]*\])", ln):
            if not part: continue
            red = part.startswith("[")
            for w in part.strip("[]").split():
                if not red and toks and toks[-1][0] != "\n" and not re.search(r"\w", w):
                    toks[-1] = (toks[-1][0] + w, toks[-1][1])   # keep trailing punctuation on the word before it
                else: toks.append((w, red))
        toks.append(("\n", False))
    for fs in (58, 52, 46, 40):
        f = font("mono_b", fs); sp = f.getlength(" "); rows, cur, w = [], [], 0
        for tok, red in toks:
            if tok == "\n":
                if cur: rows.append(cur); cur, w = [], 0
                continue
            tw = f.getlength(tok)
            if cur and w + sp + tw > maxw: rows.append(cur); cur, w = [], 0
            cur.append((tok, red, tw)); w += (sp if len(cur) > 1 else 0) + tw
        if cur: rows.append(cur)
        if len(rows) <= 4: break
    lead = int(fs * 1.55); h = 130 + lead * len(rows) + 20
    card = layer(size); d = ImageDraw.Draw(card)
    d.rectangle([x0, y0, x1, y0 + h], fill=BONE + (250,))
    fm = font("mono", 24); d.text((x0 + 40, y0 + 30), "MEMO \u00b7 INTERNAL \u00b7 NOT FOR DISTRIBUTION", font=fm, fill=(120, 114, 106, 255))
    d.rectangle([x0 + 40, y0 + 70, x1 - 40, y0 + 71], fill=(120, 114, 106, 255))
    bars = []; y = y0 + 110
    for row in rows:
        x = x0 + 40; run = None
        for tok, red, tw in row:
            d.text((x, y), tok, font=f, fill=INK + (255,))
            if red:
                run = [run[0], x + tw] if run else [x, x + tw]
            elif run:
                bars.append((run[0] - 6, y + 6, run[1] + 6, y + fs + 12)); run = None
            x += tw + sp
        if run: bars.append((run[0] - 6, y + 6, run[1] + 6, y + fs + 12))
        y += lead
    return card, bars, y0 + h

def note(text, cx, cy, size=REEL, rot=0):
    f = font("mono_b", 30); w = f.getlength(text) + 56
    n = Image.new("RGBA", (int(w), 96), BONE + (255,)); d = ImageDraw.Draw(n)
    d.text((28, 30), text, font=f, fill=INK + (255,))
    n = n.rotate(rot, expand=True, resample=Image.BICUBIC)
    L = layer(size); L.paste(n, (int(cx - n.width / 2), int(cy - n.height / 2)), n)
    pin = (int(cx - n.width / 2 + 34), int(cy - n.height / 2 + 6)); ImageDraw.Draw(L).ellipse([pin[0] - 11, pin[1] - 11, pin[0] + 11, pin[1] + 11], fill=ACCENT + (255,))
    return L, pin

def reel(c=COPY, name="conspiracy_voice"):
    A = assets([c["photo"]]); src = grade(cover(Image.open(A[c["photo"]]), (1296, 2304), (0.55, 0.5)), sat=0.3, bright=0.5, warm=0.03)
    vig = vignette(REEL, 0.85); gn = grain_arr(REEL, 9)
    hdr = layer(); d = ImageDraw.Draw(hdr); fm = font("mono", 26)
    s = f"FILE {c['file_no']}  \u00b7  DECLASSIFIED"; pv, pb = hook_layer(c["pov"]); s = "THEY DON'T WANT YOU TO KNOW  ·  " + s
    d.text(((1080 - fm.getlength(s)) / 2, pb + 26), s, font=fm, fill=DIM + (255,))
    hook = layer(); d = ImageDraw.Draw(hook); fh = font("serif", 92)
    draw_lines(d, bwrap(curly(c["hook"]), fh, 860), fh, 540, 560, BONE + (255,), 104)
    card, bars, cb = doc_layers(c["doc"])
    ny = max(1330, cb + 100); n1, p1 = note(c["notes"][0], 330, ny, rot=3); n2, p2 = note(c["notes"][1], 720, ny + 90, rot=-2)
    v1 = voice(c["hook"], SYSTEM_VOICE, speed=0.8); v2 = voice(c["voice"], SYSTEM_VOICE, speed=0.8)
    t1 = 0.3; t_card = 1.4; t_p = max(2.3, t1 + dur(v1) + 0.35); t_notes = t_p + dur(v2) + 0.5; t_string = t_notes + 0.7

    def frame(t):
        z = 1 + 0.12 * ease_in_out(t / SECONDS); ww, hh = 1296 / 1.2 / z * 1.2 * (1080 / 1296), 1920 / z
        ww = 1080 / z * (1296 / 1296); x0 = (1296 - 1080 / z * 1.2) / 2
        bw, bh = 1296 / (1.2 * z), 2304 / (1.2 * z); bx, by = (1296 - bw) / 2, (2304 - bh) * 0.55
        img = src.resize(REEL, Image.BICUBIC, box=(bx, by, bx + bw, by + bh)).convert("RGBA")
        img = Image.alpha_composite(img, vig); img = put(img, pv); img = put(img, hdr, 0.9)
        img = put(img, hook)   # series line on frame one
        o = ease_out(prog(t, t_card, 0.35)); img = put(img, card, o, dy=(1 - o) * 30)
        if t >= t_card:
            L = layer(); d = ImageDraw.Draw(L); k = ease_in_out(prog(t, t_p, 0.35))
            for (a, b, cc, e) in (bars if k < 0.995 else []):
                d.rectangle([a + (cc - a) * k, b, cc, e], fill=(10, 10, 10, int(255 * min(1, o))))
            img = Image.alpha_composite(img, L)
        o1 = ease_out(prog(t, t_notes, 0.25)); o2 = ease_out(prog(t, t_notes + 0.3, 0.25))
        img = put(img, n1, o1); img = put(img, n2, o2)
        k = ease_in_out(prog(t, t_string, 0.7))
        if k > 0:
            L = layer(); d = ImageDraw.Draw(L)
            mx, my = (p1[0] + p2[0]) / 2, min(p1[1], p2[1]) - 10   # gentle arc above the notes
            pts = [((1 - u) ** 2 * p1[0] + 2 * (1 - u) * u * mx + u * u * p2[0], (1 - u) ** 2 * p1[1] + 2 * (1 - u) * u * my + u * u * p2[1]) for u in np.linspace(0, k, 40)]
            d.line(pts, fill=ACCENT + (255,), width=5, joint="curve"); img = Image.alpha_composite(img, L)
        img = put(img, handle_layer(), 0.85)
        return add_grain(img, gn)

    sil = tmp_mp4(); render(sil, SECONDS, frame)
    hush = lambda x: x * 0.9
    a = mix(SECONDS, voices=[(v1, t1), (v2, t_p + 0.1)], music=c["music"], music_db=-23, duck=[(t_p - .05, t_p + 1.4, -8)],
            cues=[(sfx("drone"), 0, -20), (sfx("hit"), t_p - 0.02, -5), (sfx("pin", 1), t_notes, -12), (sfx("pin", 2), t_notes + 0.3, -12),
                  (sfx("swish", 3), t_card - 0.05, -16)], fx=hush)
    return mux(sil, a, out_path(name, f"{name}.mp4")), t_p

if __name__ == "__main__":
    p, tp = reel(); print(p, "reveal at", round(tp, 2), probe(p))
