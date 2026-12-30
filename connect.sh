#!/usr/bin/env bash
# Create a Claude token and save it to an app's GitHub repository, with no copying.
#   bash connect.sh owner/repo      (macOS; you approve in the browser)
set -euo pipefail
repo=${1:?usage: bash connect.sh owner/repo}
umask 077
log=$(mktemp)
trap 'rm -f "$log"' EXIT
echo "Your browser will open. Click Authorize there, then come back here."
# a very wide screen keeps the token on one line; the recording is deleted on exit
script -q "$log" sh -c 'stty cols 500 2>/dev/null; exec claude setup-token' || true
token=$(LC_ALL=C sed -E $'s/\x1b\\[[0-9;?]*[ -\\/]*[@-~]//g' "$log" | LC_ALL=C grep -aoE 'sk-ant-oat[A-Za-z0-9_-]{60,}' | awk 'length > n { n = length; t = $0 } END { print t }') || true
[ -n "$token" ] || { echo; echo "No token was created, so nothing was saved. Run this again."; exit 1; }
printf %s "$token" | gh secret set CLAUDE_CODE_OAUTH_TOKEN -R "$repo"
echo; echo "Done. The token is saved to $repo. Go back to Claude and say it is saved."
