"""Tracer v2: changelog files skipped, bulk-format commits looked through, docs/typing 'fixes' are not bug fixes."""

import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from circadian.cli import main
from circadian.gitdata import Commit, read_commits
from circadian.szz import SKIP_PATH, FORMAT_COMMIT, ignore_revs, is_fix, trace

from tests.helpers import commit, init


def c(subject: str) -> Commit:
    return Commit("a" * 40, ("b" * 40,), "x", "x@y", datetime(2024, 1, 1, tzinfo=timezone.utc), subject)


class ChangelogFilesAreSkipped(unittest.TestCase):
    def test_names(self):
        for name in ("CHANGES", "CHANGES.rst", "CHANGELOG", "docs/History.txt", "NEWS", "pkg/news.md", "AUTHORS",
                     "CONTRIBUTORS", "RELEASE_NOTES.md", "changes"):
            self.assertTrue(SKIP_PATH.search(name), name)
        for name in ("src/app.py", "tests/test_changes_view.py", "exchanges.py", "src/flask/helpers.py"):
            self.assertFalse(SKIP_PATH.search(name), name)

    def test_a_fix_that_only_edits_changes_traces_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "r"
            init(r)
            commit(r, {"CHANGES": "Version 1\nReleased on July 1st, codename Camapri.\n", "a.py": "x = 1\n"},
                   "start", "2020-01-01T10:00:00+00:00")
            commit(r, {"CHANGES": "Version 1\nReleased on July 1st, codename Camapri.\nMore.\n"}, "update CHANGES",
                   "2020-01-02T03:00:00+00:00")
            commit(r, {"CHANGES": "Version 1\nReleased on July 1st, codename Campari.\nMore.\n"}, "Fix codename",
                   "2020-01-03T10:00:00+00:00")
            res = trace(str(r), read_commits(str(r)))
            self.assertEqual(res.induced, {})
            out = Path(d) / "o.json"
            main(["report", str(r), "-o", str(Path(d) / "o.html"), "--json", str(out), "--settle-days", "0"])
            data = json.loads(out.read_text())
            self.assertEqual(data["everyone"]["total"], 1)  # CHANGES-only commits never count in the denominator
            self.assertEqual(data["meta"]["excluded_untraceable"], 2)


class FixDetection(unittest.TestCase):
    def test_not_bug_fixes(self):
        for msg in ("fix mypy errors", "Fix mypy findings", "fix pyright complaints", "Fix type hints for request",
                    "fix typing of the decorator", "Fix deprecation warning from werkzeug", "Fix wording in error message",
                    "fix grammar", "Fix comment about caching", "fix docstring", "Fix docs build", "Fix lint errors",
                    "fix style"):
            self.assertFalse(is_fix(c(msg)), msg)

    def test_real_fixes_still_count(self):
        for msg in ("Fix crash when list is empty", "fix off by one in pager", "Fix regression in routing", "bugfix: null"):
            self.assertTrue(is_fix(c(msg)), msg)


