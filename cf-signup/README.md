# cf-signup — free email signup (Cloudflare Worker + KV, no paid services)

Worker `ddd-signup` stores signups in KV namespace `ddd-signups`. The form lives on
https://demotivation.shaolinpanda.com/free/ (repo egg3degg/daily-demotivation-store).

- `POST /subscribe` (form or JSON `{email}`), honeypot field `company`, per-IP and daily caps
- `GET /unsubscribe?t=<token>`: one-click delete
- `GET /admin/export` with `Authorization: Bearer <ADMIN_TOKEN>`: JSON list of subscribers
  (token is stored in `secrets/signup_admin_token.txt`, git-ignored)
Deployed via the Cloudflare API (see tools in the task log); no wrangler needed.
