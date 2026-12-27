"""Silly-Character Ep 7-9 v2 upgrade (27 Dec 2026).

Script rules baked in: open mid-pain (0-1.5s), end on a silent escalation (no explaining tag line),
coworker-DM test. Craft: 2s hook cut on a word gap, Kuleshov look -> object -> deadpan beat,
recurring signature (chipped coffee mug + tiny red status dot), room-tone bed ducked 4-7 dB around
SFX hits and dialogue pauses, master ~-14 LUFS / <= -1.4 dBTP. YT copies get kinetic ASS captions.
v1 originals are in /workspace/silly_eps/v1_backup/.

Usage: python upgrade_v2.py 7 8 9
"""
import sys, math, json, subprocess, os
sys.path.insert(0, "/workspace/silly_eps")
from episodes import *          # noqa: F401,F403  (engine + episode helpers)
from engine import *            # noqa: F401,F403
import engine

OUT = "/workspace/silly_eps"
RED = (214, 48, 48)

# ---------------------------------------------------------------- signature prop
def signature_mug(cv, x, y, s=1.0):
    """Chipped white coffee mug with a tiny red status dot. (x, y) = bottom centre."""
    w, h = 58 * s, 56 * s
    cv.rrect((x - w / 2, y - h, x + w / 2, y), 7 * s, fill=(250, 248, 242), outline=INK, w=6)
    cv.arc(x + w / 2, y - h / 2, 17 * s, 16 * s, -80, 80, INK, 6)
    # chip: small notch bitten out of the top rim
    cv.poly([(x - 8 * s, y - h - 1), (x - 1 * s, y - h + 9 * s), (x + 7 * s, y - h - 1)], fill=(226, 211, 186), outline=INK, w=3)
    # coffee line
    cv.line([(x - w / 2 + 7 * s, y - h + 14 * s), (x + w / 2 - 7 * s, y - h + 14 * s)], (120, 82, 52), 4 * s)
    # tiny red status dot
    cv.ell(x + w / 2 - 13 * s, y - 13 * s, 6 * s, 6 * s, fill=RED, outline=INK, w=2)

# ---------------------------------------------------------------- camera
def camera(im, zoom, fx, fy):
    """Punch-in on the 2x supersampled frame around focus (fx, fy in 1080x1920 units), clamped."""
    if zoom <= 1.001:
        return im
    iw, ih = im.size
    k = iw / W
    cw, ch = iw / zoom, ih / zoom
    x0 = min(max(fx * k - cw / 2, 0), iw - cw)
    y0 = min(max(fy * k - ch / 2, 0), ih - ch)
    return im.crop((int(round(x0)), int(round(y0)), int(round(x0 + cw)), int(round(y0 + ch)))).resize((iw, ih), Image.LANCZOS)

def shot_zoom(t, cuts, ramp=0.0):
    """cuts: list of (time, zoom, fx, fy). Hard cuts (ramp 0) so the cut lands on a word gap."""
    cur = cuts[0]
    for c in cuts:
        if t >= c[0]:
            cur = c
    return cur[1], cur[2], cur[3]

# ---------------------------------------------------------------- audio: bed + ducking
def room_bed(n, seed=7):
    r = np.random.default_rng(seed)
    x = r.standard_normal(n).astype(np.float32)
    # brown-ish office room tone: integrate and gently high-pass by subtracting a moving average
    b = np.cumsum(x)
    k = 2400
    ma = np.convolve(b, np.ones(k) / k, mode="same")
    b = b - ma
    # soft air-conditioning hum
    t = np.arange(n) / SR
    hum = 0.25 * np.sin(2 * np.pi * 110 * t) + 0.12 * np.sin(2 * np.pi * 220 * t)
    b = b / (np.std(b) + 1e-9) + hum
    return (b / (np.std(b) + 1e-9)).astype(np.float32)

def _smooth(g, attack=0.04, release=0.25):
    out = np.empty_like(g)
    a_att = math.exp(-1.0 / (attack * SR))
    a_rel = math.exp(-1.0 / (release * SR))
    y = g[0]
    for i in range(len(g)):
        a = a_att if g[i] < y else a_rel
        y = a * y + (1 - a) * g[i]
        out[i] = y
    return out

