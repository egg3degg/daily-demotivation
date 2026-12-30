#!/usr/bin/env python3
"""Procedural foley / SFX builder for the DDD Godot 4.8 engine.

No music and no samples: synth SFX + room tone only, so nothing needs attribution.
Self-contained (numpy + soundfile + ffmpeg) so it runs the same on the box and on GitHub Actions.

  python3 tools/godot_engine/audio/build_audio.py <episode_id> <out.wav> [--duration SECONDS]

Output is mastered to -14 LUFS integrated with true peak <= -1.4 dBTP (target -1.6).
"""
from __future__ import annotations

import argparse, json, os, subprocess, sys
import numpy as np
import wave

def write_wav(path, x, sr=48000):
    """Write mono 16-bit PCM WAV with the stdlib (no soundfile dependency)."""
    x = np.clip(np.asarray(x, np.float32), -1.0, 1.0)
    pcm = (x * 32767.0).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())

SR = 48000
_rng = np.random.default_rng(44)

# ------------------------------------------------------------------ primitives
def env_ad(N, atk, dec):
    t = np.arange(N) / SR
    return np.minimum(1.0, t / max(atk, 1e-4)) * np.exp(-t / max(dec, 1e-4))

def tone(f0, f1, dur, atk=0.005, dec=0.1, harm=0.0):
    N = int(dur * SR); t = np.arange(N) / SR
    f = f0 + (f1 - f0) * (t / max(dur, 1e-4))
    ph = 2 * np.pi * np.cumsum(f) / SR
    return (np.sin(ph) + harm * np.sin(2 * ph)) * env_ad(N, atk, dec)

def noise(dur):
    return _rng.standard_normal(int(dur * SR))

def bandpass_sweep(x, f_start, f_end, bw=0.35):
    N = len(x); hop = 256; win = 1024; w = np.hanning(win)
    out = np.zeros(N + win)
    for i in range(0, max(1, N - win), hop):
        seg = x[i:i + win]
        if len(seg) < win:
            break
        S = np.fft.rfft(seg * w)
        fr = np.fft.rfftfreq(win, 1 / SR)
        c = f_start + (f_end - f_start) * (i / max(1, N))
        g = np.exp(-0.5 * (np.log(np.maximum(fr, 1) / c) / bw) ** 2)
        out[i:i + win] += np.fft.irfft(S * g) * w
    return out[:N]

def pop(dur=0.14, f0=320, f1=900):
    return tone(f0, f1, dur, 0.003, 0.045, 0.2)

def thud(dur=0.16):
    N = int(dur * SR)
    x = bandpass_sweep(noise(dur), 500, 180, 0.6) * env_ad(N, 0.002, 0.04)
    mx = np.max(np.abs(x)) or 1.0
    return (x / mx) * 0.6 + tone(140, 55, dur, 0.002, 0.045) * 0.7

def sparkle(dur=0.6):
    out = np.zeros(int(dur * SR))
    for j, f in enumerate([1568, 2093, 2637, 3136, 3520]):
        s = tone(f, f, 0.30, 0.003, 0.08)
        i = int(j * 0.06 * SR)
        out[i:i + len(s)] += s[:len(out) - i]
    return out

def whoosh(dur=0.28):
    N = int(dur * SR)
    x = bandpass_sweep(noise(dur), 400, 3000, 0.5)
    t = np.arange(N) / SR
    env = np.sin(np.pi * t / dur) ** 2
    return x / (np.max(np.abs(x)) or 1) * env

def clock_tick(dur=0.05):
    N = int(dur * SR)
    x = bandpass_sweep(noise(dur), 3000, 2000, 0.4) * env_ad(N, 0.001, 0.008)
    return x / (np.max(np.abs(x)) or 1) * 0.5

def snore(dur=1.1):
    N = int(dur * SR); t = np.arange(N) / SR
    f = 110 + 25 * np.sin(2 * np.pi * 0.9 * t)
    ph = 2 * np.pi * np.cumsum(f) / SR
    sig = np.sin(ph) + 0.4 * np.sin(2 * ph) + 0.2 * np.sin(3 * ph)
    env = np.sin(np.pi * t / dur) ** 1.5
    return sig * env * 0.35

def place(buf, a, t, g=1.0):
    i = int(round(t * SR)); a = np.asarray(a, np.float32) * g
    if i < 0:
        a = a[-i:]; i = 0
    a = a[:max(0, len(buf) - i)]
    if len(a) > 0:
        buf[i:i + len(a)] += a

def room_tone(N, level=0.012, hum=True, seed=7, dark=False):
    rng = np.random.default_rng(seed)
    t = np.arange(N) / SR
    r = bandpass_sweep(rng.standard_normal(N), 220 if dark else 300, 220 if dark else 300, 0.9)
    r = r / (np.std(r) + 1e-9) * level
    if hum:
        r = r + 0.0035 * np.sin(2 * np.pi * 100 * t) + 0.0018 * np.sin(2 * np.pi * 200 * t)
    return r.astype(np.float32)

def click(f=1800):
    out = np.zeros(int(0.05 * SR), np.float32)
    c = clock_tick(0.03); out[:len(c)] += c * 0.7
    tn = tone(f, f * 0.6, 0.04); out[:len(tn)] += tn * 0.5
    return out

