# Architecture notes
Chosen: GitHub Actions cron + Meta Graph API (IG + FB, never-expiring Page token) + YouTube Data API. All free. Fully automatic, twice daily, no previews or holds.
Rejected: self-hosted Postiz (needs Postgres+Redis+Temporal, 2 GB RAM; still needs own Meta/Google apps), Postiz Cloud ($29-$99/mo), Meta Business Suite (manual, no YouTube).
Facts: YouTube `videos.insert` has its own 100/day quota and unverified projects may upload public videos; Instagram image/carousel publishing needs a public JPEG URL (handled by a throw-away `media` branch); Reels use resumable upload and need none.
