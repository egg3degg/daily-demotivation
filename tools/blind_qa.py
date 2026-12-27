#!/usr/bin/env python3
"""Blind viewer QA gate for Daily Dose of Demotivation videos (free Gemini Flash tier).

  python3 tools/blind_qa.py path/to/video.mp4 [--out DIR_OR_PREFIX] [--model gemini-2.5-flash]

The model gets the rendered video and ZERO script context / no brief (strictly blind, per the Phatak and
audio-ears rules). It reports, as a first-time muted-then-unmuted viewer:
  (a) what physically happens shot by shot
  (b) the joke / punchline, whether it lands on mute, whether it is actually funny and surprising
  (c) visual defects (overlapping text/bubbles/props, unreadable captions, clipped frames) and audio defects
      (abrupt cuts, buried SFX, flat mix)
  (d) four baked-in craft checks:
      1. Open mid-pain (0-1.5s): skip setup lines, drop straight into the recognizable moment.
      2. End on a silent escalation, not an explanation (no closing line that explains the joke).
      3. Coworker-DM test: would someone actually forward this reel to a coworker/friend?
         A mild observation = FAIL / rewrite.
      4. (pipeline rule, not visual) 3-post kill rule recorded in plans/experiment_log_2026-12.json.
  (e) PASS or FAIL with concrete fixes if FAIL.

Writes <stem>.blind_qa.json and <stem>.blind_qa.md next to the video, or under --out.
The API key is read from $GEMINI_API_KEY and is never printed."""
from __future__ import annotations

import argparse, json, os, sys, time, urllib.request, urllib.error
from pathlib import Path

API = "https://generativelanguage.googleapis.com"
DEFAULT_MODELS = ["gemini-3.5-flash", "gemini-3-flash-preview", "gemini-3.6-flash", "gemini-3.5-flash-lite", "gemini-flash-latest"]

PROMPT = """You are a first-time viewer scrolling short videos on your phone. You have NOT been told anything about this video: no title, no script, no brief. Watch and listen to the whole thing, once muted and once with sound, and judge only what is actually on screen and in the audio.

Answer in JSON only, with exactly these keys:
{
  "shots": [{"start_s": number, "end_s": number, "what_happens": "physical description of framing, characters, objects, on-screen text"}],
  "joke": "the joke or punchline in one or two sentences, or 'none found'",
  "lands_on_mute": true/false,
  "funny_and_surprising": true/false,
  "funny_reason": "why it is or is not actually funny and surprising, not merely understandable",
  "visual_defects": ["overlapping text/bubbles/props, unreadable captions, clipped frames, broken drawings, etc."],
  "audio_defects": ["abrupt cuts, buried sound effects, flat mix, clipping, long dead air, etc."],
  "opens_mid_pain": true/false,
  "opens_mid_pain_reason": "Rule 1: does the first 0-1.5 seconds drop straight into a recognizable painful/relatable moment, with no setup line?",
  "ends_on_silent_escalation": true/false,
  "ending_reason": "Rule 2: does the ending land on a visual escalation in silence, or does a closing line explain the joke?",
  "coworker_dm": true/false,
  "coworker_dm_reason": "Rule 3: would a viewer actually forward this reel to a coworker or friend? A mild, generic observation is a FAIL.",
  "verdict": "PASS" or "FAIL",
  "fixes": ["concrete fixes, required if FAIL"]
}

Verdict rule: FAIL if the joke is not found, is not funny and surprising, does not land on mute, OR any of the three craft checks fails (opens_mid_pain, ends_on_silent_escalation, coworker_dm), OR there is a real visual or audio defect that hurts the joke. Otherwise PASS. Be honest and specific; do not be generous."""


def _key() -> str:
    k = os.environ.get("GEMINI_API_KEY", "").strip()
    if not k:
        sys.exit("GEMINI_API_KEY is not set")
    return k


def _req(url: str, data: bytes | None = None, headers: dict | None = None, method: str | None = None, timeout: int = 180):
    h = {"x-goog-api-key": _key()}
    h.update(headers or {})
    req = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, dict(r.headers), r.read()
    except urllib.error.HTTPError as e:
        return e.code, dict(e.headers), e.read()


def upload(path: Path) -> dict:
    size = path.stat().st_size
    st, hdr, body = _req(
        f"{API}/upload/v1beta/files",
        data=json.dumps({"file": {"display_name": path.name}}).encode(),
        headers={"X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
                 "X-Goog-Upload-Header-Content-Length": str(size), "X-Goog-Upload-Header-Content-Type": "video/mp4",
                 "Content-Type": "application/json"},
        method="POST")
    if st != 200:
        raise RuntimeError(f"upload start failed ({st}): {body[:300]!r}")
    up = hdr.get("X-Goog-Upload-URL") or hdr.get("x-goog-upload-url")
    st, hdr, body = _req(up, data=path.read_bytes(),
                         headers={"X-Goog-Upload-Command": "upload, finalize", "X-Goog-Upload-Offset": "0",
                                  "Content-Length": str(size)}, method="POST")
    if st != 200:
        raise RuntimeError(f"upload failed ({st}): {body[:300]!r}")
    f = json.loads(body)["file"]
    for _ in range(60):
        if f.get("state") == "ACTIVE":
            return f
        if f.get("state") == "FAILED":
            raise RuntimeError("Gemini file processing failed")
        time.sleep(2)
        st, _, b = _req(f"{API}/v1beta/{f['name']}")
        f = json.loads(b)
    raise RuntimeError("Gemini file not ACTIVE in time")


