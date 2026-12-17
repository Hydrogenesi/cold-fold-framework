"""Strict section-marker regression tests for scripts/validate_package.py (v0.5.7).

Approved rules:
  A  headings begin at column 1          B  S01-S17 in numerical order
  C  exactly one heading per section     D  space after the colon is optional
  Body-text references remain permitted; malformed markers are rejected.

Each test builds a complete synthetic package, edits the inventory, runs the
real validator CLI and asserts the exact set of FAILing checks. Tests FAIL
(never skip) if the production validator is missing.
Structural checks only; no scientific review.
"""
import json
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
S09 = 'Section S09'
ORDER = 'Inventory: section order'
MALFORMED = 'Inventory: malformed markers'


def headings(replace=None):
    """Valid inventory lines; `replace` maps a section ID to the line(s) used instead."""
    replace = replace or {}
    lines = ['# Synthetic audit inventory']
    for s in SECTION_IDS:
        sub = replace.get(s, f'{s}: synthetic section')
        lines.extend(sub if isinstance(sub, list) else [sub])
    return lines


class StrictSectionMarkerTests(unittest.TestCase):
    def setUp(self):
        for name in ('validate_package.py', 'validate_documents.py'):
            self.assertTrue((SCRIPTS / name).is_file(), f'Production validator file missing: scripts/{name}')
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / 'package'
        self.report_path = Path(tmp.name) / 'report.json'

    def run_inventory(self, lines):
        (self.root / 'scripts').mkdir(parents=True, exist_ok=True)
        for name in ('validate_package.py', 'validate_documents.py'):
            shutil.copy(SCRIPTS / name, self.root / 'scripts' / name)
        for name in REQUIRED_TEXT:
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(f'synthetic {name}\n', encoding='utf-8')
        (self.root / 'AUDIT_SECTIONS.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
        workbook(self.root / XLSX)
        pdf(self.root / PDF)
        result = subprocess.run(
            [sys.executable, str(self.root / 'scripts' / 'validate_package.py'),
             '--root', str(self.root), '--report', str(self.report_path)],
            text=True, capture_output=True, timeout=60)
        self.assertTrue(self.report_path.is_file(), f'No report written. stderr: {result.stderr}')
        report = json.loads(self.report_path.read_text(encoding='utf-8'))
        failed = {c['name'] for c in report['checks'] if c['status'] == 'FAIL'}
        return result.returncode, failed

    def assert_accepted(self, lines):
        code, failed = self.run_inventory(lines)
        self.assertEqual(failed, set(), 'Expected no failing checks')
        self.assertEqual(code, 0)

    def assert_rejected(self, lines, expected_failed):
        code, failed = self.run_inventory(lines)
        self.assertEqual(failed, expected_failed)
        self.assertNotEqual(code, 0)

    # Baseline
    def test_01_valid_markers_accepted(self):
        self.assert_accepted(headings())

    # Malformed markers (no valid S09 heading present)
    def test_02_missing_colon(self):
        self.assert_rejected(headings({'S09': 'S09 synthetic section'}), {S09, MALFORMED})

    def test_03_embedded_marker(self):
        self.assert_rejected(headings({'S09': 'XS09: synthetic section'}), {S09})

    def test_03b_embedded_marker_both_sides(self):
        self.assert_rejected(headings({'S09': 'XS09Y: synthetic section'}), {S09})

    def test_04_incorrect_punctuation(self):
        self.assert_rejected(headings({'S09': 'S09; synthetic section'}), {S09, MALFORMED})

    def test_05_space_before_colon(self):
        self.assert_rejected(headings({'S09': 'S09 : synthetic section'}), {S09, MALFORMED})

    def test_06_stray_malformed_line_rejected_alongside_valid_heading(self):
        self.assert_rejected(headings({'S09': ['S09: synthetic section', 'S09; stray marker']}), {MALFORMED})

    # Rule A: column 1
    def test_A1_indented_heading_rejected(self):
        self.assert_rejected(headings({'S09': '  S09: synthetic section'}), {S09})

    def test_A2_bulleted_heading_rejected(self):
        self.assert_rejected(headings({'S09': '- S09: synthetic section'}), {S09})

    def test_A3_body_text_references_permitted(self):
        self.assert_accepted(headings({'S09': ['S09: synthetic section',
                                               'See S09: and S10: for details; compare S01:.',
                                               '  Indented note citing S09: again.']}))

    # Rule B: numerical order
    def test_B1_out_of_order_rejected(self):
        lines = headings()
        i, j = lines.index('S09: synthetic section'), lines.index('S10: synthetic section')
        lines[i], lines[j] = lines[j], lines[i]
        self.assert_rejected(lines, {ORDER})

    def test_B2_body_text_between_headings_keeps_order(self):
        self.assert_accepted(headings({'S09': ['Body text before the heading.', 'S09: synthetic section',
                                               'Body text after the heading.']}))

    # Rule C: exactly one heading
    def test_C1_duplicate_heading_rejected(self):
        self.assert_rejected(headings({'S09': ['S09: synthetic section', 'S09: second heading']}), {S09})

    def test_C2_missing_heading_rejected(self):
        self.assert_rejected(headings({'S09': []}), {S09})

    # Rule D: optional space after colon
    def test_D1_no_space_after_colon_accepted(self):
        self.assert_accepted(headings({'S09': 'S09:synthetic section'}))

    def test_D2_colon_at_end_of_line_accepted(self):
        self.assert_accepted(headings({'S09': 'S09:'}))


if __name__ == '__main__':
    unittest.main()
