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

def mix_cmd(video_in_args, seconds, voice_path=None, voice_delay=0.55, music=None, music_gain_db=-17, sfx_path=None, music_cut_at=None):
    """ffmpeg args (inputs + filter + maps). Video comes from stdin (input 0).
    Bed = music (+ SFX track), ducked under the voice with sidechaincompress; fades; loudnorm -14 LUFS / -1.5 dBTP."""
    args = list(video_in_args); fo = max(0.1, seconds - 1.2); idx = 1; parts = []; bed = []
    ln = f"loudnorm=I=-14:TP=-1.5:LRA=9"
    vlab = None
    if voice_path:
        args += ["-i", voice_path]
        parts.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,adelay={int(voice_delay*1000)}:all=1,apad[vo]"); vlab = "vo"; idx += 1
    if music:
        args += ["-stream_loop", "-1", "-i", os.path.join(ROOT, music["file"])]
        cut = ""
        if music_cut_at:   # record-scratch gag: music stops dead, then creeps back in after the punchline
            c, r = music_cut_at if isinstance(music_cut_at, (tuple, list)) else (music_cut_at, seconds)
            cut = f",volume='if(lt(t,{c:.2f}),1,min(1,max(0,(t-{r:.2f})/0.9)))':eval=frame"
        gain = music_gain_db if voice_path else -1
        parts.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,volume={gain}dB,afade=t=in:d=0.35{cut}[mu]"); bed.append("[mu]"); idx += 1
    if sfx_path:
        args += ["-i", sfx_path]
        parts.append(f"[{idx}:a]aresample=44100,aformat=channel_layouts=stereo,apad[sx]"); bed.append("[sx]"); idx += 1
    if not vlab and not bed:
        args += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        return args + ["-filter_complex", f"[{idx}:a]anull[a]", "-map", "0:v", "-map", "[a]"]
    if bed:
        parts.append(f"{''.join(bed)}amix=inputs={len(bed)}:duration=first:normalize=0[bed]" if len(bed) > 1 else f"{bed[0]}anull[bed]")
    if vlab and bed:
        parts.append("[vo]asplit=2[v1][v2]")
        parts.append("[bed][v1]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=350[bd]")
        parts.append(f"[bd][v2]amix=inputs=2:duration=first:normalize=0,afade=t=out:st={fo}:d=1.2,{ln}[a]")
    elif vlab:
        parts.append(f"[vo]afade=t=out:st={fo}:d=1.0,{ln}[a]")
    else:
        parts.append(f"[bed]afade=t=out:st={fo}:d=1.2,{ln}[a]")
    return args + ["-filter_complex", ";".join(parts), "-map", "0:v", "-map", "[a]"]

# ---------- SFX (original CC0 synths in sfx/, see tools/build_sfx.py) ----------
SFX_DIR = os.path.join(ROOT, "sfx")
SFX_GAIN = {"office_ambience": -24, "typing": -17, "tick": -15, "whoosh": -13, "subdrop": -7,
            "record_scratch": -9, "ding": -12, "sad_trombone": -11}

def place_sfx(name, first_t, punch_t, end_t, seconds):
    """Standard placement for a named cue -> (cue, music_cut_at)."""
    g = SFX_GAIN[name]
    if name == "office_ambience": return (name, 0.0, g), None
    if name in ("typing", "tick"): return (name, max(0, first_t - 0.4), g), None
    if name == "whoosh": return (name, max(0, first_t - 0.25), g), None
    if name == "subdrop": return (name, max(0, punch_t - 0.12), g), None
    if name == "record_scratch": return (name, max(0, punch_t - 0.62), g), punch_t - 0.3
    if name == "ding": return (name, min(seconds - 2.2, end_t + 0.35), g), None
    if name == "sad_trombone": return (name, min(seconds - 2.7, end_t + 0.3), g), None
    raise KeyError(name)

def plan_sfx(rnd, theme, mode, first_t, punch_t, end_t, seconds, recent=(), force=None):
    if force is not None:
        cues, cut = [], None
        for n in force:
            c, k = place_sfx(n, first_t, punch_t, end_t, seconds); cues.append(c); cut = cut or k
        return cues, cut
    """Sparse, tasteful cues. ~40% of reels get none. At most one accent cue + one texture cue.
    Returns (cues, music_cut_at): cues = [(name, start_s, gain_db)]; music_cut_at = time the music stops (record scratch gag) or None."""
    if rnd.random() < 0.40: return [], None
    cues, cut = [], None
    recent = list(recent)[-2:]
    # texture (theme-aware), only sometimes
    if theme == "work" and mode != "music_only" and rnd.random() < .6:
        cues.append(("office_ambience", 0.0, SFX_GAIN["office_ambience"]) if rnd.random() < .5 else ("typing", max(0, first_t - 0.5), SFX_GAIN["typing"]))
    elif theme == "time" and rnd.random() < .5:
        cues.append(("tick", max(0, first_t - 0.2), SFX_GAIN["tick"]))
    elif rnd.random() < .35:
        cues.append(("whoosh", max(0, first_t - 0.25), SFX_GAIN["whoosh"]))
    # one accent around the punchline (the joke beat)
    if punch_t:
        opts = [("subdrop", .40), ("ding", .30), ("record_scratch", .18 if mode == "voice_music" else 0), ("sad_trombone", .12 if mode != "music_only" else 0)]
        opts = [(n, w * (0.25 if n in recent else 1)) for n, w in opts if w > 0]
        names, ws = zip(*opts); pick = rnd.choices(names, ws)[0]
        if pick == "subdrop": cues.append(("subdrop", max(0, punch_t - 0.12), SFX_GAIN["subdrop"]))
        elif pick == "record_scratch": cues.append(("record_scratch", max(0, punch_t - 0.62), SFX_GAIN["record_scratch"])); cut = punch_t - 0.3
        elif pick == "ding": cues.append(("ding", min(seconds - 2.2, end_t + 0.35), SFX_GAIN["ding"]))
        elif pick == "sad_trombone":
            st = min(seconds - 2.7, end_t + 0.3)
            if st > punch_t: cues.append(("sad_trombone", st, SFX_GAIN["sad_trombone"]))
    return cues, cut

def render_sfx(cues, seconds, out_path):
    """Mix cues into one mono wav track of the reel's length (so ffmpeg gets a single extra input)."""
    import wave
    import numpy as np
    sr = 44100; buf = np.zeros(int(sr * seconds), np.float32)
    for name, st, g in cues:
        with wave.open(os.path.join(SFX_DIR, name + ".wav")) as w: x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float32) / 32768
        if name == "office_ambience": x = np.tile(x, int(seconds / (len(x) / sr)) + 1)
        i = int(st * sr); x = x[: max(0, len(buf) - i)] * (10 ** (g / 20)); buf[i:i + len(x)] += x
    with wave.open(out_path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(buf, -1, 1) * 32767).astype("<i2").tobytes())
    return out_path
