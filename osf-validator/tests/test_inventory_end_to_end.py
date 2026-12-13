"""End-to-end inventory tests for scripts/validate_package.py (v0.5.6).

Each test builds a complete synthetic package in a temporary folder (required
files, S01-S17 inventory, Excel tracker, PDF template), runs the real
validator through its command-line interface, then checks the exit code and
the JSON report. Structural checks only; no scientific review.

Run from the repository root: python -m unittest discover -s tests -v
"""
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from test_document_contract import workbook, pdf

REPO = Path(__file__).resolve().parents[1]
SCRIPTS = REPO / 'scripts'
SECTION_IDS = [f'S{n:02d}' for n in range(1, 18)]
REQUIRED_TEXT = ('README.md', 'CHANGELOG.md', 'RELEASE_CHECKLIST.md',
                 '.github/workflows/validate-package.yml')
XLSX = 'Cold_Fold_OSF_Audit_Tracker.xlsx'
PDF = 'Cold_Fold_OSF_Section_Audit_Template.pdf'


def inventory_text(ids):
    lines = ['# Synthetic audit inventory'] + [f'{s}: synthetic section' for s in ids]
    return '\n'.join(lines) + '\n'


class InventoryEndToEndTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if not (SCRIPTS / 'validate_package.py').is_file():
            raise unittest.SkipTest('scripts/validate_package.py unavailable')

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'package'
        self.report_path = Path(tmp.name) / 'report.json'
        self.build_package(SECTION_IDS)

    def build_package(self, ids, *, with_pdf=True):
        (self.root / 'scripts').mkdir(parents=True, exist_ok=True)
        for name in ('validate_package.py', 'validate_documents.py'):
            shutil.copy(SCRIPTS / name, self.root / 'scripts' / name)
        for name in REQUIRED_TEXT:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f'synthetic {name}\n', encoding='utf-8')
        (self.root / 'AUDIT_SECTIONS.md').write_text(inventory_text(ids), encoding='utf-8')
        workbook(self.root / XLSX)
        if with_pdf:
            pdf(self.root / PDF)

    def run_validator(self):
        result = subprocess.run(
            [sys.executable, str(self.root / 'scripts' / 'validate_package.py'),
             '--root', str(self.root), '--report', str(self.report_path)],
            text=True, capture_output=True, timeout=60)
        self.assertTrue(self.report_path.is_file(), f'No report written. stderr: {result.stderr}')
        report = json.loads(self.report_path.read_text(encoding='utf-8'))
        return result, report, {c['name']: c['status'] for c in report['checks']}

    def assert_totals_consistent(self, report):
        statuses = [c['status'] for c in report['checks']]
        self.assertEqual(report['passed'], statuses.count('PASS'))
        self.assertEqual(report['failed'], statuses.count('FAIL'))

    def test_complete_package_passes(self):
        result, report, by_name = self.run_validator()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(report['failed'], 0)
        for s in SECTION_IDS:
            self.assertEqual(by_name[f'Section {s}'], 'PASS')
        self.assert_totals_consistent(report)

    def test_missing_s09_fails(self):
        self.build_package([s for s in SECTION_IDS if s != 'S09'])
        result, report, by_name = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(by_name['Section S09'], 'FAIL')
        failed = {n for n, st in by_name.items() if st == 'FAIL'}
        self.assertEqual(failed, {'Section S09'}, 'Only S09 should fail')
        self.assert_totals_consistent(report)

    def test_duplicate_s01_cannot_mask_missing_s17(self):
        # Seventeen lines in total, but S17 replaced by a second S01.
        self.build_package(SECTION_IDS[:-1] + ['S01'])
        inv = (self.root / 'AUDIT_SECTIONS.md').read_text(encoding='utf-8')
        self.assertEqual(len(re.findall(r'^S\d\d:', inv, re.M)), 17)
        result, report, by_name = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(by_name['Section S17'], 'FAIL')
        # v0.5.7 rule C: exactly one heading per section, so the duplicate S01 also fails.
        self.assertEqual(by_name['Section S01'], 'FAIL')
        self.assert_totals_consistent(report)

    def test_missing_required_pdf_fails(self):
        (self.root / PDF).unlink()
        result, report, by_name = self.run_validator()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(by_name['PDF: file readable'], 'FAIL')
        for s in SECTION_IDS:
            self.assertEqual(by_name[f'Section {s}'], 'PASS')
        self.assert_totals_consistent(report)


if __name__ == '__main__':
    unittest.main()
