"""Build every formats-v3 sample, write captions (second deadpan line, no CTA), probe each video
(duration, audio, LUFS) and draw the contact sheet. Usage: python tools/formats_v3/make_all.py [only ...]
Env: V3_OUT (default out/formats_v3), V3_ASSETS (asset cache), KOKORO_DIR (Kokoro model dir)."""
import json, sys
from common import *
import video_reel, dictionary, corporate_translator, poster_carousel, conspiracy_voice, coded_animation, chat_mockup, contact_sheet

CAPTIONS = {
    "video_reel": ("The plans are fine. They're just in a better place now.", ["#sundayscaries"]),
    "dictionary": ("Also known as: the creative process.", ["#deadline", "#worklife"]),
    "corporate_translator": ("Translation is free. Leaving at six is not.", ["#corporatelife"]),
    "poster_carousel": ("The view from the top is mostly a projector.", ["#officehumor"]),
    "conspiracy_voice": ("Nobody has ever left a quick sync. Draw your own conclusions.", ["#meetings"]),
    "coded_animation": ("The 0.5% was a reply that said \u201cnoted, thanks.\u201d / Restarting since 2019.", ["#mondaymood"]),
    "chat_mockup": ("Future You says hi. Then cancels.", ["#newyearsresolution"]),
}

def main(only=()):
    rep = {}
    run = lambda k: not only or k in only
    if run("video_reel"): p, tp = video_reel.build(); rep["video_reel"] = dict(probe(p), punch_s=round(tp, 2))
    if run("dictionary"):
        s = dictionary.still(); p, tp = dictionary.reel(); rep["dictionary"] = dict(probe(p), punch_s=round(tp, 2), still=s)
    if run("corporate_translator"):
        c = corporate_translator.carousel(); p, tp, _ = corporate_translator.reel(); rep["corporate_translator"] = dict(probe(p), punch_s=round(tp, 2), carousel=c)
    if run("poster_carousel"): rep["poster_carousel"] = dict(slides=poster_carousel.carousel())
    if run("conspiracy_voice"): p, tp = conspiracy_voice.reel(); rep["conspiracy_voice"] = dict(probe(p), punch_s=round(tp, 2))
    if run("coded_animation"):
        p, tp = coded_animation.weekend_pie(); rep["coded_animation_weekend_pie"] = dict(probe(p), punch_s=round(tp, 2))
        p, tp = coded_animation.motivation_loading(); rep["coded_animation_motivation_loading"] = dict(probe(p), punch_s=round(tp, 2))
    if run("chat_mockup"): p, tp, _ = chat_mockup.reel(); rep["chat_mockup"] = dict(probe(p), punch_s=round(tp, 2))
    for k, (cap, tags) in CAPTIONS.items():
        if run(k): save_caption(k, cap, tags)
    old = {}
    rp = out_path("report.json")
    if os.path.exists(rp): old = json.load(open(rp))
    old.update(rep); json.dump(old, open(rp, "w"), indent=1)
    print(json.dumps(rep, indent=1)); print(contact_sheet.build())

if __name__ == "__main__":
    main(sys.argv[1:])
