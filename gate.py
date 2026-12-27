#!/usr/bin/env python3
"""Apply a patch to a clean checkout, or refuse it.  gate.py <rules.json> <patch>
Exit 0: applied and staged. Exit 1: refused, reason on stdout, tree left clean."""
import json, subprocess, sys
from fnmatch import fnmatchcase

# The loop may never touch what judges it, in any app.
ALWAYS = [".github/*", ".kaizen/*", ".claude/*", ".git*", "*/.git*", "CLAUDE.md", "*/CLAUDE.md", "AGENTS.md", "*/AGENTS.md", ".mcp.json", "CNAME"]

def git(*a):
    return subprocess.run(["git", *a], capture_output=True, text=True)

def hit(path, globs):   # "*" also crosses folders
    return any(fnmatchcase(path, g) for g in globs)

def refusal(rules, patch):
    r = git("apply", "--index", "--binary", patch)
    if r.returncode: return "does not apply to the current main: " + r.stderr.strip()[:200]
    raw = git("diff", "--cached", "--raw", "--no-renames", "-z").stdout.split("\0")[:-1]
    if not raw: return "empty change"
    lines = 0
    counts = {}
    for row in git("diff", "--cached", "--numstat", "--no-renames", "-z").stdout.split("\0")[:-1]:
        add, rem, path = row.split("\t", 2)
        counts[path] = 0 if add == "-" else int(add) + int(rem)
    for meta, path in zip(raw[::2], raw[1::2]):
        _, mode, _, _, status = meta.split()
        if mode in ("120000", "160000"): return f"links are not allowed: {path}"
        if hit(path, ALWAYS + rules.get("protected", [])): return f"off limits: {path}"
        if status != "A" and hit(path, rules.get("tests", [])): return f"existing test changed: {path}"
        if path in rules.get("hand_written", []) or not hit(path, rules.get("generated", [])): lines += counts.get(path, 0)
    limit = rules.get("max_lines", 400)
    if lines > limit: return f"too big: {lines} changed lines, the limit is {limit}"

if __name__ == "__main__":
    why = refusal(json.load(open(sys.argv[1])), sys.argv[2])
    if why:
        git("reset", "-q", "--hard"); git("clean", "-fdq")
        print(why); sys.exit(1)
    print("applied")