def haptic():
    return tone(160, 90, 0.05, 0.001, 0.018).astype(np.float32) * 0.9

def alarm(dur, f=2100, rate=9.0, gain_start=0.4, gain_end=1.0):
    N = int(dur * SR); t = np.arange(N) / SR
    gate = (np.sin(2 * np.pi * rate * t) > 0).astype(np.float32)
    sig = np.sign(np.sin(2 * np.pi * f * t)) * 0.35 + np.sin(2 * np.pi * f * t) * 0.65
    g = gain_start + (gain_end - gain_start) * t / dur
    env = np.minimum(1, t / 0.004) * np.clip((dur - t) / 0.03, 0, 1)
    return (sig * gate * g * env * 0.5).astype(np.float32)

def bell_alarm(dur, f=2400, rate=14.0):
    """Twin-bell alarm clock: fast metallic trill."""
    N = int(dur * SR); t = np.arange(N) / SR
    gate = (np.sin(2 * np.pi * rate * t) > -0.2).astype(np.float32)
    sig = np.sin(2 * np.pi * f * t) * 0.6 + np.sin(2 * np.pi * f * 1.51 * t) * 0.25 + np.sin(2 * np.pi * f * 2.03 * t) * 0.12
    trem = 0.75 + 0.25 * np.sin(2 * np.pi * 31 * t)
    env = np.minimum(1, t / 0.003) * np.clip((dur - t) / 0.02, 0, 1)
    return (sig * gate * trem * env * 0.45).astype(np.float32)

def slap(dur=0.12):
    """Soft palm slap on a plastic snooze button."""
    N = int(dur * SR)
    x = bandpass_sweep(noise(dur), 1400, 500, 0.6) * env_ad(N, 0.001, 0.025)
    x = x / (np.max(np.abs(x)) or 1) * 0.6
    return (x + tone(220, 90, dur, 0.001, 0.03) * 0.6).astype(np.float32)

def buzz(dur=0.32):
    """Phone vibration motor on a wooden nightstand."""
    N = int(dur * SR); t = np.arange(N) / SR
    motor = np.sign(np.sin(2 * np.pi * 145 * t)) * 0.3 + np.sin(2 * np.pi * 290 * t) * 0.4
    rattle = bandpass_sweep(noise(dur), 900, 700, 0.5); rattle = rattle / (np.std(rattle) + 1e-9) * 0.25
    env = np.minimum(1, t / 0.01) * np.clip((dur - t) / 0.04, 0, 1)
    return ((motor + rattle) * env * 0.5).astype(np.float32)

def notif_ping():
    a = tone(1568, 1568, 0.18, 0.002, 0.06)
    b = tone(2093, 2093, 0.28, 0.002, 0.09)
    out = np.zeros(int(0.42 * SR), np.float32)
    out[:len(a)] += a
    i = int(0.09 * SR); out[i:i + len(b)] += b[:len(out) - i] * 0.8
    return out * 0.5

def fabric(dur=0.6):
    """Blanket rustle / pull."""
    N = int(dur * SR); t = np.arange(N) / SR
    x = bandpass_sweep(noise(dur), 2500, 1200, 0.7)
    env = np.sin(np.pi * t / dur) ** 1.5
    return (x / (np.max(np.abs(x)) or 1) * env * 0.6).astype(np.float32)

def pen_tick():
    return click(2600) * 0.8

def effort(dur=0.7):
    N = int(dur * SR); t = np.arange(N) / SR
    f = 140 + 30 * t / dur
    ph = 2 * np.pi * np.cumsum(f) / SR
    sig = np.sin(ph) + 0.4 * np.sin(2 * ph)
    env = np.sin(np.pi * t / dur) ** 1.3
    return (sig * env * 0.22).astype(np.float32)

def duck_bed(bed, windows):
    N = len(bed); t = np.arange(N) / SR
    duck_db = np.zeros(N)
    for t0, t1, db, ramp in windows:
        a = np.clip((t - (t0 - ramp)) / ramp, 0, 1)
        b = np.clip(((t1 + ramp) - t) / ramp, 0, 1)
        np.maximum(duck_db, db * np.minimum(a, b), out=duck_db)
    return bed * 10 ** (-duck_db / 20)

def measure(path):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    summ = r[r.rfind("Summary"):]
    I = tp = None
    for line in summ.splitlines():
        s = line.strip()
        if s.startswith("I:"): I = float(s.split()[1])
        if s.startswith("Peak:"): tp = float(s.split()[1])
    return I, tp

def master(raw, out, target_i=-14.0, tp=-1.6):
    p = subprocess.run(["ffmpeg", "-i", raw, "-af", f"loudnorm=I={target_i}:TP={tp}:LRA=11:print_format=json", "-f", "null", "-"],
                       capture_output=True, text=True).stderr
    st = json.loads(p[p.rfind("{"):p.rfind("}") + 1])
    ln = (f"loudnorm=I={target_i}:TP={tp}:LRA=11:measured_I={st['input_i']}:measured_TP={st['input_tp']}:measured_LRA={st['input_lra']}"
          f":measured_thresh={st['input_thresh']}:offset={st['target_offset']}:linear=true,alimiter=limit=0.80:level=false")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", raw, "-af", ln, "-ar", "48000", out], check=True)
    for _ in range(5):
        I, P = measure(out)
        if I is None:
            break
        if abs(I - target_i) < 0.3 and (P is None or P <= -1.4):
            break
        g = target_i - I
        if P is not None and P + g > -1.5:
            g = -1.5 - P
        tmp = out + ".tmp.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-af", f"volume={g:.2f}dB,alimiter=limit=0.80:level=false",
                        "-ar", "48000", tmp], check=True)
        os.replace(tmp, out)

