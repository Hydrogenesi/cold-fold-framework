"""Boundary and adversarial fixtures for the documented structural contract."""
import tempfile
import unittest
from pathlib import Path
from openpyxl import Workbook
from pypdf import PdfWriter
from reportlab.pdfgen import canvas
from test_document_contract import workbook, pdf, status
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from validate_documents import validate_excel, validate_pdf, SECTIONS, STATUSES

class EdgeCases(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.xlsx = self.root / 'test.xlsx'
        self.pdf = self.root / 'test.pdf'

    def test_excel_zero_bytes(self):
        self.xlsx.touch()
        self.assertEqual(status(validate_excel(self.xlsx), 'Excel: file readable'), 'FAIL')

    def test_excel_corrupt_bytes(self):
        self.xlsx.write_bytes(b'not a zip workbook')
        self.assertEqual(status(validate_excel(self.xlsx), 'Excel: file readable'), 'FAIL')

    def test_excel_extra_sheet_allowed(self):
        workbook(self.xlsx)
        from openpyxl import load_workbook
        wb = load_workbook(self.xlsx)
        wb.create_sheet('Extra'); wb.save(self.xlsx)
        self.assertEqual(status(validate_excel(self.xlsx), 'Excel: expected sheets'), 'PASS')

    def test_excel_identifiers_embedded_in_larger_tokens_rejected(self):
        workbook(self.xlsx)
        from openpyxl import load_workbook
        wb = load_workbook(self.xlsx)
        wb.active['A1'] = ' '.join('X'+s+'Y' for s in sorted(SECTIONS))
        wb.save(self.xlsx)
        self.assertEqual(status(validate_excel(self.xlsx), 'Excel: 17 section identifiers'), 'FAIL')

    def test_excel_duplicate_ids_currently_allowed(self):
        workbook(self.xlsx)
        from openpyxl import load_workbook
        wb = load_workbook(self.xlsx)
        wb.active['C1'] = 'S01 S01'
        wb.save(self.xlsx)
        self.assertEqual(status(validate_excel(self.xlsx), 'Excel: 17 section identifiers'), 'PASS')

    def test_excel_formula_like_text_not_formula(self):
        workbook(self.xlsx, formula=False)
        from openpyxl import load_workbook
        wb = load_workbook(self.xlsx)
        wb.active['A2'] = "'=1+1"
        wb.save(self.xlsx)
        self.assertEqual(status(validate_excel(self.xlsx), 'Excel: formulas present'), 'FAIL')

    def test_excel_partial_status_does_not_count(self):
        workbook(self.xlsx, statuses=False)
        from openpyxl import load_workbook
        wb = load_workbook(self.xlsx)
        wb.active['A3'] = 'Complete review'
        wb.save(self.xlsx)
        self.assertEqual(status(validate_excel(self.xlsx), 'Excel: status definitions'), 'FAIL')

    def test_excel_dropdown_statuses_accepted(self):
        workbook(self.xlsx, statuses=True, dropdown=True)
        self.assertEqual(status(validate_excel(self.xlsx), 'Excel: status definitions'), 'PASS')

    def test_pdf_zero_bytes(self):
        self.pdf.touch()
        self.assertEqual(status(validate_pdf(self.pdf), 'PDF: file readable'), 'FAIL')

    def test_pdf_corrupt_bytes(self):
        self.pdf.write_bytes(b'not a PDF')
        self.assertEqual(status(validate_pdf(self.pdf), 'PDF: file readable'), 'FAIL')

    def test_pdf_blank_page_no_text(self):
        pdf(self.pdf, text=False)
        checks = validate_pdf(self.pdf)
        self.assertEqual(status(checks, 'PDF: pages present'), 'PASS')
        self.assertEqual(status(checks, 'PDF: extractable text'), 'FAIL')

    def test_pdf_embedded_identifiers_rejected(self):
        c = canvas.Canvas(str(self.pdf))
        c.drawString(40, 750, ' '.join('X'+s+'Y' for s in sorted(SECTIONS)))
        c.showPage(); c.save()
        self.assertEqual(status(validate_pdf(self.pdf), 'PDF: 17 section identifiers'), 'FAIL')

    def test_pdf_encrypted_short_circuit(self):
        pdf(self.pdf, encrypted=True)
        checks = validate_pdf(self.pdf)
        self.assertEqual(status(checks, 'PDF: not encrypted'), 'FAIL')
        self.assertFalse(any(c['name'] == 'PDF: extractable text' for c in checks))

    def test_pdf_no_pages(self):
        writer = PdfWriter()
        with self.pdf.open('wb') as out:
            writer.write(out)
        self.assertEqual(status(validate_pdf(self.pdf), 'PDF: pages present'), 'FAIL')

    def test_pdf_duplicate_ids_currently_allowed(self):
        c = canvas.Canvas(str(self.pdf))
        c.drawString(40, 750, ' '.join(sorted(SECTIONS)))
        c.drawString(40, 720, 'S01 S01')
        c.showPage(); c.save()
        self.assertEqual(status(validate_pdf(self.pdf), 'PDF: 17 section identifiers'), 'PASS')

if __name__ == '__main__':
    unittest.main()
