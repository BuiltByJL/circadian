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
import os
import tempfile
from dataclasses import dataclass, field

from .gitdata import Commit, GitError, git

FIX_PATTERN = re.compile(
    r"\b(fix(e[sd])?|bug(fix)?s?|hot-?fix|regression|crash(es|ed)?|broken|fault|defect)\b",
    re.IGNORECASE,
)
# Commits that say "fix" but are not about wrong behaviour.
NOT_A_BUG = re.compile(
    r"\b(typos?|spelling|whitespace|lint(ing)?|format(ting)?|style|readme|docs?|documentation|pre-commit|auto-?fix(es)?|"
    r"bump|dependabot|changelog|typing|type[- ]hints?|type[- ]annotations?|mypy|pyright|deprecat\w*|wording|grammar|"
    r"docstrings?|(in|typos?|wording|fix(e[sd])?|update[sd]?|clarify|clean ?up)( the| a)? (code )?comments?(?=\s*($|[.,:;)!]|about\b|in\b|for\b|on\b)))|\[pre-commit\.ci\]",
    re.IGNORECASE,
)
BOT = re.compile(r"\[bot\]|pre-commit-ci|dependabot|renovate", re.IGNORECASE)

# Files whose changes we do not trace: docs, lock files, generated data.
SKIP_PATH = re.compile(
    r"(\.(md|rst|txt|lock|json|ya?ml|toml|csv|svg|png|jpe?g|gif|ico|pdf)$)|(^|/)(docs?|changelog|vendor|node_modules)/"
    # changelog-type files, with or without an extension: CHANGES, CHANGELOG.rst, HISTORY.txt, NEWS, AUTHORS ...
    r"|(^|/)(changes|changelog|history|news|authors|contributors|release_notes)(\.(md|rst|txt|adoc))?$",
    re.IGNORECASE,
)

# Bulk-format commits: blame ignores them, so a line that was only reformatted is blamed on whoever wrote it.
FORMAT_COMMIT = re.compile(
    r"\b(reformat\w*|isort|autopep8|yapf|ruff format|autoformat\w*|apply formatting|code style|"
    r"(?:run|apply|using|with|by|via) (?:latest )?(?:black|prettier)|(?:black|prettier) (?:format\w*|style)|"
    r"^(?:black|prettier)$|pre-commit autoupdate)\b", re.IGNORECASE)
IGNORE_REVS_FILE = ".git-blame-ignore-revs"

HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+\d+(?:,\d+)? @@")


def commit_time(c: Commit):
    """When the commit entered this history: committer time, or author time if that is unknown."""
    return c.committed or c.when


def is_fix(commit: Commit) -> bool:
    msg = commit.subject
    if msg.startswith('Revert "') and msg.endswith('"'):
        return False  # git revert quotes the original subject, including its fix words
    if BOT.search(commit.author) or BOT.search(commit.email):
        return False  # robots fixing formatting are not bug fixes
    return bool(FIX_PATTERN.search(msg)) and not NOT_A_BUG.search(msg)


# Pin diff output so user settings (noprefix, external diff tools, textconv) can't change it.
DIFF_FLAGS = ("--no-color", "--no-ext-diff", "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/",
              "--inter-hunk-context=0", "--ignore-submodules=all", "-M")


def _changed_files(repo: str, parent: str, sha: str) -> list[tuple[str, str]]:
    """(old path, new path) for files that existed before and were edited or renamed.

    Added and copied files have no old lines. Deleted files are skipped: removing code
    is not evidence that each removed line was buggy. Uses -z, so any filename is safe.
    """
    toks = git(repo, "diff", *DIFF_FLAGS, "--name-status", "-z", parent, sha).split("\0")
    files, i = [], 0
    while i < len(toks) and toks[i]:
        status = toks[i][0]
        if status in "RC":
            old, new, i = toks[i + 1], toks[i + 2], i + 3
        else:
            old = new = toks[i + 1]
            i += 2
        if status in "MTR":
            files.append((old, new))
    return files


