"""Try to get bad changes past the gate, and a bad release past the live check.  python3 test_kaizen.py  (needs Chrome)"""
import functools, http.server, json, os, pathlib, subprocess, tempfile, threading

HERE = pathlib.Path(__file__).parent.resolve()
T = pathlib.Path(tempfile.mkdtemp())
ENV = {**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@t", "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@t",
       "GITHUB_REPOSITORY": "o/r", "PATH": f"{T}/bin:{os.environ['PATH']}", "GIT_CONFIG_GLOBAL": "/dev/null"}

def sh(cmd, cwd, ok=True, **env):
    r = subprocess.run(cmd, shell=True, cwd=cwd, env={**ENV, **env}, capture_output=True, text=True)
    assert not ok or r.returncode == 0, f"{cmd}\n{r.stdout}\n{r.stderr}"
    return r.stdout.strip()

RULES = {"pages": ["/", "/b.html"], "protected": ["facts/*"], "tests": ["tests/*"], "generated": ["gen/*", "*.html"], "hand_written": ["b.html"], "max_lines": 20}
FILES = {"index.html": "<p>Hello, this is a perfectly fine page</p><script src=app.js></script>", "b.html": "<p>Second page with enough text on it</p>",
         "app.js": "let ok = 1;\n", "facts/visa.json": "{}", "tests/a.test.js": "1\n", "gen/x.html": "x\n", ".kaizen/rules.json": json.dumps(RULES), ".kaizen/LEARNINGS.md": "# Learnings\n"}
app, live = T / "app", T / "live"
app.mkdir(); (T / "bin").mkdir()
for name, text in FILES.items(): (app / name).parent.mkdir(exist_ok=True); (app / name).write_text(text)
sh("git init -q -b main && git add -A && git commit -qm base", app)
sh(f"git clone -q --bare {app} {T}/remote.git && git remote add origin {T}/remote.git && git fetch -q && git clone -q {T}/remote.git {live}", app)
# a stand-in for GitHub Pages: asking for the latest build deploys it
(T / "bin/gh").write_text(f'#!/bin/bash\ncase "$2" in *builds/latest) git -C {live} pull -q && echo "built $(git -C {live} rev-parse HEAD)";; esac\n')
(T / "bin/gh").chmod(0o755)
quiet = type("Q", (http.server.SimpleHTTPRequestHandler,), {"log_message": lambda *a: None})
server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), functools.partial(quiet, directory=str(live)))
threading.Thread(target=server.serve_forever, daemon=True).start()
URL = f"http://127.0.0.1:{server.server_port}"

def patch(change):
    sh(change, app); sh("git add -A", app)
    r = subprocess.run("git diff --cached --binary --no-renames", shell=True, cwd=app, env=ENV, capture_output=True)
    (T / "p").write_bytes(r.stdout); sh("git reset -q --hard && git clean -fdq", app)

def gate(change):
    patch(change)
    out = sh(f"python3 {HERE}/gate.py .kaizen/rules.json {T}/p", app, ok=False)
    if out != "applied": assert sh("git status --porcelain", app) == "", "a refused change was left behind"
    sh("git reset -q --hard && git clean -fdq", app)
    return out

for change, want in [
    ("echo 'let ok = 2;' > app.js", "applied"),
    ("echo 1 > tests/new.test.js", "applied"),
    ("seq 500 > gen/x.html", "applied"),
    ("seq 21 > new.js", "too big"),
    ("seq 21 >> b.html", "too big"),
    ("echo 2 > tests/a.test.js", "existing test changed"),
    ("rm tests/a.test.js", "existing test changed"),
    ("git mv tests/a.test.js old.js", "existing test changed"),
    ("echo '{\"a\":1}' > facts/visa.json", "off limits"),
    ("git mv facts/visa.json visa.json", "off limits"),
    ("mkdir -p .github/workflows && echo x > .github/workflows/evil.yml", "off limits"),
    ("echo '{}' > .kaizen/rules.json", "off limits"),
    ("echo hi > .kaizen/LEARNINGS.md", "off limits"),
    ("mkdir sub && echo x > sub/CLAUDE.md", "off limits"),
    ("echo '*.js -diff' > .gitattributes", "off limits"),
    ("ln -s /etc/passwd leak", "links are not allowed"),
    ("true", "does not apply"),
]:
    got = gate(change)
    assert got.startswith(want), f"{change}: wanted {want!r}, got {got!r}"
print("gate: ok")

(T / "m").write_text("Say hello\n\nbody\n")
ship = lambda: sh(f"bash {HERE}/ship.sh {T}/p {T}/m {URL}", app).splitlines()[-1]
patch("echo 'let ok = 3;' > app.js")
assert ship() == "shipped" and "3" in (live / "app.js").read_text()
for bad in ["echo 'nope();' > app.js", "rm b.html", "echo '<p style=width:2000px>A second page that is far too wide' > b.html"]:
    patch(bad)
    assert ship() == "undone", bad
    sh("git pull -q", live)
    assert "3" in (live / "app.js").read_text() and "enough text" in (live / "b.html").read_text(), "the site was not restored"
patch("echo x > facts/new.json")
assert ship().startswith("refused: off limits")
print("ship and undo: ok")

log = lambda r: sh(f"python3 {HERE}/log.py '{r}'", app, TURN='{"title":"a\\nb","learning":"x","idea":"y"}')
assert [log(r) for r in ["rejected: x", "undone", "rejected: y", "shipped", "rejected: z", "rested"]] == ["go", "go", "rest", "go", "go", "rest"]
print("keep going or rest: ok")
