"""`circadian demo`: a one-command, zero-setup tour on a SYNTHETIC repo.

The repo is invented here with a planted late-night bug pattern, so a first-time viewer can see what a
clear signal looks like and watch the pre-commit nudge fire. Its numbers are not findings about real people.
The history is written with `git fast-import`. Tracing it may take a minute or more.
"""

from __future__ import annotations

import os
import random
import subprocess
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

# Planted truth: chance that a commit's line is later "fixed", by 4-hour block start.
PLANTED = {0: 0.30, 4: 0.12, 8: 0.08, 12: 0.10, 16: 0.10, 20: 0.16}
HOUR_WEIGHTS = [3, 2, 1, 1, 1, 1, 1, 2, 4, 6, 8, 8, 6, 7, 8, 8, 7, 6, 5, 5, 6, 6, 5, 4]
AUTHORS = [("Sam Example", "sam@example.invalid"), ("Riley Example", "riley@example.invalid"),
           ("Alex Example", "alex@example.invalid")]
TZ = timezone(timedelta(hours=-5))


def _data(b: bytes) -> bytes:
    return b"data %d\n" % len(b) + b + b"\n"


def build_synthetic_repo(path: Path, commits: int = 600, seed: int = 7) -> int:
    """Write a synthetic history into a new repo at `path`. Returns the number of commits written."""
    rng = random.Random(seed)
    path.mkdir(parents=True, exist_ok=False)
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_SYSTEM": os.devnull}
    subprocess.run(["git", "init", "-q", "-b", "main", str(path)], check=True, env=env)
    files = [f"src/mod{i}.py" for i in range(40)]
    contents = {f: [f"value_{j} = {j}" for j in range(30)] for f in files}
    day = datetime(2023, 1, 2, tzinfo=TZ)
    pending: list[tuple[str, int]] = []
    stream: list[bytes] = []
    mark = 0

    def emit(when: datetime, who: tuple[str, str], msg: str, f: str) -> None:
        nonlocal mark
        mark += 1
        sig = f"{who[0]} <{who[1]}> {int(when.timestamp())} -0500\n".encode()
        stream.append(b"commit refs/heads/main\nmark :%d\nauthor " % mark + sig + b"committer " + sig)
        stream.append(_data(msg.encode()))
        if mark > 1:
            stream.append(b"from :%d\n" % (mark - 1))
        stream.append(f"M 100644 inline {f}\n".encode() + _data(("\n".join(contents[f]) + "\n").encode()))

    for n in range(commits):
        day += timedelta(hours=rng.uniform(6, 30))
        hour = rng.choices(range(24), weights=HOUR_WEIGHTS)[0]
        when = day.replace(hour=hour, minute=rng.randrange(60))
        who = rng.choice(AUTHORS)
        if pending and rng.random() < 0.5:  # fix an earlier bad line first
            bf, bl = pending.pop(rng.randrange(len(pending)))
            contents[bf][bl] = f"value_{bl} = {bl}  # corrected {n}"
            emit(when - timedelta(minutes=5), rng.choice(AUTHORS), f"Fix wrong value in {bf}", bf)
        f = rng.choice(files)
        line = rng.randrange(30)
        contents[f][line] = f"value_{line} = {n}"
        emit(when, who, f"Update {f}", f)
        if rng.random() < PLANTED[max(b for b in PLANTED if b <= hour)]:
            pending.append((f, line))
    subprocess.run(["git", "-C", str(path), "fast-import", "--quiet"], input=b"".join(stream) + b"done\n",
                   check=True, env=env)
    subprocess.run(["git", "-C", str(path), "checkout", "-q", "main"], check=True, env=env)
    return mark


def run_demo(out: str | None, keep: str | None, open_browser: bool) -> int:
    import argparse
    import json
    import sys

    from .cli import CACHE, check_message, cmd_report

    getattr(sys.stdout, "reconfigure", lambda **k: None)(line_buffering=True)  # keep our lines in order with git/progress output on stderr
    print("=" * 64)
    print(" Circadian demo on a SYNTHETIC repo")
    print(" The history below is invented, with a planted late-night bug pattern,")
    print(" so you can see a clear signal. These are NOT findings about real people.")
    print("=" * 64)
    base = Path(keep) if keep else Path(tempfile.mkdtemp(prefix="circadian-demo-")) / "synthetic-repo"
    n = build_synthetic_repo(base)
    print(f"\n1) Built a synthetic repo with {n} commits: {base}\n")
    print("2) Looking for earlier commits linked to possible fixes (git blame)...")
    html_out = out or "circadian-demo-SYNTHETIC.html"
    args = argparse.Namespace(repo=str(base), demo_repo=str(base), output=html_out, name="SYNTHETIC demo repo",
                              since=None, as_of=None,
                              max_fixes=100000, settle_days=30, people=0, anon=True, json=None, no_cache=False)
    rc = cmd_report(args)
    if rc:
        return rc
    cache = json.loads((base / ".git" / CACHE).read_text(encoding="utf-8"))
    print("\n3) The optional review prompt, as if you committed at 2 AM:")
    risky, msg = check_message(cache, None, 2)
    print(msg if risky else "   " + msg)
    _, msg = check_message(cache, None, 10)
    print("   ...and at 10 AM: " + msg.strip())
    page = Path(html_out).resolve()
    print(f"\n4) Open the report: {page.as_uri()}")
    print("The report includes the synthetic repo path. Check it before sharing.")
    if not keep:
        print("This repo is temporary. Use --keep with a new directory to keep a future demo.")
    if open_browser:
        import webbrowser

        if not webbrowser.open(page.as_uri()):
            print(f"Browser unavailable. Open the HTML file manually: {page.name}")
    sys.stdout.flush()
    return 0
