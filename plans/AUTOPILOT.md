# Autopilot — how it runs, and how to improve it

Everything below runs on **GitHub Actions** (free for this public repo) and the free
Cloudflare Worker. No Grok credits are used unless the bot is doing a check-in.
All times are **IST (Asia/Calcutta)**.

## The jobs

| Workflow | When (IST) | What it does |
|---|---|---|
| `post.yml` | 09:00 / 14:00 / 20:00 slots (Worker dispatch 09:05/09:35, 14:05/14:35, 20:05/20:35 + cron backup) | YouTube Short for the slot. Receipts: `state/published.json` |
| `meta-post.yml` | same | Instagram post from the pre-rendered queue (`META_FB=0`, Facebook off). Receipts: `manual_queue/state.json` + `state/used.json` |
| `watchdog.yml` | 09:50, 14:50, 20:50, 23:30 (+ backups 10:20, 15:20, 21:20, 23:50) | Checks every due slot today. A missing receipt is re-dispatched **live once** (`post.yml live=true slot=…`, `meta-post.yml dry_run=false seq=…`); the marker in `state/watchdog.json` stops a second retry. Still missing after that → alert. Also reports duplicate IG/YT posts (never deletes), auth failures, a short queue (dispatches `queue-refill.yml`), a low line bank and stale stats |
| `stats.yml` | 23:00 daily | Pages all Instagram `/media` (no short page cap), pulls per-post insights, keeps a per-post max-seen play count in `plans/metrics/plays_highwater.json` so totals do not drop when Instagram revises a number, and tries account-level profile visits/follows (a denied metric is noted, not a failure). Also YouTube stats (views, likes, comments, subscribers). Writes `plans/metrics/YYYY-MM-DD.json`, `plans/metrics/latest.json` and `plans/review_latest.md`, refreshes `plans/experiment_log_2026-12.*`, applies the kill rule |
| `queue-refill.yml` | Sunday 10:00, and on demand | Re-renders queued still reels whose length no longer matches the config; fills the IG queue to `target_days` from **unused** bank lines only (dedupe + famous-line gates); publishes `queue-media`, then union-merges `manual_queue/state.json` |
| `refill.yml` | Sunday 08:30 | (older job) Gemini line ideas into `bank.json` |

**Alerts:** one GitHub issue labeled `autopilot-alert` (GitHub emails the owner). The
watchdog comments only when the problem set changes and closes the issue after
`close_after_healthy_hours` with no problems.

**Never automatic:** deleting posts, turning Facebook back on, writing new lines,
spending money, outreach.

## The knobs: `config/autopilot.json`

Edit, commit, push. Every job reads it on its next run; no code change needed.
Missing keys fall back to the defaults in `autopilot_config.py` (which reproduce
the behaviour before the config existed).

| Key | Effect |
|---|---|
| `still_seconds_by_slot` | Still-reel length per slot, for IG queue renders **and** YouTube still reels. The length test: 09:00=5s (A1), 14:00=9s (A2), 20:00=7s (A0 control) |
| `still_variant_names`, `control_seconds` | Variant labels by length; the control the kill rule falls back to |
| `yt_format_rotation` | YouTube format rotation across slots/days (`voice_reel`, `music_reel`, `still_reel`) |
| `captions.*` | Short captions: `{line}`, optional `{footnote}` (a short second punch; the default footnote is empty), a short `{cta}` (`Free PDF in bio.`), and 2–3 `{tags}` (`ig_max_hashtags` is 3, hard cap 5). No long body text, no #shorts, no follow-beg. New renders and a `--rewrite-captions` refill pass update `caption.txt`; items due within `swap_protect_hours` are left alone |
| `watchdog.*` | `enabled`, `auto_retry`, `grace_minutes`, `check_duplicates`, `acknowledged_duplicates` (IG shortcodes / YT ids already handled, so they stop alerting), `close_after_healthy_hours`, `stats_stale_hours` |
| `stats.*` | `enabled`, `top_n` |
| `kill_rule.*` | `enabled`, `auto_apply`, `window` (`h24`), `min_n` (6), `plays_ratio` (0.5), `min_avg_watch_s` (3.0), `killed` (decisions so far, written by the job) |
| `theme_mix` | Target share of the future Instagram queue, and of YouTube picks, by theme. philosophy 0.20, work 0.25, money 0 (hard avoid: new fills and rebalances will not pick a money line while any other line exists). Remainder is life/tech. |
| `refill.*` | `enabled`, `format` (`still_reel`), `min_days_left` (7), `target_days` (14), `bank_low_threshold` (20), `protect_hours` (3; queued items due sooner are never re-rendered), `apply_duration_changes`, `apply_theme_mix` (default true), `swap_protect_hours` (24; `--rebalance-themes` / `--rewrite-captions` will not touch items due sooner than this). `--promote-yt-winners N` places the top N YouTube lines from `plans/metrics/latest.json` into far-out slots, skipping any already posted on Instagram. |

