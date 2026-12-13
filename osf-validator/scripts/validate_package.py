#!/usr/bin/env python3
"""Reusable structural package validation and report verification (not scientific review)."""
import argparse
import json
import re
from pathlib import Path

DEFAULT_FILES = ('README.md', 'CHANGELOG.md', 'RELEASE_CHECKLIST.md',
                 'AUDIT_SECTIONS.md', '.github/workflows/validate-package.yml',
                 'scripts/validate_package.py')
SCOPE = 'Structural, Excel and PDF content checks only; scientific review and author approval not assessed'
from validate_documents import validate_excel, validate_pdf

# Approved marker rules (v0.5.7):
#   A  a heading starts at column 1: 'Snn:'
#   B  S01-S17 headings appear in numerical order (first occurrences)
#   C  each section has exactly one heading
#   D  the space after the colon is optional ('S09:x' and 'S09: x' both valid)
#   Body-text references (not at column 1) are permitted and never counted.
#   A column-1 'Snn' not followed directly by ':' is a malformed marker.
HEADING_RE = re.compile(r'^S(\d{2}):', re.MULTILINE)
MALFORMED_RE = re.compile(r'^S\d{2}(?!:)', re.MULTILINE)


def check_section_markers(content: str) -> list:
    """Return per-section, order and malformed-marker checks for the inventory text."""
    checks = []
    headings = [int(m.group(1)) for m in HEADING_RE.finditer(content)]
    for n in range(1, 18):
        section = f'S{n:02d}'
        count = headings.count(n)
        ok = count == 1
        detail = '' if ok else ('Section not found' if count == 0 else f'Duplicate heading ({count} found)')
        checks.append({'name': f'Section {section}', 'status': 'PASS' if ok else 'FAIL', 'detail': detail})
    first_seen = []
    for h in headings:
        if 1 <= h <= 17 and h not in first_seen:
            first_seen.append(h)
    ordered = all(a < b for a, b in zip(first_seen, first_seen[1:]))
    checks.append({'name': 'Inventory: section order', 'status': 'PASS' if ordered else 'FAIL',
                   'detail': '' if ordered else 'Headings out of order: ' + ' '.join(f'S{h:02d}' for h in first_seen)})
    bad = [f'line {content.count(chr(10), 0, m.start()) + 1}' for m in MALFORMED_RE.finditer(content)]
    checks.append({'name': 'Inventory: malformed markers', 'status': 'FAIL' if bad else 'PASS',
                   'detail': ('Malformed marker at ' + ', '.join(bad)) if bad else ''})
    return checks


def validate(root: Path, required_files=DEFAULT_FILES, inventory='AUDIT_SECTIONS.md') -> dict:
    """Return a structured report without writing files or exiting."""
    root = Path(root).resolve()
    checks = []
    for name in required_files:
        path = root / name
        safe = path.resolve().is_relative_to(root)
        ok = safe and path.is_file() and path.stat().st_size > 0
        checks.append({'name': f'Required file: {name}', 'status': 'PASS' if ok else 'FAIL', 'detail': '' if ok else 'Missing, empty or outside root'})
    path = root / inventory
    content = path.read_text(encoding='utf-8') if path.is_file() and path.resolve().is_relative_to(root) else ''
    checks.extend(check_section_markers(content))
    checks.extend(validate_excel(root / 'Cold_Fold_OSF_Audit_Tracker.xlsx'))
    checks.extend(validate_pdf(root / 'Cold_Fold_OSF_Section_Audit_Template.pdf'))
    return {'passed': sum(c['status'] == 'PASS' for c in checks),
            'failed': sum(c['status'] == 'FAIL' for c in checks),
            'checks': checks, 'scope': SCOPE}


def verify_report(report: dict) -> None:
    """Raise ValueError if records, totals or statuses are invalid."""
    if not isinstance(report, dict):
        raise ValueError('Report must be an object')
    checks = report.get('checks')
    if not isinstance(checks, list) or not checks:
        raise ValueError('checks must be a nonempty list')
    if not isinstance(report.get('scope'), str) or not report['scope'].strip():
        raise ValueError('scope must be nonempty text')
    names = set()
    counts = {'PASS': 0, 'FAIL': 0}
    for i, item in enumerate(checks, 1):
        if not isinstance(item, dict):
            raise ValueError(f'Check {i} must be an object')
        name, status, detail = item.get('name'), item.get('status'), item.get('detail')
        if not isinstance(name, str) or not name.strip() or name in names:
            raise ValueError(f'Check {i}: missing or duplicate name')
        names.add(name)
        if not isinstance(status, str) or status not in counts:
            raise ValueError(f'{name}: invalid status')
        if not isinstance(detail, str):
            raise ValueError(f'{name}: invalid detail')
        counts[status] += 1
    for key, status in [('passed', 'PASS'), ('failed', 'FAIL')]:
        if type(report.get(key)) is not int or report[key] != counts[status]:
            raise ValueError(f'{key} does not match individual records')
    if counts['FAIL'] or not counts['PASS']:
        raise ValueError('Validation has failed checks or no passing checks')


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parent.parent)
    parser.add_argument('--report', type=Path, default=Path('validation-report.json'))
    parser.add_argument('--verify-report', type=Path, help='Verify an existing report instead of scanning files')
    args = parser.parse_args(argv)
    try:
        if args.verify_report:
            report = json.loads(args.verify_report.read_text(encoding='utf-8'))
            verify_report(report)
        else:
            report = validate(args.root)
            args.report.parent.mkdir(parents=True, exist_ok=True)
            args.report.write_text(json.dumps(report, indent=2) + '\n', encoding='utf-8')
            verify_report(report)
        print(f"PASS: {report['passed']} passed, {report['failed']} failed")
        return 0
    except (OSError, ValueError) as exc:
        print(f'FAIL: {exc}')
        return 1


if __name__ == '__main__':
    raise SystemExit(main())
