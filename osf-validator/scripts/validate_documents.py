"""Optional Excel and PDF audit-template checks; no scientific assessment."""
import re
from pathlib import Path
from openpyxl import load_workbook
from pypdf import PdfReader

SECTIONS = {f'S{i:02d}' for i in range(1, 18)}
SHEETS = {'Dashboard', 'Section Audit', 'Decision Register', 'Consistency Checks', 'Instructions'}
STATUSES = {'Complete', 'Incomplete', 'Missing', 'Requires Author Decision', 'Not Applicable', 'Unverified'}

def record(name, ok, detail=''):
    return {'name': name, 'status': 'PASS' if ok else 'FAIL', 'detail': '' if ok else detail}

def validate_excel(path: Path):
    checks = []
    if not path.is_file() or not path.stat().st_size:
        return [record('Excel: file readable', False, 'Missing or empty Excel file')]
    try:
        wb = load_workbook(path, read_only=False, data_only=False)
        checks.append(record('Excel: file readable', True))
        sheets = set(wb.sheetnames)
        checks.append(record('Excel: expected sheets', SHEETS <= sheets, f'Missing: {sorted(SHEETS-sheets)}'))
        texts = []
        formula_count = 0
        for ws in wb.worksheets:
            for row in ws.iter_rows():
                for cell in row:
                    if isinstance(cell.value, str):
                        texts.append(cell.value)
                        if cell.data_type == 'f':
                            formula_count += 1
        content = '\n'.join(texts)
        found = set(re.findall(r'(?<![A-Za-z0-9])S(?:0[1-9]|1[0-7])(?![A-Za-z0-9])', content))
        checks.append(record('Excel: 17 section identifiers', SECTIONS <= found, f'Missing: {sorted(SECTIONS-found)}'))
        checks.append(record('Excel: formulas present', formula_count > 0, 'No formula cells found'))
        status_values = set(texts)
        for ws in wb.worksheets:
            for dv in ws.data_validations.dataValidation:
                if dv.formula1:
                    status_values.update(s.strip() for s in str(dv.formula1).strip('"').split(','))
        checks.append(record('Excel: status definitions', STATUSES <= status_values, f'Missing: {sorted(STATUSES-status_values)}'))
        wb.close()
    except Exception as exc:
        checks.append(record('Excel: file readable', False, f'{type(exc).__name__}: {exc}'))
    return checks

def validate_pdf(path: Path):
    if not path.is_file() or not path.stat().st_size:
        return [record('PDF: file readable', False, 'Missing or empty PDF file')]
    checks = []
    try:
        reader = PdfReader(str(path), strict=True)
        checks.append(record('PDF: file readable', True))
        checks.append(record('PDF: not encrypted', not reader.is_encrypted, 'Encrypted PDF'))
        if reader.is_encrypted:
            return checks
        checks.append(record('PDF: pages present', len(reader.pages) > 0, 'No pages'))
        pages = [p.extract_text() or '' for p in reader.pages]
        checks.append(record('PDF: extractable text', bool(''.join(pages).strip()), 'No extractable text; OCR may be needed'))
        found = set(re.findall(r'(?<![A-Za-z0-9])S(?:0[1-9]|1[0-7])(?![A-Za-z0-9])', '\n'.join(pages)))
        checks.append(record('PDF: 17 section identifiers', SECTIONS <= found, f'Missing: {sorted(SECTIONS-found)}'))
    except Exception as exc:
        checks.append(record('PDF: file readable', False, f'{type(exc).__name__}: {exc}'))
    return checks
