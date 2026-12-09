"""Find which earlier commits wrote the lines that later "fix" commits had to change.

This is a small version of the SZZ method (Sliwerski, Zimmermann and Zeller,
"When Do Changes Induce Fixes?", MSR 2005):

1. A commit whose message looks like a bug fix is a "fix commit".
2. Every line the fix deleted or changed existed in the fix's parent.
3. `git blame` on the parent tells us which commit last wrote each of those lines.
4. Those commits are counted as "later needed a fix" (we call them fix-inducing).

It is a heuristic. A message saying "fix" is not proof of a bug, and a changed
line is not proof that line was wrong. Every report says so.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .gitdata import Commit, GitError, git

FIX_PATTERN = re.compile(
    r"\b(fix(e[sd])?|bug(fix)?s?|hot-?fix|regression|crash(es|ed)?|broken|fault|defect)\b",
    re.IGNORECASE,
)
# Commits that say "fix" but are not about wrong behaviour.
NOT_A_BUG = re.compile(
    r"\b(typos?|spelling|whitespace|lint(ing)?|format(ting)?|style|readme|docs?|documentation|pre-commit|auto-?fix(es)?|"
    r"bump|dependabot|changelog)\b|\[pre-commit\.ci\]",
    re.IGNORECASE,
)
BOT = re.compile(r"\[bot\]|pre-commit-ci|dependabot|renovate", re.IGNORECASE)

# Files whose changes we do not trace: docs, lock files, generated data.
SKIP_PATH = re.compile(
    r"(\.(md|rst|txt|lock|json|ya?ml|toml|csv|svg|png|jpe?g|gif|ico|pdf)$)|(^|/)(docs?|changelog|vendor|node_modules)/",
    re.IGNORECASE,
)

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@")


def is_fix(commit: Commit) -> bool:
    msg = commit.subject
    if BOT.search(commit.author) or BOT.search(commit.email):
        return False  # robots fixing formatting are not bug fixes
    return bool(FIX_PATTERN.search(msg)) and not NOT_A_BUG.search(msg)


def changed_old_lines(repo: str, parent: str, sha: str) -> dict[str, list[tuple[int, int]]]:
    """For each file, the line ranges (start, count) in the parent that the commit removed or changed."""
    # -M: a renamed file shows only its real edits, not "every line deleted".
    out = git(repo, "diff", "--no-color", "-M", "-U0", "-w", parent, sha)
    ranges: dict[str, list[tuple[int, int]]] = {}
    path = None
    for line in out.splitlines():
        if line.startswith("--- "):
            p = line[4:]
            path = p[2:] if p.startswith("a/") else None  # /dev/null means a new file
            continue
        if line.startswith("+++ "):
            if line[4:] == "/dev/null":
                path = None  # whole file deleted: removing code is not evidence each line was buggy
            continue
        if path is None or SKIP_PATH.search(path):
            continue
        m = HUNK.match(line)
        if m:
            start = int(m.group(1))
            count = int(m.group(2)) if m.group(2) is not None else 1
            if count > 0:  # count 0 = pure addition, nothing old to blame
                ranges.setdefault(path, []).append((start, count))
    return ranges


def blame_origins(repo: str, parent: str, path: str, spans: list[tuple[int, int]], max_lines: int) -> set[str]:
    """Commits that last wrote the given lines of `path` as of `parent`."""
    args = ["blame", "--porcelain", "-w"]
    total = 0
    for start, count in spans:
        count = min(count, max_lines - total)
        if count <= 0:
            break
        args += ["-L", f"{start},{start + count - 1}"]
        total += count
    if total == 0:
        return set()
    args += [parent, "--", path]
    try:
        out = git(repo, *args)
    except GitError:
        return set()  # file missing, binary, or not available offline
    origins = set()
    for line in out.splitlines():
        head = line.split(" ", 1)[0]
        if len(head) == 40 and all(c in "0123456789abcdef" for c in head):
            origins.add(head)
    return origins


def commit_sizes(repo: str) -> dict[str, int]:
    """Lines added + deleted per non-merge commit, ignoring docs, lock and data files. One git call."""
    out = git(repo, "log", "--no-merges", "--numstat", "--format=@%H")
    sizes: dict[str, int] = {}
    sha = None
    for line in out.splitlines():
        if line.startswith("@"):
            sha = line[1:].strip()
            sizes[sha] = 0
            continue
        parts = line.split("\t")
        if sha and len(parts) == 3 and parts[0].isdigit() and parts[1].isdigit() and not SKIP_PATH.search(parts[2]):
            sizes[sha] += int(parts[0]) + int(parts[1])
    return sizes


@dataclass
class TraceResult:
    fix_commits: list[str] = field(default_factory=list)
    # fix-inducing commit sha -> list of fix commit shas that touched its lines
    induced: dict[str, list[str]] = field(default_factory=dict)
    skipped: int = 0


def trace(repo: str, commits: list[Commit], max_fixes: int = 400, max_lines_per_file: int = 60,
          progress=None) -> TraceResult:
    """Run the SZZ-style trace over the newest `max_fixes` fix commits."""
    known = {c.sha for c in commits}
    fixes = [c for c in commits if is_fix(c) and len(c.parents) == 1][:max_fixes]
    result = TraceResult()
    for i, fix in enumerate(fixes):
        if progress:
            progress(i + 1, len(fixes))
        parent = fix.parents[0]
        try:
            ranges = changed_old_lines(repo, parent, fix.sha)
        except GitError:
            result.skipped += 1
            continue
        result.fix_commits.append(fix.sha)
        for path, spans in ranges.items():
            for origin in blame_origins(repo, parent, path, spans, max_lines_per_file):
                if origin == fix.sha or origin not in known:
                    continue  # outside the analysed window, or a merge
                result.induced.setdefault(origin, []).append(fix.sha)
    return result