# ------------------------------------------------------------------ episode mixes
def loading_life(TOTAL):
    """godot_04_loading_life: Sunday 11 PM motivation 100% vs Monday 8 AM alarm."""
    N = int(TOTAL * SR)
    bed = room_tone(N, 0.010, seed=11)
    sfx = np.zeros(N, np.float32)
    # bottom panel: alarm ringing from the first frame (opens mid-pain)
    place(sfx, bell_alarm(1.2), 0.0, 0.85)
    place(sfx, bell_alarm(0.4), 3.2, 0.8)
    # top panel: pen ticks as Sunday-me checks the Monday list
    for tt in [0.9, 1.9, 2.9]:
        place(sfx, pen_tick(), tt, 0.55)
    place(sfx, sparkle(0.6), 3.65, 0.22)            # proud victory pose
    # bottom: two sit-up attempts and flops
    place(sfx, effort(0.8), 1.3, 0.7)
    place(sfx, thud(0.18), 3.12, 0.6)
    place(sfx, effort(0.6), 3.7, 0.55)
    place(sfx, thud(0.18), 5.32, 0.6)
    # motivation bar drains, blanket pulled over the head
    place(sfx, tone(520, 180, 0.55, 0.01, 0.2), 5.42, 0.35)
    place(sfx, fabric(0.8), 5.6, 0.7)
    place(sfx, snore(1.0), 7.0, 0.35)
    bed = duck_bed(bed, [(0.0, 1.2, 6, 0.05), (5.5, 6.5, 4, 0.1)])
    t = np.arange(N) / SR
    fade_in = np.minimum(1, t / 0.01)
    fade_out = np.clip((TOTAL - t) / 0.35, 0, 1)
    return (bed + sfx) * fade_in * fade_out

def five_min_snooze(TOTAL):
    """godot_05_five_min_snooze: alarm blaring at 0.0s, snooze slaps, phone buzzes, blanket, final slap."""
    N = int(TOTAL * SR)
    bed = room_tone(N, 0.009, seed=5, dark=True)
    sfx = np.zeros(N, np.float32)
    SLAPS = [0.35, 1.25, 2.05, 2.80, 3.50, 7.55]
    # ringing windows follow the picture: silenced for 0.55s after each slap, and from 4.25s to 5.9s (blob awake)
    windows = [(0.0, SLAPS[0])]
    for i in range(len(SLAPS) - 1):
        windows.append((SLAPS[i] + 0.55, SLAPS[i + 1]))
    clipped = []
    for a, b in windows:
        if (a < 4.25 < b) or (a < 5.9 < b) or (a >= 4.25 and b <= 5.9):
            if a < 4.25:
                clipped.append((a, 4.25))
            if b > 5.9:
                clipped.append((5.9, b))
        else:
            clipped.append((a, b))
    for a, b in clipped:
        if b - a > 0.05:
            place(sfx, bell_alarm(b - a), a, 0.9)
    for s in SLAPS:
        place(sfx, slap(), s, 0.9)
        place(sfx, clock_tick(0.05), s + 0.08, 0.6)
    place(sfx, snore(0.5), 3.8, 0.3)
    # phone notifications
    for tn in [4.95, 5.55]:
        place(sfx, buzz(0.32), tn, 0.8)
        place(sfx, notif_ping(), tn + 0.02, 0.45)
    # blanket pulled over head
    place(sfx, fabric(0.8), 6.25, 0.75)
    bed = duck_bed(bed, [(0.0, 4.1, 6, 0.05), (6.2, 7.1, 4, 0.1)])
    t = np.arange(N) / SR
    fade_in = np.minimum(1, t / 0.005)
    fade_out = np.clip((TOTAL - t) / 0.35, 0, 1)
    return (bed + sfx) * fade_in * fade_out


