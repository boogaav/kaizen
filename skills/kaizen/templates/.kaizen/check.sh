#!/usr/bin/env bash
# What must pass before a change goes live. Runs on a clean Ubuntu machine and has to install what it needs.
set -euo pipefail
cd "$(dirname "$0")/.."

# For apps that commit generated pages: `rebuilds COMMAND` fails when the folder does not match what its builder makes.
# A plain `git diff` is not enough: it also reports the change being checked, and misses a hand-edited page it just rebuilt.
state() { local i; i=$(mktemp -u); cp "$(git rev-parse --git-path index)" "$i"; GIT_INDEX_FILE=$i git add -A; GIT_INDEX_FILE=$i git write-tree; }
rebuilds() {
  local before after; before=$(state); "$@"; after=$(state)
  [ "$before" = "$after" ] && return
  git diff --stat "$before" "$after" | tail -15
  echo "Pages were out of step with their builder. They are rebuilt now: run this again."; exit 1
}

echo "replace this with the app's own build and tests"; exit 1
