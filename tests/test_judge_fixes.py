"""Judge-simulation fixes in the HTML report: clock fade and centre verdict, hedged wording, plurals, header."""

import re
import tempfile
import unittest
from pathlib import Path

from circadian.cli import main
from circadian.report import clock_svg, left_out_note, overall_verdict, plural, render, size_note, who_note
from circadian.stats import BLOCK_NAMES, BLOCKS, Bucket, Profile

from tests.helpers import commit, init


def profile(hours: dict[int, tuple[int, int]]) -> Profile:
    hs = [Bucket(f"{h:02d}:00", *hours.get(h, (0, 0))) for h in range(24)]
    blocks = [Bucket(BLOCK_NAMES[(a, z)], sum(h.commits for h in hs[a:z]), sum(h.needed_fix for h in hs[a:z]))
              for a, z in BLOCKS]
    return Profile("everyone", sum(h.commits for h in hs), sum(h.needed_fix for h in hs), hs, blocks, 0)


FLAT = {h: (100, 10) for h in range(24)}
META = {"analysed": 1, "fixes": 0, "settle_days": 30}


class Clock(unittest.TestCase):
    def test_centre_verdict_matches_block_verdicts(self):
        self.assertEqual(overall_verdict(profile(FLAT)), "No riskier block")
        self.assertEqual(overall_verdict(profile({**FLAT, **{h: (100, 40) for h in range(4)}})),
                         "Riskier: Midnight-4 AM")
        self.assertEqual(overall_verdict(profile({**FLAT, **{h: (100, 1) for h in range(4, 8)}})), "Safer: 4-8 AM")
        self.assertEqual(overall_verdict(profile({})), "")

    def test_svg_renders_with_verdict_and_average(self):
        for hours, verdict in ((FLAT, "No riskier block"), ({**FLAT, **{h: (100, 40) for h in range(4)}}, "Riskier: Midnight-4 AM")):
            p = profile(hours)
            svg = clock_svg(p)
            self.assertTrue(svg.startswith("<svg") and svg.endswith("</svg>"))
            self.assertIn(f'aria-label="{verdict}"', svg)
            self.assertEqual(svg.count('class="wedge"'), 24)
            self.assertIn("average</text>", svg)

    def test_wedges_fade_with_little_data_and_thin_hours_stay_hatched(self):
        p = profile({**FLAT, 5: (25, 5), 6: (3, 3)})
        svg = clock_svg(p)
        opacities = [float(x) for x in re.findall(r'fill-opacity="([\d.]+)"', svg)]
        self.assertEqual(len(opacities), 24)
        self.assertEqual(max(opacities), 1.0)       # well-supported hours: full colour
        self.assertLess(opacities[5], opacities[4])  # 25 commits: fainter than a 100-commit hour
        self.assertAlmostEqual(opacities[5], 0.62)  # 0.25 + 0.75 * 25/50
        self.assertGreaterEqual(min(opacities), 0.25)  # but still visible
        self.assertIn('fill="url(#hatch)"', svg)      # the 3-commit hour keeps its hatching

    def test_legend_mentions_fading(self):
        page = render("x", profile(FLAT), META)
        self.assertIn("faint = few, so trust it less", page)
        self.assertNotIn("darker", page)  # one colour: darkness no longer carries meaning


class Wording(unittest.TestCase):
    def test_no_percentage_of_gap_claim_and_both_numbers_given(self):
        b = Bucket("x", 100, 20, 16.0, 12.0)
        for note, want in ((size_note(b, 0.10), "16%"), (who_note(b, 0.10), "12%")):
            self.assertIn("alone would predict " + want, note)
            self.assertIn("may explain part of it", note)
            self.assertNotRegex(note, r"explains? about")
            self.assertNotRegex(note, r"\d+% of it")

    def test_a_prediction_at_the_average_does_not_explain(self):
        note = size_note(Bucket("x", 100, 20, 10.0), 0.10)
        self.assertIn("does not seem to explain it", note)

    def test_plurals(self):
        self.assertEqual(plural(1, "commit"), "1 commit")
        self.assertEqual(plural(0, "commit"), "0 commits")
        one = left_out_note({"github_utc": 1, "excluded_bot": 1, "excluded_untraceable": 1})
        self.assertIn("1 counted commit was made", one)
        self.assertIn("1 commit by a bot", one)
        self.assertIn("1 commit that touched only", one)
        self.assertNotIn("1 commits", one)
        many = left_out_note({"github_utc": 3, "excluded_bot": 2})
        self.assertIn("3 counted commits were made", many)
        self.assertIn("2 commits by bots", many)


class Header(unittest.TestCase):
    def test_says_how_many_were_counted(self):
        p = profile(FLAT)  # 2400 counted
        page = render("x", p, {"analysed": 2600, "fixes": 5, "settle_days": 30})
        self.assertIn("2600 commits read, 2400 counted after leaving out recent, bot and untraceable ones.", page)
        self.assertIn("1 commit read", render("x", p, {"analysed": 1, "fixes": 0, "settle_days": 30}))

    def test_report_counts_after_exclusions(self):
        with tempfile.TemporaryDirectory() as d:
            r = Path(d) / "r"
            init(r)
            commit(r, {"a.py": "x = 1\n"}, "start", "2020-01-01T10:00:00+00:00")
            commit(r, {"cfg.json": "{}\n"}, "data only", "2020-01-02T10:00:00+00:00")
            out = Path(d) / "o.html"
            main(["report", str(r), "-o", str(out), "--settle-days", "0"])
            self.assertIn("2 commits read, 1 counted after leaving out", out.read_text())


if __name__ == "__main__":
    unittest.main()
