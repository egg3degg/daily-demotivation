#!/usr/bin/env python3
"""Synthesize the channel's SFX set from scratch with numpy (no samples, no third-party audio).
Everything here is our own work, dedicated CC0, so it is safe for monetisation and public redistribution.
Writes sfx/*.wav (44.1 kHz mono 16-bit) + sfx/CREDITS.md."""
import os, wave, numpy as np
SR = 44100; ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "sfx")
rng = np.random.default_rng(42)
t_ = lambda d: np.arange(int(SR * d)) / SR

def lp(x, a):  # one-pole lowpass, a in (0,1)
    y = np.empty_like(x); acc = 0.0
    for i, v in enumerate(x): acc += a * (v - acc); y[i] = acc
    return y

def bp_sweep(noise, f0, f1, q=4.0):  # state-variable bandpass with swept centre
    n = len(noise); fc = np.geomspace(f0, f1, n); low = band = 0.0; y = np.empty(n)
    for i in range(n):
        f = 2 * np.sin(np.pi * fc[i] / SR); high = noise[i] - low - band / q
        band += f * high; low += f * band; y[i] = band
    return y

def env(n, a, r):  # attack/release fractions
    e = np.ones(n); na, nr = int(n * a), int(n * r)
    e[:na] = np.linspace(0, 1, na) ** 2; e[n - nr:] = np.linspace(1, 0, nr) ** 2; return e

def norm(x, peak=0.89): return x / (np.max(np.abs(x)) + 1e-9) * peak

def whoosh():
    x = bp_sweep(rng.normal(0, 1, int(SR * .55)), 300, 4200, 3.0); return norm(x * env(len(x), .55, .45), .7)

def subdrop():
    t = t_(1.4); f = 95 * np.exp(-t * 1.6) + 28; ph = 2 * np.pi * np.cumsum(f) / SR
    return norm(np.sin(ph) * np.exp(-t * 1.9) * env(len(t), .01, .2))

def ding():
    t = t_(2.2); x = sum(a * np.sin(2 * np.pi * 1318 * m * t) * np.exp(-t * d) for m, a, d in ((1, 1, 2.2), (2.76, .45, 4), (5.4, .22, 7), (8.9, .1, 10)))
    return norm(x * env(len(t), .002, .05), .6)

def typing():
    out = np.zeros(int(SR * 2.4)); pos = int(SR * .05)
    while pos < len(out) - 2000:
        n = int(SR * .018); c = rng.normal(0, 1, n) * np.exp(-np.arange(n) / (SR * .003))
        c = c - lp(c, .25)  # keep the click, lose the thump
        out[pos:pos + n] += c * rng.uniform(.5, 1); pos += int(SR * rng.choice([.07, .09, .11, .14, .26], p=[.3, .3, .2, .15, .05]))
    return norm(out, .45)

def tick():
    out = np.zeros(int(SR * 2.0))
    for k in range(4):
        n = int(SR * .03); f = 3200 if k % 2 == 0 else 2300
        c = np.sin(2 * np.pi * f * np.arange(n) / SR) * np.exp(-np.arange(n) / (SR * .004)); out[int(k * .5 * SR):int(k * .5 * SR) + n] += c
    return norm(out, .45)

def record_scratch():
    base = rng.normal(0, 1, SR * 2) * .5 + np.sin(2 * np.pi * 220 * t_(2)) * .3
    t = t_(.62); rate = 1.6 * np.sin(2 * np.pi * 5.2 * t) * np.exp(-t * 1.2)
    pos = np.cumsum(np.abs(rate) * 1.2) + SR * .2
    y = np.interp(pos, np.arange(len(base)), base) * (np.abs(rate) / 1.6)
    y = bp_sweep(y, 900, 2600, 2.0) + .3 * y
    return norm(y * env(len(y), .02, .25), .7)

def sad_trombone():
    notes = [(233.1, .42), (220.0, .42), (207.7, .42), (196.0, 1.4)]; out = []
    for i, (f, d) in enumerate(notes):
        t = t_(d); vib = (1 + .012 * np.sin(2 * np.pi * 5.5 * t) * (t / d)) if i == 3 else 1
        ph = 2 * np.pi * np.cumsum(f * vib * np.ones_like(t)) / SR
        x = sum(np.sin(k * ph) / k ** 1.1 for k in range(1, 12))   # brassy saw-ish
        x = lp(x, .16 if i < 3 else .12) * env(len(t), .12, .35 if i < 3 else .45); out.append(x)
    return norm(np.concatenate(out), .6)

def office_ambience():
    d = 14; n = SR * d; brown = np.cumsum(rng.normal(0, 1, n)); brown -= lp(brown, .0008); brown = lp(brown, .05)
    hum = .15 * np.sin(2 * np.pi * 50 * t_(d)) + .05 * np.sin(2 * np.pi * 100 * t_(d))
    hvac = norm(brown, 1) * .6 + hum
    far = np.zeros(n); kt = typing(); kt = lp(kt, .3) * .25
    for s in (1.5, 6.2, 10.1): far[int(s * SR):int(s * SR) + len(kt)] += kt[: n - int(s * SR)]
    x = hvac + far; fade = int(SR * .5); x[:fade] *= np.linspace(0, 1, fade); x[-fade:] *= np.linspace(1, 0, fade)
    return norm(x, .35)

SET = {"whoosh": (whoosh, "soft air whoosh as text lands"), "subdrop": (subdrop, "sub-bass drop before a punchline"),
       "ding": (ding, "single desk-bell ding"), "typing": (typing, "keyboard typing burst"),
       "tick": (tick, "clock tick-tock"), "record_scratch": (record_scratch, "vinyl record scratch"),
       "sad_trombone": (sad_trombone, "wah-wah-wah-waah sad trombone (synth)"), "office_ambience": (office_ambience, "quiet office room tone")}

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True); lines = ["# SFX credits", "", "All sounds below were synthesized from scratch by `tools/build_sfx.py` (numpy oscillators and filtered noise, no recorded samples).",
        "They are original works of this project, dedicated to the public domain under **CC0 1.0** (https://creativecommons.org/publicdomain/zero/1.0/). No attribution needed; safe for monetised YouTube/Instagram.", ""]
    for name, (fn, desc) in SET.items():
        x = fn(); pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
        with wave.open(os.path.join(OUT, name + ".wav"), "wb") as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
        lines.append(f"- `{name}.wav`: {desc} ({len(x)/SR:.1f} s). CC0, original synthesis."); print(name, f"{len(x)/SR:.2f}s")
    open(os.path.join(OUT, "CREDITS.md"), "w").write("\n".join(lines) + "\n")
