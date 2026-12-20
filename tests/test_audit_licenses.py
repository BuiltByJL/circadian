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

    def test_notices_travel_with_the_sheets(self):
        audits = Path(__file__).resolve().parents[1] / "study" / "audits"
        notices = (audits / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8")
        for text in ("TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION",
                     "Portions Copyright (c) 1994, The Regents of the University of California",
                     "Neither the name of the University nor the names of its contributors"):
            self.assertIn(text, notices)
        for sheet in audits.glob("audit-*.md"):
            with self.subTest(sheet=sheet.name):
                self.assertIn("(THIRD-PARTY-NOTICES.md)", sheet.read_text(encoding="utf-8")[:600])
                self.assertIn(f"`{sheet.name}`", notices)