def activity(sig, thresh_db=-38.0, hop=480):
    n = len(sig)
    env = np.zeros(n, np.float32)
    for i in range(0, n, hop):
        seg_ = sig[i:i + hop]
        db = 20 * math.log10(float(np.sqrt(np.mean(seg_ ** 2))) + 1e-9)
        env[i:i + hop] = 1.0 if db > thresh_db else 0.0
    return env

def mix_with_ducking(vo, sfx, bed_below_db=24.0, duck_db=6.0):
    """Bed sits ~bed_below_db under the dialogue level, and ducks a further duck_db (4-7 dB)
    around SFX hits and during dialogue pauses, so one quiet sound is heard at a time."""
    n = len(vo)
    bed = room_bed(n)
    voiced = activity(vo, -36.0)
    sfx_on = activity(sfx, -40.0)
    # dialogue pauses: gaps between spoken lines (not the lead-in before the first word)
    first = int(np.argmax(voiced > 0)) if voiced.any() else 0
    pause = ((voiced < 0.5) & (np.arange(n) > first)).astype(np.float32)
    duck_zone = np.maximum(sfx_on, pause)
    # hold the duck a little past each SFX so the tail stays clear
    hold = int(0.18 * SR)
    dz = duck_zone.copy()
    idx = np.nonzero(duck_zone > 0)[0]
    for i in idx:
        dz[i:i + hold] = 1.0
    g = np.where(dz > 0.5, 10 ** (-duck_db / 20), 1.0).astype(np.float32)
    # also ease the bed down under dialogue itself by 3 dB so words stay clean
    g = g * np.where(voiced > 0.5, 10 ** (-3.0 / 20), 1.0).astype(np.float32)
    g = _smooth(g)
    vref = vo[np.abs(vo) > 1e-3]
    vrms = float(np.sqrt(np.mean(vref ** 2))) if len(vref) else 0.1
    bed = bed * (vrms * 10 ** (-bed_below_db / 20)) / (float(np.sqrt(np.mean(bed ** 2))) + 1e-9)
    return vo + sfx + bed * g, bed * g

def master(silent, wav, out):
    """Compress lightly, catch peaks, loudnorm to -14 LUFS / -1.6 dBTP. Sparse dialogue otherwise
    lands ~1.5 LU under target because the true-peak ceiling binds first."""
    af = ("acompressor=threshold=-28dB:ratio=6:attack=3:release=100:makeup=8,"
          "alimiter=limit=0.5:level=false,loudnorm=I=-14:TP=-1.6:LRA=7,alimiter=limit=0.84:level=false")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-i", wav, "-map", "0:v:0", "-map", "1:a:0",
                    "-c:v", "copy", "-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                    "-movflags", "+faststart", "-shortest", out], check=True)

