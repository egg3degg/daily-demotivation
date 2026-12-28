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

EPISODES = {
    "godot_04_loading_life": (8.6, loading_life),
    "godot_05_five_min_snooze": (8.6, five_min_snooze),
}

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