def three_am_brain(TOTAL):
    """godot_06_3am_brain: dark room tone, 3:00 AM pop + clicker slides, fabric rustle, silent stare."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.011, hum=True, seed=61, dark=True)
    sfx = np.zeros(N, np.float32)
    # 0.0-0.6s soft sleepy breath + clock tick to 3:00
    place(sfx, snore(0.55), 0.05, 0.35)
    place(sfx, clock_tick(0.05), 0.65, 0.85)
    # 0.65s 3 AM Brain pops up with sparkle + whoosh
    place(sfx, pop(0.18, 280, 960), 0.65, 0.95)
    place(sfx, sparkle(0.55), 0.72, 0.55)
    # Slide 1 click at 0.95s + Milo jolt/fabric grab at 1.25s
    place(sfx, click(2100), 0.95, 0.95)
    place(sfx, notif_ping(), 0.98, 0.50)
    place(sfx, fabric(0.45), 1.25, 0.75)
    place(sfx, thud(0.14), 1.28, 0.55)
    # Slide 2 click at 3.75s + clock tick
    place(sfx, click(2200), 3.75, 0.95)
    place(sfx, whoosh(0.22), 3.77, 0.55)
    place(sfx, clock_tick(0.05), 3.82, 0.75)
    # Slide 3 click at 6.45s + clock tick -> silent escalation 7.2s-10.0s
    place(sfx, click(2300), 6.45, 0.95)
    place(sfx, notif_ping(), 6.48, 0.45)
    place(sfx, clock_tick(0.05), 6.52, 0.75)
    # Faint lonely clock ticks during silent stare
    for tt in [7.5, 8.5, 9.5]:
        place(sfx, clock_tick(0.04), tt, 0.25)
    bed = duck_bed(bed, [(0.65, 1.5, 4, 0.1), (3.7, 4.1, 3, 0.1), (6.4, 6.8, 3, 0.1)])
    t = np.arange(N) / SR
    fade_in = np.minimum(1, t / 0.008)
    fade_out = np.clip((TOTAL - t) / 0.35, 0, 1)
    return (bed + sfx) * fade_in * fade_out


def top_of_hour(TOTAL):
    """godot_07_top_of_hour: 2:59 tick -> 3:01 laptop slam -> rapid hour cuts -> lamp click off in bed."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.028, hum=True, seed=71, dark=False)
    sfx = np.zeros(N, np.float32)
    for tt in [0.25, 0.85, 1.45]:
        place(sfx, clock_tick(0.05), tt, 0.45)
    place(sfx, clock_tick(0.06), 1.65, 0.70)
    place(sfx, slap(0.11), 2.08, 0.55)
    place(sfx, thud(0.16), 2.09, 0.55)
    place(sfx, whoosh(0.22), 3.53, 0.65)
    place(sfx, clock_tick(0.05), 3.56, 0.60)
    place(sfx, haptic(), 3.95, 0.55)
    place(sfx, whoosh(0.22), 4.83, 0.65)
    place(sfx, clock_tick(0.05), 4.86, 0.60)
    place(sfx, thud(0.18), 5.05, 0.50)
    place(sfx, whoosh(0.22), 6.08, 0.65)
    place(sfx, clock_tick(0.05), 6.11, 0.60)
    place(sfx, click(1600), 7.10, 0.65)
    place(sfx, fabric(0.45), 7.15, 0.65)
    place(sfx, notif_ping(), 7.30, 0.55)
    bed = duck_bed(bed, [(1.9, 2.3, 4, 0.08), (7.05, 7.5, 5, 0.1)])
    mix = np.tanh((bed + sfx) * 1.4) / 1.4
    t = np.arange(N) / SR
    fade_in = np.minimum(1, t / 0.008)
    fade_out = np.clip((TOTAL - t) / 0.35, 0, 1)
    return mix * fade_in * fade_out


