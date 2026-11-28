import os, sys, json, shutil
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import generate as g, audio as A
bank = g.load_bank(); Q = {q["id"]: q for q in bank["quotes"]}; L = {t["title"]: t for t in A.library()}
jobs = [("q005", {"mode": "voice_music", "voice": "narrator", "track": L["Gymnopedie No 1"]}, "reel_voice_music_narrator"),
        ("q049", {"mode": "music_only", "track": L["Fluffing a Duck"]}, "reel_music_only"),
        ("q045", {"mode": "voice_music", "voice": "receptionist", "track": L["Local Forecast - Elevator"]}, "reel_alt_voice_receptionist"),
        ("q006", {"mode": "voice_music", "voice": "trailer", "track": L["Epic Unease"]}, "reel_alt_voice_trailer")]
# art + SFX samples (python tools/render_samples.py art)
ART_JOBS = [("q056", {"mode": "voice_music", "voice": "narrator", "track": L["Lobby Time"], "sfx": ["typing", "ding"]}, "reel_art_work_voice_typing_ding"),
            ("q034", {"mode": "music_only", "track": L["Impact Prelude"], "sfx": ["whoosh", "subdrop"]}, "reel_art_dreams_music_only_subdrop"),
            ("q058", {"mode": "voice_only", "voice": "trailer", "sfx": ["whoosh", "sad_trombone"]}, "reel_art_money_trailer_trombone"),
            ("q019", {"mode": "voice_music", "voice": "narrator", "track": L["Sad Trio"], "sfx": ["tick", "record_scratch"]}, "reel_art_time_record_scratch")]
if "art" in sys.argv[1:]: jobs = ART_JOBS
out = os.path.join(g.ROOT, "samples")
for qid, plan, name in jobs:
    tmp = f"/tmp/smp_{name}"; os.makedirs(tmp, exist_ok=True)
    files, cap, yt = g.make_reel(Q[qid], tmp, plan=plan)
    shutil.copy(files[0], os.path.join(out, f"{name}.mp4"))
    open(os.path.join(out, f"{name}_caption.txt"), "w").write(f"YOUTUBE_TITLE: {yt}\n\nCAPTION:\n{cap}\n")
    print(name, open(os.path.join(tmp, f"{qid}_reel_audio.json")).read())
