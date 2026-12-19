import unittest

from circadian.cli import check_message
from circadian.meta import repo_window
from circadian.report import headline, overall_verdict
from circadian.stats import wilson
from tests.test_judge_fixes import profile


class Boundaries(unittest.TestCase):
    def test_no_fixes_cannot_trigger_a_warning(self):
        p = profile({2: (22, 0), 10: (100, 0)})
        self.assertFalse(check_message({"everyone": p.to_dict()}, None, 2)[0])

    def test_wilson_contains_extremes_exactly(self):
        for n in range(1, 201):
            self.assertEqual(wilson(0, n)[0], 0)
            self.assertEqual(wilson(n, n)[1], 1)

    def test_empty_event_groups_cannot_create_a_midnight_effect(self):
        p = profile({2: (20, 0), 10: (100000, 0)})
        row = repo_window(p.to_dict()["hours"], range(4))
        self.assertFalse(row["eligible"])
        self.assertIsNone(row["rr"])

    def test_no_usable_block_is_inconclusive(self):
        p = profile({2: (1, 1), 10: (1, 0)})
        self.assertIn("too little", headline(p).lower())
        self.assertIn("too little", overall_verdict(p).lower())
        self.assertNotIn("Commit away", check_message({"everyone": p.to_dict()}, None, 2)[1])

    def test_no_counted_history_has_no_average(self):
        import io
        import tempfile
        from contextlib import redirect_stdout
        from pathlib import Path
        from circadian.cli import main
        from tests.helpers import init, run

        with tempfile.TemporaryDirectory() as folder:
            repo = Path(folder)
            init(repo)
            run(repo, "commit", "--allow-empty", "-m", "empty")
            page = repo / "report.html"
            with redirect_stdout(io.StringIO()) as output:
                self.assertEqual(main(["report", folder, "--no-cache", "-o", str(page)]), 0)
            self.assertIn("1 commit read", output.getvalue())
            self.assertIn("No counted commits", output.getvalue())
            self.assertNotIn("0 of 0", output.getvalue())
            self.assertFalse("0.0%" in page.read_text())
