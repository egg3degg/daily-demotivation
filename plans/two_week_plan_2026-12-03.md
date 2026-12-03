# Two-week plan: Daily Dose of Demotivation

**Window:** Thursday 3 December – Thursday 17 December 2026, all times Asia/Calcutta (IST).
**Written:** 3 December 2026, evening IST.
**Status:** plan only. Nothing in this document has been implemented.

Aranya is away for these two weeks and said to continue without him, and to make other plans and strategies. This is the plan for work that can run without him on camera, plus prep for the day he is back.

## 0. Honesty first

Two weeks of better still reels will not fix the follow problem. The live numbers from about 16:10 IST on 3 December 2026 are: Instagram ~932 plays across ~26 posts and **0 followers** (~3 profile visits); YouTube 513 views across 11 Shorts; Facebook ~0. People will watch a line. They have no one to follow. That is a format ceiling, not a joke-quality ceiling, and it does not move until he is on camera.

So the job for 3–17 December is narrower than "go viral":

1. Stop wasting slots on formats that already failed.
2. Run a few clean still-reel experiments so the baseline is sharper when he films.
3. Finish the money plumbing (email capture, media kit draft, roast prep) so nothing is waiting on copy when he returns.
4. Have the 7 pilot scripts ready for a weekend shoot after 17 December.

Success for these two weeks is **not** 50k views or the first follower spike. Success is: still-reel median watch time up or at least stably measured, captions/titles cleaned, email form live, one written return briefing, and a shootable pilot pack. A breakout reel is possible any week; it is not a plan.

## 1. Already underway — do not duplicate

Other work is already covering these. This plan assumes they land, and only notes a check at each checkpoint.

| Already in motion | Why it matters here |
|---|---|
| Push the new plain, relatable joke bank | Autopilot should start using instantly readable lines (alarms, Mondays, battery, gym, money), not clever niche jokes. Work share stays ~25%. |
| Turn off Facebook posting | FB is ~0 reach. Stop spending slots and debug time on it. |
| Free email signup in front of the Permission Slip PDF | `/free/` is currently a direct download, so every visitor leaves with no email. |
| YouTube OAuth check (may expire around 5 December) | If this breaks, Shorts stop. Ping him only if a re-login needs him. |
| 7-video on-camera pilot pack (3 deadpan skits, 2 fake luxury commercials, 2 hybrids) | Ready for him to review and film after 17 December. |

This plan does not rewrite the bank, touch Meta Facebook posting, build the email form, refresh YouTube tokens, or write the pilot scripts.

## 2. Baseline to measure against

Source: live pull ~16:10 IST, 3 December 2026 (same figures as the mentorship brief). Local `state/published.json` and the 29 November insight snapshots are incomplete or stale. Do not use them as current totals.

**Instagram** (~26 posts, ~932 plays, 0 followers, ~3 profile visits, 0 comments):

| Post | Format | Plays | Watch | Notes |
|---|---|---|---|---|
| q060 "Dress for the job you want…" | still reel | 148 | 3.9 s | 114 reach, 4 likes, **1 share** (the only send in the set) |
| q069 "…caffeine and one very unhelpful alarm" | still reel | 129 | 4.5 s | Highest average watch |
| q045 "Trust the process. The process has not replied…" | voice reel | 127 | 3.4 s | Best voice reel; punch may be landing late |
| "Happiness is a choice…" / "Just do it…" | reels (YT pipeline) | 118 / 94 | — | Also still-like, punch on screen early |
| Music reels | music reel | ~20 avg | ~3.4 s on the early sample | Far behind stills |
| Quote images, carousels, hot takes | static | ~0–4 | — | Instagram is not distributing these from a cold account |

**YouTube Shorts:** 11 videos, 513 views. **"Let's circle back…"** has 330 views — about two thirds of all YouTube views. The other ten sit between 0 and 67.

**Watch-time problem:** 3.4–4.5 s average on 7–9 s reels means a large share of viewers leave mid-line. On Reels and Shorts in 2026, a sub-70% completion rate on a clip under 10 seconds usually dies around 100–300 views. The punchline has to be readable in the first 1–2 seconds, which matches the brand rule and the 2026 hook advice (open on the claim, on-screen text for muted autoplay, end when the payoff lands).