class BulkFormatCommits(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "r"
        init(self.repo)
        self.start = commit(self.repo, {"a.py": "name = 'a'\nlimit = 1\n"}, "start", "2020-01-01T10:00:00+00:00")
        self.bug = commit(self.repo, {"a.py": "name = 'a'\nlimit = 10\n"}, "raise limit", "2020-01-02T02:00:00+00:00")

    def tearDown(self):
        self.tmp.cleanup()

    def _cosmetic_then_fix(self, message, ignore_file=False):
        cosmetic = commit(self.repo, {"a.py": 'name = "a"\nlimit = 10\n'}, message, "2020-01-03T10:00:00+00:00")
        if ignore_file:
            commit(self.repo, {".git-blame-ignore-revs": f"# quote style\n{cosmetic}  # tidy\n"}, "add ignore list",
                   "2020-01-04T10:00:00+00:00")
        commit(self.repo, {"a.py": 'name = "b"\nlimit = 5\n'}, "Fix wrong name and limit", "2020-01-10T12:00:00+00:00")
        return cosmetic

    def test_message_regex(self):
        for msg in ("Reformat with black", "run isort", "apply black", "Apply formatting", "autoformat", "Run prettier",
                    "pre-commit autoupdate", "Apply code style", "ruff format all files", "reformatted"):
            self.assertTrue(FORMAT_COMMIT.search(msg), msg)
        for msg in ("Add login page", "fix crash", "blackout mode"):
            self.assertFalse(FORMAT_COMMIT.search(msg), msg)

    def test_control_cosmetic_commit_without_a_clue_is_blamed(self):
        cosmetic = self._cosmetic_then_fix("tidy quotes")
        res = trace(str(self.repo), read_commits(str(self.repo)))
        self.assertIn(cosmetic, res.induced)  # blamed for the quote style it only changed
        self.assertNotIn(self.start, res.induced)

    def test_reformat_commit_is_looked_through(self):
        cosmetic = self._cosmetic_then_fix("Reformat with black")
        commits = read_commits(str(self.repo))
        res = trace(str(self.repo), commits)
        self.assertEqual(res.format_shas, {cosmetic})
        self.assertIn(self.start, res.induced)  # the commit that really wrote the name line
        self.assertIn(self.bug, res.induced)
        self.assertNotIn(cosmetic, res.induced)

    def test_git_blame_ignore_revs_file_is_honoured(self):
        cosmetic = self._cosmetic_then_fix("tidy quotes", ignore_file=True)
        commits = read_commits(str(self.repo))
        self.assertEqual(ignore_revs(str(self.repo), commits), {cosmetic})
        res = trace(str(self.repo), commits)
        self.assertIn(self.start, res.induced)
        self.assertNotIn(cosmetic, res.induced)

    def test_unknown_ids_in_the_ignore_file_are_dropped(self):
        commit(self.repo, {".git-blame-ignore-revs": "0123456789abcdef0123456789abcdef01234567\n"}, "ignore list",
               "2020-01-04T10:00:00+00:00")
        self.assertEqual(ignore_revs(str(self.repo), read_commits(str(self.repo))), set())

    def test_format_commits_leave_the_denominator_and_are_reported(self):
        self._cosmetic_then_fix("Reformat with black")
        out, js = Path(self.tmp.name) / "o.html", Path(self.tmp.name) / "o.json"
        main(["report", str(self.repo), "-o", str(out), "--json", str(js), "--settle-days", "0"])
        data = json.loads(js.read_text())
        self.assertEqual(data["meta"]["excluded_format"], 1)
        self.assertEqual(data["everyone"]["total"], 3)  # 4 commits, minus the reformat
        self.assertIn("1 bulk reformat commit", out.read_text())


if __name__ == "__main__":
    unittest.main()


class NarrowerSkips(unittest.TestCase):
    """Source files named like changelogs are still traced; 'comment' in a real bug fix keeps it a fix."""

    def test_source_files_not_skipped(self):
        from circadian.szz import SKIP_PATH
        for name in ("src/history.py", "news.py", "app/authors_view.py", "changes_view.py"):
            self.assertFalse(SKIP_PATH.search(name), name)

    def test_comment_bugs_still_fixes(self):
        from circadian.szz import NOT_A_BUG
        for msg in ("Fix comment parsing crash", "fix crash in comment handling"):
            self.assertFalse(NOT_A_BUG.search(msg), msg)


class MovedCodeIsTracedToItsAuthor(unittest.TestCase):
    def test_moved_function_blames_original_author(self):
        import os, subprocess, tempfile
        from circadian.szz import blame_lines
        d = tempfile.mkdtemp()
        env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

        def g(*a, date="2020-01-01T10:00:00+00:00"):
            e = dict(env, GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
            return subprocess.run(["git", "-C", d, *a], check=True, capture_output=True, text=True, env=e).stdout.strip()

        g("init", "-q"); g("config", "user.email", "a@x"); g("config", "user.name", "A")
        body = "".join(f"def f{i}(x):\n    return x * {i} + {i * 7}  # unique line {i}\n" for i in range(12))
        keep = "".join(f"KEEP_{i} = {i * 13}  # stays in old.py\n" for i in range(30))
        open(os.path.join(d, "old.py"), "w").write(keep + body)
        g("add", "old.py"); g("commit", "-qm", "write functions")
        author_sha = g("rev-parse", "HEAD")
        open(os.path.join(d, "old.py"), "w").write(keep)  # split: old.py stays, the functions move out
        open(os.path.join(d, "new.py"), "w").write("# moved here\n" + body)
        g("add", "-A"); g("commit", "-qm", "move functions to new module", date="2021-01-01T10:00:00+00:00")
        head = g("rev-parse", "HEAD")
        got = blame_lines(d, head, "new.py", [(3, 3)], 60)
        self.assertTrue(got)
        self.assertEqual({t[0] for t in got}, {author_sha}, got)
