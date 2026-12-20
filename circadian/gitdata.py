"""Read commit history from a git repository using only the git command line."""

from __future__ import annotations

import os
import subprocess
from dataclasses import dataclass
from datetime import datetime


class GitError(RuntimeError):
    pass


def git(repo: str, *args: str) -> str:
    """Run a git command inside `repo` and return its text output."""
    proc = subprocess.run(
        ["git", "-C", repo, *args],
        capture_output=True,
        env={**os.environ, "GIT_NO_LAZY_FETCH": "1", "LC_ALL": "C"},
    )
    if proc.returncode != 0:
        error = proc.stderr.decode("utf-8", "replace").strip()
        raise GitError(f"git {' '.join(args[:3])} failed: {error[:300]}")
    return proc.stdout.decode("utf-8", "replace")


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


def parse_iso(text: str) -> datetime:
    """Parse git's strict ISO date. Git writes UTC as "Z", which Python before 3.11 can't read."""
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    return datetime.fromisoformat(text)


def read_commits(repo: str, since: str | None = None, max_count: int | None = None) -> list[Commit]:
    """All non-merge commits, newest first."""
    fmt = "%x00".join(["%H", "%P", "%an", "%ae", "%aI", "%s", "%cI", "%ce"])
    args = ["log", "-z", "--no-show-signature", "--no-merges", f"--format={fmt}"]
    if since:
        # A backdated commit must not stop traversal before a newer ancestor.
        args.append(f"--since-as-filter={since}")
    if max_count:
        args.append(f"--max-count={max_count}")
    try:
        out = git(repo, *args)
    except GitError as error:
        # git log fails on an unborn branch. git() pins LC_ALL to C.
        if str(error).endswith("does not have any commits yet"):
            return []
        raise
    commits = []
    fields = out.split("\0")
    for i in range(0, len(fields) - 7, 8):
        parts = fields[i:i + 8]
        sha, parents, author, email, iso, subject, citso, cemail = parts
        try:
            when = parse_iso(iso)
        except ValueError:
            continue  # git allows impossible offsets like +2500; skip those commits
        try:
            committed = parse_iso(citso)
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
