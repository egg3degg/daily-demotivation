#!/usr/bin/env python3
"""No-copying gate: flags lines too close to well-known quotes/posters (voice/famous.json) or to each other.
  python3 voice_check.py            # audit the whole bank
  python3 voice_check.py "a line"   # check one candidate"""
import json, os, sys
ROOT = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, ROOT)
import dedupe
FAMOUS = json.load(open(os.path.join(ROOT, "voice", "famous.json")))["lines"]

def too_famous(text):
    """Stricter than the bank dedupe: a borrowed proverb is fine as a setup only if the punchline is ours,
    so we flag high keyword overlap or near-identical wording against famous lines."""
    return dedupe.check(text, FAMOUS, jac=0.42, ratio=0.72)

if __name__ == "__main__":
    if len(sys.argv) > 1:
        d, m, why = too_famous(" ".join(sys.argv[1:])); print("TOO CLOSE:" if d else "ok", m, why); sys.exit(1 if d else 0)
    bank = json.load(open(os.path.join(ROOT, "bank.json"))); n = 0
    for q in bank["quotes"]:
        d, m, why = too_famous(q["text"])
        if d: n += 1; print(f"{q['id']} {q['text']}\n     ~ {m} [{why}]")
    print(f"{len(bank['quotes'])} quotes checked, {n} too close to famous lines")
