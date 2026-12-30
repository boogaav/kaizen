# Kaizen

An app that improves itself, one small checked change at a time, until you stop it. It runs on GitHub Actions with [claude-code-action](https://github.com/anthropics/claude-code-action).

Look → pick one thing → build → check → review → ship → test the live site, undo if worse → write down what was learned → again.

- The Claude that builds has a read-only GitHub token. Separate jobs check, review and publish.
- `gate.py` refuses a change that is too big, edits an existing test, or touches a protected file. The loop can never edit its own checks, goal or permissions.
- `browse.mjs` opens the app's pages in Chrome at phone and desktop width, before and after.
- `ship.sh` puts the change live, looks again, and reverts it if a new problem appears.
- It rests after three turns in a row without a shipped change, or when nothing is worth doing.

## Add it to an app

The app needs a GitHub repository whose main branch deploys by itself. It must be public: the wait between turns uses Actions minutes, which are free only there. The live check knows GitHub Pages; any other host gets a fixed three-minute wait.

1. Copy [CIV FM's `.kaizen/`](https://github.com/boogaav/civ-fm/tree/main/.kaizen) and rewrite `GOAL.md`, `check.sh` and `rules.json` for the app. Empty `LEARNINGS.md`.
2. Copy [its `kaizen.yml`](https://github.com/boogaav/civ-fm/blob/main/.github/workflows/kaizen.yml) and change `live_url`.
3. `bash connect.sh owner/repo` creates a Claude token and saves it to the repository (macOS).
4. `gh workflow run kaizen.yml` rehearses one turn and publishes nothing. Read its summary.
5. `gh variable set KAIZEN_LIVE --body true`, then run it again. It now goes on by itself.

Stop: `gh workflow disable kaizen.yml`. A turn already running still finishes, unless you cancel it.

The loop reads GitHub issues opened by the repository owner, and nobody else's.

Test: `npm install && python3 test_kaizen.py`

The keep-or-discard loop follows Karpathy's [autoresearch](https://github.com/karpathy/autoresearch).
