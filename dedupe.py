"""Similarity / dedupe gate for the quote bank (ported from my-youtube-bot deduplication_engine.py tiers:
exact/substring, keyword Jaccard, plus difflib ratio and same-opening check; the LLM tier is optional in refill.py)."""
import re, difflib
STOP = set("a an the and or but if then to of in on at for is are was be it its you your i we they he she this that with as by from not no so do does just will can than".split())

def norm(t): return re.sub(r"[^a-z0-9 ]", "", t.lower().replace("’", "'"))
def keywords(t): return {w for w in norm(t).split() if w not in STOP and len(w) > 2}
def jaccard(a, b):
    A, B = keywords(a), keywords(b)
    return len(A & B) / len(A | B) if A | B else 0.0

def check(candidate, existing, jac=0.5, ratio=0.78):
    """-> (is_dup, matched_text, reason)"""
    c = norm(candidate)
    for e in existing:
        n = norm(e)
        if c == n or (len(c) > 25 and (c in n or n in c)): return True, e, "exact/substring"
        if jaccard(candidate, e) >= jac: return True, e, f"keyword Jaccard >= {jac}"
        if difflib.SequenceMatcher(None, c, n).ratio() >= ratio: return True, e, f"text ratio >= {ratio}"
        if len(c.split()) >= 6 and c.split()[:6] == n.split()[:6]: return True, e, "same 6-word opening"
    return False, "", ""

def audit(texts, **kw):
    pairs = []
    for i, t in enumerate(texts):
        d, m, why = check(t, texts[:i], **kw)
        if d: pairs.append((t, m, why))
    return pairs

if __name__ == "__main__":
    import json, os
    bank = json.load(open(os.path.join(os.path.dirname(__file__), "bank.json")))
    items = [q["text"] for q in bank["quotes"]]
    bad = audit(items)
    print(f"{len(items)} quotes, {len(bad)} near-duplicates")
    for t, m, why in bad: print(" -", t, "\n   ~", m, f"[{why}]")
