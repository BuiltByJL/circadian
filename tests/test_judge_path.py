import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from circadian.cli import check_message, main
from circadian.report import render
from tests.test_judge_fixes import profile

STUDY = Path(__file__).resolve().parents[1] / "study"
TF = STUDY / "repos" / "tensorflow__models.json"


class JudgePath(unittest.TestCase):
    def test_nudge_includes_real_context(self):
        risky, msg = check_message(json.loads(TF.read_text()), None, 2)
        self.assertTrue(risky)
        for detail in ("30 of 311", "9.3%", "5.6%", "git diff --staged"):
            self.assertIn(detail, msg)

    def test_replay_from_fresh_clone(self):
        for hour, expected in [(2, "9.6%"), (10, "no warning")]:
            stream = io.StringIO()
            with redirect_stderr(stream), patch("circadian.cli.git", side_effect=AssertionError):
                rc = main(["check", "--profile", str(TF), "--hour", str(hour), "-v"])
            self.assertEqual(rc, 0)
            self.assertIn("Saved", stream.getvalue())
            self.assertIn(expected, stream.getvalue())

    def test_replicate_prints_both_pools(self):
        with tempfile.TemporaryDirectory() as folder:
            output = io.StringIO()
            with redirect_stdout(output):
                rc = main(["replicate", *map(str, (STUDY / "repos").glob("*.json")),
                           "-o", str(Path(folder) / "results.html")])
            self.assertEqual(rc, 0)
            for line in ("1.06 [0.92, 1.22]", "0.99 [0.77, 1.26]", "7 repos"):
                self.assertIn(line, output.getvalue())

    def test_no_double_counting_same_file(self):
        with tempfile.TemporaryDirectory() as folder:
            rc = main(["replicate", str(TF), str(TF), "-o", str(Path(folder) / "out.html")])
            self.assertEqual(rc, 2)

    def test_report_explains_uncertainty(self):
        page = render("example", profile({2: (30, 6)}), {"analysed": 30, "fixes": 6, "settle_days": 30})
        self.assertTrue("17 of 48" in page and "50" in page and "undecided" in page)
        self.assertFalse("explains the difference, not the hour" in page)

    def test_open_failure_has_manual_fallback(self):
        stream = io.StringIO()
        with tempfile.TemporaryDirectory() as folder, patch("webbrowser.open", return_value=False), \
                redirect_stdout(stream), redirect_stderr(stream):
            self.assertEqual(main(["demo", "--open", "-o", str(Path(folder) / "test.html")]), 0)
        self.assertIn("Open the HTML file manually", stream.getvalue())

    def test_strict_message_cannot_promise_a_warning_only(self):
        with redirect_stderr(io.StringIO()) as stream:
            self.assertEqual(main(["check", "--profile", str(TF), "--hour", "2", "--strict"]), 1)
        self.assertIn("Strict", stream.getvalue())

    def test_inconsistent_cache_must_fail_open(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            data = json.loads(TF.read_text())
            data["everyone"]["needed_fix"] = 0
            (p / "circadian.json").write_text(json.dumps(data))
            with patch("circadian.cli._git_dir", return_value=p):
                self.assertEqual(main(["check", "--hour", "2", "--strict"]), 0)

    def test_pool_numbers_do_not_depend_on_input_order(self):
        from circadian.meta import pool

        rows = json.loads((STUDY / "study-2026-12-10.json").read_text())["windows"]["primary"]["repos"]
        self.assertEqual(pool(rows), pool(rows[::-1]))
