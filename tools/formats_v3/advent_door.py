"""Advent Door Reel: opens a door of The Demotivational Advent Calendar in the exact page style.

Matches https://demotivation.shaolinpanda.com/advent/ (#141413 ink, #1C1C1A tiles, #B23A2A brick red,
#ECEAE4 bone white, DM Serif Display + Inter + Space Mono).
Frame 1 opens immediately moving on the calendar grid zooming into the active door, taps it open,
and reveals the full door card with Kokoro narrator voice + Kevin MacLeod music.
"""
from __future__ import annotations
import os
import numpy as np
from PIL import Image, ImageDraw
import common as C

W, H = C.REEL
BG = (20, 20, 19)
TILE = (28, 28, 26)
TILE_BORDER = (54, 54, 50)
ACTIVE_BG = (38, 25, 23)
LOCKED_TXT = (98, 95, 89)
BONE = (236, 234, 228)
ACCENT = (178, 58, 42)


def _draw_grid_scene(door_num: int, tap_p: float) -> Image.Image:
    """Draw the Advent Calendar grid matching demotivation.shaolinpanda.com/advent/."""
    img = Image.new("RGBA", C.REEL, BG + (255,))
    d = ImageDraw.Draw(img)

    # Header
    f_ey = C.font("mono", 22)
    f_h1 = C.font("serif", 74)
    f_h1i = C.font("serif_i", 74)
    f_sub = C.font("sans", 30)

    x0 = 96
    d.text((x0, 235), C.spaced("DAILY DOSE OF DEMOTIVATION PRESENTS"), font=f_ey, fill=C.DIM + (220,))
    d.text((x0, 280), "The Demotivational", font=f_h1, fill=BONE + (255,))
    d.text((x0, 358), "Advent Calendar.", font=f_h1i, fill=ACCENT + (255,))
    d.text((x0, 456), f"Today is {door_num} December. One door a day. None of them will help.",
           font=f_sub, fill=C.DIM + (235,))

    # 4x4 grid of doors around the active door (doors 13..24 so door 21 is dead-center!)
    start_door = 13 if door_num >= 13 else 1
    cols, rows = 4, 3
    gap = 20
    grid_w = W - 2 * x0
    tile_w = (grid_w - gap * (cols - 1)) // cols
    tile_h = 205
    gy0 = 540

    f_num = C.font("serif", 58)
    f_today = C.font("mono_b", 20)
    active_box = None

    for idx in range(cols * rows):
        num = start_door + idx
        r, c = divmod(idx, cols)
        tx = x0 + c * (tile_w + gap)
        ty = gy0 + r * (tile_h + gap)
        is_today = (num == door_num)
        is_locked = (num > door_num)

        fill = ACTIVE_BG if is_today else TILE
        outline = ACCENT if is_today else TILE_BORDER
        width = 3 if is_today else 2

        if is_today:
            active_box = (tx, ty, tx + tile_w, ty + tile_h)
            # Subtle press pulse when tapped
            if tap_p > 0:
                inset = int(6 * np.sin(tap_p * np.pi))
                tx += inset; ty += inset; tw = tile_w - 2 * inset; th = tile_h - 2 * inset
            else:
                tw, th = tile_w, tile_h
            d.rounded_rectangle([tx, ty, tx + tw, ty + th], radius=16, fill=fill + (255,),
                                outline=outline + (255,), width=width)
            d.text((tx + 18, ty + 14), "TODAY", font=f_today, fill=ACCENT + (255,))
            nw = f_num.getlength(str(num))
            d.text((tx + (tw - nw) / 2, ty + 68), str(num), font=f_num, fill=BONE + (255,))
            d.ellipse([tx + tw - 26, ty + th - 26, tx + tw - 14, ty + th - 14], fill=ACCENT + (255,))
        else:
            d.rounded_rectangle([tx, ty, tx + tile_w, ty + tile_h], radius=16, fill=fill + (255,),
                                outline=outline + (170 if is_locked else 255,), width=width)
            nw = f_num.getlength(str(num))
            d.text((tx + (tile_w - nw) / 2, ty + 68), str(num), font=f_num,
                   fill=(LOCKED_TXT if is_locked else BONE) + (255,))
            dot_col = LOCKED_TXT if is_locked else BONE
            d.ellipse([tx + tile_w - 26, ty + tile_h - 26, tx + tile_w - 14, ty + tile_h - 14],
                      fill=dot_col + (160 if is_locked else 220,))

    # Door 25 banner below
    y25 = gy0 + rows * (tile_h + gap) + 12
    d.rounded_rectangle([x0, y25, W - x0, y25 + 165], radius=18, fill=TILE + (255,),
                        outline=TILE_BORDER + (170,), width=2)
    d.text((x0 + 34, y25 + 22), "25", font=C.font("serif", 74), fill=LOCKED_TXT + (255,))
    d.text((x0 + 34, y25 + 112), C.spaced("THE FINAL DOOR"), font=C.font("mono", 22), fill=LOCKED_TXT + (220,))

    # Footer handle
    img = Image.alpha_composite(img, C.handle_layer(C.REEL, y=C.SAFE["bottom"] + 40, fill=C.DIM))
    return img, active_box


