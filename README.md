# Daily Dose of Demotivation: autopilot
Fully automatic, free pipeline for Instagram `@the.daily.demotivation`, its Facebook Page and YouTube Shorts `@thedailydemotivation`. Twice a day (10:00 and 19:00 IST), rotating quote images, carousels and voiced reels. No previews, no holds.

```
python3 autopilot.py                 # dry-run the due slot (renders to out/, posts nothing)
python3 autopilot.py --slot 2026-11-29T19:00   # dry-run a specific slot
python3 autopilot.py --live          # post for real (secrets via env only)
python3 autopilot.py --plan 14       # show the next 14 days of formats/picks
python3 generate.py quote|carousel|reel --id q005 --out samples --no-track
python3 dedupe.py                    # audit bank.json for near-duplicates
python3 refill.py                    # weekly bank top-up via Gemini (needs GEMINI_API_KEY; skips without)
```
Modules: `generate.py` (Pillow+ffmpeg images/video), `voice.py` (Edge-TTS voiceover + word timings), `dedupe.py` (similarity gate), `meta_pub.py` (IG + FB, permanent Page token, resumable Reels upload), `yt_upload.py` (YouTube with channel guard + refresh handling), `media_branch.py` (throw-away public URLs for IG images), `autopilot.py` (scheduler, idempotent receipts in `state/`).

## Safety guard
The scheduled workflow does nothing until the repo variable `DRY_RUN` is set to `false`. Manual runs (Actions -> post -> Run workflow) are dry unless "live" is ticked. Platforms whose secrets are missing are skipped, so YouTube can go live before Meta (or vice versa).

## Secrets (repo Settings -> Secrets -> Actions; never commit)
`META_PAGE_TOKEN` (never-expiring Page token), `IG_USER_ID`, `FB_PAGE_ID`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, optional `GEMINI_API_KEY`. See `SETUP.md`.
