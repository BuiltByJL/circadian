"""Report directions must point to the history used by the demo."""

import html
import io
import shlex
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from circadian.demo import run_demo
from circadian.report import examples_html, render
from tests.test_judge_fixes import META, profile

PAIR = dict(sha="abcdef01", time="2:00 AM", subject="Update", days=1,
            fix_sha="1234abcd", fix_subject="Fix", block="Midnight-4 AM")


class DemoReview(unittest.TestCase):
    def test_days(self):
        examples = examples_html([PAIR, dict(PAIR, days=2)])
        self.assertIn("1 day later", examples)
        self.assertIn("2 days later", examples)

    def test_demo_passes_the_generated_path_to_the_report(self):
        with patch("circadian.demo.tempfile.mkdtemp", return_value="test tmp"), \
                patch("circadian.demo.build_synthetic_repo") as build, \
                patch("circadian.cli.cmd_report", return_value=1) as report, redirect_stdout(io.StringIO()):
            for keep in (None, "my repo"):
                run_demo(None, keep, False)
                self.assertEqual(report.call_args.args[0].demo_repo, str(build.call_args.args[0]))

    def test_demo_commands_quote_the_example_repo(self):
        repo = "Sam's <demo> & test"
        page = render("SYNTHETIC demo repo", profile({}), META, examples=[PAIR], demo_repo=repo)
        self.assertIn("synthetic commits", page.lower())
        self.assertNotIn("real commits", page)
        self.assertNotIn("<demo>", page)
        commands = html.unescape(page)
        self.assertIn(f"git -C {shlex.quote(repo)} show 1234abcd", commands)
        self.assertIn(f"python3 -m circadian audit {shlex.quote(repo)}", commands)
        self.assertIn(' -o "$(mktemp -d)/audit.md"', commands)

    def test_regular_report_states_limits(self):
        page = render("example", profile({}), META, examples=[PAIR])
        self.assertNotIn("synthetic", page.lower())
        self.assertIn("UNVERIFIED", page)

    def test_deletion_limit_is_visible(self):
        self.assertIn("Deletion-only", render("example", profile({}), META))

    def test_prompt_scope(self):
        page = render("example", profile({}), META)
        self.assertIn("optional review prompt", page)
        self.assertIn("ignores the contributor-adjusted estimate", page)
        self.assertIn("Do not judge", page)
