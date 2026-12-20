"""Public release checks using the shipped evidence and a fixed test history."""

import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

from circadian.cli import check_message, main
from circadian.gitdata import Commit, GitError
from circadian.szz import TraceResult
from tests.helpers import init, run

ROOT = Path(__file__).resolve().parents[1]


class PublicReview(unittest.TestCase):
    def test_ignore_generated_sheets(self):
        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)
            init(repo)
            (repo / ".gitignore").write_bytes((ROOT / ".gitignore").read_bytes())
            sheets = ["audit.md", "out/circadian-audit-example.md", "out/audit.md"]
            self.assertEqual(run(repo, "check-ignore", "--", *sheets).splitlines(), sheets)

    def test_optional_prompt_explains_trigger(self):
        data = json.loads((ROOT / "study/repos/tensorflow__models.json").read_text())
        prompted, msg = check_message(data, None, 2)
        self.assertTrue(prompted)
        self.assertIn("Optional review", msg)
        self.assertIn("ignores the contributor-adjusted estimate", msg)

    def test_quick_start_and_public_evidence(self):
        readme = (ROOT / "README.md").read_text()
        first = readme.split("```bash")[1].split("```")[0]
        self.assertEqual(first.count("check --profile"), 2)
        self.assertNotIn("circadian demo", first)
        # The Dec 19 rerun is claimed only because its saved numbers are public.
        rerun = json.loads((ROOT / "study/pilot/flask-2026-12-19.json").read_text())
        self.assertIn("(study/pilot/flask-2026-12-19.json)", readme)
        self.assertEqual((rerun["meta"]["fixes"], rerun["meta"]["linked_fixes"], rerun["meta"]["limited_files"]), (365, 216, 1))
        self.assertEqual((rerun["everyone"]["needed_fix"], rerun["everyone"]["total"]), (287, 2157))
        self.assertIn("**216** linked", readme)
        self.assertIn("**287 of 2,157**", readme)
        # The Flask accuracy sheets are private, so the README must say so.
        self.assertIn("**17 of 48**", readme)
        self.assertIn("private, so readers cannot check this table or that range", readme)
        self.assertNotIn("all three tracer versions", readme)
        self.assertIn("0d4cc46", readme)
        self.assertNotIn("<clone>", (ROOT / "study/README.md").read_text())
        guide = (ROOT / "docs/USAGE.md").read_text()
        self.assertIn("outside the checkout", guide)
        self.assertIn("fix's parent", guide)
        self.assertIn("--as-of", guide)

    def test_no_time_promise_in_help(self):
        with redirect_stdout(io.StringIO()) as output, self.assertRaises(SystemExit):
            main(["--help"])
        self.assertNotIn("~5 seconds", output.getvalue())


class ReportReview(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.page = self.root / "report.html"
        self.sheet = self.root / "audit.md"
        self.data = self.root / "data.json"
        self.report = ["report", "--json", str(self.data), "-o", str(self.page), "--no-cache"]
        self.audit = ["audit", "-o", str(self.sheet)]
        commits = [Commit(str(i), ("0",), "Dev", "dev@example.com",
                          datetime(2020, 1, i, tzinfo=timezone.utc), "Fix crash" if i == 2 else "add")
                   for i in (1, 2)]
        for target, value in [("circadian.cli._history", (str(self.root), commits)),
                              ("circadian.cli.commit_sizes", {"1": 1, "2": 1}),
                              ("circadian.audit.fix_hunks", ["-old", "+new"])]:
            mock = patch(target, return_value=value)
            mock.start()
            self.addCleanup(mock.stop)

    @staticmethod
    def trace(*args, pairs=None, **kwargs):
        if pairs is not None:
            pairs.append(dict(origin="1", fix="2", path="a.py", lines=[(1, "old")]))
        return TraceResult(fix_commits=["2"], induced={"1": ["2"]}, total_fixes=1)

    def test_report_date_freezes_settling_boundary(self):
        with patch("circadian.cli.trace", self.trace):
            self.assertEqual(main(self.report + ["--as-of", "2020-01-31"]), 0)
        data = json.loads(self.data.read_text())
        self.assertEqual(data["everyone"]["total"], 1)
        self.assertEqual(data["meta"]["as_of"], "2020-01-31")
        self.assertIn("2020-01-31", self.page.read_text())

    def test_audit_uses_same_boundary(self):
        with patch("circadian.cli.trace", self.trace):
            self.assertEqual(main(self.audit + ["--as-of", "2020-01-30"]), 1)
            self.assertFalse(self.sheet.exists())
            self.assertEqual(main(self.audit + ["--as-of", "2020-01-31"]), 0)
        self.assertIn("2020-01-31", self.sheet.read_text())

    def test_sheet_identifies_excerpt_and_privacy(self):
        with patch("circadian.cli.trace", self.trace), redirect_stderr(io.StringIO()) as output:
            self.assertEqual(main(self.audit), 0)
        self.assertIn("outside the checkout", output.getvalue())
        self.assertIn("in the fix's parent", self.sheet.read_text())
        self.assertNotIn("as they were in the origin", self.sheet.read_text())

    def test_one_pair_in_sheet_and_status(self):
        with patch("circadian.cli.trace", self.trace), redirect_stderr(io.StringIO()) as output:
            self.assertEqual(main(self.audit + ["--as-of", "2020-01-02", "--settle-days", "1"]), 0)
        self.assertIn("1 pair of 1", output.getvalue())
        self.assertIn("1 traced pair drawn", self.sheet.read_text())
        self.assertIn("1 day excluded", self.sheet.read_text())

    def test_one_fix_and_one_counted_commit(self):
        with patch("circadian.cli.trace", self.trace), redirect_stdout(io.StringIO()) as output:
            self.assertEqual(main(self.report + ["--as-of", "2020-01-31"]), 0)
        for text in (output.getvalue(), self.page.read_text()):
            self.assertIn("1 possible fix examined", text)
            self.assertNotIn("1 commits", text)
            self.assertNotIn("1 counted commits", text)

    def test_skipped_diff_is_visible(self):
        with patch("circadian.szz.ignore_revs", return_value=set()), \
                patch("circadian.szz.changed_old_lines", side_effect=GitError("failed")), \
                redirect_stderr(io.StringIO()) as output:
            self.assertEqual(main(self.report), 0)
            self.assertEqual(main(self.audit), 1)
        self.assertEqual(json.loads(self.data.read_text())["meta"]["skipped_diffs"], 1)
        self.assertIn("1 failed diff", self.page.read_text())
        self.assertEqual(output.getvalue().count("1 failed diff"), 2)