def generate(model: str, file_uri: str) -> dict:
    payload = {
        "contents": [{"role": "user", "parts": [
            {"file_data": {"mime_type": "video/mp4", "file_uri": file_uri}},
            {"text": PROMPT}]}],
        "generationConfig": {"temperature": 0.2, "response_mime_type": "application/json"},
    }
    st, _, body = _req(f"{API}/v1beta/models/{model}:generateContent", data=json.dumps(payload).encode(),
                       headers={"Content-Type": "application/json"}, method="POST", timeout=300)
    if st != 200:
        raise RuntimeError(f"{model} failed ({st}): {body[:300].decode(errors='replace')}")
    j = json.loads(body)
    txt = "".join(p.get("text", "") for p in j["candidates"][0]["content"]["parts"])
    txt = txt.strip()
    if txt.startswith("```"):
        txt = txt.strip("`")
        txt = txt[txt.find("{"):]
    return json.loads(txt)


def hard_verdict(r: dict) -> str:
    """Local enforcement of the baked-in rules, independent of the model's own verdict."""
    checks = [r.get("lands_on_mute"), r.get("funny_and_surprising"), r.get("opens_mid_pain"),
              r.get("ends_on_silent_escalation"), r.get("coworker_dm")]
    joke_missing = str(r.get("joke", "")).strip().lower() in ("", "none found", "none")
    if joke_missing or not all(c is True for c in checks) or r.get("visual_defects") or r.get("audio_defects"):
        return "FAIL"
    return "PASS" if str(r.get("verdict", "")).upper() == "PASS" else "FAIL"


def to_md(video: Path, model: str, r: dict, final: str) -> str:
    L = [f"# Blind QA — {video.name}", "", f"Model: {model} (blind: no script, no brief)", "",
         f"**Verdict: {final}** (model said {r.get('verdict')})", "", "## Shot by shot", ""]
    for s in r.get("shots") or []:
        L.append(f"- {s.get('start_s')}–{s.get('end_s')}s: {s.get('what_happens')}")
    L += ["", "## Joke", "", f"- Joke: {r.get('joke')}", f"- Lands on mute: {r.get('lands_on_mute')}",
          f"- Funny and surprising: {r.get('funny_and_surprising')} — {r.get('funny_reason')}", "",
          "## Craft checks", "",
          f"1. Opens mid-pain (0–1.5s): {r.get('opens_mid_pain')} — {r.get('opens_mid_pain_reason')}",
          f"2. Ends on silent escalation: {r.get('ends_on_silent_escalation')} — {r.get('ending_reason')}",
          f"3. Coworker-DM test: {r.get('coworker_dm')} — {r.get('coworker_dm_reason')}", "",
          "## Defects", "", "Visual:"]
    L += [f"- {d}" for d in (r.get("visual_defects") or ["none"])]
    L += ["", "Audio:"]
    L += [f"- {d}" for d in (r.get("audio_defects") or ["none"])]
    L += ["", "## Fixes", ""]
    L += [f"- {d}" for d in (r.get("fixes") or ["none"])]
    return "\n".join(L) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("video")
    ap.add_argument("--out", help="output directory or path prefix (default: next to the video)")
    ap.add_argument("--model", default=None)
    a = ap.parse_args()
    video = Path(a.video)
    f = upload(video)
    models = [a.model] if a.model else DEFAULT_MODELS
    last = None
    for m in models:
        try:
            r = generate(m, f["uri"]); used = m; break
        except Exception as e:
            last = e; print(f"model {m}: {e}", file=sys.stderr)
    else:
        raise SystemExit(f"all models failed: {last}")
    final = hard_verdict(r)
    if a.out:
        o = Path(a.out)
        base = o / f"{video.stem}.blind_qa" if (o.is_dir() or not o.suffix) else o.with_suffix("")
        base.parent.mkdir(parents=True, exist_ok=True)
    else:
        base = video.with_name(f"{video.stem}.blind_qa")
    out = {"video": str(video), "model": used, "blind": True, "final_verdict": final, "result": r}
    Path(f"{base}.json").write_text(json.dumps(out, indent=2) + "\n")
    Path(f"{base}.md").write_text(to_md(video, used, r, final))
    print(json.dumps({"video": video.name, "model": used, "final_verdict": final, "model_verdict": r.get("verdict"),
                      "joke": r.get("joke"), "lands_on_mute": r.get("lands_on_mute"),
                      "funny_and_surprising": r.get("funny_and_surprising"), "opens_mid_pain": r.get("opens_mid_pain"),
                      "ends_on_silent_escalation": r.get("ends_on_silent_escalation"), "coworker_dm": r.get("coworker_dm"),
                      "visual_defects": r.get("visual_defects"), "audio_defects": r.get("audio_defects"),
                      "fixes": r.get("fixes")}, indent=1))
    print(f"saved {base}.json and {base}.md")
    return 0


if __name__ == "__main__":
    sys.exit(main())