# ---------------------------------------------------------------- episodes
class Ep7v2:
    """Make It Pop. Boss: 'Make it pop. But, you know, subtle.' Blob makes pop, then subtle.
    Boss: 'Love it. Now make it exactly like before.' Blob silently puts v1 back and stares."""
    name = "ep7_make_it_pop"; total = 12.4
    times = [0.6, 2.2, 4.6, 7.0, 9.2, 11.6]
    def __init__(self):
        m = Mix(self.total)
        m.voice("boss1", "ep7v2_boss1.wav", 0.10)
        m.voice("emp1", "ep7v2_emp1.wav", 2.35)
        m.voice("boss2", "ep7v2_boss2.wav", 6.55)
        self.C = dict(pop=3.95, subtle=5.15, same=9.05, stare=9.75)
        m.put(sparkle(0.4), self.C["pop"], 0.32)
        m.put(pop(0.12, 800, 300), self.C["subtle"], 0.32)
        m.put(whoosh(0.25), self.C["same"] - 0.2, 0.28)
        m.put(thud(), self.C["same"], 0.34)
        self.m = m
        self.BG = office_bg(); self.FG = desk_fg(laptop=False, mug=False)
    def caps(self):
        m = self.m; T = m.T
        return [
            ("boss", T["boss1"], m.end("boss1") + 0.25, "Make it pop.\nBut, you know, subtle."),
            ("blob", T["emp1"] - 0.05, m.end("emp1") + 0.25, "Pop. But subtle."),
            ("boss", T["boss2"] - 0.05, m.end("boss2") + 0.35, "Love it. Now make it\nexactly like before."),
        ]
    def scene(self, t):
        m = self.m; C = self.C
        im = self.BG.copy(); cv = Cv(im)
        bt = m.speaking("boss1", t) + m.speaking("boss2", t)
        draw_boss(cv, t, talk=bt, eyes="smug" if t > C["same"] else "normal")
        talk = m.speaking("emp1", t)
        # Kuleshov: blob looks at the slide while revising, then deadpan stare to camera at the end
        if t < m.T["emp1"]: eyes, mouth, look = "tired", "flat", (10, 0)
        elif t < C["same"]: eyes, mouth, look = "squint", "flat", (14, -4)
        elif t < C["stare"]: eyes, mouth, look = "wide", "flat", (16, -6)
        else: eyes, mouth, look = "dead", "flat", (0, 0)
        draw_blob(cv, t, eyes=eyes, mouth=mouth, talk=talk, look=look)
        mode, label = "plain", "v1"
        if C["pop"] <= t < C["subtle"]: mode, label = "pop", "v2: POP"
        elif C["subtle"] <= t < C["same"]: mode, label = "subtle", "v3: subtle"
        elif t >= C["same"]: mode, label = "plain", "v4: same as v1"
        deck_slide(cv, 600, 800, 230, 160, mode, label)
        im.paste(self.FG, (0, 0), self.FG)
        cv = Cv(im)
        signature_mug(cv, 530, 1090)
        return im
    def cuts(self):
        # wide -> tight on the slide/blob reaction at ~2.0s (gap between boss1 end ~1.6 and emp1 2.35)
        # back to wide for the boss reversal, then hold the payoff (blob deadpan) from 9.6, no cut during it
        return [(0.0, 1.0, 540, 960), (2.0, 1.32, 520, 860), (6.35, 1.0, 540, 960), (9.6, 1.28, 400, 900)]

