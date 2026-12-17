"""Gate every bank line: voice_check (famous lines), dedupe (bank.json + across banks), famous additions.
Usage: python tools/formats_v3/check_banks.py  -> prints flags; exit 1 if any."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
import dedupe, voice_check
BANKS = os.path.join(HERE, "banks")
BANNED = re.compile(r"\b(slack|whatsapp|netflix|instagram|tiktok|youtube|zoom call|microsoft teams|google|apple|iphone|amazon|uber|linkedin|twitter|facebook|reptil|illuminati|elite|cabal|globalist|nwo|5g|vaccine|chemtrail|flat earth|moon landing)\b", re.I)

def lines_of(fmt, it):
    if fmt == "video_reel": return [f"{it['setup']} {it['punch']}"]
    if fmt == "dictionary": return [f"{it['word']}: {it['defn']}"]
    if fmt == "corporate_translator": return [f"{m[3]} means {m[4]}" for m in it["msgs"]]
    if fmt == "poster_carousel": return [f"{s[1]}. {s[2]}" for s in it["slides"][-1:]]
    if fmt == "conspiracy_voice": return [it["voice"]]
    if fmt == "coded_animation": return [f"{it['title']}: {it['segs'][-1][0]} 0.5%"] if it["type"] == "pie" else [f"{it['title']}. {it['body']}"]
    if fmt == "chat_mockup": return [" ".join(t.lstrip('*') for _, t in it["thread"])]
    if fmt == "advent_door": return [it["line"]]
    return []

def all_text(it):
    return json.dumps(it, ensure_ascii=False)

def main():
    bank = json.load(open(os.path.join(ROOT, "bank.json")))
    extra = []
    fa = os.path.join(ROOT, "plans", "famous_additions_2026-12-13.json")
    if os.path.exists(fa):
        j = json.load(open(fa)); extra = [x if isinstance(x, str) else x.get("text", "") for x in (j.get("lines") if isinstance(j, dict) else j)]
    flags, seen = [], []
    for fn in sorted(os.listdir(BANKS)):
        fmt = fn[:-5]; data = json.load(open(os.path.join(BANKS, fn)))
        for it in data["items"]:
            if BANNED.search(all_text(it)): flags.append((it["id"], "banned brand/theory word", BANNED.search(all_text(it)).group(0)))
            for ln in lines_of(fmt, it):
                d, m, why = voice_check.too_famous(ln)
                if d: flags.append((it["id"], f"famous: {why}", m))
                if extra:
                    d, m, why = dedupe.check(ln, extra, jac=0.42, ratio=0.72)
                    if d: flags.append((it["id"], f"famous-additions: {why}", m))
                own = it.get("qid")
                others = [q["text"] for q in bank["quotes"] if q["id"] != own]
                if fmt != "video_reel":
                    d, m, why = dedupe.check(ln, others)
                    if d: flags.append((it["id"], f"bank dup: {why}", m))
                d, m, why = dedupe.check(ln, [s for _, s in seen])
                if d: flags.append((it["id"], f"cross-bank dup: {why}", m))
                seen.append((it["id"], ln))
            if fmt == "coded_animation" and it["type"] == "pie":
                tot = sum(p for _, p in it["segs"])
                if abs(tot - 100) > 0.01: flags.append((it["id"], "pie does not sum to 100", tot))
    for f in flags: print("FLAG", *f)
    print(f"{len(seen)} lines checked, {len(flags)} flags")
    return 1 if flags else 0

if __name__ == "__main__":
    sys.exit(main())
