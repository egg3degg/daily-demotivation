# Your 2026, Unwrapped

A free, shareable web toy for Daily Dose of Demotivation (@the.daily.demotivation). It's a deadpan, generic "year in review" parody and the first merged version of "Demotivate Me".

**Live:** https://demotivation.shaolinpanda.com/unwrapped/ (static files on GitHub Pages, repo egg3degg/daily-demotivation-store, `unwrapped/`). The earlier workers.dev URL is disabled.

## What it does
- Optional first name plus 4 multiple-choice answers (days, phone habit, gym status, January resolution).
- 6 swipeable story cards with invented stats. The numbers are seeded from the answers, so the same answers give the same year.
- The final card shows a summary, a 2027 forecast and "All stats made up. Like your 2026 plans.", a **Save / share image** button (1080×1920 PNG drawn on a canvas in the browser, watermark @the.daily.demotivation, Web Share API with download fallback) and a **Demotivate me about 2027** box that uses local templates.
- No AI APIs, no analytics, no cookies or storage, no network calls after load (CSP `connect-src 'none'`), no sign-up.

## Files
- `public/`: the static site (index.html, style.css, app.js, lines.js, subset woff2 fonts: DM Serif Display, Inter, Space Mono, all OFL).
- `lines.json`: the source of the 86 original lines. `public/lines.js` is generated from it:
  `{ echo '/* Generated from lines.json. All lines original. */'; printf 'window.DDD_LINES = '; cat lines.json; echo ';'; } > public/lines.js`
- `deploy/`: `build_worker.py` inlines `public/` into `worker.js`, a single Worker with no KV or assets binding. Upload it with a PUT to `/accounts/{id}/workers/scripts/ddd-unwrapped` (Cloudflare API or MCP) or with `wrangler deploy deploy/worker.js --name ddd-unwrapped`.
- `promo/`: `capture.py` takes Playwright screenshots of the real toy, and `make_promo.py` turns them into two 1080×1920 reels with the formats v3 helpers (`tools/formats_v3/common.py`). The rendered MP4s are not committed and are **not** in any posting queue.
- `tests/`: `test_flow.py` runs the end-to-end flow and `sweep_share.py` checks the share-image layout for all 400 answer combinations.

## Lines gate
Every line was checked with `voice_check.py` (famous lines), with `dedupe.py` against bank.json, `plans/famous_additions_2026-12-13.json` and all v3 banks, and for brand words. Two lines were flagged and rewritten ("could have been an email" was too close to a famous line, and "calendar has other plans" too close to the bank). One line repeats the existing v3 punchline "Same you. Better excuses.", as the brief asked.
