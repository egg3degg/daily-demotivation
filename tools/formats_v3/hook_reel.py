"""First-second A/B hook reels (~7s): moving, punch-first vertical reels for IG & YT.

Two hook styles (A/B test):
  style="A" (hook-A-punch):   Frame 1 opens immediately on a massive brick-red/bone punch word
                              with an instant scale-settle pop + felt hit SFX, then snaps into a
                              top accent header as the full deadpan line lands with voice + music.
  style="B" (hook-B-kinetic): Frame 1 opens immediately mid-motion on a kinetic word-by-word text
                              hit with horizontal slide + brick-red accent sweep + key/swish SFX,
                              then lands the deadpan punchline with voice + music.

Uses common.py visual system (INK, BONE, DIM, ACCENT, DM Serif Display, Inter, Space Mono) and
common.mux (loudness -14 LUFS, true peak <= -2.0 dBTP).
"""
from __future__ import annotations
import math, os
import numpy as np
from PIL import Image, ImageDraw
import common as C

W, H = C.REEL


def _grain_tiles(n=4):
    """Precompute a few subtle grain layers to cycle so every frame feels alive."""
    tiles = []
    for s in range(n):
        g = C.grain(C.REEL, amount=8, seed=100 + s)
        rgba = Image.new("RGBA", C.REEL, (0, 0, 0, 0))
        a = np.asarray(g, np.uint8)
        # Subtle warm-white / dark-ink speckle at very low alpha
        arr = np.zeros((H, W, 4), np.uint8)
        arr[..., :3] = a[..., None]
        arr[..., 3] = 16
        tiles.append(Image.fromarray(arr, "RGBA"))
    return tiles


def _fit_serif(text: str, maxw: int, start_px: int = 86, min_px: int = 52):
    for px in range(start_px, min_px - 2, -4):
        f = C.font("serif", px)
        lines = C.wrap(text, f, maxw)
        if len(lines) <= 4 and all(f.getlength(l) <= maxw for l in lines):
            return f, lines, px
    f = C.font("serif", min_px)
    return f, C.wrap(text, f, maxw), min_px


def _fit_word(word: str, maxw: int, start_px: int = 164, min_px: int = 84):
    for px in range(start_px, min_px - 2, -6):
        f = C.font("serif", px)
        if f.getlength(word) <= maxw:
            return f, px
    return C.font("serif", min_px), min_px


def _draw_centered_lines(d: ImageDraw.ImageDraw, lines: list[str], f, y_top: int,
                         leading: float, fill: tuple, x_offset: float = 0.0):
    y = y_top
    step = int(f.size * leading)
    for ln in lines:
        w = f.getlength(ln)
        d.text(((W - w) / 2 + x_offset, y), ln, font=f, fill=fill)
        y += step
    return y


