# Kaizen

An app that improves itself, one small checked change at a time, until you stop it. It runs on GitHub Actions with [claude-code-action](https://github.com/anthropics/claude-code-action).

Look → pick one thing → build → check → review → ship → test the live site, undo if worse → write down what was learned → again.

- The Claude that builds has a read-only GitHub token. Separate jobs check, review and publish.
- `gate.py` refuses a change that is too big, edits an existing test, or touches a protected file. The loop can never edit its own checks, goal or permissions.
- `browse.mjs` opens the app's pages in Chrome at phone and desktop width, before and after.
- `ship.sh` puts the change live, looks again, and reverts it if a new problem appears.
- It rests after three turns in a row without a shipped change, or when nothing is worth doing.

## Add it to an app

Install the plugin in Claude Code, once:

```bash
claude plugin marketplace add boogaav/kaizen && claude plugin install kaizen@kaizen
```

Then open an app's folder in a new session and say **"add Kaizen to this app"**. Claude writes the goal, checks and off-limits list from the app itself, asks how much may go live without you, and runs a rehearsal first. You create the Claude token with one command.

The app needs a GitHub repository whose main branch deploys by itself. It should be public: the wait between turns uses Actions minutes, which are free only there. The live check knows GitHub Pages; any other host gets a fixed three-minute wait.

Afterwards, ask "how is Kaizen doing?", or tell it to stop, resume or slow down. The steps are in [SKILL.md](skills/kaizen/SKILL.md), if you would rather do it by hand.

Stop: `gh workflow disable kaizen.yml`. A turn already running still finishes, unless you cancel it.

The loop reads GitHub issues opened by the repository owner, and nobody else's.

Test: `npm install && python3 test_kaizen.py`

The keep-or-discard loop follows Karpathy's [autoresearch](https://github.com/karpathy/autoresearch).
