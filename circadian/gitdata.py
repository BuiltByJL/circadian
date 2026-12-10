"""Read commit history from a git repository using only the git command line."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from datetime import datetime

FIELD = "\x1f"  # unit separator, never appears in commit metadata
RECORD = "\x1e"  # record separator


class GitError(RuntimeError):
    pass


def git(repo: str, *args: str) -> str:
    """Run a git command inside `repo` and return its text output."""
    proc = subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True,
        text=True,
        errors="replace",
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "LC_ALL": "C"},
    )
    if proc.returncode != 0:
        raise GitError(f"git {' '.join(args[:3])} failed: {proc.stderr.strip()[:300]}")
    return proc.stdout


@dataclass(frozen=True)
class Commit:
    sha: str
    parents: tuple[str, ...]
    author: str
    email: str
    when: datetime  # author time, in the author's own time zone
    subject: str
    committed: datetime | None = None  # committer time (when it entered this history, e.g. after a rebase)
    committer_email: str = ""

    @property
    def hour(self) -> int:
        """Hour of day (0-23) on the author's own clock when they wrote it."""
        return self.when.hour

    @property
    def weekday(self) -> int:
        return self.when.weekday()


def read_commits(repo: str, since: str | None = None, max_count: int | None = None) -> list[Commit]:
    """All non-merge commits, newest first."""
    fmt = FIELD.join(["%H", "%P", "%an", "%ae", "%aI", "%s", "%cI", "%ce"]) + RECORD
    args = ["log", "--no-merges", f"--format={fmt}"]
    if since:
        args.append(f"--since={since}")
    if max_count:
        args.append(f"--max-count={max_count}")
    out = git(repo, *args)
    commits = []
    for rec in out.split(RECORD):
        rec = rec.strip("\n")
        if not rec:
            continue
        parts = rec.split(FIELD)
        if len(parts) != 8:
            continue
        sha, parents, author, email, iso, subject, citso, cemail = parts
        try:
            when = datetime.fromisoformat(iso)
        except ValueError:
            continue  # git allows impossible offsets like +2500; skip those commits
        try:
            committed = datetime.fromisoformat(citso)
        except ValueError:
            committed = None
        commits.append(
            Commit(
                sha=sha,
                parents=tuple(parents.split()),
                author=author,
                email=email.lower(),
                when=when,
                subject=subject,
                committed=committed,
                committer_email=cemail.lower(),
            )
        )
    return commits


def is_repo(path: str) -> bool:
    try:
        git(path, "rev-parse", "--git-dir")
        return True
    except (GitError, FileNotFoundError):
        return False
