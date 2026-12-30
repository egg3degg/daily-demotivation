#!/usr/bin/env python3
"""Soft foley mix for godot_10_soft (Plinko willpower board), synced to the event log written by
the episode (-- --events=FILE): drop / peg / land / flick / end lines.
Peg hits -> soft wooden taps panned by peg x, drops -> soft ui drops, bucket landings -> soft
book-place / thunk, GYM rim teeter -> tiny clicks, flick -> cloth swish, end card -> soft close.
Gentle low-pass, no synth plinks. Mastered to about -14.5 LUFS, true peak <= -1.5 dBTP.
  python3 soft_mix_willpower.py events.txt out.wav [seconds]
"""
import os, subprocess, sys
import numpy as np

SR = 48000
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "soft_foley") + "/"


def load(name):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", F + name, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"],
                         capture_output=True, check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).copy()
    idx = np.argmax(np.abs(x) > 0.05 * np.abs(x).max())
    return x[max(0, idx - int(0.002 * SR)):] / (np.abs(x).max() + 1e-9)


def pitch(x, semis):
    r = 2 ** (semis / 12)
    n = int(len(x) / r)
    return np.interp(np.arange(n) * r, np.arange(len(x)), x).astype(np.float32)


def lowpass(x, a):
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc)
        y[i] = acc
    return y


def env_decay(x, sec):
    n = min(len(x), int(sec * SR))
    x = x[:n].copy()
    x *= np.linspace(1, 0, n) ** 1.5
    return x


ev = {}
for line in open(sys.argv[1]):
    p = line.split()
    if len(p) >= 3:
        ev.setdefault(p[0], []).append((float(p[1]), float(p[2])))

secs = float(sys.argv[3]) if len(sys.argv) > 3 else 10.0
N = int(round(secs * SR))
L = np.zeros(N + SR, np.float32)
R = np.zeros(N + SR, np.float32)


def put(x, t, g, pan=0.0):
    i = int(round(t * SR))
    if i >= len(L):
        return
    j = min(len(L), i + len(x))
    seg = x[: j - i] * g
    pan = float(np.clip(pan, -1, 1))
    L[i:j] += seg * np.sqrt(0.5 * (1 - pan)) * 1.4142 * 0.7071 * 1.4142
    R[i:j] += seg * np.sqrt(0.5 * (1 + pan)) * 1.4142 * 0.7071 * 1.4142


rng = np.random.default_rng(11)
wood = [env_decay(lowpass(load("wood_hit_01.ogg"), 0.32), 0.22), env_decay(lowpass(load("wood_hit_02.ogg"), 0.32), 0.22)]
drop = env_decay(lowpass(load("ui_drop_3.ogg"), 0.35), 0.25)
land = env_decay(lowpass(load("book-place.wav"), 0.30), 0.30)
thunk = env_decay(lowpass(load("organic_thunk_1.wav"), 0.25), 0.35)
click = env_decay(lowpass(load("mech_click_1.wav"), 0.30), 0.08)
swish = env_decay(lowpass(load("organic_swish.wav"), 0.30), 0.40)
close = env_decay(lowpass(load("ui_close_2.ogg"), 0.30), 0.30)

for k, (t, x) in enumerate(sorted(ev.get("peg", []))):
    put(pitch(wood[k % 2], rng.uniform(-1.5, 1.5)), t, 0.42, pan=x / 2.2 * 0.6)
for t, _ in ev.get("drop", []):
    put(drop, t, 0.20)
lands = sorted(ev.get("land", []))
for k, (t, _) in enumerate(lands):
    if abs(t - 8.70) < 0.02:
        put(thunk, t, 0.62, pan=0.35)
        put(land, t + 0.01, 0.40, pan=0.35)
    else:
        put(pitch(land, rng.uniform(-1, 2)), t, 0.36, pan=0.35)
# hero marble: lands on the GYM rim at 7.95, teeters, flicked at 8.38, drops into the bucket at 8.70
put(land, 7.95, 0.30, pan=-0.45)
put(click, 8.12, 0.16, pan=-0.45)
put(click, 8.28, 0.16, pan=-0.45)
for t, _ in ev.get("flick", []):
    put(swish, t, 0.30, pan=-0.3)
for t, _ in ev.get("end", []):
    put(close, t, 0.22)

rs = np.random.default_rng(9)
noise = lowpass(rs.standard_normal(N).astype(np.float32), 0.02)
noise /= np.abs(noise).max() + 1e-9
L[:N] += noise * 0.02
R[:N] += noise * 0.02
L = L[:N]
R = R[:N]
f = int(0.25 * SR)
L[-f:] *= np.linspace(1, 0, f)
R[-f:] *= np.linspace(1, 0, f)
st = np.stack([L, R], 1)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-af",
                "loudnorm=I=-14.5:TP=-2.0:LRA=11,volume=5.0dB,aresample=192000,alimiter=limit=0.78:attack=1:release=40:level=disabled,aresample=48000",
                "-ar", str(SR), sys.argv[2]], input=st.astype(np.float32).tobytes(), check=True)
print("peg", len(ev.get("peg", [])), "drop", len(ev.get("drop", [])), "land", len(lands))
