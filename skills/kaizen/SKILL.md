---
name: kaizen
description: Add Kaizen, the recursive self-improvement (RSI) loop, to the current app, or check, pause, resume or steer it. Use when the user says "add Kaizen", "add RSI", "make this app improve itself", "self-improving", or asks how Kaizen is doing or to stop it.
---

# Kaizen

Kaizen runs on GitHub Actions in the app's own repository. Each turn looks at the live app, builds one small change, checks and reviews it, ships it, tests the live site, undoes the change if something got worse, and writes down what it learned. Then it starts the next turn.

Plugin files: `${CLAUDE_PLUGIN_ROOT}`.

## Add it to an app

### 1. See if it fits

- The app is a website in a GitHub repository, and pushing to its main branch puts it live. If pushing does not deploy, stop and say so: Kaizen would ship changes nobody sees.
- The repository is public. In a private one the hour between turns uses paid Actions minutes, so tell the user and ask before going on. Never make a repository public yourself.
- `gh auth status` works, and the user can administer the repository.
- If `.kaizen/` already exists, it is installed: go to "Look after it".

### 2. Write its files

On a new branch from an up-to-date main, copy everything in `${CLAUDE_PLUGIN_ROOT}/skills/kaizen/templates/` into the app, hidden folders included. Then fill them in from what the app really is. Read its README, agent rules, build, tests and CI first.

- `.github/workflows/kaizen.yml`: replace `LIVE_URL` with the live origin, such as `https://example.com`.
- `.kaizen/GOAL.md`: replace every bracketed line.
- `.kaizen/check.sh`: the app's real install, build and test commands. It runs on a clean Ubuntu machine and must fail when something is broken. If pages are generated and committed, run each builder through the template's `rebuilds` function, not `git diff`; otherwise delete that function. It must not leave untracked files behind: Kaizen commits what it finds. If the app has no tests, write a small one for its main path.
- `.kaizen/rules.json` (`*` also matches across folders):
  - `pages`: 5 to 15 paths, one per kind of page. They must work without signing in.
  - `protected`: facts and data a visitor relies on, prices, legal and privacy pages, sign-in, payments, analytics, database migrations, deploy settings, and code that a push does not deploy. No test can tell that a fact is wrong, so list them all.
  - `tests`: existing tests. The loop may add tests but never change one.
  - `generated`: committed build output, which does not count towards `max_lines`. List pages written by hand under `hand_written`.

Look for text that says when something was checked or updated but is really the day of the build. Kaizen rebuilds often and would keep renewing a false claim. Fix it first.

If the repository's agent rules require approval to merge or publish, show the user the exception you would add for Kaizen, and add it only if they agree.

### 3. Prove it locally

- `bash .kaizen/check.sh` passes twice in a row, and `git status` shows nothing new afterwards.
- It fails when you break something on purpose. Then undo that.
- Every path in `pages` opens on the live site: `cd ${CLAUDE_PLUGIN_ROOT} && npm install --silent --ignore-scripts`, then `node ${CLAUDE_PLUGIN_ROOT}/browse.mjs LIVE_URL .kaizen/rules.json /tmp/kaizen-live.json`.

### 4. Ask how much it may do

Show the user the goal, the off-limits list and the pages. Then ask one question: may checked changes go live without them, or should it only rehearse for now? Also say that each turn uses their Claude plan's limits. One turn cost about $1 at API prices on a mid-sized site, and the default pace is one an hour (`pace_minutes` in `kaizen.yml`).

After they agree, commit, open a pull request, and merge it once its checks pass and they have said yes to merging.

### 5. The token

Only the user can do this: the token gives access to their Claude account. Never run it for them, and never read or ask for the token. Give them this one command to run in a terminal (macOS), with the real path and repository filled in:

    bash ${CLAUDE_PLUGIN_ROOT}/connect.sh OWNER/REPO

They click Authorize in the browser and wait for "Done". Check with `gh secret list -R OWNER/REPO`.

### 6. Rehearse, then go live

1. `gh workflow run kaizen.yml` rehearses: it publishes nothing while the `KAIZEN_LIVE` variable is not `true`.
2. When it finishes, read the run's summary and the `change` artifact. Check the whole change, not only its description. Fix what looks wrong and rehearse again.
3. Only if the user chose to go live: `gh variable set KAIZEN_LIVE --body true`, then `gh workflow run kaizen.yml`.
4. Watch the first live turn. Test its change on the live site yourself, and confirm that the next turn starts.

## Look after it

- **How is it doing:** read `.kaizen/LEARNINGS.md` on main (what shipped, what was rejected or undone, and why) and `gh run list -w kaizen.yml`. Tell the user what changed for visitors, not how many turns ran.
- **Stop:** `gh workflow disable kaizen.yml`. A turn already running still finishes unless you cancel it with `gh run cancel`.
- **Resume:** `gh workflow enable kaizen.yml`, then `gh workflow run kaizen.yml`.
- **Ask it for something:** the user opens a GitHub issue from the account that owns the repository. Kaizen takes those first and ignores everyone else's.
- **Undo a change:** `git revert` the commit on main.
- **Slower or faster:** `pace_minutes` in `kaizen.yml`.
- **"Kaizen asks" issues** are its requests to change its own rules. Only the user decides those.
