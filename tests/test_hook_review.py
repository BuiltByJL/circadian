"""Check hook setup from a source checkout without a package install."""

import io
import os
import subprocess
import tempfile
import unittest
from contextlib import redirect_stderr
from pathlib import Path

from circadian.cli import main
from tests.helpers import init, run


class HookSetup(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.repo = Path(folder.name) / "other repo"

    def test_missing_path_reports_problem_only_in_verbose_mode(self):
        for args in ([], ["-v"]):
            with redirect_stderr(io.StringIO()) as output:
                self.assertEqual(main(["check", str(self.repo), "--strict", *args]), 0)
            if args:
                self.assertIn("check skipped", output.getvalue())
                self.assertIn(self.repo.name, output.getvalue())
            else:
                self.assertEqual(output.getvalue(), "")

    def test_missing_cache_help_points_to_requested_repo(self):
        init(self.repo)
        with redirect_stderr(io.StringIO()) as output:
            self.assertEqual(main(["check", str(self.repo), "-v"]), 0)
        self.assertIn("python3 -m circadian report", output.getvalue())
        self.assertIn(str(self.repo), output.getvalue())

    def test_no_machine_paths_in_worktree_hooks_even_with_force(self):
        init(self.repo)
        run(self.repo, "config", "core.hooksPath", ".githooks")
        with redirect_stderr(io.StringIO()) as output:
            self.assertEqual(main(["install-hook", str(self.repo), "--force"]), 1)
        self.assertIn("core.hooksPath", output.getvalue())
        self.assertFalse((self.repo / ".githooks/pre-commit").exists())

    def test_install_explains_removal(self):
        init(self.repo)
        with redirect_stderr(io.StringIO()) as output:
            self.assertEqual(main(["install-hook", str(self.repo)]), 0)
        self.assertIn("remove", output.getvalue().lower())
        self.assertIn("pre-commit", output.getvalue())

    def test_printed_fallback_runs_in_the_other_repo(self):
        init(self.repo)
        hook = self.repo / ".git/hooks/pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_bytes(b"#!/bin/sh\n")
        hook.chmod(0o755)
        with redirect_stderr(io.StringIO()) as output:
            self.assertEqual(main(["install-hook", str(self.repo)]), 1)
        line = next(s for s in output.getvalue().splitlines() if "circadian check" in s)
        hook.write_bytes(("#!/bin/sh\n" + line + "\n").encode())
        saved = Path(__file__).resolve().parents[1] / "study/repos/tensorflow__models.json"
        (self.repo / ".git/circadian.json").write_bytes(saved.read_bytes())
        env = dict(os.environ, PYTHONPATH="", CIRCADIAN_FAKE_HOUR="2",
                   GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_SYSTEM=os.devnull)
        result = subprocess.run(["git", "hook", "run", "pre-commit"], cwd=self.repo,
                                env=env, text=True, capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("30 of 311", result.stderr)
