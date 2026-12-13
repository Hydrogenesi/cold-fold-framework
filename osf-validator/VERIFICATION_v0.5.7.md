# Cold Fold OSF Validator v0.5.7 — Acceptance Record

Date: 2026-12-13
Environment: cloud workspace copy (Linux, Python 3.13.18, openpyxl 3.1.5, pypdf 6.17.0, reportlab 5.0.1).
Not run on the GitHub repository or in GitHub Actions. CI on GitHub uses Python 3.12 and has not been run for v0.5.7.

Overall decision: **PASS in the workspace. NOT VERIFIED in GitHub CI.**

## A. Repository inspection
| Check | Result | Evidence |
|---|---|---|
| Actual files inspected | Done | v0.5.5 folder + v0.5.6 tests from the user's Downloads |
| Production behaviour documented | Done | v0.5.6 rule was `(?<!\w)Snn:` anywhere in the file; no line, order or duplicate checks |
| Existing tests and CI reviewed | Done | `unittest discover -s tests` already runs in `.github/workflows/validate-package.yml` |

## B. Approved marker rules → implementation
| Rule | Implementation in `scripts/validate_package.py` |
|---|---|
| A: column 1 | `HEADING_RE = ^S(\d{2}):` with MULTILINE |
| B: numerical order | first occurrences of S01-S17 must be strictly increasing → `Inventory: section order` |
| C: exactly one heading | `Section Snn` PASS only when count == 1 |
| Body-text references permitted | only column-1 `Snn:` counts as a heading |
| D: space after colon optional | regex ends at `:`; `S09:x` and `S09:` accepted |
| Malformed markers rejected | column-1 `Snn` not followed by `:` → `Inventory: malformed markers` FAIL |

## C. Regression testing
| Check | Result |
|---|---|
| Tests use production validator | Yes. Every strict-marker test runs `scripts/validate_package.py` through its CLI |
| Positive and negative test per rule | A: A1, A2 / A3 · B: B1 / B2 · C: C1, C2 / baseline · D: baseline / D1, D2 · Malformed: 02, 04, 05, 06 · Embedded: 03, 03b |
| Full suite | `python -m unittest discover -s tests -v` → **66 run, 0 failures, 0 errors, 0 skipped, exit 0** |
| Existing tests | 50 earlier tests still pass; one assertion intentionally updated (duplicate S01 now FAILs under rule C) |

## D. Mutation testing
`python scripts/run_section_mutations.py` → **exit 0, 10/10 mutations detected**

| Mutation | Caught by |
|---|---|
| permit_missing_colon | test_02_missing_colon |
| permit_embedded_marker | test_03_embedded_marker |
| permit_incorrect_punctuation | test_04_incorrect_punctuation |
| permit_space_before_colon | test_05_space_before_colon |
| ignore_malformed_markers | test_06_stray_malformed_line_rejected_alongside_valid_heading |
| A_drop_column_1_anchor | test_A1_indented_heading_rejected |
| A_count_body_text_as_headings | test_A3_body_text_references_permitted |
| B_skip_order_check | test_B1_out_of_order_rejected |
| C_allow_duplicates | test_C1_duplicate_heading_rejected |
| D_require_space_after_colon | test_D1_no_space_after_colon_accepted |

Safeguards verified by deliberately breaking things (each gave exit 1):
- a strict-marker test marked as skipped → "Skipped tests are not allowed"
- a weakened duplicate test → run failed
- a mutation target edited in the validator → "mutation target missing or ambiguous"
- `scripts/validate_package.py` checked unchanged after the run (hash and in-script comparison)

## E. CI verification
| Check | Result |
|---|---|
| Python syntax | `py_compile` on all 8 .py files: OK |
| Required tests execute | 66/66 |
| Mutation step | added to workflow after the unit tests; ran locally with exit 0 |
| Missing dependency causes failure | openpyxl made unimportable → unittest exit 1, mutation runner exit 1 |
| GitHub Actions run | **Not performed** |

## F. Release readiness
| Check | Result |
|---|---|
| No unintended behaviour changes | `validate_documents.py` byte-identical to v0.5.5; diff of `validate_package.py` limited to section checks; "Section not found" detail text kept |
| Real `AUDIT_SECTIONS.md` | all 17 sections, order and malformed checks PASS |
| Real package run | exit 1: only `Excel: file readable` and `PDF: file readable` fail (documents not in repo; known gap) |
| CHANGELOG | v0.5.7 entry added, marked proposed |
| Release approval | **Pending: needs a green GitHub Actions run and the two authoritative documents** |

## Open items (outside the approved rules)
- Markers numbered outside S01-S17 (for example `S18:`) are ignored, not flagged.
