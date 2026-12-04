#!/usr/bin/env bash
# Force-push pre-rendered manual_queue media to the orphan branch queue-media.
# History does not grow. Never includes secrets/ or state.json.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REMOTE="$(git -C "$ROOT" remote get-url origin)"
TMP="$(mktemp -d)"
trap 'rm -rf "$TMP"' EXIT

mkdir -p "$TMP/manual_queue"
# Item folders only — receipts live on main in manual_queue/state.json.
if command -v rsync >/dev/null 2>&1; then
  rsync -a --exclude 'state.json' --exclude '*.tmp' --exclude '.git' "$ROOT/manual_queue/" "$TMP/manual_queue/"
else
  cp -a "$ROOT/manual_queue/." "$TMP/manual_queue/"
  rm -f "$TMP/manual_queue/state.json"
fi

if [[ ! -d "$TMP/manual_queue" ]] || [[ -z "$(ls -A "$TMP/manual_queue")" ]]; then
  echo "no queue media to publish" >&2
  exit 1
fi

# Guard: never ship token files if someone copied secrets into a queue folder.
if find "$TMP" -type f \( -name '*token*' -o -name '*secret*' -o -name '.env*' \) | grep -q .; then
  echo "refusing to publish: found a filename that looks like a secret" >&2
  find "$TMP" -type f \( -name '*token*' -o -name '*secret*' -o -name '.env*' \) >&2
  exit 1
fi

cd "$TMP"
git init -q
git checkout -q -b queue-media
git config user.name "demotivation-bot"
git config user.email "bot@users.noreply.github.com"
cat > README.md << 'EOF'
# queue-media

Orphan branch of pre-rendered Instagram/Facebook queue files (images, reels, captions).
Force-pushed so git history does not grow. Receipts stay on `main` in `manual_queue/state.json`.

Refresh after `tools/manual_queue.py fill` with:

    bash tools/publish_queue_media.sh
EOF
git add README.md manual_queue
git commit -qm "queue media $(date -u +%Y-%m-%dT%H:%MZ)"
git remote add origin "$REMOTE"
# In GitHub Actions, actions/checkout keeps the push credential as an extraheader in the
# main checkout's local config; copy it so this temp repo can push too. No-op locally.
HDR="$(git -C "$ROOT" config --get http.https://github.com/.extraheader || true)"
if [[ -n "$HDR" ]]; then git config http.https://github.com/.extraheader "$HDR"; fi
git push -f origin queue-media
echo "published queue-media to $REMOTE"