def sunday_monday(TOTAL):
    """godot_08_sunday_monday: 0.0s alarm blaring Monday pain -> 1.85s warm Sunday flashback -> 4.55s smash-cut back + silent coffee drag."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.015, hum=True, seed=81, dark=False)
    sfx = np.zeros(N, np.float32)
    # 0.0s-1.85s: open directly in Monday 8:42 AM pain (alarm + phone buzz)
    place(sfx, alarm(1.15, f=2050, rate=9.0, gain_start=0.55, gain_end=0.75), 0.0, 0.70)
    place(sfx, buzz(0.35), 0.25, 0.80)
    place(sfx, notif_ping(), 0.28, 0.45)
    # 1.85s-4.55s: warm flashback whoosh + proud Sunday ticks & sparkle
    place(sfx, whoosh(0.24), 1.82, 0.75)
    place(sfx, pop(0.14, 340, 820), 1.92, 0.65)
    place(sfx, pen_tick(), 2.35, 0.70)
    place(sfx, pen_tick(), 2.85, 0.70)
    place(sfx, sparkle(0.55), 3.25, 0.55)
    place(sfx, click(2000), 4.05, 0.80)
    # 4.55s: HARD SMASH CUT back to cold Monday 8:42 AM
    place(sfx, thud(0.24), 4.55, 0.95)
    place(sfx, slap(0.12), 4.56, 0.65)
    place(sfx, buzz(0.35), 4.75, 0.85)
    place(sfx, notif_ping(), 4.78, 0.50)
    # 6.80s: SNOOZED x10 buzz -> cold silence for limp iced coffee drag
    place(sfx, buzz(0.35), 6.80, 0.85)
    place(sfx, notif_ping(), 6.82, 0.50)
    bed = duck_bed(bed, [(0.0, 1.3, 5, 0.08), (4.50, 5.2, 6, 0.08), (6.75, 7.3, 5, 0.1)])
    t = np.arange(N) / SR
    fade_in = np.minimum(1, t / 0.008)
    fade_out = np.clip((TOTAL - t) / 0.35, 0, 1)
    return (bed + sfx) * fade_in * fade_out


def marimba_ping(freq=520.0, dur=0.14):
    """Crisp pitched marimba/pop ping for elastic bounces & Pachinko plinks."""
    N = int(dur * SR)
    t = np.arange(N) / SR
    body = np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * freq * 2.0 * t) * np.exp(-t * 28.0)
    click_atk = np.sin(2 * np.pi * (freq * 3.2) * t) * np.exp(-t * 110.0) * 0.45
    env = np.minimum(1.0, t / 0.0025) * np.exp(-t / (dur * 0.32))
    return ((body + click_atk) * env).astype(np.float32)

def shrink_boing(f0=780.0, f1=240.0, dur=0.24):
    """Comic downward slide-whistle / shrink boing."""
    N = int(dur * SR)
    t = np.arange(N) / SR
    f = f0 * (f1 / f0) ** (t / dur) + 35.0 * np.sin(2 * np.pi * 24.0 * t) * np.exp(-t * 10.0)
    ph = 2 * np.pi * np.cumsum(f) / SR
    x = np.sin(ph) + 0.25 * np.sin(2 * ph)
    env = np.minimum(1.0, t / 0.006) * np.exp(-t / (dur * 0.48))
    return (x * env).astype(np.float32)

def call_ring(dur=1.2):
    """Crisp corporate video-call chime for JOIN CALL NOW."""
    N = int(dur * SR)
    out = np.zeros(N, np.float32)
    notes = [(0.0, 587.33), (0.14, 739.99), (0.28, 880.0), (0.44, 1174.66)]
    for t0, f in notes:
        place(out, marimba_ping(f, 0.36), t0, 0.55)
    return out

def physics_todo(TOTAL):
    """godot_09_physics_todo: hypnotic marimba bounces synced to exact wall hits -> 7.85s neon burst."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.011, hum=True, seed=91, dark=True)
    sfx = np.zeros(N, np.float32)
    # Exact deterministic bounce times matching godot_09_physics_todo.gd
    bounce_times = [0.483,1.283,1.5,1.825,2.033,2.317,2.408,2.525,2.617,2.708,2.75,2.867,2.95,3.042,3.133,3.15,3.242,3.333,3.342,3.433,3.517,3.608,3.692,3.783,3.858,3.95,4.017,4.108,4.167,4.258,4.317,4.408,4.467,4.558,4.6,4.692,4.742,4.833,4.875,4.967,5,5.092,5.133,5.225,5.258,5.35,5.375,5.467,5.492,5.583,5.608,5.7,5.725,5.817,5.842,5.933,5.95,6.042,6.058,6.15,6.167,6.258,6.275,6.367,6.375,6.467,6.483,6.575,6.583,6.675,6.683,6.775,6.783,6.875,6.967,6.975,7.067,7.158,7.25,7.258,7.35,7.433,7.525,7.617,7.708,7.8]
    scale_hz = [330.0, 392.0, 440.0, 493.88, 587.33, 659.25, 783.99, 880.0, 987.77, 1174.66]
    for idx, bt in enumerate(bounce_times):
        if bt >= 7.84:
            continue
        prog = idx / max(1, len(bounce_times) - 1)
        f = scale_hz[idx % len(scale_hz)] * (1.0 + 0.22 * prog)
        g = 0.52 if idx < 12 else (0.34 if idx < 40 else 0.24)
        place(sfx, marimba_ping(f, 0.13), bt, g)
    # 7.85s: ring burst shatter + sub thud + scatter whoosh
    place(sfx, thud(0.28), 7.85, 0.95)
    place(sfx, whoosh(0.38), 7.85, 0.80)
    place(sfx, sparkle(0.55), 7.86, 0.45)
    # 8.05s..9.5s: silent visual escalation (no chime)
    bed = duck_bed(bed, [(7.80, 8.35, 6, 0.08)])
    mix = np.tanh((bed + sfx) * 1.25) / 1.25
    t = np.arange(N) / SR
    return mix * np.minimum(1, t / 0.008) * np.clip((TOTAL - t) / 0.35, 0, 1)

