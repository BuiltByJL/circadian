"""Regression tests for the independent review of d1a4855 (findings 1-5; finding 6 is in test_circadian.py)."""

import json
import os
import subprocess
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from circadian.cli import main, pick_examples
from circadian.gitdata import Commit, read_commits
from circadian.meta import analyse_repo
from circadian.report import hour_note, left_out_note
from circadian.stats import BLOCK_NAMES, BLOCKS, Bucket, Profile, build_profile
from circadian.szz import commit_time, trace

from tests.helpers import commit, init

FAR_FUTURE = datetime(2030, 1, 1, tzinfo=timezone.utc)


def profile(hours: dict[int, tuple[int, int]]) -> Profile:
    hs = [Bucket(f"{h:02d}:00", *hours.get(h, (0, 0))) for h in range(24)]
    blocks = [Bucket(BLOCK_NAMES[(a, z)], sum(h.commits for h in hs[a:z]), sum(h.needed_fix for h in hs[a:z]))
              for a, z in BLOCKS]
    return Profile("everyone", sum(h.commits for h in hs), sum(h.needed_fix for h in hs), hs, blocks, 0)


def gcommit(repo: Path, files: dict, msg: str, author_date: str, committer_date=None,
            committer_email="dev@example.com", email="dev@example.com") -> str:
    for name, text in files.items():
        (repo / name).write_text(text)
        subprocess.run(["git", "-C", str(repo), "add", name], check=True)
    env = {**os.environ, "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_SYSTEM": "/dev/null",
           "GIT_AUTHOR_DATE": author_date, "GIT_COMMITTER_DATE": committer_date or author_date,
           "GIT_AUTHOR_EMAIL": email, "GIT_COMMITTER_EMAIL": committer_email,
           "GIT_AUTHOR_NAME": "Dev", "GIT_COMMITTER_NAME": "Dev"}
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "--no-verify", "-m", msg], check=True, env=env)
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


class Finding1EveryHourIsTested(unittest.TestCase):
    def test_big_hour_passes_even_when_a_small_hour_is_taller(self):
        # 02:00 is the tallest wedge (11 of 20 = 55%) but too small to prove anything. 14:00 (200 of 400) is clear.
        p = profile({2: (20, 11), 14: (400, 200), 20: (1000, 200)})
        note = hour_note(p)
        self.assertIn("does stand out", note)
        self.assertIn("2p-3p", note)
        self.assertNotIn("within what chance gives", note)

    def test_several_hours_pass_best_supported_first(self):
        p = profile({10: (100, 40), 14: (1000, 500), 18: (400, 160), 20: (3000, 300)})
        note = hour_note(p)
        self.assertIn("3 single hours stand out", note)
        self.assertLess(note.index("2p-3p"), note.index("6p-7p"))  # 14:00 has the highest adjusted low bound
        self.assertIn("Also clear of chance", note)

    def test_falls_back_when_no_hour_passes(self):
        p = profile({h: (100, 8) for h in range(24)} | {17: (100, 15)})
        self.assertIn("within what chance gives", hour_note(p))


