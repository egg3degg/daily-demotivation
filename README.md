# Daily Dose of Demotivation: autopilot
Free pipeline for Instagram `@the.daily.demotivation`, its Facebook Page and YouTube Shorts `@thedailydemotivation`. Three times a day (09:00, 14:00 and 20:00 IST). YouTube Shorts, Instagram and the Facebook Page all post automatically from GitHub Actions. The IG/FB queue rotates six formats (voice reel, music-only reel, 7s still reel, carousel, quote image, hot take) so we can see what performs. No previews, no holds.

```
python3 autopilot.py                 # dry-run the due YouTube slot (renders to out/, posts nothing)
python3 autopilot.py --slot 2026-11-29T09:00   # dry-run a specific slot
python3 autopilot.py --live          # post for real (secrets via env only)
python3 autopilot.py --plan 14       # show the next 14 days of YouTube reel picks
python3 tools/manual_queue.py fill --n 21   # pre-render a week of IG/FB posts (format experiment rotation)
python3 tools/manual_queue.py week          # print the planned IG/FB schedule
python3 tools/manual_queue.py next          # JSON for the oldest unposted item (format + file paths)
python3 tools/manual_queue.py done 1 --ig URL --fb URL
python3 tools/manual_queue.py stats         # posted items by format, with URLs and insights, for the weekly review
python3 tools/meta_post.py 1 --dry-run      # create IG containers only (no publish)
python3 tools/meta_post.py 1                # publish seq 1 to IG + Facebook, then mark done
python3 tools/meta_insights.py              # pull reach/plays/likes/saves/shares into stats
python3 tools/meta_ci.py --dry-run         # auth + resolve the next IG/FB item; do not publish
python3 tools/meta_ci.py                  # post the due IG/FB slot if any (same-day catch-up)
bash tools/publish_queue_media.sh         # force-push pre-rendered queue media to the queue-media branch
python3 generate.py quote|carousel|reel --id q005 --out samples --no-track
python3 dedupe.py                    # audit bank.json for near-duplicates
python3 refill.py                    # weekly bank top-up via Gemini (needs GEMINI_API_KEY; skips without)
```
Modules: `generate.py` (Pillow+ffmpeg images/video), `voice.py` (Edge-TTS voiceover + word timings), `dedupe.py` (similarity gate), `meta_pub.py` (IG + FB, permanent Page token, resumable Reels upload), `yt_upload.py` (YouTube with channel guard + refresh handling), `media_branch.py` (throw-away public URLs for IG images), `autopilot.py` (scheduler, idempotent receipts in `state/`).

## Safety guard
The scheduled YouTube workflow (`post.yml`) does nothing until the repo variable `DRY_RUN` is set to `false`. Manual YouTube runs (Actions → post → Run workflow) are dry unless "live" is ticked.

The Instagram + Facebook workflow (`meta-post.yml`) is independent. Scheduled runs post for real, but only for slots at or after `META_CUTOVER` (default `2026-11-30T20:00` IST). Manual runs default to dry-run (authenticate, resolve the next item, create IG containers, do not publish). A Cloudflare Worker (`cf-dispatcher/`) also workflow_dispatch-es both IG/FB (`dry_run=false`) and YouTube (`live=true`) at 09:05/09:35, 14:05/14:35 and 20:05/20:35 IST, because GitHub's schedule trigger has dropped runs on this repo. GitHub cron is kept as a backup; receipts and a Graph lookup make duplicate triggers safe. The Worker needs a fine-grained `GH_DISPATCH_TOKEN` (see `cf-dispatcher/README.md`). Pre-rendered media lives on the orphan `queue-media` branch, not on `main`.

## Secrets (repo Settings -> Secrets -> Actions; never commit)
`META_PAGE_TOKEN` (never-expiring Page token), `IG_USER_ID`, `FB_PAGE_ID`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, optional `GEMINI_API_KEY`. See `SETUP.md`.

## Audio
Reels pick an audio mode per slot: **voice + music 45%**, **music only 45%** (words land on the beat), **voice only 10%**, never the same mode 3 times in a row.
Voices (Kokoro-82M, Apache-2.0, runs on CPU in Actions; model cached): `narrator` (signature dry British blend, 70%), `receptionist` (calm, unbothered, 20%), `trailer` (movie-trailer deadpan, 10%). Deadpan delivery = slow speed, phrase-by-phrase synthesis, longer pause before the punchline. Edge-TTS is the fallback.
Music: 12 Kevin MacLeod (incompetech.com) excerpts, CC BY 4.0, in 4 moods (melancholy, ironic_cheerful, dramatic, elevator). The credit line is appended automatically to every caption/description. See `music/CREDITS.md`.
Mix: sidechain ducking under the voice, fades, loudnorm to -14 LUFS / -1.5 dBTP. Rebuild the library with `tools/build_music.py`; re-render samples with `tools/render_samples.py`.

## Art and SFX
- **Art** (`art.py`): each reel line is tagged with a theme (work, money, time, dreams, sleep, journey, tech, gym, love, general) and gets a matching animated background in the brand palette (near-black + lime line art: spreadsheet + unread mail, falling chart, spinning clock + crossed-out Monday, starfield + moon, draining battery, synthwave road, stuck loading bar, backwards progress bar, chat bubbles + cracking heart). Grain, vignette, a darkened text band for readability, and a 3-frame glitch on the punchline. Optional image library: see `art/README.md`.
- **SFX** (`sfx/`, built by `tools/build_sfx.py`): 8 sounds synthesized from scratch (whoosh, sub-drop, ding, typing, clock tick, record scratch, sad trombone, office room tone), our own work, CC0. Used sparingly: ~40% of reels get none; others get at most one texture cue and one punchline cue, mixed into the bed and ducked under the voice. The record-scratch gag stops the music before the punchline and lets it creep back after.

## Brand voice
`BRAND_VOICE.md` is the writing guide (mission, rules, techniques with sources, banned clichés, no-copying rule). The weekly Gemini refill sends it to the model in full, and every new line must pass `voice_check.py` (similarity to well-known quotes/posters in `voice/famous.json`) and `dedupe.py` (similarity to our own bank). Audit log: `voice/AUDIT_2026-11-28.md`.