def changed_old_lines(repo: str, parent: str, sha: str) -> dict[str, list[tuple[int, int]]]:
    """For each file, the line ranges (start, count) in the parent that the commit removed or changed."""
    ranges: dict[str, list[tuple[int, int]]] = {}
    for old, new in _changed_files(repo, parent, sha):
        if SKIP_PATH.search(old):
            continue
        specs = [f":(literal){old}"] + ([f":(literal){new}"] if new != old else [])
        out = git(repo, "diff", *DIFF_FLAGS, "-U0", "-w", parent, sha, "--", *specs)
        for line in out.split("\n"):
            m = HUNK.match(line)  # only hunk headers start with "@@"; content lines start with + - or space
            if m:
                start = int(m.group(1))
                count = int(m.group(2)) if m.group(2) is not None else 1
                if count > 0:  # count 0 = pure addition, nothing old to blame
                    ranges.setdefault(old, []).append((start, count))
    return ranges


def ignore_revs(repo: str, commits: list[Commit]) -> set[str]:
    """Commits that blame should look through: bulk-format commits by message, plus the repo's own
    .git-blame-ignore-revs (read at HEAD). Only commits in `commits` are kept, so git never sees an unknown id."""
    known = {c.sha for c in commits}
    found = {c.sha for c in commits if FORMAT_COMMIT.search(c.subject)}
    try:
        text = git(repo, "show", f"HEAD:{IGNORE_REVS_FILE}")
    except GitError:
        text = ""
    for line in text.splitlines():
        tok = line.split("#", 1)[0].strip().lower()
        if len(tok) in (40, 64) and all(ch in "0123456789abcdef" for ch in tok) and tok in known:
            found.add(tok)
    return found


def blame_lines(repo: str, parent: str, path: str, spans: list[tuple[int, int]], max_lines: int,
                ignore_file: str | None = None):
    """(commit, line number in `parent`, line text) for each blamed line, or None if git can't blame the file."""
    # -w: whitespace-only changes do not take over a line. -M/-C: lines that were only moved or copied
    # (within a file, or from another file changed in the same commit) are traced to whoever first wrote them.
    args = ["blame", "--porcelain", "-w", "-M", "-C"]
    if ignore_file:
        args += ["--ignore-revs-file", ignore_file]
    total = 0
    for start, count in spans:
        count = min(count, max_lines - total)
        if count <= 0:
            break
        args += ["-L", f"{start},{start + count - 1}"]
        total += count
    if total == 0:
        return []
    args += [parent, "--", path]
    try:
        out = git(repo, *args)
    except GitError:
        return None  # file missing, binary, or not available offline: counted, never hidden
    found, cur = [], None
    for line in out.split("\n"):
        if line.startswith("\t"):
            if cur:
                found.append((cur[0], cur[1], line[1:].removesuffix("\r")))
            cur = None
            continue
        parts = line.split(" ")
        if len(parts) >= 3 and len(parts[0]) == len(parent) and all(c in "0123456789abcdef" for c in parts[0]) \
                and parts[2].isdigit():
            cur = (parts[0], int(parts[2]))
    return found


def blame_origins(repo: str, parent: str, path: str, spans: list[tuple[int, int]], max_lines: int) -> set[str] | None:
    """Commits that last wrote the given lines of `path` as of `parent`."""
    found = blame_lines(repo, parent, path, spans, max_lines)
    return None if found is None else {sha for sha, _, _ in found}


class CommitSizes(dict[str, int]):
    """Code churn by commit, including deletions even when no code was added."""

    def __init__(self):
        super().__init__()
        self.no_additions: set[str] = set()


def untraceable(sizes: dict[str, int]) -> set[str]:
    """Commits with no added code lines have nothing for a later fix to blame."""
    if isinstance(sizes, CommitSizes):
        return sizes.no_additions.copy()
    return {sha for sha, n in sizes.items() if n == 0}