def build(cfg: dict, name: str) -> tuple[str, float]:
    door = int(cfg["door"])
    line = cfg["line"].strip()
    music = cfg.get("music") or "gymnopedie_no_1.mp3"

    # Voice narration
    spoken = f"Door {door}. {line}"
    v_arr = C.voice(spoken, voice_key="narrator")
    v_start = 1.35
    secs = max(7.2, min(8.6, round(v_start + C.dur(v_arr) + 1.5, 2)))
    punch_s = 1.45

    cues = [
        (C.sfx("click", seed=31), 0.72, -6.0),
        (C.sfx("swish", seed=32), 0.95, -9.0),
        (C.sfx("hit", seed=33), punch_s, -7.0),
    ]
    mono = C.mix(
        secs,
        voices=[(v_arr, v_start)],
        music=music,
        music_db=-19.0,
        cues=cues,
        voice_db=0.5,
        voice_duck_db=-6.5,
    )

    grid_base, active_box = _draw_grid_scene(door, 0.0)
    cx = (active_box[0] + active_box[2]) / 2 if active_box else W / 2
    cy = (active_box[1] + active_box[3]) / 2 if active_box else H / 2

    # Open card typography
    maxw = C.SAFE["right"] - C.SAFE["left"] - 20
    f_body = C.font("serif", 82 if len(line) < 70 else 70)
    body_lines = C.wrap(line, f_body, maxw)
    f_meta = C.font("mono_b", 28)
    f_top = C.font("mono", 26)
    vig = C.vignette(C.REEL, strength=0.45)
    handle = C.handle_layer(C.REEL, y=C.SAFE["bottom"] + 34, fill=C.DIM)

    def frame(t: float) -> Image.Image:
        # 0.0 -> 1.15s: Live zoom into Door N on the calendar grid (moving from frame 1!)
        # 0.70 -> 1.00s: Tap pulse on Door N
        # 0.95 -> 1.45s: Smooth door-open transition to full Door N card
        if t < 1.40:
            tap_p = C.prog(t, 0.70, 0.25)
            g_img = _draw_grid_scene(door, tap_p)[0] if tap_p > 0 and tap_p < 1 else grid_base
            zp = C.ease_in_out(C.prog(t, 0.0, 1.15))
            scale = 1.03 + 0.38 * zp   # starts at 1.03x so frame 1 is already moving
            nw, nh = int(W / scale), int(H / scale)
            fx = W / 2 + (cx - W / 2) * zp
            fy = H / 2 + (cy - H / 2) * zp
            x0 = int(C.clamp(fx - nw / 2, 0, W - nw))
            y0 = int(C.clamp(fy - nh / 2, 0, H - nh))
            base = g_img.crop((x0, y0, x0 + nw, y0 + nh)).resize(C.REEL, Image.LANCZOS)
        else:
            base = Image.new("RGBA", C.REEL, BG + (255,))

        # Open door card overlay (fades/scales in from 0.95 -> 1.40s, holds cleanly after)
        open_p = C.ease_out(C.prog(t, 0.95, 0.45))
        if open_p > 0.01:
            card = Image.new("RGBA", C.REEL, BG + (int(255 * open_p),))
            d = ImageDraw.Draw(card)
            # Top bar like door_open.png
            d.text((C.SAFE["left"], C.SAFE["top"] - 20), "← All doors",
                   font=C.font("sans_m", 30), fill=C.DIM + (int(230 * open_p),))
            cnt = f"{door} / 25"
            cw = f_top.getlength(cnt)
            d.text((C.SAFE["right"] - cw, C.SAFE["top"] - 16), cnt,
                   font=f_top, fill=C.DIM + (int(230 * open_p),))

            # Center block
            step = int(f_body.size * 1.22)
            total_h = 64 + len(body_lines) * step
            y0 = int(H * 0.46 - total_h / 2 + (1.0 - open_p) * 34)
            ey = C.spaced(f"DOOR {door} · {door} DECEMBER")
            d.text((C.SAFE["left"], y0), ey, font=f_meta, fill=ACCENT + (int(255 * open_p),))

            # Reveal lines smoothly after door opens
            for i, ln in enumerate(body_lines):
                lp = C.ease_out(C.prog(t, 1.15 + i * 0.10, 0.30))
                if lp <= 0.01:
                    continue
                d.text((C.SAFE["left"], y0 + 62 + i * step + int((1.0 - lp) * 16)),
                       ln, font=f_body, fill=BONE + (int(255 * lp),))

            # Quiet footer pill (matches calendar aesthetic, no link-beg)
            fp = C.ease_out(C.prog(t, 2.2, 0.45))
            if fp > 0.01:
                pill_txt = "The Demotivational Advent Calendar"
                pf = C.font("sans_m", 28)
                pw = pf.getlength(pill_txt)
                px0 = int((W - pw) / 2 - 36)
                px1 = int((W + pw) / 2 + 36)
                py0 = C.SAFE["bottom"] - 72
                py1 = C.SAFE["bottom"] - 10
                d.rounded_rectangle([px0, py0, px1, py1], radius=31,
                                    fill=ACTIVE_BG + (int(255 * fp),),
                                    outline=ACCENT + (int(220 * fp),), width=2)
                d.text(((W - pw) / 2, py0 + 14), pill_txt, font=pf, fill=BONE + (int(240 * fp),))

            card = Image.alpha_composite(card, handle)
            base = Image.alpha_composite(base, card)

        # Progress bar
        d_out = ImageDraw.Draw(base)
        safe_w = C.SAFE["right"] - C.SAFE["left"]
        bw = int(safe_w * C.clamp(t / secs))
        d_out.rectangle([C.SAFE["left"], C.SAFE["bottom"] + 96, C.SAFE["left"] + safe_w, C.SAFE["bottom"] + 100],
                        fill=(44, 43, 40, 255))
        if bw > 0:
            d_out.rectangle([C.SAFE["left"], C.SAFE["bottom"] + 96, C.SAFE["left"] + bw, C.SAFE["bottom"] + 100],
                            fill=ACCENT + (255,))

        return Image.alpha_composite(base, vig)

    os.makedirs(C.OUT, exist_ok=True)
    silent = os.path.join(C.OUT, f"{name}_silent.mp4")
    out = os.path.join(C.OUT, f"{name}.mp4")
    C.render(silent, secs, frame)
    C.mux(silent, mono, out, target=-14.0, max_tp=-2.0)
    return out, punch_s
