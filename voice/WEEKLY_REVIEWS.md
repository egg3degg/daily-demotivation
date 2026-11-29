# Weekly reviews — Daily Dose of Demotivation

## 2026-11-29 (Sun, ~18:00 IST) — launch week, review #1

**Sample warning:** brand launched 28–29 Nov. Only 3 IG/FB posts and 1 YouTube Short exist, all <24 h old.
Nothing below is statistically meaningful; no format decisions were made from it.

### Numbers (pulled 29 Nov ~18:00 IST)

| Post | Format | Posted (IST) | IG reach | IG views | IG likes | saves | shares | IG avg watch | FB reach/plays/reactions |
|---|---|---|---|---|---|---|---|---|---|
| 022 q106 (bonus test) | still_reel 7 s | 29 Nov 00:32 | 51 | 61 | 0 | 0 | 0 | 3.3 s | 0 / 0 / 0 |
| 001 q006 | music_reel 8 s | 29 Nov 08:55 | 9 | 14 | 1 | 0 | 0 | 3.4 s | 0 / 0 / 0 |
| 002 q018 | quote image | 29 Nov 13:55 | 0 | 0 | 0 | 0 | 0 | — | 0 / 0 / 0 |

- YouTube (public page; no local YT API creds — they live only in GitHub secrets): 1 Short, `E_GqW6nMfLs` "Don't watch the clock…" (manual, 28 Nov 21:46 IST) — 66 views, 1 like.
- Followers: IG 1 (media_count 5), FB Page 0. No change measurable yet.

### Read
- IG reels > IG image so far (61 & 14 views vs 0), but the still reel had ~17 h vs the quote's ~4 h. Too early for a winner/loser.
- IG avg watch ~3.4 s on 7–8 s reels: viewers leave before the punchline lands. Watch this on voice reels (tonight 20:00).
- FB shows zero distribution on everything (new Page, 0 followers) — expected, not a content signal.

### Changes made
1. **YouTube cron was missing slots.** GitHub dropped the 09:00/14:00 IST scheduled runs on 29 Nov; the only scheduled run fired at 17:46 IST and hit "no slot due now" (110-min window). Only 1 Short exists. Fix: workflow now runs every 30 min (`17,47 3-18 * * *` UTC) and `autopilot.due_slot` keeps the latest started slot due until the next slot starts; receipts still prevent doubles; an overtaken slot is skipped, never double-posted.
2. **Hashtag fix:** IG/FB reel captions carried `#shorts` (YouTube-only tag). `manual_queue.build_caption` now uses `#reels`; 11 queued reel captions rewritten. YouTube captions (generate.py) keep `#shorts`.
3. **FB insights fixed:** `tools/meta_insights.py` used metrics Graph v25 removed (`post_impressions*`, `post_engaged_users`) and queried video ids at the wrong level → always empty. Now uses `<page>_<post>` ids with `post_media_view`, `post_total_media_view_unique`, `post_reactions_by_type_total`, `post_clicks`, plus `/video_insights` `fb_reels_total_plays` for reels.
4. Queue: rendered Sun 6 Dec (q088 music_reel, q033 quote, q065 voice_reel) → 21 posts for Mon 30 Nov–Sun 6 Dec plus tonight's q023.
5. Format mix unchanged (data too thin). hot_take stays the experimental slot (2/week). No bank lines rewritten; `voice_check.py`: 108/108 ok, queued new lines ok.

### Next review should check
- Voice vs music vs still reel views and avg watch time once each has ≥3 posts.
- Quote image reach at 24 h+ (0 at 4 h may be insights lag).
- Whether the 30-min YT cron produced 3 Shorts/day (state/published.json receipts).
