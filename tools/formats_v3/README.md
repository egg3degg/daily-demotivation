# formats v3: motion-first samples

Built 13 Dec 2026 for the "posts are boring" review, and updated with `plans/competitor_research_2026-12-13.md`: a POV or situation hook on frame one, motion by default, length set by the content, familiar-object staging, one recurring deadpan "System" voice, and series labels on screen. Captions are a second deadpan line with no CTA.

**Look:** off-black #141413, bone #ECE7DE, one brick accent #B23A2A. DM Serif Display for titles, Inter for body text, and Space Mono only for "document" textures. A small @the.daily.demotivation mark. Reels are 1080x1920 with text kept inside y 250–1490 and x 96–930, clear of the IG/YT UI. Carousels are 1080x1350.
**Sound:** Kokoro voice, Kevin MacLeod music (CC BY) ducked under the voice and dipped on the punch, and synthesised CC0 hits. Each reel is normalised to -14 LUFS with true peak about -2 dBTP.

| Format | Script | Output |
|---|---|---|
| video_reel | `video_reel.py` | stock clip, push-in and grade, setup at 0 s, punch beat at ~2.2 s |
| dictionary | `dictionary.py` | reel (paper entry) plus a 1080x1350 post-card still |
| corporate_translator | `corporate_translator.py` | team-chat mock-up reel plus a 5-slide carousel |
| poster_carousel | `poster_carousel.py` | 4 classic posters, with the flip on the last |
| conspiracy_voice | `conspiracy_voice.py` | slow zoom, redacted memo, red string |
| coded_animation | `coded_animation.py` | (a) weekend pie chart, (b) motivation loading bar + "Update required" |
| chat_mockup | `chat_mockup.py` | "Texts From Future You" phone chat |

Run everything:
```
pip install -r requirements.txt      # Pillow, numpy, kokoro-onnx, soundfile (ffmpeg comes with the runner)
python tools/formats_v3/make_all.py  # or: make_all.py dictionary chat_mockup ...
```
Env: `V3_OUT` (default `out/formats_v3`), `V3_ASSETS` (asset cache, default `out/formats_v3_assets`), `KOKORO_DIR` (default `models/`).
Every script takes its copy from a dict or list at the top of the file (LINE, ENTRY, MSGS, SLIDES, COPY, PIE/LOAD, THREAD). To automate a format, feed those from the bank and the planner.

## Plugging into the workflows (not done: nothing live was changed)
- **post.yml (YouTube Shorts):** it already installs `requirements.txt` and caches the Kokoro model. Add an `actions/cache` step for `out/formats_v3_assets`, keyed on `hashFiles('tools/formats_v3/fetch_assets.py')`. Then let `autopilot.py` pick a v3 format for each slot (for example a `format` field in `config/`), call the matching `build()`/`reel()` with the line's fields, and pass the mp4 to `yt_upload.py` as it does today. Carousels and stills are IG-only.
- **meta-post.yml (IG/FB):** this posts pre-rendered media from `manual_queue/` (queue-media branch). Have `tools/manual_queue.py` call the v3 renderers when it builds the queue. Reels go in as the reel item, and `corporate_translator.carousel()` / `poster_carousel.carousel()` output goes in as a carousel item, which manual_queue already supports. Use `caption.txt` as the caption body, plus the music credit line from CREDITS.md. meta-post.yml itself needs no change.
- Rendering cost on a 2-core runner is roughly 1–3 min per reel (Pillow frames). That's fine for the daily queue build.

## Live (from 14 Dec 2026 20:00 IST)

- `v3.py` is the runtime: `format_for(platform, slot)` rotates the seven formats over the 09/14/20 IST slots from
  `config/autopilot.json` → `v3.start` (YouTube offset 0, Instagram offset `v3.ig_offset`), `pick_item` takes the
  least-used bank item (never the same item on both platforms within 3 days; video_reel never reuses a line already
  posted on that platform), `render_slot` renders `reel.mp4` (or `slide_N.jpg` for the Instagram poster carousel)
  plus captions with the Kevin MacLeod CC BY credit and a short CC0/PD visual credit where stock is used.
- YouTube: `autopilot.py` uses v3 for every scheduled slot at/after `v3.start` (receipt keeps `v3: {format, item}`
  so a retry re-renders the same post). `python3 tools/formats_v3/v3.py plan 7` prints both platforms' plan.
- Instagram: `tools/queue_refill.py` fills with v3 when `refill.format` is `"v3"`, and `--v3-swap` re-renders
  unposted items due after `swap_protect_hours` (queue format `v3_<name>`, posted by `kind` reel/carousel).
- If Commons can't be reached at render time, asset formats fall back to a code-drawn format (never a failed post).
- Banks: `banks/*.json`; gate every new line with `python3 tools/formats_v3/check_banks.py` (famous-line, dedupe
  against bank.json and across banks, banned brand/conspiracy words) and a web search of its key phrase.
