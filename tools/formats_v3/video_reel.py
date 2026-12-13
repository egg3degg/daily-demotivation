"""Format 1, video_reel: a moody real stock clip behind a two-beat line.
Setup on screen at 0 s, punch as its own beat at ~2.2 s with a soft hit and a music duck; slow push-in + muted grade; deadpan voice."""
import subprocess, numpy as np
from PIL import Image, ImageDraw
from common import *

LINE = dict(hook="POV: you blinked and it's Sunday night.", setup="Time flies.", punch="Mostly when you had plans for it.", clip="clock", music="gymnopedie_no_1.mp3")
SECONDS = 9.2

def clip_frames(path, seconds, slow=1.15, size=(1188, 2112)):
    """decode, slow down, crop to 9:16 and over-scale for the push-in"""
    w, h = size
    vf = f"setpts={slow}*PTS,fps={FPS},crop=ih*9/16:ih,scale={w}:{h}:flags=lanczos,unsharp=5:5:0.4"
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-vf", vf, "-t", str(seconds + 0.2), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    n = len(raw) // (w * h * 3); return [raw[i * w * h * 3:(i + 1) * w * h * 3] for i in range(n)], size

def build(line=LINE, name="video_reel"):
    A = assets([line["clip"]]); frames, (cw, ch) = clip_frames(A[line["clip"]], SECONDS)
    setup_v = voice(line["setup"], SYSTEM_VOICE); punch_v = voice(line["punch"], SYSTEM_VOICE)
    t_setup_v = 0.25; t_punch = max(2.1, t_setup_v + dur(setup_v) + 0.55)
    vig, gn = vignette(REEL, 0.7), grain_arr(REEL, 7)
    sc = scrim(REEL, 640, 1180, 0.62)
    L1 = layer(); d = ImageDraw.Draw(L1); f1 = font("serif", 128)
    y = draw_lines(d, bwrap(line["setup"], f1, 880), f1, 540, 690, BONE + (255,), 140)
    L2 = layer(); d = ImageDraw.Draw(L2); f2 = font("sans_m", 60)
    draw_lines(d, bwrap(line["punch"], f2, 860), f2, 540, y + 50, BONE + (255,), 78)
    rule = layer(); ImageDraw.Draw(rule).rectangle([500, y + 14, 580, y + 18], fill=ACCENT + (255,))
    hk, hb = hook_layer(line["hook"]); tag = series_layer("Daily Dose of Demotivation", hb + 26, fill=BONE)
    hnd = handle_layer()

    def frame(t):
        i = min(len(frames) - 1, int(t * FPS))
        src = Image.frombytes("RGB", (cw, ch), frames[i])
        z = 1.0 + 0.075 * ease_in_out(t / SECONDS)                 # slow push-in
        ww, hh = 1080 * 1.1 / z, 1920 * 1.1 / z
        x0, y0 = (cw - ww) / 2, (ch - hh) * (0.5 - 0.15 * t / SECONDS)
        img = grade(src.resize(REEL, Image.BICUBIC, box=(x0, y0, x0 + ww, y0 + hh)), sat=0.45, bright=0.72, warm=0.05).convert("RGBA")
        img = Image.alpha_composite(img, vig)
        img = Image.alpha_composite(img, sc)
        img = put(img, hk); img = put(img, tag, 0.8)
        img = put(img, L1)   # setup on frame one
        o2 = ease_out(prog(t, t_punch, 0.3)); img = put(img, rule, o2); img = put(img, L2, o2, dy=(1 - o2) * 18)
        img = put(img, hnd, ease_out(prog(t, t_punch + 1.2, 0.6)))
        return add_grain(img, gn)

    sil = tmp_mp4(); render(sil, SECONDS, frame)
    a = mix(SECONDS, voices=[(setup_v, t_setup_v), (punch_v, t_punch + 0.12)], music=line["music"], music_db=-17,
            duck=[(t_punch - 0.05, t_punch + 1.6, -11)], cues=[(sfx("hit"), t_punch - 0.02, -4), (repo_sfx("tick"), 0.0, -22)])
    return mux(sil, a, out_path(name, f"{name}.mp4")), t_punch

if __name__ == "__main__":
    p, tp = build(); print(p, "punch at", round(tp, 2), probe(p))
