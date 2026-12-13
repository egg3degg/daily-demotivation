# Daily Dose of Demotivation: full handoff

**Repo:** <https://github.com/egg3degg/daily-demotivation> (public, default branch `main`)
**Written:** Mon 7 Dec 2026, about 13:45 IST (UTC+5:30). **Updated:** Sun 13 Dec 2026, about 19:30 IST, with the 13 Dec content reset and formats v3 (see section 8A). All times below are IST unless marked UTC.
**Audience:** a coding-capable agent (Hermes, under WSL on the owner's Windows PC) that is taking this project over completely. You have no access to the previous operator's chat history or memory, so everything you need is here or in the files this document points to.
**Convention:** "the owner" is the person who owns the accounts and gives approvals. There are **no secret values** in this file, only secret *names*.

---

## 1. Summary and what "healthy" looks like

Daily Dose of Demotivation is a deadpan, anti-motivation humour brand: one-line "motivational" posters that deflate themselves ("Time flies. Mostly when you had plans for it."). **Since 13 Dec 2026 the writing is "honest truth" humour** (one specific, true observation about a moment people have lived, after Carlin, Taleb, Orwell and others; section 8A), and **from 14 Dec 2026 20:00 IST the still cards are replaced by a rotation of seven motion-first formats** (formats v3, section 8A). It runs as a **free, fully automatic pipeline**: three posts a day (09:00, 14:00, 20:00 IST) to Instagram `@the.daily.demotivation` and YouTube Shorts `@thedailydemotivation`, driven by GitHub Actions, nudged by a Cloudflare Worker, supervised by a watchdog, and measured by a daily stats job. The product side is a $7 / ₹299 PDF bundle on Dodo Payments plus a free "Permission Slip to Quit" PDF behind an email form. A paid "Personal Demotivation Roast" service is built but not launched.

Goal today: grow reach and followers (Instagram has 0 followers and very low reach; YouTube is growing slowly), without spending money and without breaking brand rules.

**Healthy means all of these are true:**

- Every slot of today has a YouTube receipt in `state/published.json` and an Instagram receipt (`status: "posted"` with an `ig` URL) in `manual_queue/state.json`. Nothing is more than about 40 minutes late.
- `gh run list` shows the latest `post`, `meta-post`, `watchdog` and `stats` runs as `success`.
- No open GitHub issue labelled `autopilot-alert` (see the note on stale issue #2 in section 9).
- The Instagram queue has at least 7 days left (`queue_days_left` in `state/watchdog.json`, 12.3 at the 13 Dec 12:55 check) and the unused bank has at least 20 lines (`bank_free`, 76 at the same check; v3 formats mostly draw from their own banks in `tools/formats_v3/banks/`).
- `plans/review_latest.md` is less than 36 hours old and its Headline shows numbers, not errors.
- Repo variable `DRY_RUN` is exactly `false` (if it is anything else, most scheduled jobs skip **silently**).
- From 14 Dec 20:00 IST, posted items carry a v3 format (`format: "v3_<name>"` in `manual_queue/state.json`, `v3: {format, item}` in YouTube receipts). If a v3 render fails repeatedly, see the rollback in section 8A.

---

## 2. Accounts and where each login or secret lives

Logins are **not in this repo**. They live in the owner's password manager and in the previous operator's browser sessions; none of that transfers automatically. Hermes must either use sessions the owner signs in for it, or the owner performs sign-in steps. Never paste secrets into chat, issues, commits or notes.

| Account / service | Identifier (public) | Used for | Where its credential lives |
|---|---|---|---|
| Instagram (Creator account) | `@the.daily.demotivation` | Reels and v3 carousels (formats v3 from 14 Dec 20:00; before that still-card reels, and earlier quotes/carousels) | Posting uses `META_PAGE_TOKEN` + `IG_USER_ID` in **GitHub Actions secrets**. The app login is in the owner's password manager. |
| Facebook Page | "Daily Dose of Demotivation" (Page ID is in `SETUP.md`) | **Posting is OFF** (`META_FB=0` in `meta-post.yml`) since 3 Dec 20:00 (about zero views) | Same `META_PAGE_TOKEN`, `FB_PAGE_ID` secrets |
| YouTube channel | `@thedailydemotivation`, channel ID `UCZoeHFfTtc_xcLTl-ljNfXQ` | Shorts | `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` in GitHub secrets. The uploader refuses to post unless the token's channel matches the ID above (`YT_EXPECTED_CHANNEL_ID` can override). |
| Google Cloud project (OAuth client for YouTube) | reported as project ID `my-youtube-bot-506618`; the 403 error text names project number `513127741436` | YouTube Data API; the **Analytics API is not enabled** (see section 9) | Owner's Google account (password manager) |
| Meta developer app | see `SETUP.md` step 2 | Graph API app behind the Page token | Owner's Meta login |
| GitHub | owner `egg3degg` | Repo, Actions, secrets, issues | `gh auth login` (token lives in the local gh config, never in the repo) |
| Cloudflare | account holding Workers `ddd-post-dispatcher` and `ddd-signup`, KV `ddd-signups` | Dispatcher cron, email signup, DNS for the store site | Owner's Cloudflare login / API token (to be re-created on Hermes' side) |
| Dodo Payments | brand "Daily Dose of Demotivation" | $7 / ₹299 bundle, discount `FIRST50DD`, future roast product | Owner's Dodo login |
| Gemini (Google AI Studio free key) | n/a | Formerly weekly extra bank lines (`refill.yml`, **disabled manually**, confirmed 13 Dec, after its unchecked "philosophy" lines were judged weak); roast candidate lines (`tools/roast.py`) | `GEMINI_API_KEY` GitHub secret (optional; jobs skip quietly without it) |
| Store site | <https://demotivation.shaolinpanda.com/> (separate repo `egg3degg/daily-demotivation-store`, GitHub Pages via `CNAME`) | Store, `/free/`, `/links/`, `/roast/` (not linked yet), `/privacy/`, `/terms/`, `/thanks/` | Public repo, no secrets |
| Obsidian vault (owner's notes) | owner's PC | Learnings and project notes live here | Local files; Hermes already knows its location from the owner's own setup |

### GitHub Actions secrets (names only, verified with `gh secret list`)

`META_PAGE_TOKEN`, `IG_USER_ID`, `FB_PAGE_ID`, `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`, `GEMINI_API_KEY`. (`GITHUB_TOKEN` is the automatic per-run token, not a stored secret.)
Repo variable: `DRY_RUN` = `false`.

### Cloudflare Worker secrets and bindings (names only, verified read-only through the Cloudflare API on 7 Dec)

| Worker | Secrets | Other bindings | Crons (UTC) |
|---|---|---|---|
| `ddd-post-dispatcher` | `GH_DISPATCH_TOKEN` (fine-grained GitHub PAT, **Actions: read/write on this one repo only**); optional `DISPATCH_KEY` for the manual `POST /run` route (not currently set) | none | `35 3,8,14 * * *` and `5 4,9,15 * * *` |
| `ddd-signup` | `ADMIN_TOKEN` (protects `GET /admin/export`) | KV namespace `SIGNUPS` (= `ddd-signups`), plain vars `PDF_URL`, `SITE` | none |

### Local-only things on the previous operator's computer (not in git, will not be in your clone)

`secrets/` (git-ignored; local copies of IDs and tokens), `models/` (Kokoro TTS model), `pilot/` (on-camera pilot pack) and the untracked planning notes `claude_brief.md`, `claude_mentorship_reply.md`, `gemini_mentorship_reply.md` (referenced by `plans/two_week_plan_2026-12-03.md`), `manual_queue/<seq>_<id>/` media (the real copies live on the orphan branch `queue-media`), `product/` (built PDFs and the bundle ZIP), `store-site/` (a clone of the store repo), `out/`, `out_roasts/`, `.venv/`, plus some uncommitted work in progress (the old `motion_reel` v2 experiment in section 8, now superseded by formats v3, which **is** in git). Everything needed to run is re-creatable from the repo plus the secrets listed above.

---

## 3. Architecture, workflows and schedules

```mermaid
flowchart TB
  CF["Cloudflare Worker ddd-post-dispatcher<br/>cron 09:05/09:35, 14:05/14:35, 20:05/20:35 IST"]
  GC["GitHub cron (backup, often dropped)"]
  CF -->|"dispatch live=true"| POST["post.yml<br/>YouTube Short"]
  CF -->|"dispatch dry_run=false"| META["meta-post.yml<br/>Instagram reel"]
  GC -.-> POST
  GC -.-> META
  POST --> YT[("YouTube<br/>@thedailydemotivation")]
  META --> IG[("Instagram<br/>@the.daily.demotivation")]
  QM[["orphan branch queue-media<br/>(rendered reels)"]] --> META
  POST -->|"receipts via tools/save_state.py"| ST[("main: state/published.json<br/>state/used.json<br/>manual_queue/state.json")]
  META -->|receipts| ST
  WD["watchdog.yml<br/>09:50 14:50 20:50 23:30 + backups"] -->|reads| ST
  WD -->|"missed slot: one live retry"| POST
  WD -->|"missed slot: one live retry"| META
  WD -->|problems| AL["GitHub issue<br/>label autopilot-alert"]
  WD -->|"queue short"| QR
  QR["queue-refill.yml<br/>Sun 10:00 + on demand"] --> QM
  QR --> ST
  SJ["stats.yml 23:00 daily"] -->|"IG Graph + YT Data API"| PM["plans/metrics/*.json<br/>plans/review_latest.md<br/>experiment log"]
  SJ -->|"kill rule edits"| CFG["config/autopilot.json"]
  CFG --> QR
  RF["refill.yml Sun 08:30"] -->|"Gemini lines + gates"| BANK["bank.json"]
  BANK --> QR
  BANK --> POST
  SITE["Store site (separate repo)<br/>/free/ form"] --> SU["Worker ddd-signup<br/>KV ddd-signups"]
  SITE --> DODO["Dodo Payments<br/>$7 / INR 299 bundle"]
```

**Design facts that matter**

- Posting is **idempotent**. Receipts are written before and after each upload, committed to `main` through `tools/save_state.py` (a JSON-aware union merge with retries, because `post.yml` and `meta-post.yml` run concurrently and both touch `state/used.json`). Extra triggers are therefore harmless.
- GitHub's `schedule` trigger has repeatedly dropped runs on this repo (29 Nov: the 09:00 and 14:00 runs never fired). That is why the Cloudflare Worker exists and why most jobs have backup crons.
- YouTube picks its line **at post time** from unused bank lines not reserved by the Instagram queue. Instagram posts **pre-rendered** reels from `manual_queue` (media on the orphan branch `queue-media`, receipts on `main`). Same line is never on both platforms.
- All state commits use `[skip ci]` and arrive on `main` every few hours. Always `git pull --rebase` before you push.

### Workflow reference (`.github/workflows/`)

Cron strings are UTC. IST = UTC + 5:30.

| Workflow | Schedule (UTC cron) | IST equivalent | Manual inputs | What it does |
|---|---|---|---|---|
| `post.yml` ("post") | `17,47 3-18 * * *`; `35 3,8,14 * * *`; `5 4,9,15 * * *`. Also Worker dispatches with `live=true`. | Every 30 min 08:47 to 00:17 (next day); 09:05, 14:05, 20:05; 09:35, 14:35, 20:35 | `live` (bool, default false), `slot` (e.g. `2026-12-07T14:00`), `kind` (quote/carousel/reel, only for a custom slot time), `item` (bank id e.g. `q019`), `audio` (JSON audio plan) | **YouTube only.** Renders the due slot's reel (Kokoro voice, music, SFX, art) and uploads. **From `v3.start` (14 Dec 20:00 IST) it renders the slot's v3 format instead** while `v3.enabled` is true. Scheduled runs skip unless `vars.DRY_RUN == 'false'`. A manual run is **dry unless `live=true`**. A slot stays due until the next slot starts. Saves `state/published.json` and `state/used.json`. |
| `meta-post.yml` ("meta-post") | same three crons as `post.yml` (backup). Worker dispatches with `dry_run=false`. | same | `dry_run` (bool, **default true**), `seq` (queue sequence number) | **Instagram** from the pre-rendered queue. Facebook disabled (`META_FB: "0"`). Fetches `queue-media`, never lets it overwrite `manual_queue/state.json`. Only slots at or after `META_CUTOVER` (`2026-11-30T20:00`). Catch-up is same IST day only. A manual run is dry unless `dry_run=false`. Saves `manual_queue/state.json`, `state/used.json`. Retries once, then opens/updates an alert issue. |
| `watchdog.yml` | `20 4,9,15 * * *`; `0,20 18 * * *`; `50 4,9,15 * * *` | 09:50, 14:50, 20:50; 23:30, 23:50; 10:20, 15:20, 21:20 | `dry_run` (default true, read-only), `now` (pretend IST time, e.g. `2026-12-04T23:30`) | Checks every due slot today (grace 40 min). A missing receipt is re-dispatched **live once** (marker in `state/watchdog.json`). Reports duplicates (never deletes), auth failures, a short queue (dispatches `queue-refill.yml`), a low bank, stale stats. Maintains **one** issue labelled `autopilot-alert`, auto-closed after 24 healthy hours. |
| `stats.yml` | `30 17 * * *` | 23:00 daily | `dry_run` (default true: commits nothing, never edits config) | Pulls Instagram insights (fully paged `/media`) and YouTube stats. Since 13 Dec the review also has **by-format tables** ("Instagram median plays by format", "YouTube views by format"), with v3 formats named `v3_<name>`; this is the scorecard for the format test. Writes `plans/metrics/YYYY-MM-DD.json`, `plans/metrics/latest.json`, `plans/review_latest.md`, refreshes `plans/experiment_log_2026-12.*`, keeps `plans/metrics/plays_highwater.json` (max-seen plays so totals never drop when Instagram revises a number), applies the kill rule. Alerts on failure. |
| `queue-refill.yml` | `30 4 * * 0` | Sundays 10:00 | `dry_run` (default true), `force` (fill to `target_days` even if not short) | **While `refill.format` is `"v3"`, fills with v3 formats** (`tools/formats_v3/v3.py`; `--v3-swap` re-renders unposted items due after `swap_protect_hours`). Otherwise re-renders queued still reels whose length no longer matches config, fills the Instagram queue to `target_days` (14) from **unused** bank lines only (dedupe + famous-line gates, theme mix), publishes `queue-media`, then union-merges `manual_queue/state.json`. Alert on failure or low bank. |
| `refill.yml` | `0 3 * * 0` | Sundays 08:30 | none | Older job: asks Gemini for new lines, dedupes against the bank, commits `bank.json`. **Disabled manually** (`gh workflow list --all` shows `disabled_manually`). Do not re-enable without the owner's yes: its lines passed the originality gates but failed the "does it make sense" test (craft study, section 8A). |

### Cloudflare Workers

- **`ddd-post-dispatcher`** (`cf-dispatcher/`, `wrangler.jsonc`): on its crons it POSTs `workflow_dispatch` to `meta-post.yml` (`dry_run=false`) and `post.yml` (`live=true`) on `main`, using `GH_DISPATCH_TOKEN`. `GET /health` returns `{ok, has_token}`. `POST /run` (needs `DISPATCH_KEY`) triggers a manual dispatch. Deploy: `npx wrangler deploy --config cf-dispatcher/wrangler.jsonc`. Cron times (UTC): `35 3,8,14 * * *` and `5 4,9,15 * * *`.
- **`ddd-signup`** (`cf-signup/src/index.js`; no wrangler config in the repo, it was deployed through the Cloudflare API): `POST /subscribe` (form or JSON `{email}`, honeypot field `company`, per-IP cap 8/hour, daily cap 300), `GET /unsubscribe?t=<token>` (one-click delete), `GET /admin/export` (Bearer `ADMIN_TOKEN`), `GET /health`. Storage: KV `SIGNUPS` with `e:<sha256(email)>` and `t:<token>` keys. CORS is limited to the `SITE` var.

---

## 4. Daily and weekly runbook for Hermes

Run from the repo root, with `gh` authenticated. Slot times are IST.

### Daily (about 5 minutes; best after 21:00 and once in the morning)

```bash
cd ~/daily-demotivation && git pull --rebase           # state commits land constantly
gh run list -L 15                                       # latest post/meta-post/watchdog/stats all "success"?
gh issue list -l autopilot-alert                        # should be empty (see section 9 about stale issue #2)
cat state/watchdog.json                                 # last_run.problems must be [], note queue_days_left and bank_free
sed -n 1,25p plans/review_latest.md                     # headline numbers, written 23:00 daily
python3 - <<'PY'
import json
s=json.load(open("manual_queue/state.json"))
posted=[i for i in s["items"] if i["status"]=="posted"]; queued=[i for i in s["items"] if i["status"]=="queued"]
print("posted",len(posted),"last",posted[-1]["planned"],"| queued",len(queued),"until",queued[-1]["planned"])
PY
```

Check that `state/published.json` has an entry with a YouTube id for each slot of today, and that the matching `manual_queue/state.json` item has `status: "posted"`.

### Catch up a missed slot (the watchdog already tries once, automatically)

```bash
# YouTube, for a standard slot time
gh workflow run post.yml -f live=true -f slot=2026-12-07T14:00
# Instagram: find the queue item whose "planned" matches, then dispatch by seq number
gh workflow run meta-post.yml -f dry_run=false -f seq=27
gh run watch                                            # follow it
```

Both are safe to repeat: receipts and an "already on the Graph / recent upload with the same title" check stop double posts. Do **not** run `python3 autopilot.py --live` or `tools/meta_post.py` locally for a normal catch-up. Use the workflows so receipts get committed correctly.

### Dry runs and checks (free, change nothing)

```bash
gh workflow run watchdog.yml                            # dry by default: reads everything
gh workflow run stats.yml                               # dry by default: prints review, commits nothing
gh workflow run queue-refill.yml                        # dry: prints plan + one test render
gh workflow run meta-post.yml                           # dry: auth + resolve next item + create IG containers, no publish
gh workflow run post.yml                                # dry render of the due slot
gh run view <run-id> --log | less
```

### Weekly (Thursdays, the owner's review day, plus Sunday jobs run themselves)

1. Read `plans/review_latest.md` and the last 3 files in `plans/metrics/`. Compare plays and followers, YouTube top 5, Instagram top/bottom 5.
2. Check the length-test table and `kill_rule.killed` in `config/autopilot.json`.
3. Check bank health: `python3 voice_check.py` and `python3 dedupe.py` should report 0 problems.
4. Make config changes (below), commit with a message that says **why**, `git pull --rebase && git push`.
5. Write a short summary for the owner and save learnings to his Obsidian vault.

### Common changes

```bash
# Refill the Instagram queue now (workflow). Dry run first, then live.
gh workflow run queue-refill.yml -f dry_run=true
gh workflow run queue-refill.yml -f dry_run=false -f force=true

# Re-balance already-queued slots toward theme_mix, promote YouTube winners, rewrite captions.
# Items due within swap_protect_hours (24h) are never touched. Run locally with secrets-free tools:
python3 tools/queue_refill.py --rebalance-themes --promote-yt-winners 5 --rewrite-captions --plan
python3 tools/queue_refill.py --rebalance-themes --promote-yt-winners 5 --rewrite-captions
bash tools/publish_queue_media.sh                       # force-pushes media to orphan branch queue-media
python3 tools/save_state.py -m "state: queue rebalance [skip ci]" manual_queue/state.json

# Show the planned Instagram schedule, next item, stats by format
python3 tools/manual_queue.py week
python3 tools/manual_queue.py next
python3 tools/manual_queue.py stats

# YouTube pick preview (dry, renders to out/, posts nothing)
python3 autopilot.py
python3 autopilot.py --plan 14

# Gate a candidate line before adding it
python3 voice_check.py "Your candidate line."
python3 dedupe.py                                       # audit the bank for near-duplicates
```

**Order matters:** when you change the queue locally, run `publish_queue_media.sh` **before** `save_state.py`, because `meta-post.yml` needs the media on `queue-media` for every item the state file lists. Never commit `manual_queue/<seq>_<id>/` folders to `main` (they are git-ignored on purpose).

### Reading a failed run

`gh run view <id> --log-failed`. Watchdog and stats failures raise an `autopilot-alert` issue by themselves. Exit-code and error text from the Graph API are echoed into the run log and into issue bodies, with tokens never printed.

---

## 5. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Scheduled jobs silently do nothing (`post`, `watchdog`, `stats`, `queue-refill`, `refill` all skip) | Repo variable `DRY_RUN` is not exactly `false` | `gh variable set DRY_RUN --body false` (the value is a string compare) |
| Instagram error `code 25 / subcode 2207050 "The Instagram account is restricted"` | Meta temporarily restricts publishing. Happened 5 Dec 09:00 (seq 19, issue #2). Later checks found Account Status clean and a test upload could start again. | Do not hammer retries. The watchdog retries once per slot. Check Instagram app → Account status. If a slot is stuck, dispatch it once more after a few hours. Do **not** appeal or request review without the owner's yes. If it persists for a day, tell the owner. |
| Instagram `OAuthException 190` or any auth failure | `META_PAGE_TOKEN` invalidated (password change, app role change, app moved out of Live) | Re-mint per `SETUP.md` step 2 (long-lived user token → `/me/accounts` → Page token, which does not expire). Update the `META_PAGE_TOKEN` secret. Needs the owner's Meta login. Keep the Meta app **Live**. |
| YouTube `invalid_grant` | OAuth consent screen in Testing mode (tokens die after 7 days) or revoked token | Consent screen → **In production**, re-run the consent flow, pick the correct channel, update `YT_REFRESH_TOKEN`. Scopes must include `youtube.upload` and `youtube.readonly`. Needs the owner's Google login. |
| YouTube upload refused: "wrong channel" | Token belongs to a different channel | Re-consent and pick **Daily Dose of Demotivation** in the channel picker. Expected ID is `UCZoeHFfTtc_xcLTl-ljNfXQ`. |
| Worker logs "GH_DISPATCH_TOKEN is not set" or a 401/403 | PAT expired (the setup note suggests 90-day expiry) or was never set | Make a new fine-grained PAT (repo `egg3degg/daily-demotivation` only, **Actions: Read and write**, nothing else) and run `npx wrangler secret put GH_DISPATCH_TOKEN --config cf-dispatcher/wrangler.jsonc`. Check `GET /health` on the Worker for `has_token`. Until fixed, GitHub cron and the watchdog still cover posting, with delays. |
| Slot missed | GitHub dropped the cron and the Worker dispatch failed or ran late | Watchdog retries once (09:50/14:50/20:50 and backups). Otherwise see "Catch up a missed slot" in section 4. |
| Duplicate post (same line twice) | Two triggers raced before a receipt landed, or a manual run was repeated | **Never delete automatically.** Report to the owner. Instagram deletion is not possible through the API (the token lacks `instagram_manage_contents`); the owner deletes in the app. After a decision, add the Instagram shortcode or YouTube id to `watchdog.acknowledged_duplicates` in `config/autopilot.json` so the alert stops. The 5 Dec cleanup list is already there. |
| Queue short (`queue_days_left` under 7) | Refill did not run or bank is exhausted | `gh workflow run queue-refill.yml -f dry_run=false -f force=true`. If the bank is low, add lines (section 6). |
| `meta-post` fails with missing media | Queue state lists items whose media is not on `queue-media` | `bash tools/publish_queue_media.sh` from a clone that has the rendered folders, or re-run the refill workflow (re-renders from state). |
| Bank low (fewer than 20 unused lines) | Normal consumption | Write new lines through the gates (section 6). `refill.yml` (Gemini) is disabled and should stay off; add lines by hand after review. |
| A v3 format fails to render or posts badly | Asset download from Wikimedia Commons fails, a bank item is malformed, or a renderer bug | Commons failures already fall back to a code-drawn format, so a post should not fail. Check `gh run view <id> --log-failed`, run `python3 tools/formats_v3/check_banks.py` and `python3 tools/formats_v3/v3.py plan 3`. If v3 keeps breaking live posts, roll back (section 8A). Do not delete any post that went out wrong; report it. |
| Instagram post count looks stuck, totals fall | Old bug: only the first page of `/media` was read, and Instagram revises play counts | Fixed 7 Dec. Stats now page fully and use `plays_highwater.json`. `media_count` can still exceed the number returned by `/media` (38 vs 32 on 7 Dec). The difference is noted in the review "gaps", not an error. |
| Stats say "YouTube Analytics API has not been used in project … or it is disabled" (403) | Analytics API is off and the token lacks `yt-analytics.readonly` | Free fix: enable **YouTube Analytics API** in the Cloud project, add the scope, re-consent (needs the owner's Google sign-in). Until then there is no YouTube watch time. |
| `git push` rejected | A bot pushed a state commit | `git pull --rebase`, then push. For state files use `python3 tools/save_state.py ...`, never hand-merge JSON. |
| Instagram `follower_count` insight denied | Permission gap | Followers still come from the profile fields. Not an error. |

---

## 6. Content system

**Files:** `bank.json` (lines), `BRAND_VOICE.md` (writing guide, read in full before writing), `voice/famous.json` (well-known lines we must not copy, grows over time), `voice/*.md|json` (audits, philosophy batch notes, caption footnotes, rework logs), `config/autopilot.json` (tunables), `captions.py`, `theme_mix.py`, `generate.py`, `art.py`, `audio.py`, `voice.py`, `music/` (12 CC-BY tracks, credit appended to captions automatically), `sfx/` (synthesised CC0 cues).

### Bank schema

```json
{
  "handle": "...",
  "quotes":    [ { "id": "q187", "text": "Begin again. You already have, several times.", "reel_ok": true, "theme": "philosophy" } ],
  "carousels": [ { "id": "c001", "title": "5 reasons to start Monday", "slides": ["...", "..."] } ],
  "hot_takes": [ { "id": "ht001", "text": "Nobody is behind. The timeline was a sales tactic." } ]
}
```

- On 13 Dec 2026 (evening): **210 quotes**. The 23 new "master-craft" lines are `q188` to `q210` (16 `reel_ok`; `q188`, `q190`, `q193`, `q194`, `q195`, `q201` and `q208` are `reel_ok: false` because they are too long for the old 80-character reel cap, so they are Instagram-only in the old reel formats). **40 old worn lines are marked `"held": true`** (`held_reason`: "old worn cliche-twist / abstract philosophy line (13 Dec content reset)"); held lines are skipped for YouTube picks more than 24 h ahead, and fall back only if nothing else is left. Earlier: 187 quotes, 28 carousels, 6 hot takes. Carousels and hot takes were used earlier and are retired from the queue.
- Quotes without a `theme` field get a theme from `captions.theme_tag()`: work ids listed in `voice/work_rebalance_2026-12-03.json` → `work`; money keywords → `money`; tech keywords → `tech`; everything else → `life`. Themes: `work`, `money`, `tech`, `life`, `philosophy` (plus art themes for backgrounds: time, dreams, sleep, journey, gym, love, general).
- `reel_ok: false` means the line is too long or unsuited to a 5 to 9 second reel.
- IDs are never reused or renumbered, because receipts refer to them. Do not edit the text of a line that has already been posted or is queued.

### Theme mix and queue rules (`config/autopilot.json`)

`theme_mix`: philosophy **0.12** (cut from 0.20 on 13 Dec: weakest theme), work 0.25, **money 0 (hard avoid, no money lines while alternatives exist)**; the remainder is life and tech. Used by both the Instagram refill and the YouTube picker. `refill`: `target_days` 14, `min_days_left` 7, `bank_low_threshold` 20, `protect_hours` 3, `swap_protect_hours` 24.

**Captions** (current rule, 7 Dec): the line, an optional short second punch (footnote), a CTA that is **empty until the bio link is live**, and **3 hashtags** (hard cap 5, never `#shorts` on Instagram, no follow-begging, no questions). Template in `captions.ig_template`. The music credit line is appended automatically for CC-BY tracks. Note: `plans/AUTOPILOT.md` and the docstring in `tools/queue_refill.py` still mention `Free PDF in bio.` or "Link in bio"; the config is the source of truth and is currently empty.

**Still-reel length test:** 09:00 = 5 s (A1), 14:00 = 9 s (A2), 20:00 = 7 s (A0, control). Kill rule (`kill_rule`): after at least 6 posts per variant, a non-control variant is dropped if its median plays are under half the still-reel median or its median average watch is under 3.0 s. Dropping switches its slots to the control length and triggers a re-render. No variant has been killed yet (`killed: []`).

**YouTube formats** rotated through `voice_reel`, `music_reel`, `still_reel` until 14 Dec 20:00 IST; after that every slot uses the v3 rotation (section 8A) while `v3.enabled` is true. Voices (Kokoro-82M, runs on CPU): `narrator` 70%, `receptionist` 20%, `trailer` 10%, with Edge-TTS as fallback. Audio mode mix: voice+music 45%, music-only 45%, voice-only 10%.

### Originality gates (every line, no exceptions)

1. `python3 voice_check.py "<line>"`: similarity against `voice/famous.json` (keyword Jaccard 0.42, text ratio 0.72). Must print `ok`.
2. `python3 dedupe.py`: similarity against our own bank. Must report 0 duplicates.
3. Since 13 Dec, also check against the extra famous list `plans/famous_additions_2026-12-13.json` (Despair, Inc. captions, classic quotes and laws) and web-search the line's distinctive phrase; a hit means drop it. Apply the craft rules: truth first, instant sense, send test, prefer an observation to a proverb twist, and score 1-10 for makes sense / relatable / clever-true, cutting anything under 7.
4. Human-voice test from `BRAND_VOICE.md`: plain, instantly relatable, punch inside the first 2 seconds of a reel, original technique not borrowed material, no philosopher names, no self-harm or suicide angles, no private details about real people.
5. Rejected near-misses go into `voice/famous.json` so they are never reintroduced.

### How to add lines

1. Write candidates following `BRAND_VOICE.md` (20 calibration examples are at the bottom).
2. Gate each one (commands above). Drop anything flagged.
3. Append to `bank.json` with the next free id (`q211`, ...), `"reel_ok": true`, and a `theme`. For v3 format banks (`tools/formats_v3/banks/*.json`), gate with `python3 tools/formats_v3/check_banks.py`.
4. Re-run `python3 voice_check.py` and `python3 dedupe.py` on the whole bank (0 and 0).
5. Commit (`bank: add q188-q19x, <why>`), push, then `gh workflow run queue-refill.yml -f dry_run=false -f force=true` if the queue needs them.
6. Record the batch in `voice/` (a short dated note like `voice/PHILOSOPHY_2026-12-05.md`).

---

## 7. Money and web properties

- **Paid product:** "The Anti-Hustle Bundle" on Dodo Payments, **$7 USD, ₹299 India** through a Localized Pricing rule, one static checkout link, redirect to `/thanks/`. Contents: Anti-Hustle Field Guide (18 pp, colour and ink-saver), 2027 Anti-Motivation Calendar (colour and ink-saver), a README. Launch discount `FIRST50DD` (limit 50, one per customer). The checkout link is in `store-site/assets/config.js` and on `/links/` in the store repo. Setup steps: `product/PHASE_B_DODO_STEPS.md` (local, not in this repo; the store repo is the public source of the links).
- **Free funnel:** "Free Permission Slip to Quit" PDF through the email form at <https://demotivation.shaolinpanda.com/free/>. Form posts to the `ddd-signup` Worker; signups are stored in KV with one-click unsubscribe. Export (owner only, needs `ADMIN_TOKEN`): `GET /admin/export`. Email list use is limited to occasional deadpan notes.
- **Links page** `/links/`: bundle, free slip, "Personal Demotivation Roast: coming soon", Instagram, YouTube, Facebook, public brand mailbox.
- **Roast service ("Personal Demotivation"):** built but **not launched**, waiting on Dodo product approval. `/roast/` exists in the store repo (preview, `noindex`, not linked). Fulfilment per order, about 5 minutes of compute and a human approval before sending: Dodo dashboard payment → read metadata (situation, name, tone, for) → `KOKORO_DIR=models .venv/bin/python tools/roast.py --order <pay_id> --situation "<situation>" --name "<name>" --tone <gentle|savage>` → review `out_roasts/<pay_id>/` (poster.jpg, poster_A4.pdf, reel.mp4, CREDITS.txt) → email within 48 hours. Exit code 3 = refused at intake (banned topic, surname or private detail: refund). Exit code 2 = no Gemini: write 5 candidates by hand and pass `--lines-file`. Delete order folders after 30 days. Terms and privacy additions for roast orders are drafted but must be added before launch (see `product/ROAST_DODO_STEPS.md`, local).
- **Cloudflare:** Worker `ddd-post-dispatcher` (posting nudges), Worker `ddd-signup` + KV `ddd-signups` (email form). Costs are zero on the free plan.
- **Spend rule:** everything above runs free. Any cost (paid tools, ads, upgraded plans, boosted posts) must be quoted to the owner and wait for a clear yes.

---

## 8. Current numbers, experiments and decisions log

### Numbers (daily review of Sun 13 Dec 12:31 IST; `plans/review_latest.md`)

| | Value |
|---|---|
| Instagram followers | **0** |
| Instagram plays | **1,358** total (max-seen; raw 1,290), 50 posts fetched of 56 in `media_count` |
| Instagram by format (median plays) | still_reel 7 (n=28, median avg watch 1.94 s), voice_reel 15.5, music_reel 20; quote/carousel/hot_take 0-2 |
| Instagram by theme (median plays) | tech 63.5, work 8, money 7.5, life 5.5, philosophy 2.5 |
| YouTube | **2** subscribers, **3,493** views, 36 Shorts |
| Queue / bank | `queue_days_left` 12.3, `bank_free` 76 (watchdog 13 Dec 12:55); 37 Instagram items queued through 25 Dec 20:00 |
| Length test | A1-5s and A2-9s killed on 11 Dec (avg watch under 3 s); all slots 7 s |

### Numbers (daily review of Mon 7 Dec 11:34 IST; `plans/metrics/latest.json`)

| | Value |
|---|---|
| Instagram followers | **0** (still 0 after about 30 posts) |
| Instagram plays | **1,033** total (max-seen; raw 965), 32 posts fetched of 38 in `media_count` |
| Instagram best post | "Dress for the job you want. Then explain why you're overdressed." 150 plays |
| Instagram newer reels | 0 to 27 plays each (5 s: median 3, 7 s: median 18, 9 s: median 11; n=2 per variant, too early) |
| Instagram profile visits | 0 in the account-level period sum |
| Instagram account status | Clean on 7 Dec (no restrictions, eligible for recommendations in Explore, Reels and feed) |
| YouTube subscribers | **2** |
| YouTube views | **2,831** across **18 Shorts** (+960 in the day to the review) |
| YouTube best Shorts | "Time flies. Mostly when you had plans for it." about 516 views (the best Short so far, in under a day); "Let's circle back…" about 400; "The brain can store anything…" about 386; "Adulthood is realising the grown-ups were guessing too." about 383; "Protect your peace. It has no calendar access." about 230 |
| Queue | 61 items: 26 posted, **35 queued** through 18 Dec 20:00 (themes: life 14, philosophy 10, work 9, tech 2, money 0) |
| Bank | 187 quotes, `bank_free` 111 unused |
| Reliability | Every slot since 5 Dec went out on time; all recent runs `success` |

**Reading the numbers:** the same lines get hundreds of views on YouTube and 3 to 27 plays on Instagram, and the account is not restricted, so Instagram's weak reach looks like a distribution or format problem, not a content or penalty problem. The **philosophy lines (q161 to q187) are winning on YouTube.** Tech lines have only 2 data points and are too few to steer by. Work humour stays at about 25% because the owner set it.

### Experiments

1. **Still-reel length A/B** (5 s / 7 s control / 9 s by slot): running, too early, no kill yet.
2. **Theme mix:** philosophy 20%, work 25%, money cut. Instagram queue was rebalanced on 7 Dec.
3. **Promote YouTube winners to Instagram:** top YouTube lines are queued as Instagram reels from 9 Dec 09:00 ("Time flies…" first).
4. **Short captions** (line + punch + 3 tags, no CTA) since 7 Dec.
5. **In progress, not live: `motion_reel` v2 format.** Animated text (setup first, punchline a beat later), a flat deadpan voiceover, a small sound hit under the punchline and a cleaner slowly moving background. Same lines as the stills. It is **off for every live slot** and lives only as **uncommitted work on the previous operator's computer** (new files such as `tools/build_sfx_v2.py`, `sfx/swish.wav`, `sfx/thud.wav`, Inter display fonts, an edit to `sfx/CREDITS.md`). It is not in `main`, so you will need to rebuild it (the design above is the spec). Plan: render **3 sample reels** ("Time flies…", "Adulthood is realising…", "Let's circle back…"), show them to the owner, and only after approval switch **half of each day's slots** to the new style on Instagram and YouTube for a 50/50 A/B test (same lines, both formats), reporting at the next Thursday review. Series label: **"Lies motivational posters told you, part N"** for philosophy lines.

### Decisions log

| Date (2026) | Decision |
|---|---|
| 28 Nov | Brand and pipeline created. YouTube Shorts from GitHub Actions, Instagram and Facebook from a pre-rendered queue. Brand voice guide and no-copying gate added. |
| 28 Nov | Posting raised to **3 per day at 09:00, 14:00, 20:00 IST** (owner's rule, so cutting to 1 per day is the owner's call only). |
| 29 Nov | YouTube cron changed to every 30 minutes with "slot stays due until the next slot" after GitHub dropped runs. |
| 30 Nov | Instagram/Facebook moved into Actions (`meta-post.yml`, cutover `2026-11-30T20:00`). Cloudflare dispatcher added because GitHub cron drops runs. |
| 3 Dec | Facebook posting **off** (`META_FB=0`, about zero views). Instagram still-reel-only queue to 18 Dec. Lines reworked for plain, instantly relatable humour with the punch in the first 2 seconds. Still-reel length test 5/7/9 s. Email signup Worker added. |
| 4 Dec | Watchdog, daily stats/review, kill rule, queue refill and `config/autopilot.json` added. A one-off cleanup of duplicate YouTube Shorts was run through a temporary workflow and then removed. |
| 5 Dec | 27 philosophy lines added (`q161` to `q187`) with 20% theme mix. IG 09:00 slot failed with "account restricted" (issue #2); the 09:00 slot went out about 5 hours late. Duplicates cleaned, kept-copy list in `watchdog.acknowledged_duplicates`. |
| 11 Dec | Kill rule dropped the 5 s and 9 s still-reel variants; all slots 7 s. |
| 13 Dec | Philosophy share cut 0.20 to 0.12 (weakest theme). Watchdog fix: only date-named metrics files count for stats staleness. |
| 13 Dec | Owner: posts aren't working; wants videos, images or something different, and better, more relatable writing. Craft rewrite: 63 candidates, 23 added as `q188`-`q210`, 40 worn lines held. Gemini `refill.yml` disabled. |
| 13 Dec | Competitor research (8A.3). Formats v3 built and wired in, live from 14 Dec 20:00 IST. Owner: "plan something for this week and execute yourself". Rebrand idea parked until after the scorecard. |
| 7 Dec | Money lines cut (`theme_mix.money = 0`), YouTube winners promoted into far-out Instagram slots, captions shortened, stats fixed (full paging, high-water plays, profile visits). `Free PDF in bio.` removed from 32 later captions because the bio link is not live yet. Instagram Account Status checked: clean. Decided **not** to add "Follow for daily disappointment" (no follow-begging). Decided **not** to change the bio before the owner reviews it. Decided to keep 3 posts a day and keep work at 25%. Started `motion_reel` v2 (samples first). |

---

## 8A. Update of 13 Dec 2026: content reset, formats v3, competitor research, this week's plan

On 13 Dec the owner said the posts "are not working", asked for "videos or images or something completely different", said the content "is not good or relatable or clever, it doesn't even make sense", and pointed to George Carlin, Nassim Taleb, legendary writers, twisted philosophers, Orwell and the usable ideas of David Icke. He then said "plan something for this week and execute yourself, don't ask me". Everything below was done under that instruction, inside the standing rules in section 10.

### 8A.1 New lines: the craft rewrite

- **Study:** `plans/craft_study_2026-12.md`. It records the *mechanisms* taken from each writer (never their words): Carlin (truth-telling, euphemism-busting), Taleb (compressed aphorism, inversion), Wilde, Twain, Bierce (cynical redefinition, which became the Dictionary format), Vonnegut, Adams, Cioran, Schopenhauer, La Rochefoucauld, Wright/Hedberg (misdirection), Seinfeld (recognition humour), Lebowitz, Orwell (doublespeak, at most 2 nods), a deadpan "conspiracy voice" about ordinary true facts, and the usable non-conspiracy ideas (conditioning, self-policing, taught wants). Despair, Inc. posters were studied to avoid them. "Unknown knowledge" used: Parkinson's law, Goodhart's law, actor-observer bias, spotlight effect, sunk cost, planning fallacy, survivorship bias, Lindy effect, hedonic adaptation, future-self research, anchoring and others.
- **Diagnosis of the old bank:** about 60% used one skeleton (motivational cliché, then a deflating twist); the weekly Gemini refill added abstract philosophy lines that pass the similarity gates but fail "does it make sense". The winners were one specific, true observation that makes sense on first read.
- **Candidates:** 63 passed the gates (`plans/candidates_2026-12-13.json`); the best 20 plus 5 runners-up are in `plans/candidates_best20.md` (commit `2333a50`).
- **Added (commit `6a4b64a`):** 23 lines as **`q188` to `q210`**. Two of the best 20 (#7 "'The role has been made redundant.' Notice how nobody made it." and #13 "Nobody made you want the bigger TV...") were left out after a review found they don't land on first read; the runners-up "'We should catch up soon' is how adults say goodbye for a year." (q206) and "'Self-care' used to be called staying in. Then someone found a way to sell it." (q207) replaced them. 23 far-out Instagram slots were swapped to new lines; the later v3 re-render replaced most of those still reels, but the new lines also feed `video_reel` and the YouTube picks.
- **Held:** 40 old worn lines marked `"held": true` in `bank.json` (skipped for YouTube picks more than 24 h ahead).
- **YouTube rule (commit `59b5537`):** `autopilot.py` lets YouTube use `q188` to `q210` even if they are in the Instagram queue, provided the Instagram slot is **at least 72 h (3 days)** away from the YouTube slot either way (`CROSS_PLATFORM_GAP_DAYS = 3`). For slots more than 24 h out it prefers the new lines. All other lines keep the never-on-both-platforms rule.
- **`refill.yml` (Gemini) is disabled manually.** New lines are written and reviewed by hand.

### 8A.2 Formats v3 (commits `e344383` samples, `c956d6d`, `4e0b7fd`, `922f1af`)

Code: `tools/formats_v3/` (read `README.md` and `CREDITS.md` there). Runtime: `v3.py`.

| Format | What it is |
|---|---|
| `video_reel` | Wikimedia Commons stock clip with push-in and grade; POV/situation hook on frame one, setup at 0 s, punch at about 2.2 s. Lines come from `bank.json`. |
| `dictionary` | "Demotivational Dictionary" paper entry (Bierce-style redefinition), reel plus a 1080x1350 post card. |
| `corporate_translator` | Team-chat mock-up: what they say / what they mean; reel plus a 5-slide carousel. |
| `poster_carousel` | Four classic motivational posters, with the flip on the last. Instagram posts it as a carousel; YouTube as a quick-cut reel. |
| `conspiracy_voice` | "They don't want you to know": slow zoom, redacted memo, red string, hushed voice. Ordinary true facts only, no real theories, people or groups. |
| `coded_animation` | Motion graphics drawn entirely in code: "Where my weekend went" pie chart, "Loading motivation..." bar that stalls and hits a dialog. |
| `chat_mockup` | "Texts From Future You" phone chat. |

- **Rotation:** `config/autopilot.json` → `v3`: `enabled: true`, `start: "2026-12-14T20:00"`, `ig_offset: 3`, seven `formats`. `format_for(platform, slot)` rotates them over the 09/14/20 IST slots; Instagram is offset by 3 so the two platforms show different formats in the same slot. Picks are theme-aware (work humour about 25-30%).
- **Content banks:** `tools/formats_v3/banks/*.json`, 61 items in total (chat_mockup 8, coded_animation 8, conspiracy_voice 8, corporate_translator 8, dictionary 9, poster_carousel 8, video_reel 10). Gate new items with `python3 tools/formats_v3/check_banks.py`.
- **Voice:** one recurring deadpan narrator, **"The System"** (Kokoro `narrator` blend); corporate messages use `receptionist`.
- **Look:** off-black #141413, bone #ECE7DE, one brick accent #B23A2A; DM Serif Display, Inter, Space Mono.
- **Assets and licences:** stock footage and photos come only from **Wikimedia Commons, CC0 / public domain** (`fetch_assets.py` refuses anything else; nothing is committed, and if Commons is unreachable the render falls back to a code-drawn format). Music is **Kevin MacLeod, CC BY 4.0**, and **the credit line is in every caption** that uses a track. Sound effects are synthesised (CC0). Fonts are OFL.
- **Live from 14 Dec 2026 20:00 IST** on both platforms. The Instagram queue items from 14 Dec 20:00 on were re-rendered as v3 (34 items, then 20 re-planned; old still-reel folders archived off-branch). The slots 13 Dec 20:00, 14 Dec 09:00 and 14 Dec 14:00 are still old still reels. As of this update v3 has only passed dry runs; the first real v3 post is 14 Dec 20:00.
- **Rollback:** set `v3.enabled` to `false` in `config/autopilot.json` **and** set `refill.format` back to `"still_reel"`, commit, push. Then re-render future Instagram items (`gh workflow run queue-refill.yml -f dry_run=false`) if they must go back to stills. Already-rendered v3 items stay in the queue until swapped.
- **Plan preview:** `python3 tools/formats_v3/v3.py plan 7`. Samples and a contact sheet were made on 13 Dec (the contact sheet is in the handoff pack as `formats_v3_contact_sheet.png`).
- The older uncommitted `motion_reel` v2 experiment (section 8) is **superseded** by formats v3.

### 8A.3 Competitor research (`plans/competitor_research_2026-12-13.md`, commit `5f12464`)

13 accounts profiled (Corporate Natalie, Corporate Bro, Work memes, Corporate Dudes, G Plus Animation, Unspirational, Texts From Your Existentialist, Despair Inc., dril, and the Indian pages Corporate World, Aiyyo Shraddha, Sahil Shah, Kanan Gill). What they do better:
1. **Open on a POV or situation** in frame one, not a proverb to decode (our still reels: median average watch 1.94 s).
2. **Motion**, and often people or a character, on screen.
3. **Recurring characters and named series** bring viewers back.
4. **Familiar-object staging**: tweet-style cards, chat bubbles, emails.
5. **Length follows the content** (15-180 s), not a fixed 7 s.
6. **Caption as a second joke**, never a request to follow.
7. **Seasonal hooks** (Mondays, year-end, appraisals, New Year).

Posting 3 times a day is not the gap; most big accounts post about once a day. Unspirational, the closest to our old still cards, has slowed down. Red flags to avoid: follow-begging, tag bait, auto-DM funnels, reposted clips.

### 8A.4 This week's plan (13-19 Dec 2026)

The owner asked the operator to plan and execute the week itself.
- **Sun-Mon 13-14 Dec:** new lines in (done, 8A.1). Formats v3 wired in (done, 8A.2).
- **From Mon 14 Dec 20:00:** posts rotate through the seven v3 formats on Instagram and YouTube; still cards retired.
- **Through the week:** each format gets **at least 3 posts**, then score **per format** using the by-format tables in `plans/review_latest.md` (median plays/views, average watch, shares, saves). Drop the weakest format(s) from the rotation (remove from `v3.formats`) and give the winners more slots. **Thursday 17 Dec** is the scorecard review.
- **Wed-Thu:** build **"Demotivate Me"**, a free web toy on the owner's Cloudflare setup: someone types a goal and gets a deadpan put-down card they can share. Keep it brand-only, free, no auto-DMs, no data collection beyond what's needed. Other ideas parked: sticker packs, a weekly "Least Achievement Award", a Monday email, "Escape the Meeting".
- **Songs:** lyrics for short deadpan jingles will be written for the owner to sing and record himself later. No AI-sung versions unless he asks.
- **Rebrand idea** ("Daily Dose of Truth" or "Daily Dose of Honesty") is **parked until after the scorecard**. Current view: keep "Daily Dose of Demotivation" (it is the distinctive hook) and, at most, add a tagline such as "Uncomfortably honest", or make "Uncomfortable Truths" a series. Nothing changes without the owner.

### 8A.5 Rules reaffirmed on 13 Dec

3 posts a day at 09:00, 14:00 and 20:00 IST; `captions.cta` is `""`; at most 3 Instagram hashtags (`captions.ig_max_hashtags: 3`); repo variable `DRY_RUN` must be exactly `false`; never delete posts without the owner's yes; no spending or outreach without his yes; the bio stays brand-only and unchanged until he reviews it; classy, with no bait or follow-begging.

---

## 9. Open items and what waits for the owner

**Waiting for the owner (he is away until 17 Dec 2026; do not act on these before then without his direct yes):**

1. **Instagram and YouTube bio and link:** apply the drafts in `plans/bio_and_profile_draft.md` (brand-only text; link to `https://demotivation.shaolinpanda.com/free/`; no real name, no casting or crypto mentions). Until the link is live, captions carry no call to action. After it is live, set `captions.cta` in `config/autopilot.json` and run the caption rewrite pass.
2. **YouTube Analytics re-auth:** enable the YouTube Analytics API in the Google Cloud project, add `yt-analytics.readonly`, re-consent (his Google sign-in), update `YT_REFRESH_TOKEN`. Free.
3. **7-video on-camera pilot** (3 deadpan skits, 2 fake luxury commercials, 2 hybrids; scripts and shot lists are in `pilot/pilot_pack.md`/`.pdf`, which is **untracked and only on the previous operator's computer**; ask the owner to export it or have it regenerated). The decisions waiting for him are listed in `plans/two_week_plan_2026-12-03.md` section 14.
4. **Roast service launch** once Dodo approves the product, plus the terms and privacy additions.
5. ~~Approval of the three `motion_reel` samples~~ Superseded on 13 Dec by formats v3 (section 8A), which the owner delegated ("up to you", "execute yourself"). Score formats per 8A.4.
6. **ComfyUI/AI video clips** (his PC) were suggested as a step up from stills; they need his PC on, so they wait for 17 Dec.
7. **Instagram "restricted" error follow-up:** if it returns, he may need to review Account Status in the app.

**Known gaps (technical):**
- A free Pexels (or Pixabay) API key would add stock-footage variety to `video_reel`; today it uses only a few Wikimedia Commons clips. Ask the owner before creating any account or key.

- YouTube Analytics API not enabled in the Cloud project (403), so no YouTube watch time.
- Instagram token lacks `instagram_manage_contents`, so posts cannot be deleted through the API.
- YouTube token scopes are `youtube.upload` and `youtube.readonly` only.
- Instagram `follower_count` insight is denied. `/media` returns fewer items than `media_count`.
- GitHub drops scheduled runs. The Worker covers posting; the watchdog, stats and refill schedules rely on GitHub cron plus the watchdog's backup crons.
- **Stale alert:** GitHub issue #2 ("IG/FB post failed: 2026-12-05T09:00 seq 19 q078") was still open on 7 Dec even though posting has been healthy since. Confirm health, then close it with a comment. (The watchdog closes its own issue after 24 healthy hours, but this one was opened by `meta-post.yml`.)
- The older `refill.yml` job (Gemini lines, weekly) is now **disabled manually**. `plans/AUTOPILOT.md` lists "writing new lines" under "never automatic". Keep it off unless the owner says otherwise.
- Facebook Page is dormant and not linked from the bio; leave as is.

---

## 10. Rules for any agent working on this project

These are the owner's rules. They override convenience.

1. **Free first.** Everything must run at zero cost. If something would cost money, quote the price and wait for a clear yes. Never spend, subscribe, buy or boost on your own.
2. **Classy, not cheap.** No bait, no engagement bait, no follow-begging ("follow for more"), no giveaway tricks, **no auto-DMs**, no mass tagging.
3. **Voice:** deadpan, plain, **instantly relatable**, universal humour. Work humour about **25%**. The punch lands in the **first 2 seconds**. No jargon, no philosopher names, no obscure references. Nothing that touches self-harm or suicide. No real-person or private details. Satire of corporate culture, not of people.
4. **Originality:** nothing copied or lightly rephrased from famous lines. Every new line passes `voice_check.py` and `dedupe.py` (section 6).
5. **Bio and profile text is brand-only:** no real name, no casting talk, no crypto. No links to the owner's personal sites. (The `/free/` store page is the one approved link, and it goes in only after he reviews the bio on 17 Dec.)
6. **Never, without the owner's direct yes:** delete posts or accounts, spend money, do outreach (DMs, emails to brands or creators, collaborations), change bio, avatar, name or pins, re-enable Facebook, publish extra posts beyond the three daily slots, change the 3-posts-a-day rule, appeal or request reviews from Meta or Google.
7. **Never paste secrets** in chat, issues, PRs, commit messages, logs or notes. Secret names only. This repo is **public**: assume strangers read every file and every commit.
8. **Don't break the autopilot.** Prefer changes through `config/autopilot.json`. Verify with dry runs before live changes. Never force-push `main`. Never edit receipts by hand; use `tools/save_state.py`.
9. **One owner at a time.** Only one agent operates the pipeline (section 11).
10. **Save learnings** (what worked, what failed, numbers, decisions) to the owner's Obsidian vault, and record decisions in this file's decisions log in the same commit as the change.
11. **Report plainly.** Lead with the outcome, say what you could not verify, and ask for approval before anything on rule 6.

---

## 11. Migration checklist: moving to Hermes

### 11.1 Local tools (WSL, Ubuntu)

Work inside the WSL home directory (for example `~/daily-demotivation`), **not** under `/mnt/c`, for speed and correct line endings. Run `git config core.autocrlf input` so shell scripts keep LF.

```bash
sudo apt update && sudo apt install -y git python3 python3-venv python3-pip ffmpeg rsync espeak-ng curl   # espeak-ng: probably needed by the Kokoro phonemizer, not verified
# gh CLI: https://cli.github.com/ ; Node 20+ for wrangler: npx wrangler --version
git clone https://github.com/egg3degg/daily-demotivation.git && cd daily-demotivation
python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt
```

Local rendering (only needed for queue refill or the roast tool) also needs the Kokoro model files in `models/`; the download commands are in `.github/workflows/post.yml` ("Download Kokoro model"). `models/` is git-ignored.

### 11.2 Authenticate

- **GitHub:** `gh auth login` (HTTPS, with `repo` and `workflow` scopes), then `gh auth status` and `gh repo view egg3degg/daily-demotivation`. A fine-grained token limited to this repo with Contents, Actions, Issues and Secrets access is the least-privilege option.
- **Cloudflare:** `npx wrangler login` (or set `CLOUDFLARE_API_TOKEN` with Workers Scripts and KV edit rights, in the shell only). Check with `npx wrangler whoami`, then `npx wrangler deployments list --name ddd-post-dispatcher`.
- **Dodo, Meta, Google Cloud, Instagram, YouTube:** web logins that only the owner can do. Hermes should ask him to sign in for it, or to do the steps in section 9.

### 11.3 Secrets: what lives where, and what must be re-created

| Secret | Lives in | Needs re-creating when |
|---|---|---|
| `META_PAGE_TOKEN`, `IG_USER_ID`, `FB_PAGE_ID` | GitHub Actions secrets (repo) | Only if Instagram auth breaks (section 5). Not needed for the move itself. |
| `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` | GitHub Actions secrets | When adding the Analytics scope on 17 Dec, or on `invalid_grant`. |
| `GEMINI_API_KEY` | GitHub Actions secrets | Only if the weekly refill or roast tool should keep using Gemini. |
| `GH_DISPATCH_TOKEN` | Cloudflare Worker secret on `ddd-post-dispatcher` | When the PAT expires, or if the owner moves the Cloudflare account. |
| `ADMIN_TOKEN` | Cloudflare Worker secret on `ddd-signup` | When rotating, or to export signups. |
| `DISPATCH_KEY` | optional Worker secret | Only if you want the manual `POST /run` route. |
| Any local copies in `secrets/` | The previous operator's computer only | Never copied. Do not look for them. |

**You do not need to move any GitHub or Cloudflare secret to move operations.** They already sit in the cloud, and the pipeline keeps running with nobody attached. You only need them again for a repair. Secrets cannot be read back from GitHub or Cloudflare; to rotate one, create a fresh value and set it:

```bash
gh secret set META_PAGE_TOKEN        # paste at the prompt, never in chat
npx wrangler secret put GH_DISPATCH_TOKEN --config cf-dispatcher/wrangler.jsonc
```

### 11.4 Single ownership: avoid double posting while two agents are live

The workflows are idempotent, so duplicate **triggers** are safe. The real risks are two agents *acting* at once: running live posts locally, force-pushing `queue-media`, rewriting config or queue state concurrently, or both closing/opening alerts. So:

1. **Name a single owner and a cut-over time** in the commit message and in the decisions log, for example `docs: ownership moves to Hermes at <time IST>`.
2. **Disable or hand over the Grok Bot check-in (checkpoint) routine** before Hermes starts changing things. In the Grok Bot app, open that bot's routines and pause or delete the demotivation check-in, or confirm it is paused. (I could not read the routine's name or state from the repo; confirm it with the owner.) The repo workflows themselves are not a Grok Bot routine, and keep running.
3. During the overlap (ideally under 24 hours), the old operator is **read-only**: no `gh workflow run`, no pushes to `main` or `queue-media`, no edits to `config/autopilot.json`, `bank.json` or `manual_queue/state.json`.
4. Hermes must **not** run `autopilot.py --live`, `tools/meta_post.py` or `tools/meta_ci.py` without `--dry-run` from its own machine. Use `gh workflow run` so receipts are committed centrally.
5. Do not add a second dispatcher (a second Worker, a Windows scheduled task or a cron that dispatches the posting workflows). The Cloudflare Worker is the only dispatcher; GitHub cron is the backup.
6. Keep `main` linear: `git pull --rebase` before every push; never force-push; use `tools/save_state.py` for state files.

### 11.5 Verification steps (Hermes runs these, then reports)

```bash
gh auth status && gh repo view egg3degg/daily-demotivation --json visibility,defaultBranchRef
gh secret list                                  # expect the 7 names in section 2
gh variable list                                # DRY_RUN=false
gh workflow list --all                          # meta-post, post, queue-refill, refill, stats, watchdog all active
gh run list -L 20                               # recent runs success; no failures this week
gh issue list -l autopilot-alert                # empty
gh workflow run watchdog.yml && gh workflow run stats.yml          # both dry
gh workflow run meta-post.yml                   # dry: IG auth + next item resolved, nothing published
gh workflow run post.yml                        # dry: YouTube render of the due slot
gh workflow run queue-refill.yml                # dry: plan + one test render
python3 voice_check.py && python3 dedupe.py     # 0 problems
python3 tools/manual_queue.py week              # schedule matches state.json
npx wrangler deployments list --name ddd-post-dispatcher           # Worker present, crons as in section 3
curl -s https://ddd-post-dispatcher.<account-subdomain>.workers.dev/health   # {"ok":true,"has_token":true}
```

Then **wait for one real slot** (09:00, 14:00 or 20:00 IST) and confirm: Worker dispatch at +5 min, `post` and `meta-post` success, one new YouTube Short, one new Instagram reel, receipts committed, no alert. Finally write a short report to the owner (what is healthy, what you could not verify, what waits for 17 Dec) and a note in his vault.

---

## 12. Start prompt for Hermes

A copy-paste prompt for the owner to give Hermes. The same text is saved as `HERMES_START_PROMPT.md` in the handoff pack.

```text
You are taking over a live project from another operator. Be careful: it posts to real accounts three times a day, runs on its own, and you can break it.

PROJECT: "Daily Dose of Demotivation", a deadpan anti-motivation humour brand owned by the owner. Instagram @the.daily.demotivation and YouTube Shorts @thedailydemotivation, posting at 09:00, 14:00 and 20:00 IST. Free pipeline: GitHub Actions plus a Cloudflare Worker. Repo: https://github.com/egg3degg/daily-demotivation (public). Since 13 Dec 2026 the content is "honest truth" humour from a craft rewrite, and from 14 Dec 2026 20:00 IST posts rotate through seven motion-first "formats v3" instead of still cards (HANDOFF.md section 8A).

STEP 1 - SET UP. In WSL, inside your own home directory (not /mnt/c), clone the repo and read HANDOFF.md at the repo root completely, before touching anything. Then read README.md, plans/AUTOPILOT.md, BRAND_VOICE.md, config/autopilot.json, plans/review_latest.md, plans/craft_study_2026-12.md, plans/competitor_research_2026-12-13.md, and tools/formats_v3/README.md with tools/formats_v3/CREDITS.md. Install the local tools listed in HANDOFF.md section 11 and run gh auth login (I will do any browser sign-in you need; ask me).

STEP 2 - VERIFY, WITHOUT CHANGING ANYTHING. Run the verification steps in HANDOFF.md section 11.5: gh secret list (names only), gh run list, gh issue list -l autopilot-alert, and the dry runs of watchdog, stats, meta-post, post and queue-refill. Also run python3 tools/formats_v3/v3.py plan 3 and python3 tools/formats_v3/check_banks.py. Then confirm one real slot posts on time, in the v3 format the plan shows. Never print, paste or log a secret value, anywhere.

STEP 3 - FOLLOW THE RULES in HANDOFF.md section 10. In short: free first (quote any cost and wait for my yes); classy, not cheap; no bait, no follow-begging, no auto-DMs; plain, instantly relatable lines with the punch in the first 2 seconds and about 25 percent work humour; every new line passes voice_check.py and dedupe.py (and check_banks.py for v3 banks); 3 posts a day; captions.cta stays ""; at most 3 Instagram hashtags; repo variable DRY_RUN must be exactly 'false'; bio is brand-only and stays unchanged until I review it. Never delete posts, spend money, do outreach, change the bio or re-enable Facebook without my direct yes. Never force-push main; pull --rebase first. Your limits: no wallet keys, no spending, no deletions and no outreach without my yes.

STEP 4 - TAKE SINGLE OWNERSHIP. Only one agent may operate this pipeline. Ask me to confirm that the Grok Bot demotivation check-in routine is paused, then record the cut-over time (IST) in the decisions log in HANDOFF.md, commit and push. Do not add a second dispatcher or run live posts from your machine; use gh workflow run.

STEP 5 - DAILY AND WEEKLY DUTY, AND SAVING LEARNINGS TO OBSIDIAN.
- Each day: follow the runbook in HANDOFF.md section 4, read plans/review_latest.md (including the by-format tables), fix problems using the troubleshooting table in section 5, and keep HANDOFF.md current.
- Each week (Thursday review): score the v3 formats and follow the plan in HANDOFF.md section 8A.4.
- Save learnings to my Obsidian vault (the owner will tell you where it is), in a folder such as "Projects/Daily Dose of Demotivation/". Do this after any meaningful piece of work (a fix, a content batch, a format change, a rollback) and at every project milestone (first v3 post, the format scorecard, the "Demotivate Me" toy, my return on 17 Dec).
- Each learning note is Markdown, named by date, e.g. "2026-12-17 Format scorecard.md". It covers: what was tried, what worked, what did not, the numbers (plays, views, watch time, followers, by format), decisions and why, dates and times in IST, and links or paths to the related repo files and commits. Link notes to each other with [[wikilinks]]. Never put secrets, tokens or passwords in a note.
- On your first run, create "Projects/Daily Dose of Demotivation/00 Handoff summary.md" in the vault, summarising this handoff plus plans/craft_study_2026-12.md, plans/competitor_research_2026-12-13.md and tools/formats_v3/README.md. The private handoff pack has ready-made notes for this folder.
- If the vault is not reachable, keep the notes in a local folder and copy them into the vault when it is available. Tell me if that happens.
- Also record decisions in the decisions log of HANDOFF.md, in the same commit as the change.

STEP 6 - OPEN ITEMS AND THIS WEEK'S PLAN. Do not start anything in section 9 that waits for me (bio and link, YouTube Analytics re-auth, on-camera pilot, roast launch). I am back on 17 Dec 2026. The old motion_reel idea was superseded by formats v3, which are in git. This week (13-19 Dec): let each v3 format get at least 3 posts, then score per format and drop the weakest; build the free "Demotivate Me" web toy on Cloudflare; prepare song lyrics for me to sing later. The rebrand idea ("Daily Dose of Truth") is parked until after the scorecard; do not change the name. If v3 breaks live posts, roll back by setting v3.enabled=false and refill.format="still_reel" in config/autopilot.json, and tell me.

REPORT BACK to me in plain language: what you verified, what is healthy, anything you could not verify or that looks wrong, the cut-over time, which vault notes you saved, and what you need from me. Keep it short.
```

---

*End of handoff. If anything here disagrees with the repo, the repo (workflows, `config/autopilot.json`, receipts in `state/` and `manual_queue/state.json`) wins. Fix this file in the same commit that resolves the disagreement.*
