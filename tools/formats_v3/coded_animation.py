"""Format 6, coded_animation: fully code-drawn motion graphics (no footage). The recurring character is 'The System':
a deadpan UI that reports on your life. Two pieces:
  (a) weekend_pie  - 'Where my weekend went', an animated pie chart with a 0.5% punch slice.
  (b) motivation_loading - progress bar crawls to 99%, then an 'Update required' dialog (adapted from the
      motivation.exe prototype in /workspace/demotivation-samples/anim.py, now with our palette, fonts, sound and voice)."""
import math
import numpy as np
from PIL import Image, ImageDraw
from common import *

SERIES = "The System \u00b7 Log #01"
SEG_COL = [(236, 231, 222), (196, 190, 180), (152, 147, 139), (104, 100, 94)]

PIE = dict(hook="POV: Sunday, 11:58 p.m.", title="Where my weekend went",
           segs=[("Sleeping in to \u201crecharge\u201d", 31), ("Planning a productive Sunday", 27),
                 ("Choosing what to watch", 24), ("Dreading Monday", 17.5), ("Actually productive", 0.5)],
           note="(replied to one email)", music="sad_trio.mp3")

def base_bg(hook, series=SERIES):
    hk, hb = hook_layer(hook); img = Image.new("RGBA", REEL, INK + (255,))
    img = put(put(put(img, vignette(REEL, 0.3)), hk), series_layer(series, hb + 26))
    return img, hb

