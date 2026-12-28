#!/usr/bin/env python3
"""Render one DDD Godot 4.8 episode headless (CPU, $0) and mux procedural foley.

  python3 tools/godot_engine/render_episode.py <episode_id> [--out out.mp4] [--godot PATH] [--frames-dir DIR]

Steps: xvfb-run + Godot 4.8 (--write-movie PNG frames, Compatibility renderer, fixed 30 fps)
       -> procedural audio (audio/build_audio.py, -14 LUFS, <= -1.4 dBTP)
       -> ffmpeg H.264 + AAC mux.

Godot binary lookup: --godot, then $GODOT_BIN, then the box copy, then 'godot' on PATH.
"""
from __future__ import annotations

import argparse, glob, json, os, shutil, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.join(HERE, "project")
sys.path.insert(0, os.path.join(HERE, "audio"))
import build_audio  # noqa: E402

FPS = 30
BOX_GODOT = "/workspace/silly_eps/godot_pilot/tools/Godot_v4.8-stable_linux.x86_64"


def find_godot(explicit=None):
    for c in [explicit, os.environ.get("GODOT_BIN"), BOX_GODOT, shutil.which("godot"), shutil.which("godot4")]:
        if c and os.path.exists(c):
            return c
    raise SystemExit("Godot binary not found (set GODOT_BIN)")


def probe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
                       capture_output=True, text=True, check=True)
    return float(r.stdout.strip())


def render(episode, out, godot=None, frames_dir=None, keep_frames=False):
    if episode not in build_audio.EPISODES:
        raise SystemExit(f"unknown episode {episode!r}; known: {', '.join(build_audio.EPISODES)}")
    g = find_godot(godot)
    tmp = frames_dir or tempfile.mkdtemp(prefix=f"godot_{episode}_")
    os.makedirs(tmp, exist_ok=True)
    for f in glob.glob(os.path.join(tmp, "f*.png")):
        os.remove(f)
    cmd = ["xvfb-run", "-a", "-s", "-screen 0 1080x1920x24", g, "--path", PROJECT,
           "--write-movie", os.path.join(tmp, "f.png"), "--fixed-fps", str(FPS), "--disable-vsync",
           "--rendering-method", "gl_compatibility", "--", f"--episode={episode}"]
    print("+", " ".join(cmd), flush=True)
    p = subprocess.run(cmd, capture_output=True, text=True)
    log = p.stdout + p.stderr
    errs = [l for l in log.splitlines() if "SCRIPT ERROR" in l or l.startswith("ERROR")]
    frames = sorted(glob.glob(os.path.join(tmp, "f*.png")))
    if p.returncode != 0 or not frames or errs:
        print(log[-4000:])
        raise SystemExit(f"Godot render failed (exit {p.returncode}, {len(frames)} frames, {len(errs)} errors)")
    video_seconds = len(frames) / FPS
    wav = os.path.join(tmp, "mix.wav")
    _, (I, P) = build_audio.build(episode, wav, video_seconds)
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%08d.png"),
                    "-i", wav, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                    "-profile:v", "high", "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k",
                    "-ar", "48000", "-movflags", "+faststart", "-shortest", out], check=True)
    # measure the delivered file (AAC can nudge peaks slightly)
    fi, fp = build_audio.measure(out)
    info = {"episode": episode, "out": os.path.abspath(out), "frames": len(frames), "seconds": round(probe_duration(out), 3),
            "wav_lufs": I, "wav_true_peak_dbtp": P, "mp4_lufs": fi, "mp4_true_peak_dbtp": fp}
    print(json.dumps(info))
    if not keep_frames and not frames_dir:
        shutil.rmtree(tmp, ignore_errors=True)
    return info


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("episode")
    ap.add_argument("--out", default=None)
    ap.add_argument("--godot", default=None)
    ap.add_argument("--frames-dir", default=None)
    ap.add_argument("--keep-frames", action="store_true")
    a = ap.parse_args()
    out = a.out or os.path.join(HERE, "renders", f"{a.episode}.mp4")
    render(a.episode, out, a.godot, a.frames_dir, a.keep_frames)
