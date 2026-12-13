# Changelog
## v0.5.0 (proposed)
- Added GitHub Actions CI on push, pull request, and manual dispatch.
- Added structural validator and JSON report upload.
- Reconstructed standalone add-on because previous package files were not accessible.

## v0.5.2 (proposed)
- Refactored structural validator into importable functions with `--root`, `--report`, and `--verify-report` CLI options.
- Added record-level JSON report reconciliation and CI report verification steps.
- Scientific audit and Excel/PDF checks remain outside this add-on's scope.

## 0.5.3
- Extended reusable validator with Excel and PDF structural/content checks.
- Added document-validation dependencies to GitHub Actions.
- Kept individual-record report verification and artifact upload.

## v0.5.4
- Added 14 Excel/PDF contract fixture tests and CI execution before package validation.
- Included EXCEL_PDF_SCHEMAS.md.
- Original authoritative documents remain unavailable for validation.

## v0.5.5 - Edge-case test expansion
- Added 15 edge-case tests for malformed and empty documents, boundary identifier matching, status/formula semantics, encrypted and zero-page PDFs, and explicitly documented permissive duplicate-ID behavior.
- No production validation rules changed; duplicate IDs remain allowed under the current structural contract.

## v0.5.6 - Package-validator and end-to-end inventory tests (proposed)
- Added tests/test_package_validator.py: 17 black-box CLI and JSON-report contract tests.
- Added tests/test_inventory_end_to_end.py: 4 end-to-end tests that run the real
  scripts/validate_package.py on a synthetic package: complete S01-S17 (PASS),
  missing S09 (FAIL), duplicate S01 masking missing S17 (FAIL), missing required PDF (FAIL).
- Verified in a cloud workspace copy of v0.5.5 (Python 3, openpyxl, pypdf, reportlab):
  50 tests, 0 failures, 0 skipped.
- Mutation check: a planted "S17 never checked" bug and a planted "exit 0 despite failures"
  bug were each caught. A loosened section match (S09 accepted without the trailing colon
  or word boundary) was NOT caught by any test.
- No production validation rules changed. CI already runs `unittest discover -s tests`,
  so the new tests run without workflow changes.
- Known gap: the repository still lacks Cold_Fold_OSF_Audit_Tracker.xlsx and
  Cold_Fold_OSF_Section_Audit_Template.pdf, so the CI "Validate package" step fails
  until the authoritative documents are added.

## v0.5.7 - Strict section-marker rules A-D (proposed)
- validate_package.py: section checks now follow the approved rules. A: heading at column 1
  (`Snn:`). B: S01-S17 headings in numerical order (first occurrences). C: exactly one heading
  per section. D: space after the colon optional. Body-text references are allowed and not
  counted. Column-1 markers such as `S09 x`, `S09;`, `S09 :` are reported as malformed.
- New report checks: `Inventory: section order` and `Inventory: malformed markers`.
  `Section Snn` now also FAILs on duplicates (detail: `Duplicate heading (n found)`).
- Intended behaviour changes from v0.5.6: indented, bulleted or mid-line markers no longer
  count as headings; duplicate headings and out-of-order headings now fail.
  tests/test_inventory_end_to_end.py updated accordingly (duplicate S01 now FAILs).
- validate_documents.py unchanged; Excel/PDF checks unchanged.
- Added tests/test_strict_section_markers.py: 16 tests, positive and negative for each rule.
- Added scripts/run_section_mutations.py and a CI step: 10 isolated mutations of the
  production rules, each required to be caught by its intended test.
- Verified in a cloud workspace copy (not on GitHub). See VERIFICATION_v0.5.7.md.
- Not covered by the approved rules: markers numbered outside S01-S17 (for example `S18:`)
  are ignored, not flagged.
- Known gap unchanged: the repository still lacks Cold_Fold_OSF_Audit_Tracker.xlsx and
  Cold_Fold_OSF_Section_Audit_Template.pdf, so CI "Validate package" fails until they are added.
