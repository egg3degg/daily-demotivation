# ddd-post-dispatcher

Cloudflare Worker cron that triggers the Instagram/Facebook (`meta-post.yml`) and YouTube (`post.yml`) GitHub Actions workflows. GitHub's own `schedule` trigger is kept as a backup; it has been dropping runs on this public repo.

Crons (UTC): `35 3,14 * * *` and `5 4,15 * * *` — 09:05/09:35 and 20:05/20:35 IST. From 26 Dec 2026 there are 2 slots/day (09:00 and 20:00 IST); `35 8 25 12 *` and `5 9 25 12 *` fire 14:05/14:35 IST on 25 Dec 2026 only, the last 14:00 day. The workflows post for real (`dry_run=false` / `live=true`). Duplicate triggers are harmless: each job is idempotent.

## Secret the user must add

This Worker needs a **fine-grained GitHub personal access token**, stored as Worker secret `GH_DISPATCH_TOKEN`. Do not use a classic token or the box `gh` login; those are broader than Actions write.

1. Open https://github.com/settings/personal-access-tokens/new
2. Name: `ddd-post-dispatcher`
3. Expiration: 90 days (or your preference; rotate before it lapses)
4. Resource owner: the owner of `egg3degg`
5. Repository access: **Only select repositories** → `egg3degg/daily-demotivation`
6. Repository permissions: **Actions: Read and write**. Leave everything else at No access. (Metadata read is included automatically.)
7. Generate the token. Do not paste it into chat.
8. Add it as the Worker secret (from a machine with Wrangler logged in):

```
npx wrangler secret put GH_DISPATCH_TOKEN --config cf-dispatcher/wrangler.jsonc
```

Optional, only if you want a manual HTTPS trigger: also `npx wrangler secret put DISPATCH_KEY` and `POST /run` with `Authorization: Bearer <DISPATCH_KEY>`.

Until `GH_DISPATCH_TOKEN` is set, the Worker deploys and the cron runs, but each run logs that the token is missing. GitHub cron and a same-morning box dispatch remain the backup.

## Deploy

```
npx wrangler deploy --config cf-dispatcher/wrangler.jsonc
```
