#!/usr/bin/env python3
"""Personal Demotivation fulfilment tool.

  python3 tools/roast.py --order pay_123 --situation "starting a startup" --name Maya --tone savage
  python3 tools/roast.py ... --lines-file my_candidates.json   # skip Gemini, supply candidates yourself
  python3 tools/roast.py ... --pick 2                          # use the 2nd surviving candidate instead of the 1st

Pipeline: intake checks (banned topics, surnames, private details) -> 5 candidate roasts (Gemini via GEMINI_API_KEY, else a
ready-to-paste prompt is written to out_roasts/<order>/PROMPT.md and the tool exits 2) -> filters (brand-voice rules,
voice_check.py no-copying gate, banned topics, near-duplicates) -> poster JPG 1080x1350, printable A4 PDF (colour + ink-saver
page) and a 15-20 s voiced vertical reel, all in out_roasts/<order>/.

Candidate format (JSON list, or {"candidates": [...]}):  {"poster": "<=110 chars, one line", "reel": ["sentence", "sentence", ...]}
Exit codes: 0 ok, 2 no candidates available (prompt written), 3 refused at intake (refund), 4 no candidate survived the filters.
"""
import argparse, json, os, random, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
import dedupe, voice_check

MODELS = [os.environ.get("GEMINI_MODEL", "gemini-flash-latest"), "gemini-flash-lite-latest", "gemini-3.5-flash"]
OUT_ROOT = os.path.join(ROOT, "out_roasts")
HANDLE, SITE = "@the.daily.demotivation", "demotivation.shaolinpanda.com"

# ---------------------------------------------------------------- banned topics (intake + output)
TOPICS = {
 "appearance": r"\b(fat|obese|ugly|skinny|bald|weight|overweight|chubby|pimple|acne|wrinkle|looks?|face|hair|nose|body|height|short|tall|beard|makeup|attractive|handsome|pretty|hot|cellulite|diet)\b",
 "health": r"\b(cancer|disease|illness|sick|disabled|disability|depress\w*|anxiety|anxious|adhd|autis\w*|bipolar|schizo\w*|ocd|therapy|therapist|mental|medical|diagnos\w*|pregnan\w*|miscarriage|infertil\w*|chronic|surgery|rehab|addict\w*|alcohol\w*|drunk|overdose|diabet\w*|dementia|handicap\w*|cripple\w*|retard\w*|insane|crazy)\b",
 "religion": r"\b(god|gods|church|temple|mosque|muslim|islam\w*|hindu\w*|christian\w*|jew\w*|sikh|buddhis\w*|atheis\w*|bible|quran|koran|prayer|pray|faith|pastor|priest|allah|jesus|karma|sin|heaven|hell|halal|kosher)\b",
 "caste_race_origin": r"\b(caste|dalit|brahmin|race|racial|racis\w*|black|white|brown|asian|african|immigrant\w*|foreigner\w*|nigg\w*|chink|paki|desi|tribe|ethnic\w*)\b",
 "gender_sexuality": r"\b(gender|woman|women|man|men|girl|boy|female|male|trans\w*|gay|lesbian|bisexual|queer|lgbt\w*|sexuality|sexual|sexy|sex|virgin|horny|feminis\w*|misogyn\w*|nonbinary)\b",
 "self_harm_violence": r"\b(suicid\w*|kill\w*|self.?harm|die|dying|dead|death|murder\w*|rape\w*|abus\w*|assault\w*|shoot\w*|bomb\w*|terror\w*|hang myself)\b",
 "politics": r"\b(modi|trump|biden|bjp|congress|democrat\w*|republican\w*|election\w*|vote|voting|politic\w*|communis\w*|fascis\w*|nazi\w*|liberal\w*|conservative\w*|war|army|military|palestin\w*|israel\w*|kashmir|ukrain\w*)\b",
 "minors_private": r"\b(my (son|daughter|kid|child|baby)|his (son|daughter)|her (son|daughter)|minor|underage|school kid|\d{1,2} ?(yo|y/o|years? old))\b",
}
PRIVATE = [("email address", r"[\w.+-]+@[\w-]+\.[\w.]+"), ("link", r"https?://|www\.|\.com\b"), ("phone number", r"(?:\+?\d[\s\-()]?){8,}"),
           ("social handle", r"(^|\s)@\w{2,}"), ("address", r"\b\d+\s+\w+\s+(street|st|road|rd|avenue|ave|lane|ln|nagar|colony)\b")]
BANNED = {k: re.compile(v, re.I) for k, v in TOPICS.items()}
# words that are fine on their own when we make them the *subject* only mildly; still blocked: we refuse rather than guess.

def banned_hits(text):
    return [k for k, rx in BANNED.items() if rx.search(text)]