def weekend_pie(c=PIE, name="coded_animation_weekend_pie"):
    bg, hb = base_bg(c["hook"], c.get("series", SERIES))
    tl = layer(); d = ImageDraw.Draw(tl); ft = font("serif", 84)
    draw_lines(d, [c["title"]], ft, 540, hb + 80, BONE + (255,), 90)
    cx, cy, R = 540, hb + 470, 290; SS = 2
    segs = c["segs"]; tot = sum(p for _, p in segs); starts = np.cumsum([0] + [p for _, p in segs])[:-1] / tot
    sweep_t0, sweep_t1 = 0.35, 2.05
    t_punch = 2.45; t_note = 4.6
    ly0 = cy + R + 70; rows = []
    for i, (lab, pct) in enumerate(segs):
        punch = i == len(segs) - 1; col = ACCENT if punch else SEG_COL[i]
        rows.append((lab, pct, col, ly0 + i * 62, punch))
    fl, fp, fpb = font("sans", 38), font("sans_m", 38), font("sans_sb", 40)
    hnd = handle_layer(y=SAFE["bottom"] + 20)
    nl = layer(); ImageDraw.Draw(nl).text((150, rows[-1][3] + 52), c["note"], font=font("sans", 32), fill=DIM + (255,))

    def frame(t):
        img = put(bg, tl)
        sw = ease_in_out(prog(t, sweep_t0, sweep_t1 - sweep_t0)) * (1 - segs[-1][1] / tot)
        P = Image.new("RGBA", (2 * R * SS + 80 * SS, 2 * R * SS + 80 * SS), (0, 0, 0, 0)); d = ImageDraw.Draw(P)
        o = 40 * SS
        for i, (lab, pct) in enumerate(segs[:-1]):
            a0 = starts[i]; a1 = min(sw, starts[i] + pct / tot)
            if a1 > a0:
                d.pieslice([o, o, o + 2 * R * SS, o + 2 * R * SS], -90 + 360 * a0, -90 + 360 * a1, fill=SEG_COL[i] + (255,), outline=INK + (255,), width=3 * SS)
        k = ease_out_back(prog(t, t_punch, 0.35))
        if t >= t_punch:   # the 0.5% slice, pulled out of the pie
            a0 = starts[-1]; mid = math.radians(-90 + 360 * (a0 + 0.0025)); off = 34 * SS * k
            ox, oy = math.cos(mid) * off, math.sin(mid) * off
            d.pieslice([o + ox, o + oy, o + ox + 2 * R * SS, o + oy + 2 * R * SS], -90 + 360 * a0, -90 + 360 * (a0 + 0.005) + 0.4, fill=ACCENT + (255,))
        P = P.resize((P.width // SS, P.height // SS), Image.LANCZOS)
        img = img.copy(); img.alpha_composite(P, (cx - R - 40, cy - R - 40))
        L = layer(); d = ImageDraw.Draw(L)
        for i, (lab, pct, col, y, punch) in enumerate(rows):
            ts = sweep_t0 + (sweep_t1 - sweep_t0) * starts[i] if not punch else t_punch
            o2 = ease_out(prog(t, ts, 0.25))
            if o2 <= 0: continue
            a = int(255 * o2)
            d.rounded_rectangle([96, y + 8, 124, y + 36], radius=6, fill=col + (a,))
            f = fpb if punch else fl
            d.text((150, y), lab, font=f, fill=(ACCENT if punch else BONE) + (a,))
            shown = pct * clamp(prog(t, ts, 0.5)) if not punch else pct
            s = f"{shown:.1f}%" if (pct % 1) else f"{shown:.0f}%"
            fpp = fpb if punch else fp
            d.text((984 - fpp.getlength(s), y), s, font=fpp, fill=(ACCENT if punch else BONE) + (a,))
        img = Image.alpha_composite(img, L)
        img = put(img, nl, ease_out(prog(t, t_note, 0.4)))
        return put(img, hnd, 0.85).convert("RGB")

    seconds = 9.0; sil = tmp_mp4(); render(sil, seconds, frame)
    v1 = voice(c["title"] + ".", SYSTEM_VOICE); v2 = voice(c.get("punch_voice", "Actually productive. Half a percent."), SYSTEM_VOICE)
    ticks = [(sfx("key", i), sweep_t0 + (sweep_t1 - sweep_t0) * s, -14) for i, s in enumerate(starts[:-1])]
    a = mix(seconds, voices=[(v1, 0.2), (v2, t_punch + 0.15)], music=c["music"], music_db=-19, duck=[(t_punch - .05, t_punch + 1.4, -9)],
            cues=ticks + [(sfx("hit"), t_punch - 0.02, -5), (sfx("key", 9), t_note, -14)])
    return mux(sil, a, out_path("coded_animation", f"{name}.mp4")), t_punch

LOAD = dict(hook="POV: Monday, 8:59 a.m.", label="Loading motivation",
            status=[(0.0, "Finding reasons\u2026"), (0.8, "Ignoring reasons\u2026"), (1.5, "Almost there\u2026")],
            title="Update required", body="Motivation needs to restart to install updates. Estimated time: Monday.",
            buttons=("Later", "Much later"), after="Next attempt: Monday", music="lobby_time.mp3")

def motivation_loading(c=LOAD, name="coded_animation_motivation_loading"):
    bg, hb = base_bg(c["hook"], c.get("series", SERIES)); W = 1080
    x0, x1, by = 140, 940, hb + 420
    lab = layer(); d = ImageDraw.Draw(lab); f = font("sans_m", 52); d.text((x0, by - 100), c["label"], font=f, fill=BONE + (255,))
    t99, t_pop, t_click, t_reset = 2.0, 2.5, 5.9, 6.25
    fpct = font("sans_sb", 64); fst = font("sans", 36)
    # dialog
    dw, dh = 860, 520; dlg = Image.new("RGBA", (dw, dh), (0, 0, 0, 0)); d = ImageDraw.Draw(dlg)
    d.rounded_rectangle([0, 0, dw - 1, dh - 1], radius=28, fill=(30, 29, 27, 250), outline=(80, 77, 72, 255), width=2)
    d.text((40, 28), spaced("THE SYSTEM"), font=font("sans_sb", 22), fill=DIM + (255,))
    d.polygon([(40, 150), (76, 88), (112, 150)], fill=ACCENT + (255,)); d.text((70, 104), "!", font=font("sans_sb", 34), fill=BONE + (255,))
    d.text((140, 92), c["title"], font=font("sans_sb", 54), fill=BONE + (255,))
    draw_lines(d, bwrap(c["body"], font("sans", 38), dw - 120), font("sans", 38), 40, 200, (205, 200, 191, 255), 52, align="left")
    bw = (dw - 120) / 2; btn = []
    for i, s in enumerate(c["buttons"]):
        bx = 40 + i * (bw + 40); btn.append((bx, dh - 130, bx + bw, dh - 46))
        d.rounded_rectangle(btn[-1], radius=16, outline=BONE + (255,), width=2)
        fb = font("sans_m", 36); d.text((bx + (bw - fb.getlength(s)) / 2, dh - 112), s, font=fb, fill=BONE + (255,))
    dx, dy = (W - dw) // 2, by + 260
    after = layer(); ImageDraw.Draw(after).text((x0, by + 190), c["after"], font=fst, fill=ACCENT + (255,))
    tgt = (dx + btn[1][0] + bw * 0.55, dy + btn[1][1] + 44)
    hnd = handle_layer(y=SAFE["bottom"] + 20)

    def pct(t):
        if t < t99: return 0.99 * ease_out(t / t99)
        if t < t_reset: return 0.99
        return 0.99 * (1 - ease_in_out(prog(t, t_reset, 0.5)))
    def cursor(d, x, y):
        d.polygon([(x, y), (x, y + 46), (x + 12, y + 35), (x + 22, y + 56), (x + 30, y + 52), (x + 20, y + 32), (x + 36, y + 32)], fill=BONE + (255,), outline=INK + (255,))
    def frame(t):
        img = put(bg, lab); d = ImageDraw.Draw(img); p = pct(t)
        col = ACCENT if t >= t_reset else BONE
        d.rounded_rectangle([x0, by, x1, by + 56], radius=28, outline=BONE + (255,), width=3)
        if p > 0.01: d.rounded_rectangle([x0 + 8, by + 8, x0 + 8 + (x1 - x0 - 16) * p, by + 48], radius=20, fill=col + (255,))
        s = f"{int(round(p * 100))}%"; d.text((x1 - fpct.getlength(s), by + 80), s, font=fpct, fill=col + (255,))
        st = [s for t0, s in c["status"] if t >= t0][-1] if t < t_reset else ""
        if t99 <= t < t_reset: st = "Almost there" + "." * (1 + int(t * 3) % 3)
        d.text((x0, by + 96), st, font=fst, fill=DIM + (255,))
        if t >= t_reset: img = put(img, after, ease_out(prog(t, t_reset + 0.3, 0.4)))
        if t_pop <= t < t_click + 0.18:
            k = ease_out_back(prog(t, t_pop, 0.3)); s = 0.9 + 0.1 * k
            g = dlg if s >= 0.999 else dlg.resize((int(dw * s), int(dh * s)), Image.BICUBIC)
            if t >= t_click:   # pressed
                g = g.copy(); ImageDraw.Draw(g).rounded_rectangle([int(v * s) for v in btn[1]], radius=16, fill=ACCENT + (120,))
            o = ease_out(prog(t, t_pop, 0.2)) * (1 - prog(t, t_click + 0.05, 0.13))
            L = layer(); L.paste(g, (int(dx + (dw - g.width) / 2), int(dy + (dh - g.height) / 2)), g); img = put(img, L, o)
        if 4.3 <= t < t_click + 0.35:
            k = ease_in_out(prog(t, 4.6, 1.1)); sx, sy = 880, 1560
            L = layer(); cursor(ImageDraw.Draw(L), sx + (tgt[0] - sx) * k, sy + (tgt[1] - sy) * k); img = Image.alpha_composite(img, L)
        return put(img, hnd, 0.85).convert("RGB")

    seconds = 9.2; sil = tmp_mp4(); render(sil, seconds, frame)
    v1 = voice(c.get("voice1", "Update required."), SYSTEM_VOICE); v2 = voice(c.get("voice2", "Next attempt. Monday."), SYSTEM_VOICE)
    ticks = [(sfx("key", i), x, -15) for i, x in enumerate(np.cumsum(0.06 + 0.12 * np.linspace(0, 1, 14) ** 2)) if x < t99]
    a = mix(seconds, voices=[(v1, t_pop + 0.4), (v2, t_reset + 0.45)], music=c["music"], music_db=-20,
            duck=[(t_pop - .05, t_pop + 1.5, -9), (t_reset, seconds, -6)],
            cues=ticks + [(sfx("buzz"), t_pop, -16), (sfx("click"), t_click, -6), (repo_sfx("subdrop"), t_reset, -10)])
    return mux(sil, a, out_path("coded_animation", f"{name}.mp4")), t_pop

if __name__ == "__main__":
    p, tp = weekend_pie(); print(p, "punch at", tp, probe(p))
    p, tp = motivation_loading(); print(p, "punch at", tp, probe(p))