## Kill rule (automatic)

From the 24h snapshots in `plans/experiment_log_2026-12.json`: once a non-control
variant has ≥ `min_n` posted still reels, it is dropped if its median plays are below
`plays_ratio` × the median of all still reels, or its median average watch is below
`min_avg_watch_s`. Dropping = its slots in `still_seconds_by_slot` switch to
`control_seconds`, the decision (with the numbers) is appended to `kill_rule.killed`
and to the experiment log, and `queue-refill.yml` re-renders the queued items for
those slots. The control is never dropped.

## How the bot reviews (check-ins)

1. Read `plans/review_latest.md` (and older `plans/metrics/*.json` for trends).
2. Check the open `autopilot-alert` issue, if any: `gh issue list -l autopilot-alert`.
3. Decide changes and make them in `config/autopilot.json` (e.g. lengths, tag core,
   template, refill targets, acknowledged duplicates). Commit with a message that
   says why, then `git pull --rebase && git push`.
4. Anything that changes live captions/format beyond the knobs, deletes posts,
   re-enables Facebook or costs money needs Aranya's yes first.
5. Verify with dry runs:
   `gh workflow run watchdog.yml` (dry by default), `gh workflow run stats.yml`,
   `gh workflow run queue-refill.yml` (plan + one test render).
6. New lines: add to `bank.json` (run `python3 voice_check.py` and `dedupe.py` gates),
   then `gh workflow run queue-refill.yml -f dry_run=false -f force=true` if the queue needs them.
   To swap already-queued items (due after 24h) toward theme_mix, replace avoided
   (money) lines, and optionally place YouTube winners onto Instagram, run locally:
   `python3 tools/queue_refill.py --rebalance-themes --promote-yt-winners 5 --rewrite-captions --plan`
   then without `--plan`. Publish media with `bash tools/publish_queue_media.sh` and
   merge queue state with `python3 tools/save_state.py`.

## 7 Dec 2026 review changes

- Instagram queue: every far-out (due after 24 hours) money-theme slot was swapped to a life or philosophy line. The top YouTube Shorts not already on Instagram were scheduled into those slots. Work stays at about 25%. `theme_mix.money` is 0.
- Captions are short from this date: the line, an optional one-line punch, "Free PDF in bio.", and 2–3 hashtags. Music credits stay at the end (CC-BY). Already-queued items due after 24 hours had `caption.txt` rewritten; nearer slots were not touched.
- Stats: the Instagram media list is fully paged, totals report both raw and max-seen plays (`plans/metrics/plays_highwater.json`), and account-level profile visits/follows are attempted. A copy of the day's metrics is written to `plans/metrics/latest.json`.

## Known gaps

- YouTube average view duration needs the `yt-analytics.readonly` OAuth scope; the
  stored refresh token was minted for upload/read. If the review lists this gap,
  re-consent with that scope added to get it (free).
- GitHub sometimes drops scheduled runs; the Worker covers posting, and the watchdog
  has backup crons, but the watchdog/stats/refill schedules themselves rely on GitHub cron.
