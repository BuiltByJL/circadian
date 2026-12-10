import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from circadian.cli import check_message, main
from circadian.gitdata import Commit, read_commits
from circadian.report import render
from circadian.stats import build_profile, wilson
from circadian.szz import is_fix, trace

from tests.helpers import commit, init

FAR_FUTURE = datetime(2030, 1, 1, tzinfo=timezone.utc)


def c(subject: str) -> Commit:
    return Commit("a" * 40, ("b" * 40,), "x", "x@y", datetime(2024, 1, 1, tzinfo=timezone.utc), subject)


class FixDetection(unittest.TestCase):
    def test_fix_words(self):
        self.assertTrue(is_fix(c("Fix crash when list is empty")))
        self.assertTrue(is_fix(c("fixes #12: off by one")))
        self.assertTrue(is_fix(c("hotfix: null pointer")))

    def test_not_fixes(self):
        self.assertFalse(is_fix(c("Add login page")))
        self.assertFalse(is_fix(c("Fix typo in README")))
        self.assertFalse(is_fix(c("prefix all routes with /api")))  # 'prefix' is not 'fix'
        self.assertFalse(is_fix(c("[pre-commit.ci] auto fixes from pre-commit.com hooks")))
        bot = Commit("a" * 40, ("b" * 40,), "dependabot[bot]", "x@y", datetime(2024, 1, 1, tzinfo=timezone.utc), "fix: bump")
        self.assertFalse(is_fix(bot))


