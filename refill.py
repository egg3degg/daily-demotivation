#!/usr/bin/env python3
"""Weekly bank refill (free). Needs GEMINI_API_KEY (free AI Studio key). Skips quietly if it is not set.
Generates new deadpan lines + carousels with Gemini, then runs them through the dedupe gate (dedupe.py) and a tone filter before adding to bank.json."""
import json, os, re, sys, requests
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
import dedupe
MODEL = os.environ.get("GEMINI_MODEL", "gemini-flash-latest")
BAD = re.compile(r"\b(suicid|kill myself|self.?harm|die\b|death|cancer|depress(ed|ion)|abuse|rape|racis|nazi|drugs?)\b", re.I)

def ask(prompt):
    r = requests.post(f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent",
        headers={"x-goog-api-key": os.environ["GEMINI_API_KEY"]}, timeout=90,
        json={"contents": [{"parts": [{"text": prompt}]}], "generationConfig": {"temperature": 1.0, "responseMimeType": "application/json"}})
    r.raise_for_status(); return json.loads(r.json()["candidates"][0]["content"]["parts"][0]["text"])

def main(n=21):
    if not os.environ.get("GEMINI_API_KEY"): print("GEMINI_API_KEY not set - skipping refill"); return
    bank = json.load(open(os.path.join(ROOT, "bank.json")))
    existing = [q["text"] for q in bank["quotes"]]
    sample = "\n".join(existing[-25:])
    out = ask(f"""Write {n} NEW original deadpan, dry, witty 'demotivational' one-liners (max 110 characters each) in the style below.
Rules: funny and relatable (work, procrastination, adulting, ambition, Mondays, social media). NOT dark, no self-harm, death, illness, politics, religion, or insults of groups.
Do not reuse structures or jokes below. Return JSON: {{"quotes": ["..."], "carousels": [{{"title": "...", "slides": ["cover title", "point", "point", "point", "punchline"]}}]}} with {n} quotes and 3 carousels.
Style samples:\n{sample}""")
    added = 0; nxt = len(bank["quotes"]) + 1
    for t in out.get("quotes", []):
        t = t.strip()
        if BAD.search(t) or not 20 <= len(t) <= 120: continue
        dup, m, why = dedupe.check(t, existing)
        if dup: print("skip dup:", t, "~", m, f"[{why}]"); continue
        bank["quotes"].append({"id": f"q{nxt:03d}", "text": t, "reel_ok": len(t) <= 80}); existing.append(t); nxt += 1; added += 1
    titles = [c["title"] for c in bank["carousels"]]; cn = len(bank["carousels"]) + 1
    for c in out.get("carousels", []):
        s = c.get("slides", [])
        if not (3 <= len(s) <= 5) or BAD.search(" ".join(s)) or dedupe.check(c.get("title", ""), titles, jac=0.6)[0]: continue
        bank["carousels"].append({"id": f"c{cn:03d}", "title": c["title"], "slides": s}); titles.append(c["title"]); cn += 1; added += 1
    json.dump(bank, open(os.path.join(ROOT, "bank.json"), "w"), indent=1, ensure_ascii=False)
    print(f"added {added} items; bank now {len(bank['quotes'])} quotes / {len(bank['carousels'])} carousels")

if __name__ == "__main__": main()