def build(cfg: dict, name: str, style: str = "A") -> tuple[str, float]:
    """Render a ~7s hook reel.
    cfg keys:
      punch_word: str (e.g. "PLANS.")
      setup: str      (first sentence / setup)
      punch: str      (punchline; may be empty if single-sentence line)
      full_text: str  (complete line for narration)
      music: str      (filename in music/)
      voice_mode: str ("voice" | "music_only", default "voice")
      series: str     (optional small top label)
    Returns (mp4_path, punch_s).
    """
    style = style.upper()
    punch_word = (cfg.get("punch_word") or "").strip()
    setup = (cfg.get("setup") or "").strip()
    punch = (cfg.get("punch") or "").strip()
    full_text = (cfg.get("full_text") or f"{setup} {punch}".strip()).strip()
    music = cfg.get("music") or "gymnopedie_no_1.mp3"
    voice_mode = cfg.get("voice_mode", "voice")
    series = (cfg.get("series") or "").strip()

    # Synthesize narrator voice if voice_mode != music_only
    voices = []
    if voice_mode != "music_only":
        v_arr = C.voice(full_text, voice_key="narrator")
        v_dur = C.dur(v_arr)
        v_start = 0.85 if style == "A" else 0.55
        voices.append((v_arr, v_start))
        secs = max(6.8, min(7.8, round(v_start + v_dur + 1.45, 2)))
    else:
        secs = 7.0

    punch_s = 1.05 if style == "A" else 2.25

    # Audio cues
    cues = []
    if style == "A":
        cues.append((C.sfx("hit", seed=11), 0.02, -5.0))
        cues.append((C.sfx("swish", seed=12), 0.88, -11.0))
        if punch:
            cues.append((C.sfx("hit", seed=13), min(secs - 1.6, 3.05), -8.0))
    else:
        cues.append((C.sfx("swish", seed=21), 0.01, -9.0))
        cues.append((C.sfx("key", seed=22), 0.35, -10.0))
        cues.append((C.sfx("key", seed=23), 0.70, -10.0))
        cues.append((C.sfx("hit", seed=24), punch_s, -5.0))

    mono = C.mix(
        secs,
        voices=voices,
        music=music,
        music_db=-16.0 if voice_mode == "music_only" else -19.5,
        cues=cues,
        voice_db=0.5,
        voice_duck_db=-6.5,
    )

    # Visual precomputes
    safe_w = C.SAFE["right"] - C.SAFE["left"]
    max_text_w = safe_w - 20
    vig = C.vignette(C.REEL, strength=0.45)
    handle = C.handle_layer(C.REEL, y=C.SAFE["bottom"] + 34, fill=C.DIM)
    grains = _grain_tiles(4)
    f_pw, pw_px = _fit_word(punch_word.upper() if punch_word else "WAIT.", max_text_w, start_px=152, min_px=76)
    f_pw_small = C.font("mono_b", 34)
    f_setup, setup_lines, _ = _fit_serif(setup or full_text, max_text_w, start_px=82, min_px=54)
    f_punch, punch_lines, _ = _fit_serif(punch, max_text_w, start_px=84, min_px=56) if punch else (None, [], 0)
    f_tag = C.font("mono", 24)

    # Pre-split kinetic words for style B
    b_words = (setup or full_text).split()
    # Group into 3-4 punchy chunks so frame 1 is immediately readable and moving
    n_chunks = min(4, max(2, len(b_words)))
    chunk_sz = max(1, math.ceil(len(b_words) / n_chunks))
    b_chunks = [" ".join(b_words[i:i + chunk_sz]) for i in range(0, len(b_words), chunk_sz)]
    f_b = C.font("serif", 78 if len(setup or full_text) < 55 else 66)

    def frame_a(t: float) -> Image.Image:
        base = Image.new("RGBA", C.REEL, C.INK + (255,))
        d = ImageDraw.Draw(base)

        # Subtle moving horizontal accent rule at top & bottom progress bar
        prog_all = C.clamp(t / secs)
        bar_w = int(safe_w * prog_all)
        d.rectangle([C.SAFE["left"], C.SAFE["bottom"] + 96, C.SAFE["left"] + safe_w, C.SAFE["bottom"] + 100],
                    fill=(44, 43, 40, 255))
        if bar_w > 0:
            d.rectangle([C.SAFE["left"], C.SAFE["bottom"] + 96, C.SAFE["left"] + bar_w, C.SAFE["bottom"] + 100],
                        fill=C.ACCENT + (255,))

        # Phase 1 (0.00 -> 0.90s): Massive punch word ALREADY VISIBLE at t=0.0s with scale/settle pop
        # Phase 2 (0.90 -> 1.35s): Punch word snaps up into brick-red mono eyebrow + red rule expands
        move_p = C.ease_in_out(C.prog(t, 0.85, 0.45))

        if move_p < 0.99:
            # Frame 1 punch word — starts at 1.08x and settles to 1.0x immediately (never blank!)
            settle = 1.0 + 0.08 * (1.0 - C.ease_out(C.prog(t, 0.0, 0.22)))
            cur_px = max(36, int(round((pw_px * (1.0 - move_p) + 42 * move_p) * settle)))
            f_cur = C.font("serif", cur_px)
            pw_txt = punch_word.upper()
            tw = f_cur.getlength(pw_txt)
            y_start = H * 0.44 - cur_px * 0.55
            y_end = C.SAFE["top"] + 130
            y_cur = y_start + (y_end - y_start) * move_p
            alpha = int(255 * (1.0 - 0.85 * move_p))
            # Brick-red accent flash bar behind punch word on frame 1
            flash = 1.0 - C.prog(t, 0.0, 0.85)
            if flash > 0.02:
                pad_x, pad_y = 36, 18
                bx0 = int((W - tw) / 2 - pad_x)
                bx1 = int((W + tw) / 2 + pad_x)
                by0 = int(y_cur - pad_y + 10)
                by1 = int(y_cur + cur_px + pad_y)
                d.rounded_rectangle([bx0, by0, bx1, by1], radius=10,
                                    fill=C.ACCENT + (int(235 * flash),))
            d.text(((W - tw) / 2, y_cur), pw_txt, font=f_cur, fill=C.BONE + (alpha,))

        # Eyebrow header + red rule once settled
        if t >= 0.95:
            ey_p = C.ease_out(C.prog(t, 0.95, 0.30))
            ey_txt = C.spaced(punch_word.upper())
            ew = f_pw_small.getlength(ey_txt)
            d.text(((W - ew) / 2, C.SAFE["top"] + 120), ey_txt, font=f_pw_small,
                   fill=C.ACCENT + (int(255 * ey_p),))
            rw = int(120 * ey_p)
            d.rectangle([(W - rw) // 2, C.SAFE["top"] + 178, (W + rw) // 2, C.SAFE["top"] + 183],
                        fill=C.ACCENT + (int(255 * ey_p),))

        # Full deadpan setup & punch
        if t >= 1.05:
            sp = C.ease_out(C.prog(t, 1.05, 0.38))
            dy = (1.0 - sp) * 28
            total_h = len(setup_lines) * int(f_setup.size * 1.24) + (len(punch_lines) * int(f_punch.size * 1.24) + 56 if punch_lines else 0)
            y0 = int(H * 0.48 - total_h / 2 + 40)
            y_after = _draw_centered_lines(d, setup_lines, f_setup, int(y0 + dy), 1.24,
                                           C.BONE + (int(255 * sp),))
            if punch_lines and t >= 2.85:
                pp = C.ease_out(C.prog(t, 2.85, 0.32))
                pdy = (1.0 - pp) * 22
                # Subtle brick-red left/center accent dot before punchline
                _draw_centered_lines(d, punch_lines, f_punch, int(y_after + 44 + pdy), 1.24,
                                     C.BONE + (int(255 * pp),))
                # Brick-red underline under final line of punch
                last_w = f_punch.getlength(punch_lines[-1])
                uw = int(last_w * C.ease_out(C.prog(t, 3.05, 0.35)))
                uy = int(y_after + 44 + len(punch_lines) * int(f_punch.size * 1.24) + 8)
                d.rectangle([(W - uw) // 2, uy, (W + uw) // 2, uy + 5], fill=C.ACCENT + (255,))

        base = Image.alpha_composite(base, handle)
        base = Image.alpha_composite(base, vig)
        base = Image.alpha_composite(base, grains[int(t * 12) % len(grains)])
        return base

    def frame_b(t: float) -> Image.Image:
        base = Image.new("RGBA", C.REEL, C.INK + (255,))
        d = ImageDraw.Draw(base)

        # Progress bar
        prog_all = C.clamp(t / secs)
        bar_w = int(safe_w * prog_all)
        d.rectangle([C.SAFE["left"], C.SAFE["bottom"] + 96, C.SAFE["left"] + safe_w, C.SAFE["bottom"] + 100],
                    fill=(44, 43, 40, 255))
        if bar_w > 0:
            d.rectangle([C.SAFE["left"], C.SAFE["bottom"] + 96, C.SAFE["left"] + bar_w, C.SAFE["bottom"] + 100],
                        fill=C.ACCENT + (255,))

        # Small moving red accent bar sweeping across at t=0.0s (visible from frame 1!)
        sweep_p = C.ease_out(C.prog(t, 0.0, 0.45))
        sw_w = int(160 * (0.25 + 0.75 * sweep_p))
        d.rectangle([C.SAFE["left"], C.SAFE["top"] + 110, C.SAFE["left"] + sw_w, C.SAFE["top"] + 117],
                    fill=C.ACCENT + (255,))
        if series:
            d.text((C.SAFE["left"], C.SAFE["top"] + 62), C.spaced(series.upper()), font=f_tag, fill=C.DIM + (230,))

        # Kinetic chunks: chunk 0 is ALREADY sliding in at t=0.0s (frame 1 never static/blank!)
        step_y = int(f_b.size * 1.24)
        total_h = len(b_chunks) * step_y + (len(punch_lines) * int(f_punch.size * 1.26) + 70 if punch_lines else 0)
        y_start = int(H * 0.46 - total_h / 2)

        for idx, ch in enumerate(b_chunks):
            # Chunk 0 starts at t=-0.08 so frame 1 (t=0) is already 35% into its kinetic slide!
            t0 = -0.08 if idx == 0 else 0.24 * idx
            cp = C.ease_out(C.prog(t, t0, 0.26))
            if cp <= 0.01:
                continue
            dx = (1.0 - cp) * (-110 if idx % 2 == 0 else 110)
            y = y_start + idx * step_y
            d.text((C.SAFE["left"] + dx, y), ch, font=f_b, fill=C.BONE + (int(255 * cp),))

        # Punchline hit with brick-red vertical accent bar
        if punch_lines and t >= punch_s:
            pp = C.ease_out(C.prog(t, punch_s, 0.26))
            py0 = y_start + len(b_chunks) * step_y + 56
            p_step = int(f_punch.size * 1.24)
            bar_h = int(len(punch_lines) * p_step * pp)
            d.rectangle([C.SAFE["left"], py0 + 6, C.SAFE["left"] + 8, py0 + 6 + bar_h],
                        fill=C.ACCENT + (255,))
            dx = (1.0 - pp) * 60
            for j, ln in enumerate(punch_lines):
                d.text((C.SAFE["left"] + 30 + dx, py0 + j * p_step), ln,
                       font=f_punch, fill=C.BONE + (int(255 * pp),))

        base = Image.alpha_composite(base, handle)
        base = Image.alpha_composite(base, vig)
        base = Image.alpha_composite(base, grains[int(t * 12) % len(grains)])
        return base

    os.makedirs(C.OUT, exist_ok=True)
    silent = os.path.join(C.OUT, f"{name}_silent.mp4")
    out = os.path.join(C.OUT, f"{name}.mp4")
    C.render(silent, secs, frame_a if style == "A" else frame_b)
    C.mux(silent, mono, out, target=-14.0, max_tp=-2.0)
    return out, punch_s