def physics_willpower(TOTAL):
    """godot_10_physics_willpower: crisp wooden/bell Plinko plinks synced to 12 marbles + GYM rim suspense."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.011, hum=False, seed=101, dark=False)
    sfx = np.zeros(N, np.float32)
    drops = [0.0, 0.26, 0.62, 1.46, 1.94, 2.42, 2.90, 3.38, 3.86, 4.34, 4.82]
    tease_flags = [False, True, False, True, False, True, False, True, False, True, False]
    row_hz = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    for i, d0 in enumerate(drops):
        cur = d0 + 0.24
        for r in range(6):
            place(sfx, marimba_ping(row_hz[r] * (0.98 + 0.01 * (i % 4)), 0.11), cur, 0.40)
            cur += 0.25
        if tease_flags[i]:
            place(sfx, marimba_ping(1244.5, 0.09), cur + 0.16, 0.48) # brass deflector ping!
            land_t = cur + 0.50
        else:
            land_t = cur + 0.34
        place(sfx, pop(0.11, 300 + i * 22, 680 + i * 28), land_t, 0.52)
    # Hero marble #12 (drop 5.95s, 6 peg hits @ 0.28s, lands on GYM rim 7.95s, teeters, drops into REELS 8.70s!)
    cur = 5.95 + 0.24
    for r in range(6):
        place(sfx, marimba_ping(row_hz[r], 0.13), cur, 0.52)
        cur += 0.28
    # 7.95s: lands on GYM rim -> tiny suspenseful wobble ticks
    place(sfx, click(1500), 7.95, 0.65)
    place(sfx, clock_tick(0.04), 8.12, 0.42)
    place(sfx, clock_tick(0.04), 8.28, 0.42)
    # 8.40s: tips off rim -> comical descending slide -> 8.70s magenta bucket plop!
    place(sfx, shrink_boing(680.0, 310.0, 0.26), 8.40, 0.55)
    place(sfx, pop(0.16, 360, 880), 8.70, 0.85)
    place(sfx, thud(0.14), 8.70, 0.55)
    bed = duck_bed(bed, [(7.95, 8.65, 5, 0.08)])
    mix = np.tanh((bed + sfx) * 1.25) / 1.25
    t = np.arange(N) / SR
    return mix * np.minimum(1, t / 0.008) * np.clip((TOTAL - t) / 0.35, 0, 1)

def world_snooze_tax(TOTAL):
    """godot_11_world_snooze_tax: alarm -> 5 rhythmic snooze slaps + downward shrink boings -> 8:15 AM desk cut + JOIN CALL chime + tiny sigh."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.012, hum=False, seed=111, dark=False)
    sfx = np.zeros(N, np.float32)
    # Beat 1: 7:00 AM alarm ringing -> slap at 1.45s -> shrink boing at 1.65s
    place(sfx, bell_alarm(1.15, f=2350, rate=13.0), 0.25, 0.72)
    place(sfx, slap(0.11), 1.45, 0.85)
    place(sfx, shrink_boing(760.0, 260.0, 0.26), 1.65, 0.78)
    # Beat 2: rapid montage snoozes #2..#5 (progressively higher tiny pitch!)
    snoozes = [(2.85, 840, 300), (3.85, 940, 340), (4.80, 1080, 390), (5.75, 1240, 450)]
    for st, f0, f1 in snoozes:
        place(sfx, bell_alarm(0.36, f=2400, rate=15.0), st - 0.50, 0.65)
        place(sfx, slap(0.10), st - 0.14, 0.82)
        place(sfx, shrink_boing(f0, f1, 0.22), st, 0.78)
    # Beat 3: 6.95s hard cut to 8:15 AM desk -> corporate video-call ring -> 9.1s tiny defeated sigh
    place(sfx, whoosh(0.24), 6.90, 0.80)
    place(sfx, thud(0.18), 6.95, 0.70)
    place(sfx, call_ring(1.2), 7.25, 0.78)
    place(sfx, call_ring(1.0), 8.20, 0.52)
    # Tiny defeated sigh at 9.1s
    place(sfx, tone(540.0, 310.0, 0.55, 0.06, 0.25), 9.10, 0.34)
    place(sfx, fabric(0.35), 9.12, 0.28)
    bed = duck_bed(bed, [(0.25, 1.5, 5, 0.08), (6.90, 7.25, 5, 0.08), (9.05, 9.8, 4, 0.1)])
    mix = np.tanh((bed + sfx) * 1.25) / 1.25
    t = np.arange(N) / SR
    return mix * np.minimum(1, t / 0.008) * np.clip((TOTAL - t) / 0.35, 0, 1)


