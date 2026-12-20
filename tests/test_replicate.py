import json
import math
import re
import tempfile
import unittest
from pathlib import Path

from circadian.cli import main
from circadian.demo import build_synthetic_repo
from circadian.meta import analyse_repo, pool, rate_ratio, study
from circadian.study import render_study


def report_json(name, window=(25, 5), other=(50, 5), total=None):
    """A minimal `report --json` dict. Hours 0-3 get `window` (commits, fixes) each; the other 20 hours get `other`."""
    hours = [{"label": f"{h:02d}:00", "commits": (window if h < 4 else other)[0],
              "needed_fix": (window if h < 4 else other)[1]} for h in range(24)]
    return {"repo": name, "everyone": {"total": sum(h["commits"] for h in hours), "hours": hours}}


class RateRatio(unittest.TestCase):
    def test_hand_computed_case(self):
        # Window: 20 of 100 need a fix (0.20). Other hours: 100 of 1000 (0.10). RR = 0.20 / 0.10 = 2.
        # SE = sqrt(1/20 - 1/100 + 1/100 - 1/1000) = sqrt(0.05 - 0.01 + 0.01 - 0.001) = sqrt(0.049) = 0.221359
        # log RR = ln 2 = 0.693147; 1.959964 * 0.221359 = 0.433860
        # low = exp(0.259287) = 1.29595; high = exp(1.127007) = 3.08626
        r = rate_ratio(20, 100, 100, 1000)
        self.assertFalse(r["corrected"])
        self.assertAlmostEqual(r["rr"], 2.0, places=9)
        self.assertAlmostEqual(r["se"], 0.221359, places=5)
        self.assertAlmostEqual(r["low"], 1.2960, places=3)
        self.assertAlmostEqual(r["high"], 3.0863, places=3)

    def test_zero_count_correction(self):
        # kW = 0 of 30; other 100 of 1000. Add 0.5 to each k and 1 to each n:
        # kW = 0.5 of 31, kR = 100.5 of 1001. RR = (0.5/31) / (100.5/1001) = 0.016129 / 0.100400 = 0.16064
        # SE = sqrt(1/0.5 - 1/31 + 1/100.5 - 1/1001) = sqrt(2 - 0.032258 + 0.009950 - 0.000999) = 1.40595
        r = rate_ratio(0, 30, 100, 1000)
        self.assertTrue(r["corrected"])
        self.assertAlmostEqual(r["rr"], 0.16064, places=4)
        self.assertAlmostEqual(r["se"], 1.40595, places=4)
        self.assertTrue(all(math.isfinite(r[k]) for k in ("rr", "low", "high", "se")))

    def test_all_commits_needing_a_fix_is_corrected_too(self):
        r = rate_ratio(30, 30, 100, 1000)
        self.assertTrue(r["corrected"])
        self.assertTrue(math.isfinite(r["se"]))


class Pooling(unittest.TestCase):
    def rows(self, *reports):
        return [{"repo": r["repo"], "commits": 0, **analyse_repo(r)["windows"]["primary"]} for r in reports]

    def test_two_identical_repos_same_rr_narrower_range(self):
        a, b = report_json("a"), report_json("b")
        one = analyse_repo(a)["windows"]["primary"]
        pooled = pool(self.rows(a, b))
        self.assertTrue(pooled["pooled"])
        self.assertAlmostEqual(pooled["fixed"]["rr"], one["rr"], places=9)
        self.assertAlmostEqual(pooled["random"]["rr"], one["rr"], places=9)
        self.assertGreater(pooled["fixed"]["low"], one["low"])
        self.assertLess(pooled["fixed"]["high"], one["high"])
        self.assertGreater(pooled["random"]["low"], one["low"])

    def test_identical_repos_have_zero_heterogeneity(self):
        pooled = pool(self.rows(report_json("a"), report_json("b"), report_json("c")))
        self.assertAlmostEqual(pooled["q"], 0.0, places=9)
        self.assertEqual(pooled["i2"], 0.0)
        self.assertEqual(pooled["random"]["tau2"], 0.0)

    def test_different_repos_show_heterogeneity(self):
        pooled = pool(self.rows(report_json("a", window=(25, 15)), report_json("b", window=(25, 1))))
        self.assertGreater(pooled["i2"], 50)
        self.assertGreater(pooled["random"]["high"] - pooled["random"]["low"],
                           pooled["fixed"]["high"] - pooled["fixed"]["low"])

    def test_one_repo_is_not_pooled(self):
        pooled = pool(self.rows(report_json("a")))
        self.assertFalse(pooled["pooled"])
        self.assertEqual(pooled["note"], "not enough repos to pool")

    def test_thin_repo_shown_but_excluded(self):
        thin = report_json("thin", window=(2, 1), other=(50, 5))  # 8 window commits
        res = study([analyse_repo(report_json("a")), analyse_repo(report_json("b")), analyse_repo(thin)])
        w = res["windows"]["primary"]
        self.assertEqual(len(w["repos"]), 3)
        self.assertEqual(w["repos"][2]["verdict"], "too little data")
        self.assertFalse(w["repos"][2]["eligible"])
        self.assertEqual(w["pooled"]["n_repos"], 2)

    def test_pilot_is_listed_but_not_pooled(self):
        repos = [analyse_repo(report_json("a")), analyse_repo(report_json("b"))]
        pilot = analyse_repo(report_json("pilot", window=(25, 20)))  # wildly different: would move the pool
        base = study(repos)["windows"]["primary"]["pooled"]
        with_pilot = study(repos, [pilot])["windows"]["primary"]
        self.assertEqual(with_pilot["pooled"], base)
        self.assertEqual([r["repo"] for r in with_pilot["pilot"]], ["pilot"])
        self.assertNotIn("pilot", [r["repo"] for r in with_pilot["repos"]])

    def test_verdicts(self):
        self.assertEqual(analyse_repo(report_json("r", window=(25, 15)))["windows"]["primary"]["verdict"], "riskier")
        self.assertEqual(analyse_repo(report_json("r", window=(25, 1), other=(50, 10)))["windows"]["primary"]["verdict"], "safer")
        self.assertEqual(analyse_repo(report_json("r", window=(50, 5)))["windows"]["primary"]["verdict"],
                         "not clearly different")

    def test_secondary_window_uses_hours_8_to_11(self):
        r = report_json("r")
        for h in (8, 9, 10, 11):
            r["everyone"]["hours"][h].update(commits=100, needed_fix=50)
        w = analyse_repo(r)["windows"]["secondary"]
        self.assertEqual((w["window_commits"], w["window_needed_fix"]), (400, 200))

    def test_bad_input_is_a_clear_error(self):
        with self.assertRaises(ValueError):
            analyse_repo({"nope": 1})
        with self.assertRaises(ValueError):
            analyse_repo({"everyone": {"total": 1, "hours": []}})


