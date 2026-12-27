#!/usr/bin/env bash
# Put a checked patch live and undo it if the live site gets worse.
#   ship.sh <patch> <message-file> <live-url>     prints "shipped", "undone" or "refused: why" on the last line
# Runs inside the app's checkout of its main branch. Needs GH_TOKEN, GITHUB_REPOSITORY and git push rights.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd) patch=$1 message=$2 live=$3
rules=.kaizen/rules.json tmp=$(mktemp -d) branch=$(git branch --show-current)

push() { for _ in 1 2 3 4; do git pull -q --rebase origin "$branch" && git push -q origin "$branch" && return; sleep 5; done; return 1; }

deployed() { # wait until the host serves a build that contains HEAD
  local status commit
  if ! gh api "repos/$GITHUB_REPOSITORY/pages" >/dev/null 2>&1; then sleep 180; return; fi   # shortcut: fixed wait for hosts other than GitHub Pages, ask the host when one is added
  for _ in $(seq 80); do
    read -r status commit < <(gh api "repos/$GITHUB_REPOSITORY/pages/builds/latest" --jq '.status+" "+.commit') || true
    git fetch -q origin "$branch"
    if git merge-base --is-ancestor HEAD "${commit:-none}" 2>/dev/null; then
      [ "$status" = built ] && return
      [ "$status" = errored ] && return 1
    fi
    sleep 15
  done
  return 1
}

if ! why=$(python3 "$here/gate.py" "$rules" "$patch"); then echo "refused: $why"; exit; fi
git commit -qF "$message"
node "$here/browse.mjs" "$live" "$rules" "$tmp/before.json"
push
sha=$(git rev-parse HEAD)
if deployed && node "$here/browse.mjs" "$live" "$rules" "$tmp/after.json" "$tmp/before.json"; then echo shipped; exit; fi
git revert --no-edit "$sha" >/dev/null
push
echo undone
