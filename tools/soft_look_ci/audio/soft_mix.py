#!/usr/bin/env python3
import os
"""Soft foley mix for godot_09_soft, synced to the event log written by the episode
(-- --events=FILE). Uses the CC0 foley in /workspace/demotivation/sfx/foley/.
Wall hits -> soft wood taps, ball-ball hits -> soft clinks, spawns -> soft drops,
burst -> muffled slam. Gentle low-pass, no harsh transients. Mastered to about -14.5 LUFS, <= -1.5 dBTP.
  python3 soft_mix.py events.txt out.wav [seconds]
"""
import numpy as np, subprocess, sys
SR = 48000
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'sfx', 'foley') + '/'

def load(name):
    raw = subprocess.run(['ffmpeg','-v','error','-i',F+name,'-ac','1','-ar',str(SR),'-f','f32le','-'],capture_output=True,check=True).stdout
    x = np.frombuffer(raw, dtype=np.float32).copy()
    idx = np.argmax(np.abs(x) > 0.05*np.abs(x).max())
    x = x[max(0, idx-int(0.002*SR)):]
    return x/(np.abs(x).max()+1e-9)

def pitch(x, semis):
    r = 2**(semis/12); n = int(len(x)/r)
    return np.interp(np.arange(n)*r, np.arange(len(x)), x).astype(np.float32)

def lowpass(x, a):
    y = np.zeros_like(x); acc = 0.0
    for i in range(len(x)):
        acc += a*(x[i]-acc); y[i] = acc
    return y

def env_decay(x, sec):
    n = min(len(x), int(sec*SR))
    x = x[:n].copy(); x *= np.linspace(1, 0, n)**1.5
    return x

ev = {'wall': [], 'bb': [], 'spawn': []}
for l in open(sys.argv[1]):
    p = l.split()
    if p and p[0] in ev:
        ev[p[0]].append((float(p[1]), float(p[2])))

def dedupe(xs, gap):
    out = []
    for t, s in sorted(xs):
        if not out or t - out[-1][0] >= gap:
            out.append((t, s))
    return out

wall = dedupe(ev['wall'], 0.07)
bb = dedupe(ev['bb'], 0.09)
sp = dedupe(ev['spawn'], 0.05)
secs = float(sys.argv[3]) if len(sys.argv) > 3 else 9.5
N = int(round(secs*SR))
mix = np.zeros(N + SR, np.float32)

def put(x, t, g, pan=0.0):
    i = int(round(t*SR))
    if i >= len(mix): return
    j = min(len(mix), i+len(x))
    mix[i:j] += x[:j-i]*g

wh = [env_decay(lowpass(load('wood_hit_01.ogg'), 0.35), 0.35), env_decay(lowpass(load('wood_hit_02.ogg'), 0.35), 0.35)]
cl = env_decay(lowpass(load('glass-clink.wav'), 0.30), 0.30)
dr = env_decay(lowpass(load('ui_drop_2.ogg'), 0.35), 0.30)
slam = env_decay(lowpass(load('wood_slam_01.ogg'), 0.22), 1.2)
fall = env_decay(lowpass(load('wood_falling_01.ogg'), 0.25), 1.0)
rng = np.random.default_rng(5)
for k, (t, s) in enumerate(wall):
    if t >= 7.85: continue
    g = 0.35 + 0.25*min(1.0, s/5.0)
    put(pitch(wh[k % 2], rng.uniform(-2, 2)), t, g)
for t, s in bb:
    g = (0.10 + 0.10*min(1.0, s/4.0)) * (1.0 if t < 7.85 else 0.8)
    put(pitch(cl, rng.uniform(-4, 3)), t, g)
for t, s in sp:
    put(pitch(dr, rng.uniform(-2, 2)), t, 0.22)
put(slam, 7.85, 0.55)
put(fall, 7.93, 0.30)
# quiet room tone
rs = np.random.default_rng(9)
noise = lowpass(rs.standard_normal(N).astype(np.float32), 0.02)
noise /= np.abs(noise).max()+1e-9
mix[:N] += noise*0.025
mix = mix[:N]
f = int(0.25*SR); mix[-f:] *= np.linspace(1, 0, f)
st = np.stack([mix, mix], 1)
subprocess.run(['ffmpeg','-v','error','-y','-f','f32le','-ar',str(SR),'-ac','2','-i','-','-af','loudnorm=I=-14.5:TP=-2.0:LRA=11,volume=3.0dB,alimiter=limit=0.72:attack=2:release=60:level=disabled','-ar',str(SR),sys.argv[2]], input=st.astype(np.float32).tobytes(), check=True)
print('wall', len(wall), 'bb', len(bb), 'spawn', len(sp))