class SizeAdjustment(unittest.TestCase):
    def test_size_explains_a_fake_night_effect(self):
        """Night commits are mostly big; big commits need fixes more, whatever the hour.

        Size rates are learned with the night block left out, from daytime big commits: they predict the night rate.
        """
        from circadian.stats import build_profile
        commits, induced, sizes = [], {}, {}
        for i in range(600):
            night = i % 3 == 0
            big = (i % 5 != 0) if night else (i % 10 == 1)
            sha = f"{i:040x}"
            when = datetime(2024, 1, 1 + i % 28, 2 if night else 14, tzinfo=timezone.utc)
            commits.append(Commit(sha, ("0" * 40,), "x", "x@y", when, "change"))
            sizes[sha] = 500 if big else (5 if i % 2 else 50)
            if (big and (i // 3) % 2 == 0) or (not big and i % 20 == 3):  # fix chance depends on size only
                induced[sha] = ["f"]
        p = build_profile(commits, induced, settle_days=0, now=FAR_FUTURE, sizes=sizes)
        night = p.blocks[0]
        self.assertGreater(night.rate, p.baseline)
        self.assertAlmostEqual(night.size_ratio, 1.0, delta=0.2)

    def test_size_rates_leave_the_judged_block_out(self):
        """Only night commits are big, and only they fail: size must NOT get credit for explaining the night."""
        from circadian.stats import build_profile
        commits, induced, sizes = [], {}, {}
        for i in range(300):
            night = i % 3 == 0
            sha = f"{i:040x}"
            when = datetime(2024, 1, 1 + i % 28, 2 if night else 14, tzinfo=timezone.utc)
            commits.append(Commit(sha, ("0" * 40,), "x", "x@y", when, "change"))
            sizes[sha] = 500 if night else 20 + i % 7
            if night and i % 2 == 0:
                induced[sha] = ["f"]
        night = build_profile(commits, induced, settle_days=0, now=FAR_FUTURE, sizes=sizes).blocks[0]
        self.assertGreater(night.rate, 0.2)
        self.assertLess(night.expected / night.commits, 0.05)  # was ~= the night rate before leave-one-block-out


class Wilson(unittest.TestCase):
    def test_known_values(self):
        lo, hi = wilson(10, 100)
        self.assertAlmostEqual(lo, 0.0552, places=3)
        self.assertAlmostEqual(hi, 0.1744, places=3)

    def test_empty(self):
        self.assertEqual(wilson(0, 0), (0.0, 1.0))


class TraceOnRealGit(unittest.TestCase):
    """A 2 AM commit writes a bug; a noon commit fixes it. The 2 AM commit must be blamed."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self.tmp.name) / "r"
        init(self.repo)
        self.base = commit(self.repo, {"app.py": "a = 1\nb = 2\nc = 3\n"}, "start", "2024-03-01T10:00:00-05:00")
        self.bad = commit(self.repo, {"app.py": "a = 1\nb = 20\nc = 3\n"}, "tweak b", "2024-03-02T02:15:00-05:00")
        self.add = commit(self.repo, {"app.py": "a = 1\nb = 20\nc = 3\nd = 4\n"}, "add d", "2024-03-03T15:00:00-05:00")
        self.fix = commit(self.repo, {"app.py": "a = 1\nb = 2\nc = 3\nd = 4\n"}, "Fix wrong b value",
                          "2024-03-04T12:00:00-05:00")

    def tearDown(self):
        self.tmp.cleanup()

    def test_hour_is_author_local_time(self):
        commits = {x.sha: x for x in read_commits(str(self.repo))}
        self.assertEqual(commits[self.bad].hour, 2)  # 02:15 on the author's clock, not UTC 07:15

    def test_blames_the_commit_that_wrote_the_line(self):
        commits = read_commits(str(self.repo))
        res = trace(str(self.repo), commits)
        self.assertEqual(res.fix_commits, [self.fix])
        self.assertIn(self.bad, res.induced)
        self.assertNotIn(self.add, res.induced)
        self.assertNotIn(self.base, res.induced)

    def test_profile_counts(self):
        commits = read_commits(str(self.repo))
        res = trace(str(self.repo), commits)
        p = build_profile(commits, res.induced, settle_days=0, now=FAR_FUTURE)
        self.assertEqual(p.total, 4)
        self.assertEqual(p.needed_fix, 1)
        self.assertEqual(p.hours[2].needed_fix, 1)
        self.assertEqual(p.blocks[0].needed_fix, 1)

    def test_recent_commits_left_out(self):
        commits = read_commits(str(self.repo))
        p = build_profile(commits, {}, settle_days=30, now=datetime(2024, 3, 10, tzinfo=timezone.utc))
        self.assertEqual(p.total, 0)
        self.assertEqual(p.excluded_recent, 4)

    def test_examples_point_at_the_2am_commit(self):
        from circadian.cli import pick_examples
        commits = read_commits(str(self.repo))
        res = trace(str(self.repo), commits)
        p = build_profile(commits, res.induced, settle_days=0, now=FAR_FUTURE)
        ex = pick_examples(commits, res.induced, p)
        self.assertEqual([e["sha"] for e in ex], [self.bad])
        self.assertEqual(ex[0]["fix_sha"], self.fix)
        self.assertEqual(ex[0]["days"], 2)

    def test_report_command_writes_html_and_cache(self):
        out = Path(self.tmp.name) / "r.html"
        rc = main(["report", str(self.repo), "-o", str(out), "--settle-days", "0"])
        self.assertEqual(rc, 0)
        self.assertIn("<svg", out.read_text())
        cache = json.loads((self.repo / ".git" / "circadian.json").read_text())
        self.assertEqual(cache["everyone"]["needed_fix"], 1)

    def test_install_hook_never_overwrites(self):
        hook = self.repo / ".git" / "hooks" / "pre-commit"
        hook.parent.mkdir(exist_ok=True)
        hook.write_text("#!/bin/sh\necho mine\n")
        self.assertEqual(main(["install-hook", str(self.repo)]), 1)
        self.assertEqual(hook.read_text(), "#!/bin/sh\necho mine\n")

    def test_install_hook_fresh(self):
        self.assertEqual(main(["install-hook", str(self.repo)]), 0)
        self.assertIn("circadian check", (self.repo / ".git" / "hooks" / "pre-commit").read_text())


class RenamesAndDeletes(unittest.TestCase):
    """A fix that only renames or deletes a file must not blame every old line."""

    def test_rename_and_delete_do_not_blame(self):
        from tests.helpers import run
        with tempfile.TemporaryDirectory() as t:
            r = Path(t) / "r"
            init(r)
            body = "".join(f"x{i} = {i}\n" for i in range(30))
            start = commit(r, {"old.py": body, "gone.py": body}, "start", "2024-01-01T10:00:00-05:00")
            run(r, "mv", "old.py", "new.py")
            run(r, "rm", "-q", "gone.py")
            run(r, "-c", "user.email=dev@example.com", "commit", "-q", "-m", "Fix import path",
                when="2024-01-02T10:00:00-05:00")
            res = trace(str(r), read_commits(str(r)))
            self.assertNotIn(start, res.induced)


class ReviewFindings(unittest.TestCase):
    """Cases found by the independent review on Dec 9, 2026."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def _bug_and_fix(self, name: str, configure=None) -> tuple[Path, str]:
        r = self.root / "r"
        init(r)
        if configure:
            configure(r)
        lines = [f"v{i} = {i}" for i in range(10)]
        commit(r, {name: "\n".join(lines) + "\n"}, "start", "2024-01-01T10:00:00-05:00")
        lines[5] = "v5 = 500"
        bad = commit(r, {name: "\n".join(lines) + "\n"}, "tweak", "2024-01-02T02:00:00-05:00")
        lines[5] = "v5 = 5"
        commit(r, {name: "\n".join(lines) + "\n"}, "Fix wrong v5", "2024-01-03T12:00:00-05:00")
        return r, bad

    def test_odd_filenames_are_traced(self):
        for name in ["my app.py", "caf\u00e9.py", 'q"x.py']:
            with self.subTest(name=name):
                r, bad = self._bug_and_fix(name)
                self.assertIn(bad, trace(str(r), read_commits(str(r))).induced)
                import shutil
                shutil.rmtree(r)

    def test_user_diff_settings_do_not_break_trace(self):
        from tests.helpers import run
        r, bad = self._bug_and_fix("app.py", lambda r: run(r, "config", "diff.noprefix", "true"))
        res = trace(str(r), read_commits(str(r)))
        self.assertIn(bad, res.induced)
        self.assertEqual(res.blame_failures, 0)

    def test_blame_failures_are_counted_not_hidden(self):
        from tests.helpers import run
        # git itself refuses to blame when this file is configured but missing; we must say so
        r, bad = self._bug_and_fix("app.py", lambda r: run(r, "config", "blame.ignoreRevsFile", ".nope"))
        res = trace(str(r), read_commits(str(r)))
        self.assertGreater(res.blame_failures, 0)

    def test_deleted_sql_comment_does_not_hide_later_hunks(self):
        from circadian.szz import changed_old_lines
        r = self.root / "s"
        init(r)
        lines = ["-- note"] + [f"select {i};" for i in range(1, 10)]
        a = commit(r, {"m.sql": "\n".join(lines) + "\n"}, "start", "2024-01-01T10:00:00-05:00")
        new = lines[1:]
        new[6] = "select 700;"
        b = commit(r, {"m.sql": "\n".join(new) + "\n"}, "Fix query", "2024-01-02T10:00:00-05:00")
        self.assertEqual(changed_old_lines(str(r), a, b), {"m.sql": [(1, 1), (8, 1)]})

    def test_broken_cache_never_blocks_a_commit(self):
        r = self.root / "c"
        init(r)
        commit(r, {"a.py": "x = 1\n"}, "start", "2024-01-01T10:00:00-05:00")
        (r / ".git" / "circadian.json").write_text("{not json")
        self.assertEqual(main(["check", str(r)]), 0)
        self.assertEqual(main(["check", str(r), "--strict"]), 0)

    def test_hook_script_only_blocks_in_strict_mode(self):
        r = self.root / "h"
        init(r)
        main(["install-hook", str(r)])
        text = (r / ".git" / "hooks" / "pre-commit").read_text()
        self.assertNotIn("exit 1", text)

    def test_impossible_timezone_is_skipped_not_fatal(self):
        import subprocess
        r = self.root / "t"
        init(r)
        good = commit(r, {"a.py": "x = 1\n"}, "start", "2024-01-01T10:00:00-05:00")
        tree = subprocess.run(["git", "-C", str(r), "rev-parse", "HEAD^{tree}"], capture_output=True, text=True).stdout.strip()
        raw = (f"tree {tree}\nparent {good}\nauthor A <a@b> 1700000000 +2500\n"
               f"committer A <a@b> 1700000000 +0000\n\nweird zone\n")
        sha = subprocess.run(["git", "-C", str(r), "hash-object", "-t", "commit", "-w", "--stdin", "--literally"],
                             input=raw, capture_output=True, text=True).stdout.strip()
        subprocess.run(["git", "-C", str(r), "update-ref", "HEAD", sha], check=True)
        self.assertEqual([c.sha for c in read_commits(str(r))], [good])

    def test_empty_repo_is_a_message_not_a_crash(self):
        r = self.root / "e"
        init(r)
        self.assertEqual(main(["report", str(r), "-o", str(self.root / "e.html")]), 1)

    def test_size_note_reports_share_explained(self):
        from circadian.report import size_note
        from circadian.stats import Bucket
        b = Bucket("x", 100, 20, 16.0)  # 20% observed, size predicts 16%, average 10%
        note = size_note(b, 0.10)
        self.assertIn("predicts 16%", note)
        self.assertIn("actually had 20%", note)
        self.assertIn("may explain part of it", note)
        self.assertNotIn("%  of it", note)
        self.assertNotRegex(note, r"explains? about \d+%")

    def test_partial_trace_limits_the_window(self):
        r, bad = self._bug_and_fix("app.py")
        commit(r, {"b.py": "y = 1\n"}, "Fix crash in b", "2024-02-01T12:00:00-05:00")
        res = trace(str(r), read_commits(str(r)), max_fixes=1)
        self.assertEqual(res.total_fixes, 2)
        self.assertIsNotNone(res.window_start)


def fake_cache(late_commits: int, late_bad: int, other_commits: int, other_bad: int) -> dict:
    """A profile where midnight-4 AM has its own rate and every other hour shares another."""
    from circadian.stats import Bucket, Profile, BLOCK_NAMES, BLOCKS

    hours = [Bucket(f"{h:02d}:00", 0, 0) for h in range(24)]
    hours[1] = Bucket("01:00", late_commits, late_bad)
    hours[14] = Bucket("14:00", other_commits, other_bad)
    blocks = [Bucket(BLOCK_NAMES[(a, z)], sum(h.commits for h in hours[a:z]), sum(h.needed_fix for h in hours[a:z]))
              for a, z in BLOCKS]
    total = late_commits + other_commits
    p = Profile("everyone", total, late_bad + other_bad, hours, blocks, 0)
    return {"everyone": p.to_dict(), "people": {}}


class Check(unittest.TestCase):
    def test_warns_at_risky_hour(self):
        cache = fake_cache(200, 60, 2000, 200)  # 30% late vs 10% otherwise
        risky, msg = check_message(cache, None, 2)
        self.assertTrue(risky)
        self.assertIn("x as often", msg)

    def test_quiet_at_normal_hour(self):
        cache = fake_cache(200, 60, 2000, 200)
        risky, _ = check_message(cache, None, 14)
        self.assertFalse(risky)

    def test_no_warning_when_data_is_thin(self):
        cache = fake_cache(5, 3, 2000, 200)  # 60% but only 5 commits
        risky, _ = check_message(cache, None, 2)
        self.assertFalse(risky)

    def test_headline_mentions_safer_block(self):
        from circadian.report import headline
        from circadian.stats import Bucket, Profile, BLOCK_NAMES, BLOCKS
        hours = [Bucket(f"{h:02d}:00", 0, 0) for h in range(24)]
        hours[5] = Bucket("05:00", 400, 4)
        hours[10] = Bucket("10:00", 2000, 200)
        hours[14] = Bucket("14:00", 2000, 200)
        blocks = [Bucket(BLOCK_NAMES[(a, z)], sum(h.commits for h in hours[a:z]),
                         sum(h.needed_fix for h in hours[a:z])) for a, z in BLOCKS]
        p = Profile("everyone", 4400, 404, hours, blocks, 0)
        self.assertIn("safer", headline(p))

    def test_render_handles_empty_profile(self):
        p = build_profile([], {})
        html = render("empty", p, {"analysed": 0, "fixes": 0, "settle_days": 30})
        self.assertIn("Not enough history", html)


class JudgeGaps(unittest.TestCase):
    """Added after the Dec 9 judge simulation."""

    def _two_authors(self, night_author_day_rate=None):
        """A careless author does most commits at 2 AM (some by day); a careful one mostly by day."""
        commits, induced = [], {}
        for who in ("night@x", "day@x"):
            for j in range(200):
                odd_hour = j % 7 == 0
                at_night = odd_hour != (who == "night@x") if who == "day@x" else not odd_hour
                sha = f"{len(commits):040x}"
                when = datetime(2020, 1, 1 + j % 28, 2 if at_night else 14, tzinfo=timezone.utc)
                commits.append(Commit(sha, ("0" * 40,), "x", who, when, "work"))
                if (who == "night@x" and j % 10 < 4) or (who == "day@x" and j % 20 == 1):
                    induced[sha] = ["f"]
        return commits, induced

    def test_who_explains_a_fake_night_effect(self):
        from circadian.report import who_note
        # the careless author's own daytime commits fail just as often, so the people, not the hour, explain it
        commits, induced = self._two_authors()
        p = build_profile(commits, induced, settle_days=0, now=FAR_FUTURE)
        late = p.blocks[0]
        self.assertGreater(late.rate, p.baseline)
        self.assertAlmostEqual(late.expected_who / late.commits, late.rate, delta=0.05)
        self.assertIn("who made them may explain part of it", who_note(late, p.baseline))

    def test_who_rates_leave_the_judged_block_out(self):
        """An author who ONLY commits at night has no daytime record, so 'who' cannot explain away the night."""
        commits, induced = [], {}
        for i in range(200):
            night = i % 2 == 0
            sha = f"{i:040x}"
            when = datetime(2020, 1, 1 + i % 28, 2 if night else 14, tzinfo=timezone.utc)
            commits.append(Commit(sha, ("0" * 40,), "x", "night@x" if night else "day@x", when, "work"))
            if (night and i % 10 < 4) or (not night and i % 20 == 1):
                induced[sha] = ["f"]
        late = build_profile(commits, induced, settle_days=0, now=FAR_FUTURE).blocks[0]
        self.assertLess(late.expected_who / late.commits, 0.1)

    def test_tallest_hour_is_judged_against_24_tests(self):
        from circadian.report import hour_note
        from circadian.stats import Bucket, Profile, BLOCK_NAMES, BLOCKS
        hours = [Bucket(f"{h:02d}:00", 100, 8) for h in range(24)]
        hours[17] = Bucket("17:00", 100, 15)  # a bit tall, but one of 24
        blocks = [Bucket(BLOCK_NAMES[(a, z)], sum(h.commits for h in hours[a:z]),
                         sum(h.needed_fix for h in hours[a:z])) for a, z in BLOCKS]
        p = Profile("everyone", 2400, sum(h.needed_fix for h in hours), hours, blocks, 0)
        self.assertIn("within what chance gives", hour_note(p))
        hours[17] = Bucket("17:00", 100, 40)
        self.assertIn("does stand out", hour_note(p))

    def test_typo_commit_receipts_go_last(self):
        from circadian.cli import pick_examples
        from circadian.stats import Profile, Bucket
        t = lambda d, h: datetime(2020, 1, d, h, tzinfo=timezone.utc)
        mk = lambda sha, when, subj: Commit(sha, ("0" * 40,), "x", "a@x", when, subj)
        commits = [mk("f2", t(20, 12), "Fix crash in loader"), mk("f1", t(19, 12), "Fix crash in parser"),
                   mk("b", t(10, 2), "Add parser cache"), mk("a", t(9, 2), "Various typos.")]
        blocks = [Bucket(n, 50, 5) for n in ["Midnight-4 AM", "4-8 AM", "8 AM-noon", "Noon-4 PM", "4-8 PM", "8 PM-midnight"]]
        prof = Profile("everyone", 300, 30, [], blocks, 0)
        ex = pick_examples(commits, {"a": ["f2"], "b": ["f1"]}, prof)
        self.assertEqual([e["sha"] for e in ex], ["b", "a"])
        self.assertFalse(ex[0]["flagged"])

    def test_demo_builds_fast_and_the_nudge_fires(self):
        import contextlib
        import io
        from circadian.demo import run_demo
        with tempfile.TemporaryDirectory() as d:
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf), contextlib.redirect_stderr(io.StringIO()):
                rc = run_demo(str(Path(d) / "out.html"), str(Path(d) / "repo"), False)
            self.assertEqual(rc, 0)
            out = buf.getvalue()
            self.assertIn("SYNTHETIC", out)
            self.assertIn("it's midnight-4 am on your clock", out)
            self.assertIn("SYNTHETIC demo repo", (Path(d) / "out.html").read_text())


if __name__ == "__main__":
    unittest.main()
