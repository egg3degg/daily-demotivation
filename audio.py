"""Reel audio: characterful free voices (Kokoro-82M, Apache-2.0, CPU) + licence-safe music + broadcast-style mix.
- Deadpan delivery: phrase-by-phrase synthesis with deliberate pauses (longer beat before the punchline), slightly slow speed.
- Mix: music ducked under the voice with sidechain compression, fades, loudnorm to -14 LUFS / -1.5 dBTP.
- Fallback: Edge-TTS (voice.py) if Kokoro or its model files are unavailable."""
import json, os, random, re, subprocess, sys
import numpy as np
ROOT = os.path.dirname(os.path.abspath(__file__))
MODEL_DIR = os.environ.get("KOKORO_DIR", os.path.join(ROOT, "models"))
SR = 24000
# Signature narrator + alternates. Blends make the voice our own instead of a stock preset everyone recognises.
VOICES = {
    "narrator":   {"label": "dry British narrator (signature)", "mix": {"bm_george": 0.6, "bm_fable": 0.4}, "lang": "en-gb", "speed": 0.86, "pitch": 0.0, "weight": 70},
    "receptionist": {"label": "calm, unbothered receptionist", "mix": {"af_heart": 0.75, "af_nicole": 0.25}, "lang": "en-us", "speed": 0.9, "pitch": 0.0, "weight": 20},
    "trailer":    {"label": "movie-trailer deadpan", "mix": {"am_michael": 0.6, "am_onyx": 0.4}, "lang": "en-us", "speed": 0.82, "pitch": -1.5, "weight": 10},
}
MODES = {"voice_music": 45, "music_only": 45, "voice_only": 10}
MOOD_W = {"voice_music": {"melancholy": 35, "elevator": 30, "dramatic": 20, "ironic_cheerful": 15},
          "music_only": {"ironic_cheerful": 35, "elevator": 25, "dramatic": 25, "melancholy": 15}}

def library():
    return json.load(open(os.path.join(ROOT, "music", "library.json")))

def pick_mode(rnd, recent):
    """weighted, never the same mode 3x in a row"""
    opts = dict(MODES)
    if len(recent) >= 2 and recent[-1] == recent[-2]: opts.pop(recent[-1], None)
    return rnd.choices(list(opts), weights=list(opts.values()))[0]

def pick_voice(rnd): return rnd.choices(list(VOICES), weights=[v["weight"] for v in VOICES.values()])[0]

def pick_track(rnd, mode, recent_files=()):
    w = MOOD_W.get(mode, MOOD_W["voice_music"]); mood = rnd.choices(list(w), weights=list(w.values()))[0]
    pool = [t for t in library() if t["mood"] == mood and t["file"] not in recent_files] or [t for t in library() if t["mood"] == mood]
    return rnd.choice(pool)

_K = None
def _kokoro():
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        _K = Kokoro(os.path.join(MODEL_DIR, "kokoro-v1.0.onnx"), os.path.join(MODEL_DIR, "voices-v1.0.bin"))
    return _K

def _style(k, mix):
    return sum(k.get_voice_style(n) * w for n, w in mix.items())

def phrases(text):
    """split into deadpan beats: sentences, and long sentences at commas/em-dashes"""
    parts = re.split(r"(?<=[.!?])\s+", text.strip())
    out = []
    for p in parts:
        out += [s.strip() for s in re.split(r"(?<=[,;:—])\s+", p) if s.strip()] if len(p) > 48 else [p]
    return out

def synth(text, voice_key, out_wav):
    """-> (word_timings [(word,start,end)], speech_end_s). Pauses: 0.28 s after commas, 0.5 s between sentences, 0.75 s before the final punchline."""
    v = VOICES[voice_key]; k = _kokoro(); style = _style(k, v["mix"])
    ph = phrases(text); chunks, timings, t = [], [], 0.0
    for i, p in enumerate(ph):
        a, sr = k.create(p, voice=style, speed=v["speed"], lang=v["lang"])
        a = np.trim_zeros(np.asarray(a, np.float32), "fb") if len(a) else a
        words = p.split(); wts = [max(2, len(re.sub(r"\W", "", w))) + (1.5 if w[-1] in ",;:" else 2.5 if w[-1] in ".!?" else 0) for w in words]
        dur = len(a) / sr; tt = t
        for w, wt in zip(words, wts):
            d = dur * wt / sum(wts); timings.append((w, tt, tt + d)); tt += d
        chunks.append(a); t += dur
        if i < len(ph) - 1:
            gap = 0.75 if i == len(ph) - 2 and len(ph) > 1 else (0.5 if p[-1] in ".!?" else 0.28)
            chunks.append(np.zeros(int(sr * gap), np.float32)); t += gap
    audio = np.concatenate(chunks)
    import soundfile as sf
    sf.write(out_wav, audio, SR)
    if v["pitch"]:
        f = 2 ** (v["pitch"] / 12); tmp = out_wav + ".p.wav"
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out_wav, "-af", f"asetrate={int(SR*f)},aresample={SR},atempo={1/f:.4f}", tmp], check=True)
        os.replace(tmp, out_wav)
    return timings, t

def synth_any(text, voice_key, out_base):
    """Kokoro first; Edge-TTS fallback."""
    try:
        wav = out_base + ".wav"; wt, end = synth(text, voice_key, wav); return wt, end, wav, voice_key
    except Exception as e:
        print("WARN Kokoro unavailable, falling back to Edge-TTS:", str(e)[:160], file=sys.stderr)
        import voice as V
        mp3 = out_base + ".mp3"; wt, end = V.synth(text, mp3); return wt, end, mp3, "edge-tts"

def beat_times(track, start, end):
    period = 60.0 / track["bpm"]; b = track["first_beat"]
    while b < start: b += period
    out = []
    while b < end: out.append(b); b += period
    return out

def mix_cmd(video_in_args, seconds, voice_path=None, voice_delay=0.55, music=None, music_gain_db=-17):
    """ffmpeg args (inputs + filter + maps) for the three modes. Video comes from stdin (input 0)."""
    args = list(video_in_args); fo = max(0.1, seconds - 1.2)
    if voice_path and music:
        args += ["-i", voice_path, "-stream_loop", "-1", "-i", os.path.join(ROOT, music["file"])]
        fc = (f"[1:a]aresample=44100,aformat=channel_layouts=stereo,adelay={int(voice_delay*1000)}:all=1,apad,volume=1.0,asplit=2[v1][v2];"
              f"[2:a]aresample=44100,volume={music_gain_db}dB,afade=t=in:d=0.4[m];"
              f"[m][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[md];"
              f"[md][v2]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={fo}:d=1.2,loudnorm=I=-14:TP=-1.5:LRA=9[a]")
    elif voice_path:
        args += ["-i", voice_path]
        fc = f"[1:a]aresample=44100,aformat=channel_layouts=stereo,adelay={int(voice_delay*1000)}:all=1,apad,afade=t=out:st={fo}:d=1.0,loudnorm=I=-14:TP=-1.5:LRA=9[a]"
    elif music:
        args += ["-stream_loop", "-1", "-i", os.path.join(ROOT, music["file"])]
        fc = f"[1:a]aresample=44100,aformat=channel_layouts=stereo,afade=t=in:d=0.3,afade=t=out:st={fo}:d=1.2,loudnorm=I=-14:TP=-1.5:LRA=9[a]"
    else:
        args += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]; fc = "[1:a]anull[a]"
    return args + ["-filter_complex", fc, "-map", "0:v", "-map", "[a]"]
