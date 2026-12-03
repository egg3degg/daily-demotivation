#!/usr/bin/env python3
"""One-off: 2026-12-03 humour/sarcasm craft upgrade. Reworks weak unposted/unqueued lines (ids kept) and appends new lines.
Writes voice/craft_upgrade_2026-12-03.json (before/after record + technique + work tag). Idempotent: refuses to run twice."""
import json, os, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0, ROOT)
REC = os.path.join(ROOT, "voice", "craft_upgrade_2026-12-03.json")
if os.path.exists(REC): sys.exit("already applied")

# id: (new text, technique, work?)
REWORK = {
 "q003": ("Follow your dreams. They moved out and left no forwarding address.", "precise mundane detail", False),
 "q010": ("Your potential is limitless. Your stamina has a fair-use policy.", "jargon transplant", False),
 "q011": ("Every expert was once a beginner. Now they sell the beginner's course.", "reversal, punch up at gurus", False),
 "q013": ("Rome wasn't built in a day. The invoice took centuries.", "proverb setup, bathos", False),
 "q014": ("Nothing is impossible. It just needs a form, in triplicate, by Friday.", "bureaucratic logic", True),
 "q015": ("Think outside the box. Then tick the box marked 'Other'.", "literalism, bureaucratic logic", True),
 "q017": ("Start each day with gratitude. Your inbox has started without you.", "misdirection", True),
 "q020": ("Stay positive. Someone has to, and your bank balance won't.", "personified system", False),
 "q025": ("Your only limit is you. And Legal. And the budget. Mostly the budget.", "rule of three plus tag", True),
 "q026": ("Today's goal: one thing. The to-do list has submitted forty.", "bureaucratic personification", False),
 "q029": ("Make today count. Your step counter will, and it's judgemental.", "personified gadget, last-word sting", False),
 "q030": ("You can't pour from an empty cup. Your manager would like you to try.", "proverb setup, punch up", True),
 "q031": ("Opportunity knocks once. Then sends a reminder, a survey and an upsell.", "escalation, rule of three", False),
 "q035": ("Don't count the days. Your subscription already does, to the second.", "precise detail", False),
 "q039": ("Smile. It's in the job description, just under 'other duties'.", "corporate literalism", True),
 "q042": ("The grass is always greener. The lawn-care company saw to that.", "follow the money, last-word reveal", False),
 "q043": ("Happiness is a choice. Like most choices now, it's behind a login.", "bathos", False),
 "q044": ("Take it one day at a time. The bills have opted for all at once.", "antithesis", False),
 "q046": ("Pressure makes diamonds. Mostly for the people applying it.", "reversal, punch up", False),
 "q047": ("Chase your passion. It was last seen leaving with someone richer.", "personification, understatement", False),
 "q048": ("Not all who wander are lost. Some are looking for meeting room 4B.", "quote setup, precise mundane detail", True),
 "q051": ("You're one in a million. Unfortunately, so is your CV.", "reversal", True),
 "q053": ("Make your future self proud. They're currently on hold.", "bathos", False),
 "q054": ("Rise and grind. Coffee beans hear that too, and look at them.", "literalism, absurd turn", False),
 "q055": ("Everyone gets 24 hours. Some get theirs delivered, with staff.", "reveal in last words, punch up", False),
 "q056": ("Plan your work, then work your plan. The plan has been restructured.", "corporate deflation", True),
 "q057": ("Teamwork makes the dream work. The credit goes on one name.", "antithesis, punch up", True),
 "q063": ("Productivity apps: twelve ways to organise the work you aren't doing.", "precise number, reversal", False),
 "q064": ("Be so good they can't ignore you. They'll manage. They're professionals.", "understatement", True),
 "q066": ("A goal without a plan is a wish. A plan without a budget is a slide.", "Wildean antithesis", True),
 "q067": ("Don't quit your daydream. It's the only job with no meetings.", "reframe", True),
 "q068": ("Set boundaries. Then watch them get scheduled over.", "literalism", True),
 "q070": ("Be fearless. Except, perhaps, of 'got a minute?'", "suppressed dread, last-word sting", True),
 "q072": ("Breathe in confidence. Breathe out doubt. Hold for the next available agent.", "bathos, register clash", False),
 "q074": ("Life is short. The cookie banner, somehow, is longer.", "precise mundane detail", False),
}
NEW = [
 # work / office
 ("Your out-of-office reply has a better work-life balance than you do.", "personification", True),
 ("The meeting ran long, like a guest who had brought his own slippers.", "Wodehouse simile", True),
 ("The new manager has a vision. It looks a lot like your weekend.", "reveal", True),
 ("Mandatory fun starts at 4 PM. Attendance will be measured, as will joy.", "bureaucratic logic", True),
 ("'Per my last email' is corporate for 'I have kept the receipts'.", "euphemism-bust", True),
 ("Team-building worked. Everyone now agrees about the team-building.", "reversal", True),
 ("Your manager has an open-door policy and a closed-mind procedure.", "Wildean antithesis", True),
 ("A pizza party is how a company says 'thank you' without saying 'raise'.", "euphemism-bust", True),
 ("The strategy deck had forty slides and one idea, which was the logo.", "precise detail, bathos", True),
 ("Every 'quick sync' is a long ask wearing a small hat.", "Wodehouse personification", True),
 ("'We're all in this together', wrote the CEO, from somewhere warmer.", "understatement, punch up", True),
 ("The office plant got promoted. It now has a bigger pot.", "bathos", True),
 ("The all-hands meeting was a success. Several hands were present.", "British understatement", True),
 ("The reorg plan was as clear as a group chat about splitting the bill.", "elaborate polite simile", True),
 # universal
 ("'No problem at all,' you say, the way a kettle says it's fine.", "suppressed rage simile", False),
 ("Life is a journey. Mostly the part where you wait for the replacement bus.", "bathos", False),
 ("Adulthood: realising the grown-ups were also guessing, just with a mortgage.", "reveal", False),
 ("Your phone knows you better than anyone, and it's selling the notes.", "punch up at tech", False),
 ("Every app wants to be your friend. Friends rarely bill monthly.", "antithesis", False),
 ("The universe is vast, ancient and indifferent. Rather like the help desk.", "cosmic deflation", False),
 ("Starlight takes millennia to reach you. Your refund, slightly longer.", "cosmic deflation", False),
 ("The brain is the most complex thing in the universe. Mine stores jingles.", "cosmic deflation, self-deprecation", False),
 ("Your password must contain a capital, a symbol and the soul of a poet.", "escalation, rule of three", False),
 ("'We value your privacy,' said the cookie banner, like a pickpocket.", "Wodehouse simile", False),
 ("The gym membership is going well. It hasn't seen me, and it's thriving.", "reversal", False),
 ("Self-improvement is a booming industry. The self remains roughly the same.", "Wildean inversion", False),
 ("Your rent went up. The ceiling, regrettably, did not.", "British understatement", False),
 ("'Cosy', said the listing. 'Cupboard', said the tape measure.", "dialogue antithesis", False),
 ("Your bank cares about you. It says so in the fee notification.", "last-word sting", False),
 ("Interest rates went up. Interest in your savings did not.", "pun, antithesis", False),
 ("Influencers wake at 5 AM, journal, meditate, then film it. Twice.", "tag", False),
 ("Hustle culture: working weekends for a man who owns a weekend home.", "punch up, reveal", False),
 ("The economy is resilient. You, it has been decided, will be the resilience.", "bureaucratic passive voice", False),
 ("Your subscription renews automatically. Your enthusiasm does not.", "Wildean antithesis", False),
 ("Dinner parties are job interviews with dessert.", "reframe", False),
 ("Hope is the thing with feathers. Insurance is the thing with exclusions.", "borrowed setup, antithesis", False),
 ("Nostalgia is the past with the prices taken out.", "epigram", False),
 ("The weekend was lovely. It lasted roughly as long as a sneeze.", "simile, understatement", False),
 ("Sunday evening is just Monday doing a soundcheck.", "personification", False),
 ("Happiness can't be bought. It can be leased, subject to conditions.", "legalese", False),
 ("Fortune favours the bold. Fortune's lawyers favour the small print.", "proverb setup, escalation", False),
 ("Patience is a virtue. It's also your airline's entire business model.", "reframe, punch up", False),
 ("Your data has travelled more than you have this year.", "precise mundane", False),
 ("Seize the day. The day has a strict returns policy.", "jargon transplant", False),
 ("'Thank you for holding,' said the recording, with the warmth of a parking meter.", "Wodehouse simile", False),
 ("Every 'limited time offer' has been limited since about 2009.", "precise detail", False),
 ("Same price, fewer crisps. The bag has never looked happier.", "personification", False),
 ("Early adopters pay double to find the bugs for everyone else.", "reveal", False),
 ("New Year's resolutions are January's opening offer.", "jargon transplant", False),
 ("The house is a forever home. The mortgage agrees: forever.", "repetition, last-word sting", False),
 ("Experts say rest is vital. The experts are not hiring.", "misdirection", False),
 ("Online reviews: four stars from people who were paid in a fifth.", "reveal", False),
]
bank = json.load(open(os.path.join(ROOT, "bank.json")))
by = {q["id"]: q for q in bank["quotes"]}
rec = {"date": "2026-12-03", "reworked": [], "added": []}
for i, (t, tech, work) in REWORK.items():
    q = by[i]; rec["reworked"].append({"id": i, "before": q["text"], "after": t, "technique": tech, "work": work})
    q["text"] = t; q["reel_ok"] = len(t) <= 80
nxt = len(bank["quotes"]) + 1
for t, tech, work in NEW:
    i = f"q{nxt:03d}"; nxt += 1
    bank["quotes"].append({"id": i, "text": t, "reel_ok": len(t) <= 80})
    rec["added"].append({"id": i, "text": t, "technique": tech, "work": work})
json.dump(bank, open(os.path.join(ROOT, "bank.json"), "w"), indent=1, ensure_ascii=False)
json.dump(rec, open(REC, "w"), indent=1, ensure_ascii=False)
print(len(REWORK), "reworked,", len(NEW), "added; bank", len(bank["quotes"]))
