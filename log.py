#!/usr/bin/env python3
"""Add one turn to .kaizen/LEARNINGS.md and say whether to go on.  log.py <result>
Reads the turn (JSON from the builder) in $TURN. Prints "go" or "rest"."""
import datetime, json, os, re, sys

FILE = ".kaizen/LEARNINGS.md"
one = lambda s, n: re.sub(r"\s+", " ", str(s or "")).strip()[:n]
result, turn = one(sys.argv[1], 300), json.loads(os.environ.get("TURN") or "{}")
with open(FILE, "a") as f:
    f.write(f"- {datetime.date.today()} | {result} | {one(turn.get('title'), 100) or 'no change'} | learned: {one(turn.get('learning'), 400)} | idea: {one(turn.get('idea'), 300)}\n")
last = [l.split(" | ")[1] for l in open(FILE) if l.startswith("- ") and l.count(" | ") >= 4][-3:]
print("rest" if result == "rested" or len(last) == 3 and "shipped" not in last else "go")
