import contextlib
import io
import re
import tempfile
import unittest
from pathlib import Path

from circadian.audit import parse_sheet, sample_pairs, score
from circadian.cli import main
from circadian.gitdata import read_commits
from circadian.szz import trace

from tests.helpers import commit, init


def build_repo(root: Path) -> Path:
    """One big fix that rewrites 40 lines (40 pairs would flood a sample) plus 9 small fixes of one line each."""
    r = root / "r"
    init(r)
    for part in range(8):  # 8 commits write 5 lines each, so the one big fix blames 8 different origins
        body = [f"line{i} = {i}" for i in range(5 * (part + 1))]
        commit(r, {"big.py": "\n".join(body) + "\n"}, f"grow big file {part}", f"2019-12-{10 + part}T10:00:00-05:00")
    for k in range(9):
        commit(r, {f"f{k}.py": f"x = {k}\ny = 0\n"}, f"add f{k}", f"2020-01-02T0{k}:00:00-05:00")
    commit(r, {"big.py": "\n".join(f"line{i} = {i + 1}" for i in range(40)) + "\n"}, "Fix wrong values in big",
           "2020-03-01T12:00:00-05:00")
    for k in range(9):
        commit(r, {f"f{k}.py": f"x = {k + 1}\ny = 0\n"}, f"Fix crash in f{k}", f"2020-03-0{k + 2}T12:00:00-05:00")
    return r


class Audit(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = build_repo(self.root)

    def tearDown(self):
        self.tmp.cleanup()

    def sheet(self, name, *extra):
        out = self.root / name
        with contextlib.redirect_stderr(io.StringIO()):
            rc = main(["audit", str(self.repo), "-o", str(out), *extra])
        self.assertEqual(rc, 0)
        return out.read_text()

    def pairs(self):
        found = []
        trace(str(self.repo), read_commits(str(self.repo)), pairs=found)
        return found

    def test_same_seed_same_sheet_other_seed_other_sample(self):
        a = self.sheet("a.md", "-n", "4", "--seed", "7")
        self.assertEqual(a, self.sheet("b.md", "-n", "4", "--seed", "7"))
        self.assertNotEqual(a, self.sheet("c.md", "-n", "4", "--seed", "8"))

    def test_sample_function_is_reproducible_and_order_independent(self):
        pairs = self.pairs()
        s1 = sample_pairs(pairs, 5, 2026)
        self.assertEqual(s1, sample_pairs(list(reversed(pairs)), 5, 2026))

    def test_at_most_one_pair_per_fix(self):
        pairs = self.pairs()
        big_fix = {p["fix"] for p in pairs if p["path"] == "big.py"}
        self.assertEqual(len(big_fix), 1)
        self.assertEqual(len(pairs), 8 + 9)  # the big fix alone gives 8 pairs
        picked = sample_pairs(pairs, 100, 1)
        fixes = [p["fix"] for p in picked]
        self.assertEqual(len(fixes), len(set(fixes)))
        self.assertEqual(len(picked), 10)  # 1 big fix + 9 small ones
        text = self.sheet("all.md", "-n", "100")
        self.assertEqual(len(set(re.findall(r"- Fix: `(\w+)`", text))), 10)

    def test_sheet_has_the_pieces_and_parses_back(self):
        text = self.sheet("s.md", "-n", "3")
        self.assertEqual(len(re.findall(r"^## \d+$", text, re.M)), 3)
        self.assertEqual(text.count("Verdict: [ ] real bug origin  [ ] not a bug origin  [ ] can't tell"), 3)
        self.assertEqual(text.count("\nReason:"), 3)
        for piece in ("- Origin: `", "- Fix: `", "- File: `", "~~~text", "~~~diff", "@@"):
            self.assertIn(piece, text)
        self.assertEqual(parse_sheet(text), {"real": 0, "not": 0, "unsure": 0, "unfilled": 3, "ambiguous": 0})
        filled = text.replace("[ ] real bug origin", "[x] real bug origin", 2)  # tick "real" on the first two items
        self.assertEqual(parse_sheet(filled), {"real": 2, "not": 0, "unsure": 0, "unfilled": 1, "ambiguous": 0})

    def test_blocks_are_trimmed_to_25_lines(self):
        text = self.sheet("all.md", "-n", "100")
        self.assertIn("more lines not shown", text)
        for block in re.findall(r"~~~(?:text|diff)\n(.*?)\n~~~", text, re.S):
            self.assertLessEqual(len(block.splitlines()), 26)  # 25 plus the "... more" line

    def test_blamed_lines_are_the_origin_text(self):
        small = next(p for p in self.pairs() if p["path"] == "f0.py")
        self.assertEqual(small["lines"], [(1, "x = 0")])

    def test_audit_on_empty_repo_is_a_message(self):
        r = self.root / "e"
        init(r)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["audit", str(r), "-o", str(self.root / "e.md")]), 1)