class Finding2UntraceableAndBots(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = self.root / "r"
        init(self.repo)
        commit(self.repo, {"cfg.json": '{"x":1}\n', "a.py": "x = 1\n"}, "init", "2020-01-01T10:00:00+00:00")
        commit(self.repo, {"cfg.json": '{"x":2}\n'}, "set x to 2", "2020-01-02T03:00:00+00:00")  # data only, 3 AM
        commit(self.repo, {"a.py": "x = 2\n"}, "bump", "2020-01-03T05:00:00+00:00", email="dependabot@example.com")
        commit(self.repo, {"cfg.json": '{"x":3}\n'}, "fix crash: x must be 3", "2020-02-01T10:00:00+00:00")

    def tearDown(self):
        self.tmp.cleanup()

    def test_report_leaves_them_out_and_says_so(self):
        out, js = self.root / "o.html", self.root / "o.json"
        self.assertEqual(main(["report", str(self.repo), "-o", str(out), "--json", str(js), "--settle-days", "0"]), 0)
        data = json.loads(js.read_text())
        self.assertEqual(data["meta"]["excluded_untraceable"], 2)  # the 3 AM json edit and the json-only fix
        self.assertEqual(data["meta"]["excluded_bot"], 1)
        hours = data["everyone"]["hours"]
        self.assertEqual((hours[3]["commits"], hours[5]["commits"]), (0, 0))
        self.assertEqual(data["everyone"]["total"], 1)  # only "init" is traceable
        self.assertEqual(data["everyone"]["excluded_bot"], 1)
        page = out.read_text()
        self.assertIn("Left out of these numbers", page)
        self.assertIn("2 commits that touched only docs, lock or data files", page)
        self.assertIn("1 commit by a bot", page)
        cache = json.loads((self.repo / ".git" / "circadian.json").read_text())  # what `check` reads
        self.assertEqual(cache["everyone"]["hours"][3]["commits"], 0)

    def test_replicate_gets_it_for_free(self):
        js = self.root / "o.json"
        main(["report", str(self.repo), "-o", str(self.root / "o.html"), "--json", str(js), "--settle-days", "0"])
        w = analyse_repo(json.loads(js.read_text()))["windows"]["primary"]
        self.assertEqual(w["window_commits"], 0)  # the 3 AM data-only commit is not in the midnight-4 AM window

    def test_per_person_profile_leaves_them_out_too(self):
        from circadian.szz import commit_sizes, untraceable
        commits = read_commits(str(self.repo))
        skip = untraceable(commit_sizes(str(self.repo)))
        p = build_profile(commits, {}, who="dev@example.com", email="dev@example.com", settle_days=0, now=FAR_FUTURE,
                          untraceable=skip)
        self.assertEqual((p.total, p.excluded_untraceable, p.excluded_bot), (1, 2, 0))

    def test_note_text(self):
        self.assertEqual(left_out_note({}), "")
        self.assertIn("5 commits by bots", left_out_note({"excluded_bot": 5}))


class Finding3WindowUsesCommitterDates(unittest.TestCase):
    def test_rebased_fix_does_not_hide_an_untraced_fix(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "r"
            init(r)
            gcommit(r, {"a.py": "A=1\nB=1\n"}, "add A", "2020-01-01T02:00:00+00:00")
            gcommit(r, {"a.py": "A=1\nB=2\n"}, "change B", "2020-02-01T14:00:00+00:00")
            f1 = gcommit(r, {"a.py": "A=0\nB=2\n"}, "fix A bug", "2020-06-01T10:00:00+00:00")
            f2 = gcommit(r, {"a.py": "A=0\nB=3\n"}, "fix B bug", "2019-12-01T10:00:00+00:00",
                         committer_date="2020-07-01T10:00:00+00:00")  # rebased: old author date, new committer date
            commits = read_commits(str(r))
            res = trace(str(r), commits, max_fixes=1)
            self.assertEqual(res.fix_commits, [f2])  # the newest fix by committer date is traced
            self.assertEqual(res.window_start, datetime(2020, 6, 1, 10, tzinfo=timezone.utc))  # f1's committer date
            kept = [c.subject for c in commits if commit_time(c) > res.window_start]
            self.assertEqual(kept, ["fix B bug"])  # "add A" and "change B" could have been fixed by untraced f1


class Finding4GithubUtc(unittest.TestCase):
    def test_counted_and_hours_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "r"
            init(r)
            gcommit(r, {"a.py": "x = 1\n"}, "web edit", "2020-01-01T02:00:00+00:00", committer_email="noreply@github.com")
            gcommit(r, {"a.py": "x = 2\n"}, "local, utc clock", "2020-01-02T02:00:00+00:00")  # not by GitHub
            gcommit(r, {"a.py": "x = 3\n"}, "web edit, ny clock", "2020-01-03T02:00:00-05:00",
                    committer_email="noreply@github.com")  # real offset: fine
            js, out = Path(d) / "o.json", Path(d) / "o.html"
            main(["report", str(r), "-o", str(out), "--json", str(js), "--settle-days", "0"])
            data = json.loads(js.read_text())
            self.assertEqual(data["meta"]["github_utc"], 1)
            self.assertEqual(data["everyone"]["hours"][2]["commits"], 3)  # no change to the hours
            self.assertIn("1 counted commit was made through GitHub", out.read_text())


class Finding5ReceiptsOnlyFromCountedCommits(unittest.TestCase):
    def test_only_filter(self):
        t = lambda d: datetime(2020, 1, d, 2, tzinfo=timezone.utc)
        mk = lambda sha, d, subj: Commit(sha, ("0" * 40,), "x", "a@x", t(d), subj)
        commits = [mk("fix", 20, "Fix crash in parser"), mk("b", 3, "change b"), mk("a", 2, "change a")]
        induced = {"a": ["fix"], "b": ["fix"]}
        p = Profile("everyone", 2, 0, [Bucket(f"{h:02d}:00", 0, 0) for h in range(24)],
                    [Bucket(n, 0, 0) for n in BLOCK_NAMES.values()], 0)
        self.assertEqual({e["sha"] for e in pick_examples(commits, induced, p)}, {"a", "b"})
        self.assertEqual([e["sha"] for e in pick_examples(commits, induced, p, only={"b"})], ["b"])

    def test_report_receipts_skip_commits_left_out(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "r"
            init(r)
            commit(r, {"a.py": "x = 1\ny = 1\n"}, "start", "2020-01-01T10:00:00+00:00")
            bot = commit(r, {"a.py": "x = 2\ny = 1\n"}, "tweak x", "2020-01-02T02:00:00+00:00", email="dependabot@example.com")
            human = commit(r, {"a.py": "x = 2\ny = 2\n"}, "tweak y", "2020-01-03T02:00:00+00:00")
            commit(r, {"a.py": "x = 3\ny = 3\n"}, "Fix wrong x and y", "2020-01-10T12:00:00+00:00")
            out = Path(d) / "o.html"
            main(["report", str(r), "-o", str(out), "--settle-days", "0"])
            page = out.read_text()
            self.assertIn(human[:8], page)
            self.assertNotIn(bot[:8], page)  # the bot commit is not in the statistics, so no receipt for it


if __name__ == "__main__":
    unittest.main()