**What the winners share:** a plain, relatable office or life line; the joke on screen immediately; short. Not carousels, not caption questions, not Facebook.

## 3. Operating rules for the fortnight

- **Classy, no bait, no auto-DMs.** No comment-to-DM, follow-for-follow, pods, bought views, "tag a friend" giveaways, or "comment ROAST for a link."
- **Universal, plain, relatable.** Global English. No India-specific slang, money or places. Punch up at systems, not at the viewer.
- **Work humour stays about 25%** of the bank and of the posting mix. Tag each post as work / money / life / tech / other and *measure* whether work over-indexes (two of the three IG leaders and the YouTube outlier are work-adjacent). Do not quietly raise the quota during this window. Report the split on 17 December and decide then.
- **Free only.** Anything with a price is flagged below and waits for his yes. No outreach, no new accounts created in his name, no emails or DMs to creators or brands.
- **Stay quiet unless something breaks.** Weekly reviews are written into the repo, not sent to him as "all good" pings.
- **One variable at a time.** If two experiments run in the same week, they must be on different axes (for example length vs caption), never two typography changes at once.

## 4. Autopilot experiments

Keep posting **3 still reels a day** at 09:00 / 14:00 / 20:00 IST for these two weeks. Both mentors argued for cutting to one hero post a day. That is probably right once he is on camera. While he is away, 3 still reels a day is the only way to get a usable sample, and cutting volume is a strategy change that needs his yes (see §12). Do not keep burning slots on quote images, carousels, hot takes or music-led reels: those already lost, clearly, in this sample.

Current IG format week in `tools/manual_queue.py` still rotates all six formats. YouTube already rotates `voice_reel` / `music_reel` / `still_reel`. The experiment vehicle should be still reels on both, with at most a small voice-reel holdout.

### How to measure (every experiment)

Pull at **24 h and 72 h** after each post (Insights lag in the first hours). Use `tools/meta_insights.py` for Instagram. For YouTube, local receipts do not hold watch-time; pull views plus, if the token allows, average view duration and "viewed vs swiped away" / stayed-to-watch from YouTube Analytics into the same weekly log. Facebook can be ignored.

| Metric | How | Baseline now | Why |
|---|---|---|---|
| Average watch time, and % of length | IG `ig_reels_avg_watch_time` vs duration; YT AVD if available | 3.4–4.5 s on 7–9 s clips (~40–65%) | First ranking signal. Target: **70%+** on a 5–7 s still |
| Sends per reach | shares ÷ reach | 0.9% on q060; 0 on almost everything else | Strongest IG signal for reaching non-followers (Mosseri, 2025; still the 2026 emphasis) |
| Likes per reach | likes ÷ reach | 3.5% on q060 | Secondary |
| Plays / views at 24 h and 72 h | IG views; YT views | Still-reel leaders 127–148; music ~20; static ~0–4 | Use medians, not one hit |
| Follows and profile visits | IG insights | 0 follows, ~3 visits | Will likely stay 0 until he is on camera. Still log it. |
| Email sign-ups | Kit (once the form is live) | 0 (no form yet) | The asset we own |

Stop watching: raw play totals without a denominator, comment counts, and Facebook.

Log each post in `plans/experiment_log_2026-12.md` (create when experiments start) with: time IST, platform, item id, variant, duration, theme tag (work/money/life/tech/other), 24 h and 72 h metrics, and a one-line note.

### Sample size, kill, and double-down

These numbers are small. Treat them as decision rules, not science.

- **Minimum sample:** 6 posts per variant before calling a winner or a loser. At 3 posts/day, that is two days per variant. Do not kill a variant after 1–2 posts.
- **Kill rule:** after ≥6 posts, if a variant's median plays are below **half** the current still-reel median, or its median average watch is **under 3.0 s**, stop it.
- **Win rule:** median watch % is clearly higher (aim 70%+ of length) *or* median plays beat the still-reel median by 2× with watch time no worse. Then make that the new default.
- **Double-down:** any post that beats the still-reel median by **5×**, or gets **2+ sends**, or holds **70%+** of its length, gets 3 close variations within 48 hours (same premise, new line). The bank already has cousins; this can be done in the queue without him.
- **Holdout:** leave a small voice-reel sample (for example 2 posts a week, same new-bank lines) so we do not accidentally bury q045's format. Music reels, quotes, carousels and hot takes are not holdouts; they already failed.

