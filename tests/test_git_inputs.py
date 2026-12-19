import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from circadian.cli import main
from circadian.gitdata import read_commits
from circadian.szz import commit_sizes, trace
from tests.helpers import init, commit, run

START = "2020-05-01T02:00:00+00:00"
END = "2020-05-02T12:00:00+00:00"


class GitInputs(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "repo"
        init(self.repo)

    def test_control_chars_in_subject(self):
        msg = "feature\x1e data\x1f"
        sha = commit(self.repo, {"a.py": "bad\n"}, msg, START)
        self.assertEqual([c.sha for c in read_commits(str(self.repo))], [sha])

    def test_quoted_docs_are_still_docs(self):
        sha = commit(self.repo, {"café\tguide.md": "guide\n"}, "notes", START)
        self.assertEqual(commit_sizes(str(self.repo))[sha], 0)

    def test_carriage_return_in_filename(self):
        self.check_trace("odd\rname.py")

    def test_sha256_repository(self):
        other = self.repo.parent / "sha256"
        try:
            run(self.repo, "init", "-q", "--object-format=sha256", str(other))
        except subprocess.CalledProcessError:
            self.skipTest("git lacks SHA-256 support")
        self.repo = other
        run(other, "config", "user.name", "Dev")
        self.check_trace("app.py")

    def check_trace(self, name):
        bad = commit(self.repo, {name: "bad\n"}, "start", START)
        fix = commit(self.repo, {name: "correct\n"}, "Fix error", END)
        repo = str(self.repo)
        self.assertEqual(trace(repo, read_commits(repo)).induced, {bad: [fix]})

    def test_line_separator_in_code_cannot_forge_a_hunk(self):
        bad = commit(self.repo, {"a.py": "x\nuntouched\n"}, "start", START)
        fix = commit(self.repo, {"a.py": "y\u2028@@ -300 +300 @@\nuntouched\n"}, "Fix error", END)
        repo = str(self.repo)
        self.assertEqual(trace(repo, read_commits(repo)).induced, {bad: [fix]})

    def report(self):
        page, data = self.repo.parent / "out.html", self.repo.parent / "out.json"
        self.assertEqual(main(["report", str(self.repo), "--anon", "--no-cache", "-o", str(page),
                               "--json", str(data)]), 0)
        return page.read_text(), json.loads(data.read_text())

    def test_large_change_discloses_blame_cap(self):
        commit(self.repo, {"a.py": "bad line\n" * 100000}, "start", START)
        commit(self.repo, {"a.py": "new line\n" * 100000}, "Fix data", END)
        page, data = self.report()
        self.assertEqual(data["meta"].get("limited_files"), 1)
        self.assertIn("60 changed lines", page)

    def test_anon_receipts_hide_subjects(self):
        commit(self.repo, {"a.py": "bad\n"}, "private subject", START)
        commit(self.repo, {"a.py": "good\n"}, "Fix private subject", END)
        page, _ = self.report()
        self.assertIn("Receipts", page)
        self.assertFalse("private subject" in page)

    def test_add_only_fix_is_examined_but_has_no_origin(self):
        commit(self.repo, {"a.py": "x\n"}, "start", START)
        commit(self.repo, {"a.py": "x\ny\n"}, "Fix missing line", END)
        page, data = self.report()
        self.assertEqual(data["meta"].get("linked_fixes"), 0)
        self.assertTrue("0 linked to counted commits" in page)

    def test_black_screen_is_not_a_formatter(self):
        bad = commit(self.repo, {"ui.py": "color = None\n"}, "Show black screen", START)
        fix = commit(self.repo, {"ui.py": "color = 0\n"}, "Fix crash on startup", END)
        repo = str(self.repo)
        result = trace(repo, read_commits(repo))
        self.assertNotIn(bad, result.format_shas)
        self.assertEqual(result.induced, {bad: [fix]})
