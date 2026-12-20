"""Release checks for Git history, hook installation and independent study inputs."""

import io
import json
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timedelta
from pathlib import Path
from unittest.mock import patch

from circadian.cli import main
from circadian.gitdata import read_commits
from circadian.stats import build_profile
from circadian.szz import commit_sizes, ignore_revs, trace, untraceable
from tests.helpers import commit, init, run
from tests.test_judge_path import TF

FIRST = "2020-01-01T02:00:00-05:00"
LAST = "2020-03-01T14:00:00+00:00"


class History(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.repo = self.root / "repo"
        init(self.repo)

    def test_subfolder_report_and_audit_match_root(self):
        commit(self.repo, {"src/a.py": "bad\n"}, "start", FIRST)
        commit(self.repo, {"src/a.py": "good\n"}, "Fix crash", LAST)
        results = []
        for path in (self.repo, self.repo / "src"):
            data, sheet = self.root / "out.json", self.root / "audit.md"
            self.assertEqual(main(["report", str(path), "--json", str(data), "--no-cache",
                                   "-o", str(self.root / "out.html")]), 0)
            report = json.loads(data.read_text())
            self.assertEqual(report["everyone"]["needed_fix"], 1)
            self.assertEqual(main(["audit", str(path), "-o", str(sheet)]), 0)
            results.append((report["repo"], report["everyone"], sheet.read_bytes()))
        self.assertEqual(results[0], results[1])

    def check_history_error(self, repo, reason):
        for cmd in ("report", "audit"):
            out = self.root / cmd
            with self.subTest(cmd=cmd), redirect_stderr(io.StringIO()) as errors:
                rc = main([cmd, str(repo), "-o", str(out)])
                self.assertEqual(rc, 2, errors.getvalue())
                self.assertIn(reason, errors.getvalue().lower())
                self.assertFalse(out.exists())
                self.assertFalse((repo / ".git" / "circadian.json").exists())

    def test_shallow_clone(self):
        commit(self.repo, {"a.py": "bad\n"}, "start", FIRST)
        commit(self.repo, {"notes.md": "notes\n"}, "notes", FIRST)
        commit(self.repo, {"a.py": "good\n"}, "Fix crash", LAST)
        shallow = self.root / "shallow"
        run(self.repo, "clone", "--no-local", "--depth=2", str(self.repo), str(shallow))
        self.assertEqual(run(shallow, "rev-parse", "--is-shallow-repository").strip(), "true")
        self.check_history_error(shallow, "shallow")

    def test_broken_history_is_not_empty(self):
        parent = commit(self.repo, {"a.py": "a\n"}, "start", FIRST)
        commit(self.repo, {"a.py": "b\n"}, "change", LAST)
        obj = self.repo / ".git" / "objects" / parent[:2] / parent[2:]
        obj.rename(self.root / "missing")
        self.check_history_error(self.repo, "git log")

    def test_rebase_settles_by_committer_but_groups_by_author(self):
        commit(self.repo, {"a.py": "bad\n"}, "start", FIRST)
        run(self.repo, "commit", "--amend", "--no-edit", when=LAST)
        commits = read_commits(str(self.repo))
        now = datetime.fromisoformat(LAST)
        self.assertEqual(commits[0].hour, 2)
        self.assertEqual(build_profile(commits, {}, now=now).excluded_recent, 1)
        settled = build_profile(commits, {}, now=now + timedelta(days=31))
        self.assertEqual(settled.hours[2].commits, 1)
        self.assertEqual(settled.hours[14].commits, 0)

    def test_deletions_are_churn_but_not_origins(self):
        commit(self.repo, {"a.py": "bad\n" * 11 + "keep\n"}, "start", FIRST)
        fix = commit(self.repo, {"a.py": "keep\n", "notes.md": "notes\n"}, "Fix crash", LAST)
        sizes = commit_sizes(str(self.repo))
        self.assertEqual(sizes[fix], 11)
        self.assertEqual(untraceable(sizes), {fix})
        data = self.root / "out.json"
        self.assertEqual(main(["report", str(self.repo), "--json", str(data), "--no-cache",
                               "-o", str(self.root / "out.html")]), 0)
        report = json.loads(data.read_text())
        self.assertEqual(report["everyone"]["needed_fix"], 1)
        self.assertEqual(report["everyone"]["total"], 1)
        self.assertEqual(report["meta"]["excluded_untraceable"], 1)
        self.assertEqual(main(["audit", str(self.repo), "-o", str(self.root / "audit.md")]), 0)

    def test_compact_rename_into_docs(self):
        body = "keep\n" * 20
        commit(self.repo, {"src/a.py": body}, "start", FIRST)
        (self.repo / "docs").mkdir()
        run(self.repo, "mv", "src/a.py", "docs/a.py")
        move = commit(self.repo, {"docs/a.py": body + "note\n"}, "move", LAST)
        self.assertIn("{src => docs}/a.py", run(self.repo, "show", "-M", "--numstat", "--format=", move))
        self.assertEqual(commit_sizes(str(self.repo))[move], 0)

    def test_sha256_ignore_list_and_blame(self):
        repo = self.root / "long"
        run(self.repo, "init", "-q", "--object-format=sha256", str(repo))
        run(repo, "config", "user.name", "Dev")
        origin = commit(repo, {"a.py": "bad\n"}, "start", FIRST)
        other = commit(repo, {"b.py": "b\n"}, "unrelated", FIRST)
        fix = commit(repo, {"a.py": "good\n", ".git-blame-ignore-revs": other + "\n"}, "Fix crash", LAST)
        self.assertEqual(len(origin), 64)
        commits = read_commits(str(repo))
        self.assertEqual(ignore_revs(str(repo), commits), {other})
        self.assertEqual(trace(str(repo), commits).induced, {origin: [fix]})

    def test_hook_uses_lf_even_when_text_writes_default_to_crlf(self):
        original = Path.open

        def windows_open(path, mode="r", *args, **kwargs):
            if mode == "w" and kwargs.get("newline") is None:
                kwargs["newline"] = "\r\n"
            return original(path, mode, *args, **kwargs)

        with patch.object(Path, "open", windows_open):
            self.assertEqual(main(["install-hook", str(self.repo)]), 0)
        hook = (self.repo / ".git/hooks/pre-commit").read_bytes()
        self.assertTrue(hook.startswith(b"#!/bin/sh\n"), hook)
        self.assertNotIn(b"\r", hook)

    def test_hook_preserves_windows_pythonpath(self):
        probe = self.repo / "python probe"
        probe.write_bytes(b'#!/bin/sh\nprintf "%s" "$PYTHONPATH" > observed\nexit 1\n')
        probe.chmod(0o755)
        with patch("circadian.cli.git", return_value=".git/hooks"), patch.object(os, "pathsep", ";"), \
                patch("sys.executable", "./python probe"):
            self.assertEqual(main(["install-hook", str(self.repo)]), 0)
        existing = r"C:\one;D:\two words"
        with patch.dict(os.environ, {"PYTHONPATH": existing}):
            run(self.repo, "hook", "run", "pre-commit")  # warn-only even if the probe fails
        self.assertEqual((self.repo / "observed").read_text(), f"{Path(__file__).resolve().parents[1]};{existing}")


class StudyInputs(unittest.TestCase):
    def test_duplicate_inputs(self):
        with tempfile.TemporaryDirectory() as folder:
            copy = Path(folder) / "copy.json"
            copy.write_bytes(TF.read_bytes())
            pilot = TF.parents[1] / "pilot/flask.json"
            out = Path(folder) / "out.html"
            for args in ([TF], [copy], ["--pilot", TF], ["--pilot", copy], ["--pilot", pilot, pilot]):
                with self.subTest(args=args), redirect_stderr(io.StringIO()) as errors, redirect_stdout(io.StringIO()):
                    rc = main(["replicate", str(TF), *map(str, args), "-o", str(out)])
                    self.assertEqual(rc, 2)
                    self.assertIn("duplicate", errors.getvalue())
                    self.assertFalse(out.exists())
