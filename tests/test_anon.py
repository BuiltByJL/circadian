import json
import tempfile
import unittest
from pathlib import Path

from circadian.cli import main

from tests.helpers import commit, init, run

SECRET_EMAIL = "zelda.quillfeather@leaktest.example"
SECRET_NAME = "Zelda Quillfeather"


class AnonDoesNotLeak(unittest.TestCase):
    """report --anon must hide every real author name and email, in the JSON and in the HTML."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.repo = self.root / "r"
        init(self.repo)
        run(self.repo, "config", "user.name", SECRET_NAME)
        lines = [f"v{i} = {i}" for i in range(30)]
        commit(self.repo, {"m.py": "\n".join(lines) + "\n"}, "start", "2024-03-01T10:00:00-05:00", email=SECRET_EMAIL)
        for i in range(24):  # 25 commits by one author, so they get a per-person profile
            lines[i] = f"v{i} = {i + 100}"
            commit(self.repo, {"m.py": "\n".join(lines) + "\n"}, f"change v{i}",
                   f"2024-03-{2 + i:02d}T02:30:00-05:00", email=SECRET_EMAIL)
        for i in range(3):  # a fix that changes lines written at 2 AM, so the receipts section has content
            lines[i] = f"v{i} = {i}"
        commit(self.repo, {"m.py": "\n".join(lines) + "\n"}, "Fix wrong values", "2024-04-10T12:00:00-05:00",
               email=SECRET_EMAIL)

    def tearDown(self):
        self.tmp.cleanup()

    def _report(self, *extra):
        out, js = self.root / "o.html", self.root / "o.json"
        rc = main(["report", str(self.repo), "-o", str(out), "--json", str(js), "--settle-days", "0", *extra])
        self.assertEqual(rc, 0)
        return out.read_text(), js.read_text()

    def test_anon_hides_email_and_name_in_json_and_html(self):
        page, js = self._report("--anon", "--people", "5")  # asking for people explicitly: aliases only
        for text in (page, js):
            for secret in (SECRET_EMAIL, SECRET_NAME, "quillfeather", "leaktest"):
                self.assertNotIn(secret.lower(), text.lower())
        data = json.loads(js)
        self.assertEqual(list(data["people"]), ["Author 1"])
        self.assertEqual(data["people"]["Author 1"]["who"], "Author 1")
        self.assertIn("Receipts", page)  # the receipts section was really rendered and checked

    def test_anon_leaves_the_people_section_out_unless_asked(self):
        page, js = self._report("--anon")
        self.assertEqual(json.loads(js)["people"], {})
        self.assertNotIn("Per person", page)
        self.assertNotIn("Author 1", page)
        # the check cache keeps them: `check` needs the profile
        self.assertIn(SECRET_EMAIL, (self.repo / ".git" / "circadian.json").read_text())

    def test_people_without_anon_still_default_to_shown(self):
        page, js = self._report()
        self.assertIn("Per person", page)
        self.assertIn(SECRET_EMAIL, js)

    def test_without_anon_real_identity_is_kept(self):
        """Guards the test above: the secret does appear when --anon is off, so the check can fail."""
        _, js = self._report()
        self.assertIn(SECRET_EMAIL, js)


if __name__ == "__main__":
    unittest.main()
