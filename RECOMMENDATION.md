# Auto-publish recommendation (all free)

## Pick: GitHub Actions cron + Meta Graph API (IG + FB) + YouTube Data API
Same pattern Aranya already runs for Life Is Wild (`egg3degg/my-youtube-bot`) and Sambhala Studio (`auto-short-generator`). `publish.py` and `.github/workflows/post.yml` are written and dry-run tested.

| Option | Cost | Verdict |
|---|---|---|
| **GitHub Actions + Graph API + YouTube API** | $0 (public repo = free minutes; Meta Standard Access needs no App Review for your own account; YouTube allows 100 uploads/day, unverified projects can post public) | **Recommended.** Runs with the PC off. Needs a one-time token setup and a 60-day Meta token refresh. |
| Self-hosted Postiz | $0 software, but needs Postgres + Redis + Temporal (2 GB RAM min). The Oracle free VM has 1 GB, and this box has no Docker. | Not worth it. You still must create your own Meta and Google apps. |
| Postiz Cloud | $29/mo (Standard, 5 channels), $39/mo (Team). 7-day trial. | Paid, so only with your OK. Handles app setup for you. |
| Meta Business Suite scheduler | $0 | IG + FB only, no YouTube, manual uploads, no automation. Good fallback for a first week. |
| Browser posting by Hermes (as for @acharya.vaidyadev) | $0 | Works but fragile. Use as the fallback if Graph API setup stalls. |

Public media URL for Instagram: raw GitHub URLs from a public repo (free, used in `post.yml`). Alternative: Cloudflare R2 (10 GB free; the existing bucket is private, so a presigned URL or a second public bucket is needed).

## Browser steps that need Aranya (or the box browser with the vault; no agent types passwords)
1. **GitHub**: create a public repo (e.g. `daily-demotivation`) under his account; push `/workspace/demotivation` (excluding `obsidian/`, `.env*`); add repo secrets (below).
2. **Meta for Developers** (developers.facebook.com, as the Meta account that owns the Page): reuse the existing app from the Sambhala work or create a free one. Add product "Instagram API with Instagram Login". Add `the.daily.demotivation` under App roles → Instagram Testers, then accept the invite in the Instagram app (Settings → Apps and websites → Tester invites). Generate a token with `instagram_business_basic` + `instagram_business_content_publish`; exchange it for a 60-day long-lived token. Note the Instagram user ID. Secrets: `IG_USER_ID`, `IG_ACCESS_TOKEN`.
3. **Facebook Page token** (optional, for FB cross-posting): Graph API Explorer, permissions `pages_manage_posts`, `pages_read_engagement`, `pages_show_list`, then take the Page access token for Page 1499959049865082. Secrets: `FB_PAGE_ID`, `FB_PAGE_TOKEN`. (Instagram's "share to Facebook" toggle is an alternative but only applies to reels/posts made in-app.)
4. **Google Cloud** (signed in as egg3degg@gmail.com): reuse the existing OAuth client, or create one. Enable YouTube Data API v3. **Set the OAuth consent screen to "In production"** (otherwise refresh tokens die after 7 days; this already broke Life Is Wild). Run the one-time consent flow, choosing the **Daily Dose of Demotivation** channel on the account/channel picker, and save the refresh token. Secrets: `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN`.
5. **Test**: run the workflow manually (`workflow_dispatch`) with a private/unlisted first post, then enable the schedule.

## Blockers and risks
- No tokens exist yet; nothing has been posted. Steps 2-4 need a signed-in browser (the box browser is logged into IG and FB; Google/Meta developer sign-ins may need fresh codes from Aranya via the secure form).
- Meta long-lived tokens expire in 60 days: add a refresh step or calendar reminder (about day 50).
- Facebook Page publishing in Development mode shows posts only to people with an app role. Set the app to Live (free; needs a privacy policy URL) if Page posts must be public. Instagram posting does not have this problem.
- The vault's default rule is human approval before publishing; he asked for full automation. The recommended compromise is a Telegram or chat preview with an opt-out hold. Hermes has been asked.
- Carousels and quote images are not posted to YouTube (Shorts needs video). Reels go to IG, FB and YouTube.