### Experiment A — length (run first, days 1–6 of a still-reel-only queue)

**Hypothesis:** a 5-second still raises completion, and completion matters more than a longer linger. 7 s is the current default in `generate.py` (`make_still_reel(..., seconds=7)`). 9 s is probably too long given 3.4–4.5 s watches.

| Variant | Duration | How to assign |
|---|---|---|
| A0 control | 7 s | 20:00 IST slots |
| A1 short | 5 s | 09:00 IST slots |
| A2 long | 9 s | 14:00 IST slots |

One variable only: duration. Same typography, same caption style, same music treatment. Need ≥6 posts each (two days of the pattern, repeated).

**Kill:** 9 s if % watched is under 50% and plays trail 5 s and 7 s. **Promote:** the shortest length that holds watch time and does not lose plays.

### Experiment B — first-frame hook (after A has a winner, or in week 2)

**Hypothesis:** muted autoplay is decided on frame one. The whole line, punch word visible immediately, should beat a delayed twist. Winners already show the joke at once; this tests whether we can raise the 3.9–4.5 s watch.

| Variant | Treatment |
|---|---|
| B0 | Current card: full line visible from frame 1 (control) |
| B1 | Setup line large from frame 1; punch line already visible but visually second (two-block typography, no delay) |
| B2 | Setup for 0.4 s, punch reveals. This is the risky one: it may hurt muted viewers |

**Kill:** B2 if average watch or 24 h plays fall below B0 after 6 posts. **Do not** ship a fade-in logo or a delayed punch as the default without a win.

### Experiment C — captions (can start in parallel; it should not change plays much)

Current IG caption (`tools/manual_queue.py`): the line, then "Follow @the.daily.demotivation for your daily dose of demotivation. 🫠", then "Link in bio.", then 9–10 hashtags. Mentors and the data agree: caption questions got 0 comments; drop them (they may already be gone from some templates — keep them gone).

| Variant | Caption |
|---|---|
| C0 | Current follow-beg + link + tags |
| C1 | The line, then a 6–10 word **second punchline** in the caption (a dry footnote, not a question), then "Link in bio." once the email form is the bio link, then 3–5 tags. No "follow us" line |

**Measure:** profile visits and sends, not plays. **Kill:** if C1 does not beat C0 on visits/sends after 2 weeks, keep the shorter caption anyway — the follow-beg is cheap and we have 0 follows to lose. Bias toward C1 on taste.

### Experiment D — YouTube titles (parallel, YouTube only)

Current title in `generate.py`: the joke, truncated, plus ` #Shorts`. That is not required for a vertical video to be a Short, and it wastes title space. 2026 Shorts SEO practice: the title is the search index, the on-screen line is the hook; front-load a searchable phrase in the first 30–50 characters; keep the title accurate; put 1–3 hashtags in the **description**, not the title. YouTube does not offer title A/B tests on Shorts, so compare across posts.

The outlier title was already a searchable office phrase: "Let's circle back…". That is the pattern to copy, not a generic "You won't believe this."

| Variant | Title pattern | Example shape (do not reuse the line) |
|---|---|---|
| D0 | Raw line, no `#Shorts` in the title | `Let's circle back is corporate for never again` |
| D1 | Topic + line | `Office jargon: let's circle back means never again` |

**Measure:** 72 h YouTube views, and stayed-to-watch if we can pull it. **Kill:** D1 if it consistently trails D0 — a forced "Office humour:" prefix may look like spam on a joke this short. **Default lean:** D0, with the `#Shorts` tag moved to the description, unless D1 clearly wins on the work-jargon lines that people actually search.

### Experiment E — posting time (prep only this fortnight)

09:00 IST is late evening on the US East Coast and the small hours in the UK. Mentors suggested a hero slot around 18:30–21:30 IST for a Western-leaning audience. We do **not** have audience-country data in the files. Do not move the Worker or the 09/14/20 slots in these two weeks.

**Prep:** at the 6 December and 13 December checkpoints, pull IG audience country (Graph audience insights if the token allows; otherwise a note that this needs him in Instagram Insights). If the audience is mostly IN, keep mornings. If it is US/UK-heavy, propose a hero-slot test for after 17 December.

