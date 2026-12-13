"""Black-box regression tests for scripts/validate_package.py.

Run from repository root: python -m unittest discover -s tests -v
Override script path with VALIDATOR_SCRIPT if necessary.
"""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(os.environ.get('VALIDATOR_SCRIPT', 'scripts/validate_package.py')).resolve()


def invoke(*args):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)],
                          text=True, capture_output=True, timeout=30)


def report(checks, **overrides):
    data = {'passed': sum(c['status'] == 'PASS' for c in checks),
            'failed': sum(c['status'] == 'FAIL' for c in checks),
            'checks': checks, 'scope': 'Structural checks only'}
    data.update(overrides)
    return data


def check(name='required file', status='PASS', detail=''):
    return {'name': name, 'status': status, 'detail': detail}


class PackageValidatorCLITests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not SCRIPT.is_file():
            raise unittest.SkipTest(f'Validator unavailable: {SCRIPT}')

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.path = self.root / 'report.json'

    def verify(self, data=None, raw=None):
        if raw is not None:
            self.path.write_text(raw, encoding='utf-8')
        elif data is not None:
            self.path.write_text(json.dumps(data), encoding='utf-8')
        return invoke('--verify-report', self.path)

    def test_valid_report_passes(self):
        self.assertEqual(self.verify(report([check('a'), check('b')])).returncode, 0)

    def test_missing_report_rejected(self):
        self.assertNotEqual(self.verify().returncode, 0)

    def test_malformed_json_rejected(self):
        self.assertNotEqual(self.verify(raw='{bad').returncode, 0)

    def test_json_array_root_rejected(self):
        self.assertNotEqual(self.verify(data=[]).returncode, 0)

    def test_missing_checks_rejected(self):
        self.assertNotEqual(self.verify(data={'passed': 1, 'failed': 0, 'scope': 'x'}).returncode, 0)

    def test_empty_checks_rejected(self):
        self.assertNotEqual(self.verify(data=report([])).returncode, 0)

    def test_duplicate_check_names_rejected(self):
        self.assertNotEqual(self.verify(data=report([check('same'), check('same')])).returncode, 0)

    def test_invalid_check_status_rejected(self):
        self.assertNotEqual(self.verify(data=report([check(status='SKIP')])).returncode, 0)

    def test_missing_check_detail_rejected(self):
        bad = check(); del bad['detail']
        self.assertNotEqual(self.verify(data=report([bad])).returncode, 0)

    def test_passed_total_mismatch_rejected(self):
        self.assertNotEqual(self.verify(data=report([check()], passed=2)).returncode, 0)

    def test_failed_total_mismatch_rejected(self):
        self.assertNotEqual(self.verify(data=report([check()], failed=1)).returncode, 0)

    def test_boolean_totals_rejected(self):
        self.assertNotEqual(self.verify(data=report([check()], passed=True)).returncode, 0)

    def test_negative_totals_rejected(self):
        self.assertNotEqual(self.verify(data=report([check()], failed=-1)).returncode, 0)

    def test_failed_record_rejected(self):
        self.assertNotEqual(self.verify(data=report([check(status='FAIL')])).returncode, 0)

    def test_missing_scope_rejected(self):
        bad = report([check()]); del bad['scope']
        self.assertNotEqual(self.verify(data=bad).returncode, 0)

    def test_missing_required_files_fail_validation(self):
        result = invoke('--root', self.root, '--report', self.path)
        self.assertNotEqual(result.returncode, 0)
        self.assertTrue(self.path.exists(), 'Expected a report even when package validation fails')
        data = json.loads(self.path.read_text(encoding='utf-8'))
        self.assertGreater(data['failed'], 0)

    def test_report_written_to_requested_path(self):
        result = invoke('--root', self.root, '--report', self.path)
        self.assertTrue(self.path.exists(), result.stderr)
        data = json.loads(self.path.read_text(encoding='utf-8'))
        self.assertIsInstance(data.get('checks'), list)
        self.assertGreater(len(data['checks']), 0)


if __name__ == '__main__':
    unittest.main()
