"""Python 3.9 and 3.10 can't read git's "Z" (UTC) dates with datetime.fromisoformat."""

import tempfile
import unittest
from datetime import timedelta
from pathlib import Path

from circadian.gitdata import parse_iso, read_commits
from tests.helpers import commit, init


class UtcDates(unittest.TestCase):
    def test_z_means_utc(self):
        d = parse_iso("2020-01-01T02:30:00Z")
        self.assertEqual(d.hour, 2)
        self.assertEqual(d.utcoffset(), timedelta(0))

    def test_offsets_still_work(self):
        self.assertEqual(parse_iso("2020-01-01T02:30:00-05:00").utcoffset(), timedelta(hours=-5))

    def test_utc_commits_are_read(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "r"
            init(r)
            commit(r, {"a.py": "x = 1\n"}, "start", "2020-01-01T02:00:00+00:00")
            got = read_commits(str(r))
            self.assertEqual(len(got), 1)
            self.assertEqual(got[0].hour, 2)


if __name__ == "__main__":
    unittest.main()
