#!/usr/bin/env python3
"""Build the small curated music library: download Kevin MacLeod (incompetech.com, CC BY 4.0) tracks,
cut a 24 s excerpt, loudness-normalise, estimate BPM + first beat (numpy onset autocorrelation), write music/library.json.
Run once locally; the excerpts + library.json are committed (trimming is allowed under CC BY 4.0 with attribution)."""
import json, os, subprocess, urllib.parse, urllib.request, numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); OUT = os.path.join(ROOT, "music")
BASE = "https://incompetech.com/music/royalty-free/mp3-royaltyfree/"
TRACKS = {   # mood: [(title, start_offset_s)]
    "melancholy":      [("Gymnopedie No 1", 2), ("Gymnopedie No 3", 1), ("Sad Trio", 0)],
    "ironic_cheerful": [("Fluffing a Duck", 0), ("Monkeys Spinning Monkeys", 0), ("Carefree", 0)],
    "dramatic":        [("Impact Prelude", 0), ("Epic Unease", 0), ("Volatile Reaction", 0)],
    "elevator":        [("Local Forecast - Elevator", 0), ("Lobby Time", 0), ("Airport Lounge", 0)],
}
def bpm(path):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", "11025", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32); hop = 256; n = len(x) // hop
    env = np.sqrt((x[: n * hop].reshape(n, hop) ** 2).mean(1)); on = np.maximum(0, np.diff(np.log1p(env * 100)))
    fps = 11025 / hop; ac = np.correlate(on - on.mean(), on - on.mean(), "full")[len(on) - 1:]
    lags = np.arange(len(ac)); b = 60 * fps / np.maximum(lags, 1); mask = (b >= 70) & (b <= 160)
    lag = lags[mask][np.argmax(ac[mask])]; tempo = 60 * fps / lag
    phase = np.argmax([on[p::lag].sum() for p in range(lag)]) / fps
    return round(float(tempo), 1), round(float(phase), 3)
lib = []
os.makedirs(OUT, exist_ok=True)
for mood, items in TRACKS.items():
    for title, off in items:
        slug = title.lower().replace(" - ", "_").replace(" ", "_"); full = f"/tmp/{slug}_full.mp3"; out = os.path.join(OUT, f"{slug}.mp3")
        if not os.path.exists(full): urllib.request.urlretrieve(BASE + urllib.parse.quote(title) + ".mp3", full)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-ss", str(off), "-t", "24", "-i", full, "-af", "loudnorm=I=-16:TP=-1.5:LRA=11,afade=t=in:d=0.3",
                        "-ac", "2", "-ar", "44100", "-b:a", "128k", out], check=True)
        t, ph = bpm(out)
        lib.append({"file": f"music/{slug}.mp3", "title": title, "mood": mood, "bpm": t, "first_beat": ph,
                    "source": f"https://incompetech.com/music/royalty-free/index.html?isrc=&Search=Search&keywords={urllib.parse.quote(title)}",
                    "credit": f"\"{title}\" Kevin MacLeod (incompetech.com) Licensed under Creative Commons: By Attribution 4.0 https://creativecommons.org/licenses/by/4.0/"})
        print(mood, title, t, ph)
json.dump(lib, open(os.path.join(OUT, "library.json"), "w"), indent=1)
open(os.path.join(OUT, "CREDITS.md"), "w").write("# Music credits\nAll tracks: Kevin MacLeod (incompetech.com), CC BY 4.0. Excerpts (24 s, trimmed and loudness-normalised).\nThe credit line is added automatically to every caption/description that uses a track.\n\n" + "\n".join(f"- {x['credit']}" for x in lib) + "\n")
