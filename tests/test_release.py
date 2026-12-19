"""Judge-facing regression checks using only the bundled evidence."""
import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from circadian.cli import check_message, main
from circadian.meta import analyse_repo, study
from circadian.report import render
from circadian.study import render_study
from tests.test_judge_fixes import profile, META
from tests.test_judge_path import TF


class Release(unittest.TestCase):
    def test_copy_cannot_supply_second_repo(self):
        with tempfile.TemporaryDirectory() as d:
            copy = Path(d) / 'copy.json'
            copy.write_bytes(TF.read_bytes())
            out = Path(d) / 'out.html'
            with redirect_stderr(io.StringIO()) as errors, redirect_stdout(io.StringIO()):
                rc = main(['replicate', str(TF), str(copy), '-o', str(out)])
            self.assertEqual(rc, 2)
            self.assertIn('duplicate', errors.getvalue())
            self.assertFalse(out.exists())

    def test_impossible_hour_rejected(self):
        data = json.loads(TF.read_text())
        data['everyone']['hours'][0]['needed_fix'] = -1
        with self.assertRaises(ValueError):
            analyse_repo(data)

    def test_wrong_total_rejected(self):
        data = json.loads(TF.read_text())
        data['everyone']['total'] += 1
        with self.assertRaises(ValueError):
            analyse_repo(data)

    def test_wrong_hour_rejected_by_strict_check(self):
        data = json.loads(TF.read_text())
        data['everyone']['hours'][0]['label'] = '12:00'
        with self.assertRaises(ValueError):
            check_message(data, None, 2)

    def test_quiet_hour_is_not_a_safety_claim(self):
        msg = check_message(json.loads(TF.read_text()), None, 10)[1]
        self.assertNotIn('safer', msg)
        self.assertIn('link rate', msg)

    def test_lead_states_limits(self):
        page = render('r', profile({2: (40, 2)}), META)
        self.assertTrue('possible fixes' in page.split('</h1>')[0])
        self.assertTrue('unadjusted' in page.split('class=grid')[0])

    def test_study_does_not_certify_timing(self):
        page = render_study(study([]), 'study', 'Notes')
        self.assertFalse('Written before' in page)
        self.assertTrue('timing unverified' in page)

    def test_touch_and_keyboard_alternative(self):
        page = render('r', profile({2: (40, 2)}), META)
        self.assertTrue('<summary>' in page and '02:00</th>' in page)
        self.assertEqual(page.count('scope="row"'), 24)

    def test_scroll_tables_locally(self):
        for page in (render('r', profile({}), META), render_study(study([analyse_repo(json.loads(TF.read_text()))]), 'study')):
            self.assertTrue('overflow-x:auto' in page and 'tabindex="0"' in page)
