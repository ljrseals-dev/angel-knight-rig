#!/usr/bin/env bash
# Push this repo to GitHub after a delay.
#
# Usage:
#   ./push_with_delay.sh [DELAY] [REMOTE_URL]
#   DELAY accepts anything `sleep` does: 90, 30m, 2h  (default: 10m)
#   REMOTE_URL defaults to git@github.com:ljrseals-dev/angel-knight-rig.git
#
# Create the empty repo on GitHub first (no README), and be signed in
# (SSH key or `gh auth login`). Press Ctrl+C during the wait to cancel.
set -euo pipefail
cd "$(dirname "$0")"

DELAY="${1:-10m}"
REMOTE="${2:-git@github.com:ljrseals-dev/angel-knight-rig.git}"

if ! git remote get-url origin >/dev/null 2>&1; then
  git remote add origin "$REMOTE"
fi

echo "Pushing to $(git remote get-url origin) in $DELAY (Ctrl+C to cancel)..."
sleep "$DELAY"
git branch -M main
git push -u origin main
echo "Pushed."