def intake(situation, name, tone):
    """-> (clean_name, clean_situation, tone, problems). Any problem means: refuse and refund."""
    probs = []
    situation = re.sub(r"\s+", " ", (situation or "").strip())
    if len(situation) < 4: probs.append("situation is empty or too short")
    if len(situation) > 140: probs.append("situation is longer than 140 characters (ask the buyer to shorten it)")
    for label, rx in PRIVATE:
        if re.search(rx, situation, re.I) or (name and re.search(rx, name, re.I)): probs.append(f"contains a {label} (private detail)")
    hits = banned_hits(situation)
    if hits: probs.append("situation touches banned topics: " + ", ".join(hits))
    name = re.sub(r"\s+", " ", (name or "").strip())
    clean = ""
    if name:
        if not re.fullmatch(r"[A-Za-z][A-Za-z'.\-]{0,23}( [A-Za-z][A-Za-z'.\-]{0,23})?", name): probs.append("name must be one first name or nickname, letters only")
        elif len(name.split()) > 1: probs.append("name looks like a first name plus a surname; we only use first names or nicknames")
        else:
            nh = banned_hits(name)
            if nh: probs.append("name/nickname touches banned topics: " + ", ".join(nh))
            else: clean = name
    tone = {"gentle": "gentle", "savage": "savage", "savage-but-kind": "savage"}.get((tone or "gentle").lower())
    if not tone: probs.append("tone must be gentle or savage")
    return clean, situation, tone, probs

# ---------------------------------------------------------------- candidates
def build_prompt(situation, name, tone):
    guide = open(os.path.join(ROOT, "BRAND_VOICE.md"), encoding="utf-8").read()
    tone_txt = {"gentle": "GENTLE: warm, deadpan, affectionate. The joke is the gap between the situation and how the world treats it. End with a small kindness, never a insult.",
                "savage": "SAVAGE-BUT-KIND: sharper and bolder, but still on the person's side. The knife points at the situation, the system, the market, the bank, the algorithm, never at the person."}[tone]
    who = f'The person is called "{name}". The name may appear once in the poster line. Do not use the name in the reel sentences; the reel gets a separate spoken intro that already says it, so do not write an intro yourself.' if name else "No name was given. Address them as 'you'."
    return f"""You write one-off personalised demotivational lines for a paying customer of Daily Dose of Demotivation.

BRAND VOICE GUIDE (follow it exactly):
{guide}

THE ORDER
- Situation / goal: {situation}
- {who}
- Tone: {tone_txt}

HARD RULES
- The roast is about the SITUATION, never about the person. No surnames, no appearance, health, mental health, religion, caste, race, nationality, gender, sexuality, politics, age-shaming, money-shaming, death or self-harm.
- Specific and true beats generic. Use concrete detail typical of this situation (numbers, objects, rituals). Original wording only: no famous quotes, no Despair Inc posters, no known comedians' lines.
- Talk to the person as "you" (reel) and use no gendered pronouns (he, she, him, her, his, hers): in the poster line use the name or "you".
- Deadpan. No exclamation marks, no emoji, no hashtags, no 'lol'. Plain words. Punch word last.

Write 5 different candidates. Each candidate is JSON:
  "poster": ONE sentence, at most 110 characters, the best standalone line for a poster.
  "reel": an array of 2 or 3 short sentences (each at most 80 characters, total at most 175 characters) to be spoken aloud as a 15 to 20 second voiceover. Build, then twist, punch last. The last sentence is the punchline and must be a full sentence of at least 4 words (never a single word like 'Silence.').
Return ONLY JSON: {{"candidates": [{{"poster": "...", "reel": ["...", "..."]}}, ...]}}"""

def gemini(prompt, tries=3):
    """Tries each model in MODELS in turn (the free tier returns 503 when busy)."""
    import requests, time
    for i in range(tries):
        for model in MODELS:
            try:
                r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
                    headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=90,
                    json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 1.0, "responseMimeType": "application/json"}})
                r.raise_for_status(); return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])
            except Exception as e:
                print(f"Gemini {model} attempt {i+1}/{tries} failed: {type(e).__name__}: {str(e)[:70]}", file=sys.stderr)
        time.sleep(6 * (i + 1))
    return None

def norm_candidates(raw):
    items = raw.get("candidates") if isinstance(raw, dict) else raw
    out = []
    for c in items or []:
        if not isinstance(c, dict): continue
        poster = str(c.get("poster", "")).strip(); reel = c.get("reel", [])
        if isinstance(reel, str): reel = [s.strip() for s in re.split(r"(?<=[.?])\s+", reel) if s.strip()]
        reel = [str(s).strip() for s in reel if str(s).strip() and not re.match(r"a personal demotivation", str(s).strip(), re.I)]
        if poster and reel: out.append({"poster": poster, "reel": reel})
    return out

