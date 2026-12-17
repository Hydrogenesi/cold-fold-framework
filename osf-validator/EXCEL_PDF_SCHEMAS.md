# Cold Fold Signatures OSF Audit Package
## Excel and PDF Structural Schema Contract

Status: Documented from the available v0.5.3 `scripts/validate_documents.py` implementation. This is a validator contract, not a scientific audit or evidence that the original templates pass.

## 1. Excel contract

**Filename:** `Cold_Fold_OSF_Audit_Tracker.xlsx`

### Enforced requirements

| ID | Requirement | Validation behavior |
|---|---|---|
| XLSX-01 | File exists and is nonempty | Missing or zero-length file fails. |
| XLSX-02 | Workbook is readable by `openpyxl.load_workbook(..., read_only=False, data_only=False)` | Open/read exceptions fail. |
| XLSX-03 | Required worksheets are present | `Dashboard`, `Section Audit`, `Decision Register`, `Consistency Checks`, `Instructions`; additional sheets allowed. |
| XLSX-04 | Section identifiers are present | Every token `S01` through `S17` must appear in string cell values somewhere in the workbook. |
| XLSX-05 | Formula present | At least one string-valued cell with `data_type == 'f'` anywhere in workbook. |
| XLSX-06 | Status definitions present | Every exact status string must appear either as an entire string cell value or as a comma-delimited token from a data-validation `formula1`. |

Exact status strings: `Complete`, `Incomplete`, `Missing`, `Requires Author Decision`, `Not Applicable`, `Unverified`.

### Not currently enforced

- Required column names or positions, row counts, and individual section row uniqueness.
- Formula correctness, evaluation, cached results, or dashboard accuracy.
- Whether data-validation rules cover actual status entry cells.
- Decision-register completeness, cross-sheet links, or audit evidence quality.
- Scientific validity or submission authorization.

## 2. PDF contract

**Filename:** `Cold_Fold_OSF_Section_Audit_Template.pdf`

### Enforced requirements

| ID | Requirement | Validation behavior |
|---|---|---|
| PDF-01 | File exists and is nonempty | Missing or zero-length file fails. |
| PDF-02 | PDF is parseable | `pypdf.PdfReader(path, strict=True)` must succeed. |
| PDF-03 | PDF is not encrypted | `reader.is_encrypted` must be false. |
| PDF-04 | At least one page | `len(reader.pages) > 0`. |
| PDF-05 | Extractable text | Concatenated `page.extract_text()` output must contain non-whitespace characters. |
| PDF-06 | Section identifiers present | Every token `S01` through `S17` must appear in extracted text across all pages. |

### Not currently enforced

- A fixed page count, page sequence, section ordering, or visual fidelity.
- Presence of fields for evidence, gaps, corrections, acceptance criteria, decisions, or signatures.
- Accessibility, form usability, text accuracy, or scientific validity.
- OCR support for image-only scanned pages.

## 3. Identifier matching

The current validator recognizes tokens matching `S01`–`S17` when not immediately adjacent to ASCII letters or digits. IDs can appear anywhere in the workbook or PDF and need not be unique or ordered.

## 4. Report contract

The surrounding reusable package validator uses a JSON report with `passed` and `failed` nonnegative integer totals, a nonempty `checks` array, and a nonempty `scope` string. Each check has a unique nonempty `name`, `status` of `PASS` or `FAIL`, and string `detail`. Report verification should reconcile individual statuses with totals. Structural validation is not scientific approval.

## 5. Proposed future hardening (not implemented)

1. Require exactly one audit row for each section ID in `Section Audit`.
2. Freeze explicit column headers and cell/range locations in a separately versioned workbook schema.
3. Require status dropdown rules on designated entry ranges, not just status text presence.
4. Validate dashboard formulas against approved formula expressions and calculated outputs separately.
5. Require named PDF section headings and assessment prompts, and check their order.
6. Add visual/accessibility review as a separate gate; text extraction alone is insufficient.
7. Add positive and negative fixture tests for each rule.

## 6. Source and verification notes

Derived by inspection of `work/scripts/validate_documents.py` inside `Cold_Fold_OSF_Validator_v0.5.3_Excel_PDF.zip` available in this session. Original authoritative Excel and PDF templates were not available for content verification. No claim is made that they satisfy this contract.

Library references:
- openpyxl workbook usage: https://openpyxl.readthedocs.io/en/3.0/usage.html
- openpyxl data validation: https://openpyxl.readthedocs.io/en/stable/validation.html
- pypdf PdfReader: https://pypdf.readthedocs.io/en/latest/modules/PdfReader.html
