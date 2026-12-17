#!/usr/bin/env python3
"""Fail-closed mutation check for the production section-marker rules A-D (v0.5.7).

For each mutation, copies scripts/ and tests/ into a fresh temporary folder,
loosens the real regex in scripts/validate_package.py, runs
tests/test_strict_section_markers.py and requires:
  * the intended regression test to FAIL,
  * the valid-marker baseline test to still PASS,
  * no errors, no skips, and the expected number of tests executed.
The repository checkout is never modified. Exit code 0 only if every mutation
is detected and the unmutated baseline passes.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGET_FILE = 'scripts/validate_package.py'
EXPECTED_TESTS = 16
BASELINE_TEST = 'test_01_valid_markers_accepted'

H = "HEADING_RE = re.compile(r'^S(\\d{2}):', re.MULTILINE)"
M = "MALFORMED_RE = re.compile(r'^S\\d{2}(?!:)', re.MULTILINE)"
O = "ordered = all(a < b for a, b in zip(first_seen, first_seen[1:]))"
C = "ok = count == 1"

MUTATIONS = {
    # name: (exact production source, loosened replacement, test that must catch it)
    'permit_missing_colon': (H, "HEADING_RE = re.compile(r'^S(\\d{2})(?::|\\s)', re.MULTILINE)", 'test_02_missing_colon'),
    'permit_embedded_marker': (H, "HEADING_RE = re.compile(r'^\\w?S(\\d{2}):', re.MULTILINE)", 'test_03_embedded_marker'),
    'permit_incorrect_punctuation': (H, "HEADING_RE = re.compile(r'^S(\\d{2})[:;]', re.MULTILINE)", 'test_04_incorrect_punctuation'),
    'permit_space_before_colon': (H, "HEADING_RE = re.compile(r'^S(\\d{2})\\s*:', re.MULTILINE)", 'test_05_space_before_colon'),
    'ignore_malformed_markers': (M, "MALFORMED_RE = re.compile(r'(?!x)x', re.MULTILINE)", 'test_06_stray_malformed_line_rejected_alongside_valid_heading'),
    'A_drop_column_1_anchor': (H, "HEADING_RE = re.compile(r'^[ \\t]*S(\\d{2}):', re.MULTILINE)", 'test_A1_indented_heading_rejected'),
    'A_count_body_text_as_headings': (H, "HEADING_RE = re.compile(r'(?<!\\w)S(\\d{2}):', re.MULTILINE)", 'test_A3_body_text_references_permitted'),
    'B_skip_order_check': (O, "ordered = True", 'test_B1_out_of_order_rejected'),
    'C_allow_duplicates': (C, "ok = count >= 1", 'test_C1_duplicate_heading_rejected'),
    'D_require_space_after_colon': (H, "HEADING_RE = re.compile(r'^S(\\d{2}): ', re.MULTILINE)", 'test_D1_no_space_after_colon_accepted'),
}

RUNNER = r'''
import json, sys, unittest, io
sys.path.insert(0, "tests")
suite = unittest.defaultTestLoader.loadTestsFromName("test_strict_section_markers")
res = unittest.TextTestRunner(stream=io.StringIO(), verbosity=0).run(suite)
print(json.dumps({
    "discovered": suite.countTestCases(),
    "executed": res.testsRun,
    "failures": [t.id().rsplit(".", 1)[-1] for t, _ in res.failures],
    "errors": [t.id().rsplit(".", 1)[-1] for t, _ in res.errors],
    "skipped": len(res.skipped),
}))
'''


def make_workspace(dest: Path) -> None:
    shutil.copytree(ROOT / 'scripts', dest / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copytree(ROOT / 'tests', dest / 'tests', ignore=shutil.ignore_patterns('__pycache__'))


def run_tests(workspace: Path) -> dict:
    env = dict(os.environ, PYTHONDONTWRITEBYTECODE='1')
    proc = subprocess.run([sys.executable, '-c', RUNNER], cwd=workspace, env=env,
                          capture_output=True, text=True, timeout=300)
    if proc.returncode != 0:
        raise RuntimeError(f'Test runner crashed:\n{proc.stdout}{proc.stderr}')
    report = json.loads(proc.stdout.strip().splitlines()[-1])
    if report['discovered'] != EXPECTED_TESTS or report['executed'] != EXPECTED_TESTS:
        raise RuntimeError(f'Expected {EXPECTED_TESTS} tests, got {report}')
    if report['skipped']:
        raise RuntimeError(f'Skipped tests are not allowed: {report}')
    if report['errors']:
        raise RuntimeError(f'Test errors are not evidence of detection: {report["errors"]}')
    return report


def main() -> int:
    source = (ROOT / TARGET_FILE).read_text(encoding='utf-8')
    for target in {t for t, _, _ in MUTATIONS.values()}:
        if source.count(target) != 1:
            print(f'FAIL: mutation target missing or ambiguous in {TARGET_FILE}: {target}')
            return 1
    try:
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp)
            make_workspace(ws)
            base = run_tests(ws)
            if base['failures']:
                print(f'FAIL: baseline has failing tests: {base["failures"]}')
                return 1
        print(f'PASS: baseline, {EXPECTED_TESTS} strict-marker tests executed, 0 failures')

        detected = 0
        for name, (target, loosened, expected) in MUTATIONS.items():
            mutated = source.replace(target, loosened, 1)
            if mutated == source:
                print(f'FAIL: mutation not applied: {name}')
                return 1
            compile(mutated, TARGET_FILE, 'exec')
            with tempfile.TemporaryDirectory() as tmp:
                ws = Path(tmp)
                make_workspace(ws)
                (ws / TARGET_FILE).write_text(mutated, encoding='utf-8')
                rep = run_tests(ws)
            failures = rep['failures']
            if BASELINE_TEST in failures:
                print(f'FAIL: {name} broke the valid-marker baseline, not a clean detection: {failures}')
                return 1
            if expected not in failures:
                print(f'FAIL: mutation SURVIVED: {name} (intended test {expected} passed; failures={failures})')
                return 1
            detected += 1
            print(f'DETECTED: {name} by {expected} (all failing tests: {failures})')
    except (RuntimeError, OSError, ValueError, SyntaxError) as exc:
        print(f'FAIL: {exc}')
        return 1

    if detected != len(MUTATIONS):
        print('FAIL: incomplete mutation detection')
        return 1
    if (ROOT / TARGET_FILE).read_text(encoding='utf-8') != source:
        print(f'FAIL: {TARGET_FILE} changed during mutation testing')
        return 1
    print(f'PASS: {detected}/{len(MUTATIONS)} mutations detected; {TARGET_FILE} unchanged')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