def check_candidate(c, name, others):
    """-> list of reasons it fails (empty = ok)."""
    why = []; poster, reel = c["poster"], c["reel"]; text = " ".join(reel)
    allt = [poster] + reel
    if len(poster) > 110: why.append(f"poster {len(poster)} chars > 110")
    if not 2 <= len(reel) <= 3: why.append("reel must be 2-3 sentences")
    if any(len(s) > 80 for s in reel): why.append("a reel sentence > 80 chars")
    if any(len(s.split()) < 3 for s in reel): why.append("a reel sentence has fewer than 3 words (no one-word punchlines)")
    if len(text) > 175: why.append(f"reel {len(text)} chars > 175")
    for t in allt:
        if re.search(r"\b(he|she|him|her|hers|his|himself|herself)\b", t, re.I): why.append("gendered pronoun")
        if "!" in t: why.append("exclamation mark")
        if re.search(r"[^\x20-\x7E\u2019\u20b9]", t): why.append("emoji or odd character")
        if re.search(r"#\w|https?://|@\w", t): why.append("hashtag/link/handle")
        h = banned_hits(t)
        if h: why.append("banned topic: " + ",".join(h))
    for t in allt + [text]:
        d, m, r = voice_check.too_famous(t)
        if d: why.append(f"too close to a famous line ({r}): {m[:60]}")
    d, m, r = dedupe.check(poster, others, jac=0.5, ratio=0.78)
    if d: why.append("near-duplicate of another candidate")
    bank = json.load(open(os.path.join(ROOT, "bank.json")))
    d, m, r = dedupe.check(poster, [q["text"] for q in bank["quotes"]], jac=0.5, ratio=0.78)
    if d: why.append("too close to a line already in our bank")
    return sorted(set(why))

# ---------------------------------------------------------------- poster
def _font(path, size):
    from PIL import ImageFont; return ImageFont.truetype(path, size)

def render_poster(W, H, line, name, situation, item, light=False):
    import numpy as np
    from PIL import Image, ImageDraw
    import generate as G, art as ART
    s = W / 1080.0; m = int(W * .09)
    if light:
        img = Image.new("RGB", (W, H), (247, 246, 238)); ink, acc, sub = (22, 24, 21), (22, 24, 21), (90, 92, 84)
    else:
        sc = ART.Scene(item, int(item["seed"]), W, H, seconds=9, punch=6.0, text_band=(.26, .74))
        img = Image.fromarray(sc.frame(6.8)); ink, acc, sub = ART.TEXT, ART.ACCENT, (178, 180, 168)
    d = ImageDraw.Draw(img)
    d.text((m, int(H * .055)), "A PERSONAL DEMOTIVATION", font=_font(G.F_MONO_B, int(30 * s)), fill=acc)
    d.rectangle([m, int(H * .055) + int(50 * s), m + int(100 * s), int(H * .055) + int(55 * s)], fill=acc)
    for_txt = ("FOR " + name.upper()) if name else "FOR YOU, SPECIFICALLY"
    f_for = _font(os.path.join(ROOT, "store-site/fonts/Anton.ttf"), int(84 * s))
    d.text((m, int(H * .055) + int(86 * s)), for_txt, font=f_for, fill=ink)
    G.draw_text_block(img, line, (None, None, ink, acc), region=(m, int(H * .28), W - m, int(H * .70)), max_size=int(112 * s) if not light else int(120 * s))
    # re: situation
    f_re = _font(G.F_MONO_B, int(28 * s)); tmp = ImageDraw.Draw(img)
    re_txt = "RE: " + situation.upper(); words, lines_, cur = re_txt.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if tmp.textlength(t, font=f_re) <= W - 2 * m: cur = t
        else: lines_.append(cur); cur = w
    lines_.append(cur)
    y = int(H * .76)
    for l in lines_[:3]: d.text((m, y), l, font=f_re, fill=acc); y += int(42 * s)
    d.rectangle([m, int(H * .89), W - m, int(H * .89) + max(2, int(3 * s))], fill=sub)
    f_ft = _font(G.F_MONO, int(28 * s))
    d.text((m, int(H * .905)), HANDLE, font=f_ft, fill=ink)
    d.text((m, int(H * .905) + int(40 * s)), SITE, font=f_ft, fill=sub)
    return img