### What not to experiment on right now

- New art palettes, new voices, or new music beds (too many variables; the still card plus a quiet bed is the winner).
- Caption questions.
- Boosting, paid tests, or lookalike ads.
- Volume cuts or new platforms (see §6 and §12).

## 5. Hashtags and SEO

This is a real hygiene bug, not a growth hack.

**Instagram.** Since 18 December 2025, Instagram allows **5 hashtags per post or Reel** (Help Center / @creators). More than five can fail a comment or look sloppy. Hashtags help search; Adam Mosseri has said they do not increase reach. Our captions currently ship **9–10 tags**: `#demotivation #demotivational #sarcasm #deadpan #relatable #humor #quotes #memes #adulting` plus `#reels` (IG) or `#shorts` (YouTube). `#shorts` does not belong on Instagram (this was already fixed once in queue captions; `generate.py` still appends it for reels).

Proposed IG set of five, specific and honest: `#demotivation #deadpan #relatable #adulting #reels`. Rotate the fifth tag only when the line is clearly work (`#officehumour`) or money (`#money`). Drop `#memes #quotes #humor #sarcasm #demotivational` — too generic to help search.

**YouTube.** Title: the line, no hashtag. Description: the line, the music credit, then at most three tags, e.g. `#Shorts #demotivation #officehumour` when it is a work line. Tags field: minimal, if used at all.

**Threads** (if he later opens an account): one topic tag only, e.g. `#demotivation`.

Hashtag changes can start the moment still-reel-only posting is approved. They are reversible.

## 6. Cross-posting at zero cost

Faceless still reels can travel. Anything that needs his face, his phone, or a new login waits.

| Channel | Feasible without his face? | Needs his login / action? | Recommendation for 3–17 Dec |
|---|---|---|---|
| Instagram Reels | Yes (already) | Already connected via Meta Graph | Keep as the main stage. Still reels only. |
| YouTube Shorts | Yes (already) | Already connected; OAuth may need him around 5 Dec if it expires | Keep in sync with the same still reels. No filler that IG would not post. |
| Facebook Page | Yes, but ~0 reach | Already connected | Leave **off**. Optional later: IG's native auto-cross-post, only if a Reel clearly breaks out. Do not spend time on it. |
| Threads | Yes — text lines from the bank, no face | **Yes.** Need a Threads account (usually the IG login) and, for automation, Threads API tokens. Not set up. | Do not open or post while he is away. Prep a 14-day text queue (see below) for him to paste or to automate after he signs in. Best use later: 2–3 lines a day as a free joke lab; render only the top 20%. |
| X | Yes — text lines | **Yes.** A brand account and posting access (the personal X plugin is not the brand). | Same as Threads: draft, do not post. Low priority. |
| LinkedIn | Text or video | **Yes.** His personal profile or a company page. | Prep 4 "policy memo" drafts for after 17 Dec. Do not post from his name while he is away. This is where brand buyers scroll, so it matters later, not this week. |
| TikTok | Faceless still reels would fit the format | **Not practical.** TikTok remains banned in India (government confirmation after the August 2025 access rumours; Delhi HC still treated the June 2020 block as in force as of 26 November 2026). The app is off Indian stores; access workarounds are a VPN/SIM mess and not something we should do. | **Park it.** Revisit only if the ban is formally lifted. Do not create an account, do not use a VPN, do not ask him to. |
| Pinterest | Posters, later | New account | Not now. Mentors put this around day 60. |
| Instagram Trial Reels | Same files | **Yes — the Instagram app**, not the Graph publishing we use | Note for after 17 Dec: use Trial Reels to test hooks without filling the grid. Cannot be done from this pipeline today. |

**Threads / X joke-lab queue (prep only).** Pick 20–30 unused bank lines, plain text, one topic tag, no CTA, no link. Store them in `plans/threads_queue_draft.md` when someone implements this plan — not before, and not posted. When he is back, 5 minutes a day of pasting is enough until API tokens exist.

## 7. Collab and duet ideas (prep only — no contact)

Do not message anyone until he is back and says yes. A faceless quote account also has little to offer a collaborator today. The offer becomes real once the CDO character and the first skits exist.

**The offer, when he is ready:** "I'll write, shoot and edit a 15-second deadpan skit with you, and we co-post it as an Instagram Collab." His filmmaking is the gift. A Collab post reaches both audiences. Aim, later, at 3 pitches a week.