class Ep8v2:
    """Reply-All Reminder. Opens mid-storm: pings, shaking laptop, badge already climbing 14 -> 31.
    Boss, over the pings: 'Reply-all and tell them to stop replying-all!' Blob: 'On it.'
    Replies pile up. Boss asks why. Silent ending: REPLY ALL bubble + counter ticks to 42."""
    name = "ep8_reply_all_reminder"; total = 13.2
    times = [0.2, 0.8, 1.5, 5.0, 7.4, 12.6]
    def __init__(self):
        m = Mix(self.total)
        m.voice("boss1", "ep8v3_boss1.wav", 0.75)
        m.voice("emp1", "ep8v2_emp1.wav", 3.55)
        m.voice("boss2", "ep8v2_boss2.wav", 7.75)
        self.C = dict(send=4.55, pings0=4.80, pings1=7.3, boss_mad=7.75, boss_reply=11.15, tick=11.55)
        # storm already in progress at t=0
        for k in range(9):
            m.put(ping_sfx(), 0.0 + 0.19 * k, 0.30)
        m.put(keys_clack(5), 3.65, 0.32)
        m.put(whoosh(0.25), self.C["send"], 0.42)
        for k in range(8):
            m.put(ping_sfx(), self.C["pings0"] + 0.34 * k, 0.26)
        m.put(boing(), 7.7, 0.22)
        m.put(keys_clack(3), 10.75, 0.28)
        m.put(whoosh(0.22), self.C["boss_reply"], 0.4)
        m.put(ping_sfx(), self.C["tick"], 0.34)
        self.m = m
        self.BG = office_bg(); self.FG = desk_fg(laptop=False, mug=False)
    def caps(self):
        m = self.m; T = m.T
        return [
            ("boss", T["boss1"], m.end("boss1") + 0.2, "Reply-all and tell them\nto stop replying-all!"),
            ("blob", T["emp1"] - 0.05, m.end("emp1") + 0.2, "On it."),
            ("boss", T["boss2"] - 0.05, m.end("boss2") + 0.25, "Why is everyone replying all\nto say stop replying all?"),
        ]
    def count(self, t):
        C = self.C
        if t < 1.5:
            n = 14 + (31 - 14) * (t / 1.5)
        elif t < C["pings0"]:
            n = 31 + (34 - 31) * ((t - 1.5) / (C["pings0"] - 1.5))
        elif t < C["pings1"]:
            n = 34 + (41 - 34) * ((t - C["pings0"]) / (C["pings1"] - C["pings0"]))
        else:
            n = 41
        if t >= C["tick"]:
            n = 42
        return int(n)
    def scene(self, t):
        m = self.m; C = self.C
        im = self.BG.copy(); cv = Cv(im)
        bt = m.speaking("boss1", t) + m.speaking("boss2", t)
        mad = t >= C["boss_mad"]
        storm = t < 2.8 or C["pings0"] <= t < C["pings1"]
        draw_boss(cv, t, talk=bt, eyes="wide" if (mad or t < 2.8) else "normal", mouth="flat" if mad else "smile")
        talk = m.speaking("emp1", t)
        if t < C["send"]: eyes, mouth, look = "wide", "o", (6, 8)
        elif t < C["boss_mad"]: eyes, mouth, look = "wide", "wavy", (-6, 8)
        elif t < C["boss_reply"]: eyes, mouth, look = "wide", "flat", (14, -2)
        else: eyes, mouth, look = "dead", "flat", (0, 0)
        draw_blob(cv, t + 0.4, eyes=eyes, mouth=mouth, talk=talk, look=look, sweat=(t < C["boss_reply"]))  # skip the t=0 blink so frame 1 is wide-eyed
        n = self.count(t)
        shake = 0.0
        if storm:
            shake = 7.0 * math.sin(t * 55.0)
        flash = 0.8 if (storm and int(t * 6) % 2 == 0) else 0
        laptop_screen_back(cv, 345 + shake, 1090, 230, 120, [120, 150, 90], flash=flash)
        # notification bubbles popping from frame 1
        u = 1.0 if t > 0.12 else back_out(seg(t, 0.0, 0.12))
        pop = 1.0 + 0.06 * math.sin(t * 28.0)
        bubble(cv, 430, 600, f"Re: please stop replying all ({n})", u * pop * 1.25, f=F_MED if "F_MED" in globals() else F_SMALL)
        if t < 3.2:
            for j, (bx, by, ph) in enumerate(((760, 560, 0.0), (820, 760, 0.35), (690, 470, 0.7))):
                age = (t + ph) % 0.55
                uu = back_out(min(1.0, age / 0.12)) * (1.0 if age < 0.42 else max(0.0, 1 - (age - 0.42) / 0.13))
                bubble(cv, bx, by, "Re: stop!", uu * 0.72, f=F_SMALL)
        cv.ell(500 + shake, 960, 46, 46, fill=(220, 60, 60), outline=INK, w=6)
        cv.text((500 + shake, 960), str(n), F_MED if "F_MED" in globals() else F_SMALL, (255, 255, 255))
        if t >= C["boss_reply"]:
            u2 = back_out(seg(t, C["boss_reply"], C["boss_reply"] + 0.25), 1.8)
            cv.rrect((770 - 105 * u2, 690 - 26 * u2, 770 + 105 * u2, 690 + 26 * u2), 12, fill=(255, 236, 170), outline=INK, w=4)
            if u2 > 0.6: cv.text((770, 690), "REPLY ALL", F_SIGN, INK)
        im.paste(self.FG, (0, 0), self.FG)
        cv = Cv(im)
        signature_mug(cv, 600, 1090)
        return im
    def cuts(self):
        return [(0.0, 1.0, 540, 960), (1.9, 1.22, 500, 880), (7.6, 1.0, 540, 960), (11.0, 1.12, 540, 900)]

