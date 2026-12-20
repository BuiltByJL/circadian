"""Keep source attribution visible when another audit sheet is published."""
import unittest
from pathlib import Path


class AuditLicenses(unittest.TestCase):
    def test_each_sheet_has_a_license_review_entry(self):
        study = Path(__file__).resolve().parents[1] / "study"
        review = study / "AUDIT-LICENSES.md"
        self.assertTrue(review.is_file())
        notes = review.read_text(encoding="utf-8")
        for sheet in (study / "audits").glob("audit-*.md"):
            with self.subTest(sheet=sheet.name):
                self.assertIn(f"(audits/{sheet.name})", notes)