def commit_sizes(repo: str, docs_only: set[str] | None = None) -> CommitSizes:
    """Lines added + deleted per non-merge commit, ignoring docs, lock and data files. One git call."""
    out = git(repo, "log", "--no-merges", "--numstat", "-M", "--ignore-submodules=all", "-z",
              "--no-show-signature", "--format=@%H")
    sizes = CommitSizes()
    sha = None
    records = iter(out.split("\0"))
    for record in records:
        line = record.lstrip("\n")
        if line.startswith("@"):
            sha = line[1:].strip()
            sizes[sha] = 0
            sizes.no_additions.add(sha)
            first_file = True
            continue
        parts = line.split("\t", 2)
        if len(parts) == 3 and not parts[2]:  # rename: old and new paths follow separately
            next(records)
            parts[2] = next(records)
        if sha and len(parts) == 3:
            skipped = SKIP_PATH.search(parts[2])
            if docs_only is not None:
                if skipped and first_file:
                    docs_only.add(sha)
                elif not skipped:
                    docs_only.discard(sha)
            first_file = False
            if not skipped and parts[0].isdigit() and parts[1].isdigit():
                sizes[sha] += int(parts[0]) + int(parts[1])
                if int(parts[0]) > 0:
                    sizes.no_additions.discard(sha)
    return sizes


@dataclass
class TraceResult:
    fix_commits: list[str] = field(default_factory=list)
    # fix-inducing commit sha -> list of fix commit shas that touched its lines
    induced: dict[str, list[str]] = field(default_factory=dict)
    skipped: int = 0
    blame_failures: int = 0
    limited_files: int = 0
    format_shas: set = field(default_factory=set)  # bulk-format commits (blame looks through them)
    total_fixes: int = 0  # fix commits found in history (traced or not)
    window_start: object = None  # when only the newest fixes are traced, stats start after the newest untraced fix


DEFAULT_LINE_LIMIT = 60


def trace(repo: str, commits: list[Commit], max_fixes: int = 400, max_lines_per_file: int = DEFAULT_LINE_LIMIT,
          progress=None, pairs: list | None = None) -> TraceResult:
    """Run the SZZ-style trace over the newest `max_fixes` fix commits.

    If `pairs` is a list, every traced pair is appended to it as a dict: origin, fix, path (in the fix's parent)
    and the blamed lines [(line number in the parent, text)]. Used by `circadian audit`.
    """
    known = {c.sha for c in commits}
    # newest first by COMMITTER date (when a fix entered the history), not author date: rebases keep old author dates
    all_fixes = sorted((c for c in commits if is_fix(c) and len(c.parents) == 1), key=commit_time, reverse=True)
    fixes = all_fixes[:max_fixes]
    result = TraceResult(total_fixes=len(all_fixes))
    if len(all_fixes) > len(fixes):
        # A commit that entered the history before an untraced fix may have been fixed by it. Leave those out
        # (stats start after the newest untraced fix) so every counted commit had the same chance to be caught.
        result.window_start = max(commit_time(c) for c in all_fixes[max_fixes:])
    result.format_shas = ignore_revs(repo, commits)
    tmp = None
    if result.format_shas:
        fd, tmp = tempfile.mkstemp(prefix="circadian-ignore-", suffix=".txt")
        with os.fdopen(fd, "w") as fh:
            fh.write("\n".join(sorted(result.format_shas)) + "\n")
    try:
        _trace_fixes(repo, fixes, known, result, max_lines_per_file, progress, pairs, tmp)
    finally:
        if tmp:
            os.unlink(tmp)
    return result


def _trace_fixes(repo, fixes, known, result, max_lines_per_file, progress, pairs, ignore_file) -> None:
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
            if sum(count for _, count in spans) > max_lines_per_file:
                result.limited_files += 1
            found = blame_lines(repo, parent, path, spans, max_lines_per_file, ignore_file)
            if found is None:
                result.blame_failures += 1
                continue
            for origin in {sha for sha, _, _ in found}:
                if origin == fix.sha or origin not in known:
                    continue  # outside the analysed window, or a merge
                result.induced.setdefault(origin, []).append(fix.sha)
                if pairs is not None:
                    pairs.append({"origin": origin, "fix": fix.sha, "path": path,
                                  "lines": sorted((n, t) for sha, n, t in found if sha == origin)})
