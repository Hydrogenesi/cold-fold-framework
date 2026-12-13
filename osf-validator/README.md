# Cold Fold Signatures OSF audit package: GitHub Actions validation add-on

This is a **reconstructed, standalone validation add-on**, not a verified copy of the previously described v0.4.0 archive. Earlier Word/Excel/PDF assets were not available in this workspace. Merge these files into the original package/repository, preserving its templates and original validator where appropriate.

## Workflow
1. Place `.github/workflows/validate-package.yml` at the repository root.
2. Place `scripts/validate_package.py` and the markdown inventory at the repository root as packaged.
3. Commit and push, open a pull request, or run **Actions > Validate Cold Fold audit package > Run workflow**.
4. Review the job outcome and download the `cold-fold-validation-report` artifact.
5. Resolve failures and rerun validation.
6. Review the actual preregistration evidence and obtain author approval separately before OSF submission.

Local command: `python scripts/validate_package.py --report validation-report.json`.

This validator checks required files and section IDs S01-S17 only.

Section-marker rules for `AUDIT_SECTIONS.md` (v0.5.7):
- A: a heading starts at column 1 as `Snn:` (for example `S09: Null models`).
- B: S01-S17 headings appear in numerical order.
- C: each section has exactly one heading.
- D: the space after the colon is optional (`S09:Null models` is valid).
- References to sections inside body text (not at column 1) are allowed and are not counted.
- A column-1 marker such as `S09 x`, `S09;` or `S09 :` is reported as malformed. It does not validate scientific correctness, approvals, or the unavailable historical templates.

## Reusable validator interface

- Run on a package directory: `python scripts/validate_package.py --root . --report validation-results/report.json`
- Verify any existing JSON report: `python scripts/validate_package.py --verify-report validation-results/report.json`
- Import from Python: `from scripts.validate_package import validate, verify_report`; call `validate(Path(...))`, then `verify_report(report)`.
- Exit status 0 means valid; 1 means validation failure. The report is written even when structural checks fail.
- JSON contract: `passed` and `failed` integer totals, `checks` array of unique `name`, `status` (`PASS`/`FAIL`), `detail` strings, and nonempty `scope`.
- Required file inventory is configurable when calling `validate(root, required_files=..., inventory=...)` programmatically.
- The script does **not** inspect Excel/PDF content; those checks require separately implemented and tested validators.

## v0.5.3 Excel and PDF checks
Install dependencies: `python -m pip install openpyxl pypdf`.
Place `Cold_Fold_OSF_Audit_Tracker.xlsx` and `Cold_Fold_OSF_Section_Audit_Template.pdf` at the package root.
Run `python scripts/validate_package.py --root . --report validation-results/report.json`.
Excel checks: readable workbook, five expected sheet names, S01-S17 text, formulas, and six status labels.
PDF checks: readable, unencrypted, pages present, extractable text, and S01-S17 text.
Missing documents cause FAIL. Formula presence does not prove correct calculation; PDF text extraction does not prove visual fidelity. The original package did not contain the Excel/PDF templates; supply the authoritative files before release.

## Schema contract tests
Install `openpyxl`, `pypdf`, and `reportlab`, then run `python -m unittest discover -s tests -v`. The tests create temporary positive and negative Excel/PDF fixtures; they do not certify the authoritative documents.

### Edge-case regression tests (v0.5.5)
Run `python -m unittest discover -s tests -v`. The suite includes `tests/test_edge_cases.py`. Some cases intentionally confirm current permissive behavior (duplicate identifiers and extra sheets), not stricter future requirements.
