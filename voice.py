"""Free deadpan voiceover via Edge-TTS (ported idea from my-youtube-bot voice_generator.py:
retry across voices, sentence-boundary timing split into per-word timings)."""
import asyncio, os, re
VOICES = [os.environ.get("TTS_VOICE", "en-GB-RyanNeural"), "en-US-GuyNeural", "en-US-BrianMultilingualNeural"]
RATE, PITCH = os.environ.get("TTS_RATE", "-8%"), os.environ.get("TTS_PITCH", "-4Hz")

async def _stream(text, out):
    last = None
    for i, v in enumerate(VOICES):
        try:
            import edge_tts
            events = []
            with open(out, "wb") as f:
                async for ch in edge_tts.Communicate(text, v, rate=RATE, pitch=PITCH).stream():
                    if ch["type"] == "audio": f.write(ch["data"])
                    elif ch["type"] in ("WordBoundary", "SentenceBoundary"): events.append(ch)
            if os.path.getsize(out) > 2000: return events
        except Exception as e:
            last = e; await asyncio.sleep(1.5 * (i + 1))
    raise RuntimeError(f"edge-tts failed: {last}")

def word_timings(events, text):
    """-> [(word, start_s, end_s)]. Uses WordBoundary if present, else splits each sentence window by word weight."""
    wb = [e for e in events if e["type"] == "WordBoundary"]
    if wb: return [(e["text"], e["offset"] / 1e7, (e["offset"] + e["duration"]) / 1e7) for e in wb]
    out = []
    for e in (x for x in events if x["type"] == "SentenceBoundary"):
        words = e["text"].split(); s0, dur = e["offset"] / 1e7, e["duration"] / 1e7
        wts = [max(2.0, len(re.sub(r"\W", "", w))) + (2.2 if w[-1] in ",;" else 3.8 if w[-1] in ".?!" else 0) for w in words]
        t = s0
        for w, wt in zip(words, wts):
            d = dur * wt / sum(wts); out.append((w, t, t + d)); t += d
    return out

def synth(text, out_mp3):
    ev = asyncio.run(_stream(text, out_mp3))
    wt = word_timings(ev, text)
    if not wt: raise RuntimeError("no word timings from edge-tts")
    return wt, max(e for _, _, e in wt)