class Html(unittest.TestCase):
    def test_prereg_escaped_and_no_nan(self):
        res = study([analyse_repo(report_json("a<b>")), analyse_repo(report_json("b")),
                     analyse_repo(report_json("z", window=(25, 0)))])  # zero-count repo: corrected, still finite
        text = "We expect <script>alert(1)</script> & 1 < 2."
        page = render_study(res, "T <i>", text)
        self.assertIn("<pre>" + "We expect &lt;script&gt;alert(1)&lt;/script&gt; &amp; 1 &lt; 2." + "</pre>", page)
        self.assertNotIn("<script>", page)
        self.assertNotIn("a<b>", page)
        self.assertNotRegex(page.lower(), r"\bnan\b|\binf\b")
        self.assertIn("<svg", page)
        self.assertIn("corrected", page)
        json.dumps(res, allow_nan=False)

    def test_headline_says_not_clear_when_range_includes_one(self):
        flat = [analyse_repo(report_json(n, window=(50, 5))) for n in "ab"]  # same rate in and out of the window
        primary = render_study(study(flat), "T").split("Secondary window")[0]
        self.assertIn("Across 2 repos, midnight-4 AM commits later needed a fix 1.00 times as often", primary)
        self.assertIn("not a clear difference", primary)

    def test_headline_has_no_caveat_when_range_excludes_one(self):
        clear = [analyse_repo(report_json(n)) for n in "ab"]  # 2x in the window, tight range
        primary = render_study(study(clear), "T").split("Secondary window")[0]
        self.assertIn("Across 2 repos, midnight-4 AM commits later needed a fix 2.00 times as often", primary)
        self.assertNotIn("not a clear difference", primary)

    def test_one_repo_says_not_enough(self):
        page = render_study(study([analyse_repo(report_json("a"))]), "T")
        self.assertIn("not enough repos to pool", page.lower())


class EndToEnd(unittest.TestCase):
    def test_two_synthetic_repos_through_report_then_replicate(self):
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            jsons = []
            for i, seed in enumerate((1, 2)):
                repo = d / f"repo{i}"
                build_synthetic_repo(repo, commits=500, seed=seed)
                js = d / f"r{i}.json"
                rc = main(["report", str(repo), "-o", str(d / f"r{i}.html"), "--json", str(js), "--max-fixes", "100000",
                           "--people", "0", "--name", f"synthetic-{i}"])
                self.assertEqual(rc, 0)
                jsons.append(str(js))
            prereg = d / "prereg.md"
            prereg.write_text("Primary: hours 0-3. <b>Fixed</b> before looking.\n")
            out, js_out = d / "study.html", d / "study.json"
            pilot = d / "pilot.json"
            pilot.write_text(json.dumps(report_json("pilot")))
            rc = main(["replicate", jsons[0], jsons[1], "-o", str(out), "--json", str(js_out), "--prereg", str(prereg),
                       "--title", "My study", "--pilot", str(pilot)])
            self.assertEqual(rc, 0)
            page = out.read_text()
            self.assertIn("<title>My study</title>", page)
            self.assertIn("&lt;b&gt;Fixed&lt;/b&gt;", page)
            self.assertIn("Pilot (not pooled)", page)
            self.assertNotRegex(page.lower(), r"\bnan\b|\binf\b")
            data = json.loads(js_out.read_text())
            prim = data["windows"]["primary"]
            self.assertEqual([r["repo"] for r in prim["repos"]], ["synthetic-0", "synthetic-1"])
            self.assertEqual(len(prim["pilot"]), 1)
            self.assertEqual(prim["pilot"][0]["repo"], "pilot")
            self.assertTrue(prim["pooled"]["pooled"])
            self.assertEqual(prim["pooled"]["n_repos"], 2)
            self.assertIn("random", prim["pooled"])
            self.assertIn("fixed", prim["pooled"])

    def test_unreadable_input_exits_2(self):
        with tempfile.TemporaryDirectory() as d:
            bad = Path(d) / "bad.json"
            bad.write_text("{not json")
            self.assertEqual(main(["replicate", str(bad), "-o", str(Path(d) / "o.html")]), 2)


if __name__ == "__main__":
    unittest.main()
