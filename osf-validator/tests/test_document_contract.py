"""Positive/negative fixtures for EXCEL_PDF_SCHEMAS.md (structural checks only)."""
import sys
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook
from openpyxl.worksheet.datavalidation import DataValidation
from pypdf import PdfWriter
from reportlab.pdfgen import canvas

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate_documents import SECTIONS, SHEETS, STATUSES, validate_excel, validate_pdf


def workbook(path, *, sheets=True, ids=True, formula=True, statuses=True, dropdown=False):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Dashboard'
    if sheets:
        for name in sorted(SHEETS - {'Dashboard'}):
            wb.create_sheet(name)
    ws['A1'] = ' '.join(sorted(SECTIONS)) if ids else 'S01'
    if formula:
        ws['A2'] = '=1+1'
    if statuses:
        if dropdown:
            dv = DataValidation(type='list', formula1='"' + ','.join(sorted(STATUSES)) + '"')
            ws.add_data_validation(dv)
            dv.add('B2')
        else:
            for i, status in enumerate(sorted(STATUSES), 3):
                ws.cell(i, 1, status)
    wb.save(path)


def pdf(path, *, ids=True, text=True, encrypted=False):
    raw = path.with_name('raw.pdf')
    c = canvas.Canvas(str(raw))
    if text:
        c.drawString(40, 750, ' '.join(sorted(SECTIONS)) if ids else 'S01')
    c.showPage()
    c.save()
    if encrypted:
        writer = PdfWriter()
        writer.append(str(raw))
        writer.encrypt('password')
        with path.open('wb') as out:
            writer.write(out)
        raw.unlink()
    else:
        raw.replace(path)


def status(checks, name):
    matches = [c['status'] for c in checks if c['name'] == name]
    if not matches:
        raise AssertionError(f'Missing check record: {name}')
    return matches[-1]


class DocumentContractTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)
        self.x = self.root / 'audit.xlsx'
        self.p = self.root / 'audit.pdf'

    def test_excel_valid(self):
        workbook(self.x)
        self.assertTrue(all(c['status'] == 'PASS' for c in validate_excel(self.x)))

    def test_excel_statuses_in_dropdown(self):
        workbook(self.x, dropdown=True)
        self.assertEqual(status(validate_excel(self.x), 'Excel: status definitions'), 'PASS')

    def test_excel_missing_and_empty(self):
        self.assertEqual(status(validate_excel(self.x), 'Excel: file readable'), 'FAIL')
        self.x.touch()
        self.assertEqual(status(validate_excel(self.x), 'Excel: file readable'), 'FAIL')

    def test_excel_corrupt(self):
        self.x.write_bytes(b'not an xlsx')
        self.assertEqual(status(validate_excel(self.x), 'Excel: file readable'), 'FAIL')

    def test_excel_missing_sheet(self):
        workbook(self.x, sheets=False)
        self.assertEqual(status(validate_excel(self.x), 'Excel: expected sheets'), 'FAIL')

    def test_excel_missing_ids(self):
        workbook(self.x, ids=False)
        self.assertEqual(status(validate_excel(self.x), 'Excel: 17 section identifiers'), 'FAIL')

    def test_excel_missing_formula(self):
        workbook(self.x, formula=False)
        self.assertEqual(status(validate_excel(self.x), 'Excel: formulas present'), 'FAIL')

    def test_excel_missing_status(self):
        workbook(self.x, statuses=False)
        self.assertEqual(status(validate_excel(self.x), 'Excel: status definitions'), 'FAIL')

    def test_pdf_valid(self):
        pdf(self.p)
        self.assertTrue(all(c['status'] == 'PASS' for c in validate_pdf(self.p)))

    def test_pdf_missing_and_empty(self):
        self.assertEqual(status(validate_pdf(self.p), 'PDF: file readable'), 'FAIL')
        self.p.touch()
        self.assertEqual(status(validate_pdf(self.p), 'PDF: file readable'), 'FAIL')

    def test_pdf_corrupt(self):
        self.p.write_bytes(b'not a pdf')
        self.assertEqual(status(validate_pdf(self.p), 'PDF: file readable'), 'FAIL')

    def test_pdf_encrypted(self):
        pdf(self.p, encrypted=True)
        self.assertEqual(status(validate_pdf(self.p), 'PDF: not encrypted'), 'FAIL')

    def test_pdf_no_extractable_text(self):
        pdf(self.p, text=False)
        self.assertEqual(status(validate_pdf(self.p), 'PDF: extractable text'), 'FAIL')

    def test_pdf_missing_ids(self):
        pdf(self.p, ids=False)
        self.assertEqual(status(validate_pdf(self.p), 'PDF: 17 section identifiers'), 'FAIL')


if __name__ == '__main__':
    unittest.main()