**Who to look for (5k–50k, not mega-accounts):** workplace and office-humour creators; anti-hustle but classy accounts (not rage-bait); adulting / rent / money humour; dry finance or tech accounts that already laugh at jargon. Search terms to use later: "office humour", "corporate dictionary", "anti hustle", "meetings be like", "deadpan workplace." Prefer English, global, not India-only.

**Formats worth stocking scripts for:**

1. **Collab skit.** He plays the calm "life coach"; they play the eager intern, the guru, or the one still in the meeting. One joke, punch in two seconds.
2. **Remix / reaction** (Instagram remix, once he can film): a hustle-guru clip, cut to him in silence for three seconds, then a 7-word verdict. Classy, not mean, no pile-ons at individuals who are struggling.
3. **Original audio.** After the first on-camera batch, publish one distinctive spoken line as original audio so other people can reuse it. Needs his voice.
4. **Dictionary swap.** They supply a piece of jargon; he delivers the definition. Numbered series ("Corporate Dictionary #n") gives people a reason to follow.

**While he is away:** write a one-page target list and 5 short pitch drafts into the repo. Do not send them. Do not duet or remix other people's content from the brand account without him.

## 8. Email list growth

The other executor is adding the form. This section is only the growth plan around it.

**Tool:** Kit (formerly ConvertKit) Free — $0 up to 10,000 subscribers, unlimited forms, landing pages and **broadcasts**. Confirmed against Kit's help centre, 23 September 2026. **Kit Free does not include email sequences or visual automations** (those are on paid Creator plans). Do not upgrade to get a welcome sequence unless he says yes.

**beehiiv Free** is also $0, but only to 2,500 subscribers, and automations start on Lite (about $49/month billed yearly). Prefer Kit.

**How to deliver the PDF on Free:** the form's thank-you page (and any confirmation Kit still sends on Free) should give the Permission Slip immediately. Do not hold the file hostage behind a paid automation. The weekly memo is a manual broadcast, not a drip.

**Welcome, as two broadcasts we send by hand (or he sends when back):**

1. Right after signup, if we can see new subscribers: "Here is your Permission Slip." No pitch.
2. A few days later, or in week 1 of the weekly memo: a quiet mention of the $7 / ₹299 bundle and code FIRST50DD. One line, not a hard sell.

**Weekly memo (start even at 12 people, once the form is live):** "Weekly Memo from the CDO" — the week's three best lines, one unused line as a small exclusive, one sentence of product or roast-coming-soon at the bottom. Draft in the repo each Sunday. Sending the actual email needs Kit access; if that access is not set up, leave the draft for him.

**Growth while he is away will be slow.** There are 0 followers and almost no profile visits. We cannot change the Instagram or YouTube bio from here without his app login. Once he is back: bio link goes to the email form, not straight to the store; bio becomes a promise, not a slogan. Until then, the links page should already point at the form (that's the other executor's job).

**Do not:** buy lists, run paid lead ads, add pop-ups that trap people, or join paid "creator recommendation" networks that cost money. Kit's free Creator Network recommendations can stay on if they are on by default; he can turn them off later if they feel off-brand.

## 9. Brand-deal prep (no contacting anyone)

A media kit at 0 followers is a draft, not a pitch. The point of writing it now is that a single breakout reel can attract a first inbound, and we should not be inventing numbers at midnight.

### One-page media kit outline

Draft later as `plans/media_kit_outline.md` (or a one-page PDF when the design pass happens). Sections, in order:

1. **Wordmark and one-liner.** "Daily Dose of Demotivation — the world's most honest life coach." Deadpan, polished, anti-hustle, never cheap.
2. **What we make.** 5–15 s on-camera skits, still-reel lines, and fake luxury commercials / brand-parody spots. Mention the studio only as the production engine, not as a second brand.
3. **Audience (honest).** Intended: 18–35, global English, work / money / adulthood. **Do not invent demographics or follower counts.** Until Insights exist, write "early; figures updated after each month" and leave a blank table: top countries, age split, followers, average views, average watch, sends per reach.
4. **Proof, when we have it.** Thumbnails and URLs of the best three posts, starting with "Let's circle back…", q060, q069, q045. Replace these after the pilot.
5. **Formats a brand can buy (later).** (a) Integrated CDO skit, 15 s. (b) Fake luxury commercial for their product, in our tone. (c) A short still-reel pack for their own channels, produced by the studio. Each with a deliverable list (1x 9:16, caption, one revision).
6. **Rates.** Leave as "on request" or clearly marked placeholders. A common rule of thumb is about $10 per 1,000 followers per post — treat it as a floor later, not a quote now. Studio packages (Claude's guess: $500–2,000 for 3–5 shorts; Gemini's benchmark: $1,500–5,000 per client package) are the real money, and they can be pitched from the work, not from follower count. Do not publish a number he has not approved.
7. **What we will not do.** No bait, no fake testimonials, no punching down, no partisan politics, no "the CDO suddenly loves hustle." Brands should expect to be in on the joke.
8. **Contact.** `nothing@shaolinpanda.com` and the store URL. No personal number.

### Brand categories to pitch later

Punch up at systems; only pitch brands that can laugh at the world they live in. No messages go out in this window.

**Good fit (first list):**

- HR / employee-experience tools that will let us mock bad management, not employees
- Meeting and productivity tools that will let us mock the "quick call" (the line already works)
- Coffee, tea, and breakfast brands (alarms, Monday, caffeine)
- Coworking, remote-work, and "office anywhere" brands
- Job boards and career platforms, if they will accept a joke about automated rejection
- Fintech, neobanks, and budgeting apps that will accept a joke about banks and rent — never payday loans
- Sleep, mattress, and wind-down brands
- Office snacks, lunch, and "you forgot to eat" brands
- Noise-cancelling / focus-audio, if the joke is the open-plan office, not the customer

**Possible later, with care:** mid-market SaaS that wants a deadpan product ad as a portfolio piece for the studio (this is the actual 90-day money).

**Do not pitch:** MLMs, hustle-guru courses, gambling, payday credit, weight-loss or body brands, anything that needs us to betray the "viewer is in on it" rule.

**When to start outreach:** after he is back, after at least a few on-camera posts exist, and only with his yes. A free spec parody of a brand we admire can wait until there is a showreel. Do not send cold emails in this fortnight.

## 10. Roast service prep

The Personal Demotivation Roast is built (renderer, three worked examples, `/roast/` page, coming-soon on the links page) and is **waiting on a Dodo Payments compliance answer**. The same Dodo account sells the $7 bundle, so a policy miss could put the whole checkout at risk. Do not create the Dodo product, do not email compliance, and do not add `/roast/` to the live nav until that answer is in and he says go.

**Prep that is safe in the repo, and can be drafted while he is away:**

- Terms and privacy paragraphs already written in `product/ROAST_DODO_STEPS.md` §5 — apply them to `store-site/terms/` and `privacy/` as a draft, but do not push a "live" roast.
- Reposition the offer as a **gift** (coworker farewell, birthday, promotion), not a mean personal attack. Mentors both said **$9 is too cheap** for a human-reviewed custom video; $19–29 (Claude) or $25–49 (Gemini) is the range to put in front of him. Price is his decision.
- A one-page FAQ: turnaround 48 hours, we can refuse and refund, no real-person private details, no impersonation, synthetic voice, human review, one free factual fix.
- A fulfilment checklist from `ROAST_DODO_STEPS.md` §6, so the first order does not scramble anyone.
- Keep FIRST50DD on the bundle only.

**Do not:** change the live price, email Dodo, run a test charge, or advertise the roast as available.

## 11. Weekly checkpoint schedule

All reviews are written into `voice/WEEKLY_REVIEWS.md` (and a short note under `plans/`). Do not message him unless posting is down, OAuth needs him, or a charge / policy issue appears.