class Ep9v2:
    """Morning Person. Opens at 6 a.m. with alarms going and the boss shouting.
    Blob reaches out, flips last night's 'Tomorrow: morning person' note face down, and goes back to sleep."""
    name = "ep9_morning_person"; total = 9.6
    times = [0.5, 2.1, 4.0, 6.2, 8.4, 10.8]
    def __init__(self):
        m = Mix(self.total)
        m.voice("boss1", "ep9v2_boss1.wav", 0.15)
        m.voice("boss2", "ep9v2_boss2.wav", 3.05)
        self.C = dict(boss_in=0.0, flip=5.05, asleep=6.2, snore=6.9)
        for k in range(5):
            m.put(alarm_beep(2), 0.0 + 0.42 * k, 0.14)
        m.put(boing(), 0.05, 0.25)
        m.put(pop(0.1, 500, 900), self.C["flip"], 0.3)
        m.put(snore(0.8), self.C["snore"], 0.5)
        self.m = m
        self.BG = bedroom_bg(); self.FG = bed_fg()
    def caps(self):
        m = self.m; T = m.T
        return [
            ("boss", T["boss1"], m.end("boss1") + 0.3, "It's tomorrow!\nSix a.m. run!"),
            ("boss", T["boss2"] - 0.05, m.end("boss2") + 0.3, "You set twelve alarms."),
        ]
    def scene(self, t):
        m = self.m; C = self.C
        im = self.BG.copy(); cv = Cv(im)
        cv.ell(330, 300, 44, 44, fill=(255, 222, 120))
        draw_clock(cv, 6, 0)
        cv.rrect((800, 425, 960, 470), 12, fill=(255, 252, 245), outline=INK, w=5)
        cv.text((880, 448), "6:00 AM", F_SMALL, INK)
        u = back_out(seg(t, 0.0, 0.35), 1.8)
        bx = lerp(1220, 770, u)
        bt = m.speaking("boss1", t) + m.speaking("boss2", t)
        draw_boss(cv, t, x=bx, talk=bt, hat="party", eyes="normal")
        if t < 1.9: eyes, mouth = "wide", "o"
        elif t < C["flip"]: eyes, mouth = "tired", "flat"
        elif t < C["asleep"]: eyes, mouth = "dead", "flat"
        else: eyes, mouth = "closed", "flat"
        look = (16, 8) if C["flip"] - 0.6 <= t < C["asleep"] else (0, 0)
        sink = 70 * ease_io(seg(t, C["asleep"], C["asleep"] + 0.7))
        draw_blob(cv, t, cx=400, base=1190 + sink, eyes=eyes, mouth=mouth, talk=0.0, scale=0.95, look=look)
        im.paste(self.FG, (0, 0), self.FG)
        cv = Cv(im)
        # alarm clocks on bedside table
        for k in range(4):
            ax = 905 + k * 38; ay = 975
            shake = 4 * math.sin(t * 40 + k) if t < C["asleep"] else 0
            cv.ell(ax + shake, ay, 22, 22, fill=(230, 80, 80), outline=INK, w=4)
            cv.line([(ax + shake, ay), (ax + shake, ay - 12)], INK, 3)
        cv.rrect((890, 905, 1050, 945), 10, fill=(255, 252, 245), outline=INK, w=4)
        cv.text((970, 925), "ALARMS x12", F_SMALL, INK)
        # last night's note on the blanket edge, flipped face down by the blob
        flip = ease_io(seg(t, C["flip"], C["flip"] + 0.45))
        nx, ny = 560, 1062
        if flip < 0.5:
            cv.rrect((nx - 100, ny - 40, nx + 100, ny + 40), 6, fill=(255, 244, 170), outline=INK, w=4)
            cv.text((nx, ny - 13), "Tomorrow:", F_SMALL, INK)
            cv.text((nx, ny + 17), "morning person", F_SMALL, INK)
        else:
            # the flip reveals an identical note underneath: postponing again
            cv.rrect((nx - 100, ny - 40, nx + 100, ny + 40), 6, fill=(255, 244, 170), outline=INK, w=4)
            cv.text((nx, ny - 13), "Tomorrow:", F_SMALL, INK)
            cv.text((nx, ny + 17), "morning person", F_SMALL, INK)
            cv.rrect((nx - 92, ny - 62, nx + 108, ny - 30), 6, fill=(250, 236, 150), outline=INK, w=4)
        # signature mug on the bedside table, left of the alarms
        signature_mug(cv, 845, 1000, 0.8)
        if t > C["asleep"] + 0.3:
            for k in range(3):
                yy = 960 - 30 * k - 20 * math.sin(t * 3 + k)
                cv.text((300 + k * 40, yy), "z", F_SIGN, (90, 100, 140))
        return im
    def cuts(self):
        # open wide on the 6am chaos, hook cut ~2.0s to blob in bed, wide for boss line 2, payoff tight on note + blob from 5.0
        return [(0.0, 1.0, 540, 960), (2.0, 1.18, 500, 900), (3.0, 1.0, 540, 960), (4.95, 1.15, 540, 930)]

EPS_V2 = {7: Ep7v2, 8: Ep8v2, 9: Ep9v2}

