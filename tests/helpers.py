"""Build small throwaway git repos with exact commit times for tests and demos."""

from __future__ import annotations

import os
import subprocess
from pathlib import Path


def run(repo: Path, *args: str, when: str | None = None) -> str:
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null"}
    # A release shell may export an identity that overrides the fixture's local git config.
    for role in ("AUTHOR", "COMMITTER"):
        for field in ("NAME", "EMAIL"):
            env.pop(f"GIT_{role}_{field}", None)
    if when:
        env["GIT_AUTHOR_DATE"] = when
        env["GIT_COMMITTER_DATE"] = when
    return subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True, text=True, env=env).stdout


def init(repo: Path) -> None:
    repo.mkdir(parents=True, exist_ok=True)
    run(repo, "init", "-q", "-b", "main")
    run(repo, "config", "user.email", "dev@example.com")
    run(repo, "config", "user.name", "Dev")
    run(repo, "config", "commit.gpgsign", "false")
    run(repo, "config", "core.hooksPath", ".git/hooks")


def commit(repo: Path, files: dict[str, str], message: str, when: str, email: str = "dev@example.com") -> str:
    for name, text in files.items():
        if os.name == "nt" and any(ch in name for ch in '\t\r"'):
            # Git histories can contain paths that Windows cannot check out.
            blob = subprocess.run(["git", "-C", str(repo), "hash-object", "-w", "--stdin"],
                                  input=text.encode(), capture_output=True, check=True).stdout.decode().strip()
            run(repo, "-c", "core.protectNTFS=false", "update-index", "--add", "--cacheinfo",
                "100644", blob, name)
            continue
        p = repo / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
        run(repo, "add", name)
    run(repo, "-c", f"user.email={email}", "commit", "-q", "--no-verify", "-m", message, when=when)
    return run(repo, "rev-parse", "HEAD").strip()