| When (IST) | What | Decision to make |
|---|---|---|
| **Sun 6 Dec, ~18:00** | Checkpoint 1. Confirm: new bank live or not; FB posting off; email form live; YouTube still posting after the ~5 Dec OAuth window; still-reel-only queue running or still on the old six-format rotation. Pull 24 h / 72 h stats for everything posted 3–6 Dec. | If experiments have not been approved, keep logging the current mix and do not change the repo. If A is running, check that each variant has or will have n=6. |
| **Wed 9 Dec, ~18:00** | Mid-week pulse, 20 minutes. 24 h and 72 h on Experiment A. Watch for a dropped YouTube or IG slot. | Kill 9 s early only if it is already hopeless *and* n≥6. Otherwise wait until Sunday. |
| **Sun 13 Dec, ~18:00** | Checkpoint 2, the real review. Top 3 / bottom 3, work vs non-work split, caption and title variants if they started, email sign-up count, any follows or profile visits. | Lock a default still-reel length. Start or skip Experiment B. Draft the weekly memo if anyone is on the list. |
| **Wed 16 Dec or Thu 17 Dec, morning** | **Return briefing** (one short note): what ran, what won, what is waiting for his yes, the pilot pack location, the first shoot plan, bio/link changes only he can do, collab drafts (unsent), media kit outline, roast status. | His decisions, not ours. |

A 30-minute Sunday habit is enough. No daily dashboards.

## 12. What can be implemented in the repo now, vs what needs his yes

**Not implemented in this pass.** Reversible means we can switch the default back in one commit and the next slot uses the old behaviour. Live-channel changes are marked.

### Safe, reversible, and worth doing without waiting (once someone is asked to implement)

These change code or copy, not his accounts, and can be reverted.

1. **Still-reel-only format week** in `tools/manual_queue.py` (and YouTube `yt_format` in `autopilot.py`): stop scheduling quote images, carousels, hot takes and music reels. Keep a 2-per-week voice-reel holdout if wanted. This *does* change what goes out publicly, but the data already says those formats get ~0–20 plays and the stills get ~100–150. Revert by restoring `FORMAT_WEEK`.
2. **Hashtag trim to 5** on IG, drop `#shorts` from IG captions, move YouTube `#Shorts` from the title into the description (`generate.py` `HASHTAGS` / `caption_for`, `manual_queue.build_caption`).
3. **Caption default to C1** (second punchline footnote, no follow-beg). Keep "Link in bio." once the bio points at the email form.
4. **YouTube title: raw line, no `#Shorts` in the title** (Experiment D0 as the new default, D1 as a labelled variant).
5. **Still-reel duration flag** so 5 / 7 / 9 s can be set per slot for Experiment A (`make_still_reel` already takes `seconds=7`; wire it through the queue and autopilot with a receipt field).
6. **Experiment log file** and a small weekly stats helper that appends 24 h / 72 h pulls to it (wrap `meta_insights.py`; YouTube analytics only if the existing Actions token can read it — no new OAuth scopes without a yes).
7. **Drafts only, never sent:** media kit outline, 5 collab pitch drafts + target criteria, Threads/X 14-day line queue, 4 LinkedIn memo drafts, weekly memo template, roast FAQ and terms/privacy draft, return-briefing skeleton.

### Needs his yes (do not do these while he is away)

- Cutting the cadence from 3 posts/day to 1 hero post/day (mentors recommend it; it shrinks the experiment sample and is a brand-strategy change).
- Moving the 09:00 / 14:00 / 20:00 IST slots, or the Cloudflare Worker times, before we have audience-country data.
- Opening Threads, X, LinkedIn, Pinterest or TikTok accounts, or posting on them.
- Any Instagram / YouTube **bio, avatar, or pinned-post** change (needs his app). Same for Trial Reels.
- Commenting in character on other people's posts (needs him, and needs the CDO voice to exist on camera first).
- Contacting creators, brands, or Dodo compliance. Any email, DM, or form in his name.
- Going live with the roast, changing roast or bundle prices, test charges, or new Dodo products.
- Paid tools or boosts (see below).
- Raising work humour above ~25% on the basis of one week's data.
- Replacing Kokoro with his real voice on the still reels (good idea later; needs a recording session).

### Waiting on other executors, then a check only

Bank push, Facebook off, email form, YouTube OAuth, pilot pack. If any of these have not landed by the 6 December checkpoint, note it in the review. Do not rebuild them here.

## 13. Money: free path, and anything that costs

Nothing below should be bought or upgraded without a quoted cost and his yes.

