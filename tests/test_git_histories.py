"""Exercise the tracer against actual Git operations and non-default settings."""

import tempfile
import unittest
from pathlib import Path

from circadian.cli import main, pick_examples
from circadian.gitdata import read_commits
from circadian.stats import build_profile
from circadian.szz import commit_sizes, trace
from tests.helpers import commit, init, run

FIRST = "2020-01-01T02:00:00+00:00"
SECOND = "2020-01-02T02:00:00+00:00"
LAST = "2020-01-05T02:00:00+00:00"


class GitHistories(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.repo = Path(tmp.name) / "repo"
        init(self.repo)

    def traced(self, **kwargs):
        return trace(str(self.repo), read_commits(str(self.repo)), **kwargs)

    def test_revert_does_not_turn_quoted_fix_into_a_second_fix(self):
        bad = commit(self.repo, {"a.py": "bad\n"}, "start", FIRST)
        fix = commit(self.repo, {"a.py": "good\n"}, "Fix crash", SECOND)
        run(self.repo, "revert", "--no-edit", fix, when=LAST)
        self.assertEqual(self.traced(max_fixes=1).induced, {bad: [fix]})

    def test_submodule_pointers_are_not_source_lines(self):
        dep = self.repo.parent / "dep"
        init(dep)
        old = commit(dep, {"a.py": "bad\n"}, "start", FIRST)
        new = commit(dep, {"a.py": "good\n"}, "Fix crash", SECOND)
        for sha, msg, date in [(old, "pin", FIRST), (new, "Fix crash", SECOND)]:
            run(self.repo, "update-index", "--add", "--cacheinfo", f"160000,{sha},lib")
            run(self.repo, "commit", "-m", msg, when=date)
        self.assertEqual(list(commit_sizes(str(self.repo)).values()), [0, 0])
        result = self.traced()
        self.assertEqual((result.induced, result.blame_failures), ({}, 0))

    def test_rename_size_matches_trace_with_renames_disabled_in_config(self):
        bad = commit(self.repo, {"old.py": "bad\n"}, "start", FIRST)
        run(self.repo, "config", "diff.renames", "false")
        run(self.repo, "mv", "old.py", "new.py")
        run(self.repo, "commit", "-m", "move", when=SECOND)
        move = run(self.repo, "rev-parse", "HEAD").strip()
        fix = commit(self.repo, {"new.py": "good\n"}, "Fix crash", LAST)
        self.assertEqual(commit_sizes(str(self.repo))[move], 0)
        self.assertEqual(self.traced().induced, {bad: [fix]})

    def test_inter_hunk_context_does_not_blame_untouched_lines(self):
        run(self.repo, "config", "diff.interHunkContext", "3")
        commit(self.repo, {"a.py": "left\nuntouched\nright\n"}, "start", FIRST)
        bad = commit(self.repo, {"a.py": "bad1\nuntouched\nbad2\n"}, "change", SECOND)
        fix = commit(self.repo, {"a.py": "good1\nuntouched\ngood2\n"}, "Fix crash", LAST)
        self.assertEqual(self.traced().induced, {bad: [fix]})

    def test_since_finds_newer_parent_behind_backdated_tip(self):
        sha = commit(self.repo, {"a.py": "bad\n"}, "start", LAST)
        commit(self.repo, {"b.py": "b\n"}, "backdated", FIRST)
        commits = read_commits(str(self.repo), since=SECOND)
        self.assertEqual([c.sha for c in commits], [sha])

    def test_rebase_receipt_uses_elapsed_time_in_history(self):
        commit(self.repo, {"a.py": "old\n"}, "start", FIRST)
        run(self.repo, "checkout", "-b", "topic")
        commit(self.repo, {"a.py": "good\n"}, "Fix crash", FIRST)
        run(self.repo, "checkout", "main")
        bad = commit(self.repo, {"a.py": "bad\n"}, "change", SECOND)
        run(self.repo, "checkout", "topic")
        run(self.repo, "rebase", "-X", "theirs", "main", when=LAST)
        commits = read_commits(str(self.repo))
        self.assertLess(commits[0].when, commits[1].when)
        links = self.traced().induced
        examples = pick_examples(commits, links, build_profile(commits, links))
        self.assertEqual([(e["sha"], e["days"]) for e in examples], [(bad, 3)])

    def test_empty_commit_is_not_reported_as_docs(self):
        run(self.repo, "commit", "--allow-empty", "-m", "empty", when=FIRST)
        page = self.repo / "report.html"
        self.assertEqual(main(["report", str(self.repo), "--no-cache", "-o", str(page)]), 0)
        self.assertNotIn("touched only docs", page.read_text())

    def test_local_hours_across_dst_and_fractional_offsets(self):
        stamps = ["2020-03-08T01:59:00-05:00", "2020-03-08T03:00:00-04:00",
                  "2020-11-01T01:30:00-04:00", "2020-11-01T01:30:00-05:00",
                  "2020-11-02T00:15:00+05:45", "2020-11-02T23:50:00-03:30"]
        for i, stamp in enumerate(stamps):
            commit(self.repo, {"a.py": str(i)}, "修正" if i else "ajout", stamp)
        commits = read_commits(str(self.repo))
        self.assertEqual([c.when.isoformat() for c in reversed(commits)], stamps)
        profile = build_profile(commits, {})
        self.assertEqual({i: h.commits for i, h in enumerate(profile.hours) if h.commits},
                         {0: 1, 1: 3, 3: 1, 23: 1})

    def test_squash_with_coauthor_and_bot_changes(self):
        bad = commit(self.repo, {"a.py": "bad\n"}, "añadir cálculo", FIRST)
        run(self.repo, "checkout", "-b", "topic")
        commit(self.repo, {"a.py": "temporary\n"}, "intermediate", SECOND)
        commit(self.repo, {"a.py": "good\n"}, "修复崩溃", SECOND)
        run(self.repo, "checkout", "main")
        run(self.repo, "merge", "--squash", "topic")
        run(self.repo, "commit", "-m", "fix: 修复崩溃\n\nCo-authored-by: Test [bot] <bot@example.invalid>",
            when=SECOND)
        fix = run(self.repo, "rev-parse", "HEAD").strip()
        commit(self.repo, {"a.py": "robot\n"}, "Fix crash", LAST, email="ci[bot]@example.invalid")
        links = self.traced().induced
        self.assertEqual(links, {bad: [fix]})
        profile = build_profile(read_commits(str(self.repo)), links)
        self.assertEqual((profile.total, profile.excluded_bot), (2, 1))