class AuditScore(unittest.TestCase):
    # Hand-made sheet: 8 real, 2 not a bug, 1 can't tell, 1 left blank, 1 with two boxes ticked.
    # precision = 8 / (8 + 2) = 0.8, "can't tell", blank and double-ticked items left out.
    # Wilson 95% range for 8 of 10 (z = 1.96, z^2 = 3.8416):
    #   denom  = 1 + 3.8416/10                       = 1.38416
    #   centre = (0.8 + 3.8416/20) / 1.38416         = 0.99208 / 1.38416 = 0.71675
    #   half   = 1.96 * sqrt(0.16/10 + 3.8416/400) / 1.38416
    #          = 1.96 * sqrt(0.016 + 0.009604) / 1.38416 = 1.96 * 0.160013 / 1.38416 = 0.22659
    #   range  = 0.71675 - 0.22659 = 0.4902  to  0.71675 + 0.22659 = 0.9433
    SHEET = "\n".join(
        ["# sheet", "Verdict: [ ] real bug origin  [ ] not a bug origin  [ ] can't tell  <- only the line start counts"]
        + ["Verdict: [x] real bug origin  [ ] not a bug origin  [ ] can't tell"] * 8
        + ["Verdict: [ ] real bug origin  [x] not a bug origin  [ ] can't tell"] * 2
        + ["Verdict: [ ] real bug origin  [ ] not a bug origin  [x] can't tell",
           "Verdict: [x] real bug origin  [x] not a bug origin  [ ] can't tell",
           "Reason: Verdict: [x] real bug origin (text inside a reason is not a verdict line)"])

    def test_counts_and_precision(self):
        c = parse_sheet(self.SHEET)
        self.assertEqual(c, {"real": 8, "not": 2, "unsure": 1, "unfilled": 1, "ambiguous": 1})
        s = score(c)
        self.assertEqual(s["decided"], 10)
        self.assertAlmostEqual(s["precision"], 0.8)
        self.assertAlmostEqual(s["low"], 0.4902, places=3)
        self.assertAlmostEqual(s["high"], 0.9433, places=3)

    def test_nothing_decided(self):
        c = parse_sheet("Verdict: [ ] real bug origin  [ ] not a bug origin  [x] can't tell\n")
        self.assertEqual(c["unsure"], 1)
        self.assertIsNone(score(c)["precision"])

    def test_command_prints_counts_and_range(self):
        with tempfile.TemporaryDirectory() as d:
            f = Path(d) / "sheet.md"
            f.write_text(self.SHEET)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(main(["audit-score", str(f)]), 0)
            out = buf.getvalue()
            self.assertIn("real bug origin: 8", out)
            self.assertIn("not a bug origin: 2", out)
            self.assertIn("can't tell: 1", out)
            self.assertIn("unfilled: 1", out)
            self.assertIn("8/10 = 80%", out)
            self.assertIn("49%-94%", out)

    def test_missing_file_exits_2(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["audit-score", "/nonexistent/sheet.md"]), 2)


if __name__ == "__main__":
    unittest.main()
