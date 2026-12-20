"""`circadian audit`: draw a reproducible sample of traced pairs for a human to check, and score the filled sheet.

The question for each pair: is the origin commit really where the bug came from, or did the fix just happen to
touch lines it wrote (a rename, a reformat, a harmless tweak)? Only a person can say. `audit-score` turns the
ticked boxes into a precision with an honest range.
"""

from __future__ import annotations

import random
import re

from .gitdata import Commit, git
from .report import plural
from .stats import wilson
from .szz import DIFF_FLAGS, SKIP_PATH, _changed_files

MAX_BLOCK = 25
VERDICT_LINE = ("Verdict: [ ] real bug origin  [ ] not a bug origin  [ ] can't tell")
CHOICES = (("real", "real bug origin"), ("not", "not a bug origin"), ("unsure", "can't tell"))


def sample_pairs(pairs: list[dict], n: int, seed: int) -> list[dict]:
    """At most one pair per fix commit, then n of those, drawn with random.Random(seed) on a sorted list."""
    rng = random.Random(seed)
    by_fix: dict[str, list[dict]] = {}
    for p in sorted(pairs, key=lambda p: (p["fix"], p["origin"], p["path"])):
        by_fix.setdefault(p["fix"], []).append(p)
    one_each = [rng.choice(by_fix[f]) for f in sorted(by_fix)]
    return rng.sample(one_each, min(n, len(one_each)))


def _trim(lines: list[str]) -> list[str]:
    if len(lines) <= MAX_BLOCK:
        return lines
    return lines[:MAX_BLOCK] + [f"... ({len(lines) - MAX_BLOCK} more lines not shown)"]


def fix_hunks(repo: str, pair: dict) -> list[str]:
    """The fix's diff hunks that touch the blamed lines (a little context, trimmed)."""
    fix, path = pair["fix"], pair["path"]
    parent = git(repo, "rev-parse", fix + "^").strip()
    new = dict(_changed_files(repo, parent, fix)).get(path, path)
    specs = [f":(literal){path}"] + ([f":(literal){new}"] if new != path else [])
    out = git(repo, "diff", *DIFF_FLAGS, "-U2", "-w", parent, fix, "--", *specs).splitlines()
    blamed = {n for n, _ in pair["lines"]}
    hunks, cur = [], None
    for line in out:
        m = re.match(r"^@@ -(\d+)(?:,(\d+))? ", line)
        if m:
            cur = [line, int(m.group(1)), int(m.group(2)) if m.group(2) is not None else 1]
            hunks.append(cur)
        elif cur is not None:
            cur.append(line)
    keep: list[str] = []
    for h in hunks:
        start, count = h[1], h[2]
        if any(start <= n < start + max(count, 1) + 2 for n in blamed):
            keep += [h[0]] + h[3:]
    return keep


def _day(c: Commit) -> str:
    return c.when.strftime("%Y-%m-%d")


def build_sheet(repo: str, name: str, sample: list[dict], by_sha: dict[str, Commit], total_pairs: int, seed: int,
                max_fixes: int) -> str:
    out = [f"# Circadian tracer audit: {name}", "",
           f"{plural(len(sample), 'traced pair')} drawn at random (seed {seed}, `--max-fixes {max_fixes}`) from "
           f"{plural(total_pairs, 'traced pair')}, at most one per fix commit.", "",
           "Private sheet. Keep subjects, files, code and diffs outside the checkout.", "",
           "Git attributes lines changed by a possible **fix** to a candidate **origin**. "
           "Check the excerpts and the fix's change, then "
           "tick exactly one box with `[x]`. Mark \"real bug origin\" only if the origin plausibly introduced the bug "
           "the fix repairs. Mark \"not a bug origin\" if the fix is not a bug fix, or the origin only moved, renamed "
           "or reformatted the lines. Use \"can't tell\" freely. Pass the saved path to `python3 -m circadian audit-score`.",
           "Run `python3 -m circadian ...` commands from inside the circadian folder (the one that contains the `circadian` package).",
           ""]
    for i, p in enumerate(sample, 1):
        o, f = by_sha[p["origin"]], by_sha[p["fix"]]
        blamed = _trim([f"{n}: {t}" for n, t in p["lines"]])
        diff = _trim(fix_hunks(repo, p))
        out += [f"## {i}", "",
                f"- Origin: `{o.sha[:12]}` {o.subject} ({_day(o)})",
                f"- Fix: `{f.sha[:12]}` {f.subject} ({_day(f)})",
                f"- File: `{p['path']}`", "",
                "Blamed lines and line numbers in the fix's parent (the origin may differ):", "",
                "~~~text", *blamed, "~~~", "",
                "The fix's change around those lines:", "",
                "~~~diff", *diff, "~~~", "",
                VERDICT_LINE, "Reason:", ""]
    return "\n".join(out)


BOX = re.compile(r"\[( |x|X)\]\s*(real bug origin|not a bug origin|can't tell)")


def parse_sheet(text: str) -> dict:
    """Count the verdicts in a sheet. A line with no box ticked is unfilled; more than one ticked is ambiguous."""
    counts = {"real": 0, "not": 0, "unsure": 0, "unfilled": 0, "ambiguous": 0}
    for line in text.splitlines():
        if not line.startswith("Verdict:"):
            continue
        ticked = [label for mark, label in BOX.findall(line) if mark in "xX"]
        if len(ticked) == 1:
            counts[{lab: key for key, lab in CHOICES}[ticked[0]]] += 1
        elif ticked:
            counts["ambiguous"] += 1
        else:
            counts["unfilled"] += 1
    return counts


def score(counts: dict) -> dict:
    """precision = real / (real + not), with a Wilson 95% range. "can't tell", unfilled and ambiguous are left out."""
    decided = counts["real"] + counts["not"]
    if not decided:
        return {"decided": 0, "precision": None, "low": None, "high": None}
    lo, hi = wilson(counts["real"], decided)
    return {"decided": decided, "precision": counts["real"] / decided, "low": lo, "high": hi}