def frame_fn(ep, captions=True):
    caps = ep.caps()
    cuts = ep.cuts()
    def f(fi):
        t = fi / FPS
        im = ep.scene(t)                      # 2x supersampled
        z, fx, fy = shot_zoom(t, cuts)
        im = camera(im, z, fx, fy)
        cv = Cv(im)                           # captions drawn after the camera so they stay full size
        if captions:
            draw_captions(cv, t, caps)
        watermark(cv)
        return im.resize((W, H), Image.LANCZOS)
    return f

# ---------------- YouTube copies: kinetic ASS captions ----------------
def _ass_time(t):
    t = max(0.0, t); h = int(t // 3600); m = int(t % 3600 // 60); sec = t % 60
    return f"{h}:{m:02d}:{sec:05.2f}"

ASS_HEAD = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Kin,Baloo 2,92,&H00FFFFFF,&H0000D7FF,&H0033282B,&H80000000,-1,0,0,0,100,100,0,0,1,8,3,2,70,70,560,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
# PrimaryColour white = spoken/upcoming word colour after highlight? In ASS karaoke, SecondaryColour is the
# pre-highlight colour and PrimaryColour fills in as the word is sung. We want the active word highlighted,
# so Secondary = white (not yet highlighted) and Primary = warm yellow (highlighted).
ASS_HEAD = ASS_HEAD.replace("&H00FFFFFF,&H0000D7FF", "&H0000D7FF,&H00FFFFFF")

def write_ass(ep, path):
    lines = [ASS_HEAD]
    for sp, a, b, txt in ep.caps():
        words = txt.replace("\n", " ").split()
        if not words: continue
        # weight word time by length so longer words hold longer
        wts = [max(2, len(w)) for w in words]
        tot = sum(wts); span = max(0.3, (b - a) - 0.05)
        parts = []
        for w, wt in zip(words, wts):
            cs = int(round(span * wt / tot * 100))
            parts.append("{\\kf%d}%s" % (cs, w.replace("{", "").replace("}", "")))
        colour = "&H0040B0FF&" if sp == "boss" else "&H00F0C060&"
        tag = "{\\fad(60,60)\\1c" + colour + "}"
        lines.append(f"Dialogue: 0,{_ass_time(a)},{_ass_time(b)},Kin,,0,0,0,,{tag}" + " ".join(parts) + "\n")
    open(path, "w").write("".join(lines))

def build_yt(n):
    ep = EPS_V2[n]()
    d = f"{OUT}/{ep.name}"
    silent = f"{d}/silent_yt.mp4"
    render_video(frame_fn(ep, captions=False), ep.total, silent)
    ass = f"{d}/{ep.name}_yt.ass"
    write_ass(ep, ass)
    tmp = f"{d}/yt_subbed.mp4"
    fontsdir = "/usr/share/fonts/truetype/sand-box/google/Baloo 2"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", silent, "-vf",
                    f"ass={ass}:fontsdir={fontsdir}", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                    "-pix_fmt", "yuv420p", tmp], check=True)
    out = f"{d}/{ep.name}_yt.mp4"
    master(tmp, f"{d}/mix.wav", out)
    print(ep.name + "_yt", json.dumps(measure(out)))

def build(n):
    ep = EPS_V2[n]()
    d = f"{OUT}/{ep.name}"; os.makedirs(d, exist_ok=True)
    mix, bed = mix_with_ducking(ep.m.vo, ep.m.sfx)
    sf_write = __import__("soundfile").write
    sf_write(f"{d}/mix.wav", mix, SR)
    ff = frame_fn(ep)
    render_video(ff, ep.total, f"{d}/silent.mp4")
    master(f"{d}/silent.mp4", f"{d}/mix.wav", f"{d}/{ep.name}.mp4")
    contact_sheet(ff, ep.times, f"{d}/{ep.name}_contact.png")
    info = measure(f"{d}/{ep.name}.mp4")
    info["voices"] = {k: [round(v, 2), round(ep.m.D[k], 2)] for k, v in ep.m.T.items()}
    info["cuts"] = ep.cuts()
    print(ep.name, json.dumps(info))

if __name__ == "__main__":
    yt = "--yt" in sys.argv
    for a in sys.argv[1:]:
        if a == "--yt": continue
        (build_yt if yt else build)(int(a))