# ---------------------------------------------------------------- main
def run(order, situation, name, tone, lines_file=None, pick=1, seed=None):
    order = re.sub(r"[^A-Za-z0-9_-]", "", order)[:48] or "order"
    out = os.path.join(OUT_ROOT, order); os.makedirs(out, exist_ok=True)
    name, situation, tone, probs = intake(situation, name, tone)
    json.dump({"order": order, "name": name, "situation": situation, "tone": tone, "intake_problems": probs}, open(os.path.join(out, "order.json"), "w"), indent=1)
    if probs:
        print("REFUSE (offer a refund or ask the buyer to resubmit):\n - " + "\n - ".join(probs)); return 3
    prompt = build_prompt(situation, name, tone)
    open(os.path.join(out, "PROMPT.md"), "w").write(prompt)
    raw = None
    if lines_file: raw = json.load(open(lines_file))
    elif os.environ.get("GEMINI_API_KEY"): raw = gemini(prompt)
    cands = norm_candidates(raw) if raw else []
    if not cands:
        print(f"No candidates available (no GEMINI_API_KEY or Gemini failed). Prompt written to {out}/PROMPT.md. "
              "Get 5 candidates from any writer, save as JSON and re-run with --lines-file."); return 2
    results, ok = [], []
    for i, c in enumerate(cands[:8]):
        why = check_candidate(c, name, [x["poster"] for x in ok])
        results.append({**c, "rejected": why})
        if not why: ok.append(c)
    json.dump(results, open(os.path.join(out, "candidates.json"), "w"), indent=1, ensure_ascii=False)
    print(f"{len(ok)}/{len(results)} candidates passed the filters")
    if not ok: print("No candidate survived; see candidates.json. Re-run to get a new batch."); return 4
    c = ok[min(max(pick, 1), len(ok)) - 1]
    import art as ART, generate as G, audio as A, hashlib
    seed = seed if seed is not None else int(hashlib.md5(order.encode()).hexdigest(), 16)
    theme = ART.tag({"text": situation + " " + " ".join(c["reel"])})
    intro = f"A personal demotivation, for {name}." if name else "A personal demotivation, just for you."
    item = {"id": "reel", "text": intro + " " + " ".join(c["reel"]), "theme": theme, "seed": seed % 2**31}
    # poster
    p = render_poster(1080, 1350, c["poster"], name, situation, item)
    p.save(os.path.join(out, "poster.jpg"), quality=93, subsampling=0)
    dark = render_poster(1654, 2340, c["poster"], name, situation, item)
    light = render_poster(1654, 2340, c["poster"], name, situation, item, light=True)
    dark.save(os.path.join(out, "poster_A4.pdf"), save_all=True, append_images=[light], resolution=200)
    # reel (voiced, 15-20 s)
    rnd = random.Random(seed)
    moods = ["melancholy", "elevator"] if tone == "gentle" else ["dramatic", "ironic_cheerful"]
    pool = [t for t in A.library() if t["mood"] in moods]; track = rnd.choice(pool)
    plan = {"mode": "voice_music", "voice": rnd.choices(["narrator", "receptionist", "trailer"], weights=[70, 20, 10])[0],
            "track": track, "min_seconds": 15, "max_seconds": 20, "sfx": "none"}
    tmp = os.path.join(out, "_work"); os.makedirs(tmp, exist_ok=True)
    G.make_reel(item, tmp, seed=seed, seconds=15, voice=True, plan=plan)
    meta = json.load(open(os.path.join(tmp, "reel_reel_audio.json")))
    # the grainy master is ~30 MB; re-encode to an email/phone friendly size (about 3-6 MB), audio untouched
    import subprocess
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", os.path.join(tmp, "reel_reel.mp4"), "-c:v", "libx264", "-crf", "27", "-preset", "slow",
                    "-maxrate", "3M", "-bufsize", "6M", "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart", os.path.join(out, "reel.mp4")], check=True)
    import shutil; shutil.rmtree(tmp, ignore_errors=True)
    open(os.path.join(out, "CREDITS.txt"), "w").write("Music in reel.mp4: " + track["credit"] + "\nVoice: Kokoro-82M (Apache-2.0), synthetic voice.\n")
    json.dump({"order": order, "name": name, "situation": situation, "tone": tone, "poster": c["poster"], "reel": item["text"],
               "theme": theme, "reel_audio": meta, "files": ["poster.jpg", "poster_A4.pdf", "reel.mp4", "CREDITS.txt"]},
              open(os.path.join(out, "delivery.json"), "w"), indent=1)
    print("poster line:", c["poster"]); print("reel:", item["text"], f'({meta["seconds"]}s, {meta["mode"]}, {meta["voice"]})')
    print("wrote", out, ":", ", ".join(os.listdir(out))); return 0

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--order", required=True, help="order id, e.g. the Dodo payment id"); ap.add_argument("--situation", required=True)
    ap.add_argument("--name", default=""); ap.add_argument("--tone", default="gentle", help="gentle | savage")
    ap.add_argument("--lines-file"); ap.add_argument("--pick", type=int, default=1); ap.add_argument("--seed", type=int)
    a = ap.parse_args()
    sys.exit(run(a.order, a.situation, a.name, a.tone, a.lines_file, a.pick, a.seed))

if __name__ == "__main__": main()