def volt_charger(TOTAL):
    """godot_12_volt_charger: low-battery beeps + tiny scroll ticks -> half-hearted reach effort -> 1% drop -> 6.6s power-down -> DEAD SILENT 7.4..10.0s escalation."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.011, hum=True, seed=121, dark=True)
    sfx = np.zeros(N, np.float32)
    # 0.0-3.0s: soft low-battery warning pings + lazy phone scroll ticks + cozy fabric rustle
    for bt in [0.25, 1.45, 2.65]:
        place(sfx, tone(880.0, 620.0, 0.14, 0.008, 0.09), bt, 0.55)
    for st in [0.65, 1.05, 1.85, 2.25]:
        place(sfx, click(1550), st, 0.32)
    place(sfx, fabric(0.45), 0.35, 0.28)
    # 3.0-5.35s: strained reach effort -> "TOO FAR" pop -> arm drops heavily onto carpet -> 1% warning ping
    place(sfx, effort(0.85), 3.15, 0.58)
    place(sfx, pop(0.12, 340, 760), 4.20, 0.62)
    place(sfx, thud(0.18), 5.30, 0.78)
    place(sfx, fabric(0.32), 5.32, 0.38)
    place(sfx, tone(780.0, 520.0, 0.18, 0.006, 0.12), 5.38, 0.68)
    # 5.6-6.3s: stubbornly scrolls again
    for st in [5.70, 6.02, 6.32]:
        place(sfx, click(1600), st, 0.35)
    # 6.60s: classic descending power-down sweep -> 6.95s dark phone drops onto carpet -> 7.4..10.0s DEAD SILENCE!
    place(sfx, tone(620.0, 110.0, 0.52, 0.01, 0.42), 6.60, 0.88)
    place(sfx, thud(0.16), 6.95, 0.68)
    bed = duck_bed(bed, [(6.58, 7.20, 4, 0.08), (7.35, TOTAL, 1, 0.06)])
    mix = np.tanh((bed + sfx) * 1.25) / 1.25
    t = np.arange(N) / SR
    return mix * np.minimum(1, t / 0.008) * np.clip((TOTAL - t) / 0.35, 0, 1)

def pip_garbage_draft(TOTAL):
    """godot_13_pip_garbage_draft: overthinking swell + 3 red warning pops -> 5.0s angry slap -> rapid typing -> DONE.pdf chime -> 7.9s cut -> DEAD SILENT comparison."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.011, hum=True, seed=131, dark=True)
    sfx = np.zeros(N, np.float32)
    # 0.2-4.8s: rising tension hum + 3 crisp warning bubble pops
    place(sfx, tone(140.0, 340.0, 4.4, 0.35, 0.25, harm=0.25), 0.35, 0.34)
    for bt, f0 in [(1.10, 420), (2.25, 490), (3.40, 560)]:
        place(sfx, pop(0.13, f0, f0 * 1.9), bt, 0.72)
        place(sfx, buzz(0.16), bt + 0.03, 0.38)
    # 5.00s: angry slap on monolith + comic deflation whoosh!
    place(sfx, slap(0.12), 5.00, 0.92)
    place(sfx, thud(0.16), 5.02, 0.70)
    place(sfx, shrink_boing(820.0, 320.0, 0.24), 5.06, 0.65)
    # 5.30-7.30s: furious happy typing clicks + ascending marimba momentum!
    scale_hz = [523.25, 587.33, 659.25, 783.99, 880.0, 1046.5]
    idx = 0
    ct = 5.32
    while ct < 7.26:
        place(sfx, click(1900 + (idx % 5) * 140), ct, 0.52)
        if idx % 3 == 0:
            place(sfx, marimba_ping(scale_hz[(idx // 3) % len(scale_hz)], 0.11), ct, 0.36)
        ct += 0.075
        idx += 1
    # 7.35s: DONE.pdf stamp + crisp sparkle
    place(sfx, thud(0.14), 7.35, 0.72)
    place(sfx, notif_ping(), 7.36, 0.78)
    place(sfx, sparkle(0.40), 7.38, 0.42)
    # 7.90s: hard cut whoosh -> 8.15..10.5s DEAD SILENT split-stage comparison!
    place(sfx, whoosh(0.22), 7.88, 0.75)
    bed = duck_bed(bed, [(5.00, 5.25, 5, 0.08), (8.12, TOTAL, 1, 0.06)])
    mix = np.tanh((bed + sfx) * 1.25) / 1.25
    t = np.arange(N) / SR
    return mix * np.minimum(1, t / 0.008) * np.clip((TOTAL - t) / 0.35, 0, 1)

def kip_tomorrow_you(TOTAL):
    """godot_14_kip_tomorrow_you: remote clicks + muffled glass bangs -> cheerful thumbs-up ping -> betrayal PLAY + ceramic crack -> 7.5s hard cut -> DEAD SILENT 7:00 AM stare."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.011, hum=False, seed=141, dark=True)
    sfx = np.zeros(N, np.float32)
    # 0.85s: Present-Kip cheerfully taps NEXT EPISODE remote
    place(sfx, click(2100), 0.85, 0.78)
    place(sfx, marimba_ping(659.25, 0.16), 0.88, 0.58)
    # 1.25-3.85s: Tomorrow-Kip's muffled frantic bangs on the glass + NO bubble pop
    place(sfx, pop(0.12, 360, 740), 1.25, 0.58)
    for bt in [1.35, 1.72, 2.10, 2.48, 2.86, 3.24, 3.60]:
        place(sfx, thud(0.10), bt, 0.55)
        place(sfx, click(950), bt, 0.32)
    # 4.10s: Present-Kip cheerful thumbs-up "YOU GOT THIS!" chime
    place(sfx, marimba_ping(783.99, 0.18), 4.10, 0.65)
    place(sfx, marimba_ping(1046.5, 0.22), 4.24, 0.65)
    # 5.40s: Present-Kip taps PLAY again -> 5.55s sharp ceramic crack + slow slump slide
    place(sfx, click(2150), 5.40, 0.82)
    place(sfx, marimba_ping(587.33, 0.16), 5.44, 0.55)
    place(sfx, slap(0.08), 5.55, 0.88)
    place(sfx, click(3200), 5.56, 0.75)
    place(sfx, tone(420.0, 150.0, 0.75, 0.02, 0.60), 5.65, 0.42)
    # 7.50s: Hard cut whoosh to 7:00 AM -> 7.78..10.5s DEAD SILENT stare + silent flashing ALARM IN 19 MIN!
    place(sfx, whoosh(0.22), 7.46, 0.82)
    place(sfx, thud(0.16), 7.50, 0.68)
    bed = duck_bed(bed, [(7.46, 7.75, 4, 0.08), (7.78, TOTAL, 1, 0.06)])
    mix = np.tanh((bed + sfx) * 1.25) / 1.25
    t = np.arange(N) / SR
    return mix * np.minimum(1, t / 0.008) * np.clip((TOTAL - t) / 0.35, 0, 1)

EPISODES = {
    "godot_04_loading_life": (8.6, loading_life),
    "godot_05_five_min_snooze": (8.6, five_min_snooze),
    "godot_06_3am_brain": (10.0, three_am_brain),
    "godot_07_top_of_hour": (10.0, top_of_hour),
    "godot_08_sunday_monday": (9.8, sunday_monday),
    "godot_09_physics_todo": (9.5, physics_todo),
    "godot_10_physics_willpower": (10.0, physics_willpower),
    "godot_11_world_snooze_tax": (12.5, world_snooze_tax),
    "godot_12_volt_charger": (10.0, volt_charger),
    "godot_13_pip_garbage_draft": (10.5, pip_garbage_draft),
    "godot_14_kip_tomorrow_you": (10.5, kip_tomorrow_you),
}


def typing_burst(dur=0.9, rate=11.0):
    N = int(dur * SR)
    out = np.zeros(N, np.float32)
    t = 0.0
    while t < dur - 0.05:
        place(out, click(1500 + 400 * _rng.random()), t, 0.5 + 0.3 * _rng.random())
        t += (1.0 / rate) * (0.7 + 0.6 * _rng.random())
    return out


def got_a_sec(TOTAL):
    """godot_15_got_a_sec: 0.0s chat ping 'Got a sec?' -> 1.8s laptop opens -> boss typing 3.0-6.6s -> 6.65s ping 'nvm'."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.014, hum=True, seed=151, dark=False)
    sfx = np.zeros(N, np.float32)
    place(sfx, notif_ping(), 0.05, 0.85)
    place(sfx, buzz(0.30), 0.06, 0.55)
    place(sfx, fabric(0.5), 1.70, 0.45)
    place(sfx, thud(0.16), 2.35, 0.45)
    for t0 in (3.0, 4.1, 5.2):
        place(sfx, typing_burst(0.85), t0, 0.55)
    for t0 in (3.0, 4.2, 5.4):
        place(sfx, clock_tick(), t0, 0.6)
    place(sfx, notif_ping(), 6.65, 0.9)
    place(sfx, buzz(0.30), 6.66, 0.5)
    bed = duck_bed(bed, [(0.0, 0.6, 5, 0.08), (6.6, 7.2, 5, 0.08)])
    t = np.arange(N) / SR
    return (bed + sfx) * np.minimum(1, t / 0.008) * np.clip((TOTAL - t) / 0.35, 0, 1)



def quick_sync(TOTAL):
    """godot_16_quick_sync: 0.0s call join chime -> clock ticks as the call drags -> 6.45s notification for the follow-up."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.014, hum=True, seed=161, dark=False)
    sfx = np.zeros(N, np.float32)
    place(sfx, notif_ping(), 0.05, 0.8)
    place(sfx, pop(0.14, 420, 760), 0.25, 0.45)
    for t0 in (2.2, 3.6, 5.0):
        place(sfx, clock_tick(), t0, 0.7)
        place(sfx, pop(0.10, 300, 520), t0 + 0.08, 0.35)
    place(sfx, notif_ping(), 6.45, 0.9)
    place(sfx, buzz(0.30), 6.46, 0.45)
    place(sfx, fabric(0.7), 7.6, 0.4)
    bed = duck_bed(bed, [(0.0, 0.6, 5, 0.08), (6.4, 7.0, 5, 0.08)])
    t = np.arange(N) / SR
    return (bed + sfx) * np.minimum(1, t / 0.008) * np.clip((TOTAL - t) / 0.35, 0, 1)


def quick_call(TOTAL):
    """godot_17_quick_call: 0.0s call connected tone -> ticks as the call drags -> 6.65s message ping."""
    N = int(TOTAL * SR)
    bed = room_tone(N, level=0.014, hum=True, seed=171, dark=False)
    sfx = np.zeros(N, np.float32)
    place(sfx, pop(0.16, 520, 880), 0.04, 0.6)
    place(sfx, notif_ping(), 0.10, 0.6)
    for t0 in (1.8, 3.4, 5.0):
        place(sfx, clock_tick(), t0, 0.7)
    place(sfx, notif_ping(), 6.65, 0.9)
    place(sfx, buzz(0.30), 6.66, 0.45)
    bed = duck_bed(bed, [(0.0, 0.6, 5, 0.08), (6.6, 7.2, 5, 0.08)])
    t = np.arange(N) / SR
    return (bed + sfx) * np.minimum(1, t / 0.008) * np.clip((TOTAL - t) / 0.35, 0, 1)


EPISODES["godot_15_got_a_sec"] = (10.0, got_a_sec)
EPISODES["godot_16_quick_sync"] = (10.0, quick_sync)
EPISODES["godot_17_quick_call"] = (10.0, quick_call)

def build(episode, out, duration=None):
    if episode not in EPISODES:
        raise SystemExit(f"no audio recipe for episode {episode!r}; known: {', '.join(EPISODES)}")
    total, fn = EPISODES[episode]
    if duration:
        total = duration
    mix = fn(total).astype(np.float32)
    raw = out + ".raw.wav"
    write_wav(raw, mix, SR)
    master(raw, out)
    os.remove(raw)
    return total, measure(out)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("out")
    ap.add_argument("--duration", type=float, default=None)
    a = ap.parse_args()
    total, (I, P) = build(a.episode, a.out, a.duration)
    print(json.dumps({"episode": a.episode, "seconds": total, "lufs": I, "true_peak_dbtp": P}))