| Item | Cost | Action |
|---|---|---|
| Kit Free | $0 up to 10,000 subscribers | Use this. |
| Kit Creator (sequences / automations) | Paid (do not subscribe on our say-so) | Flag only if he wants a true welcome drip. |
| beehiiv Lite | ~$49/month billed yearly | Not needed. |
| Postiz Cloud | $29–$99/month | Already rejected. Stay on GitHub Actions. |
| Boosting Reels / ads / lead ads | Paid, variable | No. |
| Print-on-demand merch (Printful / Gelato) | Unit cost later, no inventory | After 25k followers and 3 proven lines, not now. |
| Gemini bank refill | Existing optional `GEMINI_API_KEY`, weekly `refill.yml` | Fine if the key stays on a free quota. Do not add a paid API plan. |
| VPN or foreign-store tricks for TikTok | Not a money issue; a policy issue | Do not. |
| Dodo test purchase of the roast | About $9, refundable | Only with his yes after compliance answers. |

The $7 / ₹299 bundle and code FIRST50DD stay up and get no more build time. Platform ad revenue is irrelevant at this size (and YouTube's 2027 Partner thresholds are far away). The 90-day money, when he is back, is still: email list, then roasts, then deadpan studio work for brands.

## 14. Return pack for 17 December

When he is back, hand him one short briefing and these artefacts (paths may fill in as other work lands):

1. This plan, plus the experiment log and the 6 Dec / 13 Dec reviews.
2. The 7-video pilot pack (scripts, hooks, shot lists, captions, metrics) — written by the other executor.
3. What only he can do in the first 48 hours: review the 7 scripts; change the IG and YouTube bios and the bio link to the email form; pin the best still reel; film the first batch if he is willing; sign into Threads if he wants the joke lab; re-auth YouTube if it is still outstanding.
4. Unsent drafts: media kit outline, collab pitches, LinkedIn memos, weekly memo.
5. Decisions waiting: cadence cut to 1/day, roast price and Dodo email, whether to raise or keep the 25% work share, whether to record his own voiceovers.

The first week he is back should be a shoot week, not another tooling week.

## Sources

- Channel figures: live pull ~16:10 IST, 3 December 2026, as recorded in `claude_brief.md`.
- Brand rules: `BRAND_VOICE.md`. Mentorship: `claude_mentorship_reply.md`, `gemini_mentorship_reply.md`. Pipeline: `README.md`, `autopilot.py`, `generate.py`, `tools/manual_queue.py`, `tools/meta_insights.py`, `product/ROAST_DODO_STEPS.md`.
- Short-form practice, 2026: hook in the first 1–3 seconds and on-screen text for muted viewers ([Hootsuite, 2026](https://blog.hootsuite.com/short-form-video/), [RGBA on the 3-second hook](https://rgba.ai/blog/the-first-3-seconds-why-videos-go-viral-or-die)); IG ranking on watch time, likes per reach and sends per reach ([Influanced on Mosseri, 2025–26](https://influanced.com/learn/algorithms/how-the-instagram-reels-algorithm-works/), [Viewgum summary of platform ranking](https://viewgum.com/guides/how-short-video-feeds-rank-videos), including Meta's July 2026 Reels ranking comments). Practical IG length often cited at 7–15 s; our watch data says stay at the short end.
- Instagram 5-hashtag cap, from 18 December 2025 ([Instagram Help / @creators, reported through 2026](https://postnext.io/blog/instagram-hashtag-limit/)). YouTube Shorts titles and 1–3 description hashtags ([Clyper, Nov 2026](https://www.clyper.io/guides/youtube-shorts-seo); [YouTube Help on hashtags](https://support.google.com/youtube/answer/6390658)).
- TikTok still banned in India: government and TikTok statements after August 2025 access rumours ([TechCrunch, 22 Aug 2025](https://techcrunch.com/2025/08/22/tiktok-denies-india-comeback-after-reports-of-website-going-live/)); Delhi HC still treating the 2020 block as in force ([The Hindu, 27 Nov 2026](https://www.thehindu.com/news/cities/delhi/delhi-hc-pulls-up-tiktok-for-hiding-india-ban-while-seeking-trademark-protection/article71751067.ece)).
- Kit Free: $0 to 10,000 subscribers, broadcasts but no sequences ([Kit Help, 23 Sep 2026](https://help.kit.com/en/articles/16627071-the-kit-free-plan)). beehiiv Free: $0 to 2,500; Lite ~$49/month yearly ([beehiiv pricing, 2026](https://www.beehiiv.com/pricing)).
