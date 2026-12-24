# Task 24 — Sanitize dangling metadata CSV rows

**Status:** done

**Priority:** Bug; release milestone `release_1.6.0`.

**Issue:** [#361 — Input validation should sanitize metadata CSV](https://github.com/qcif/taxodactyl/issues/361)

**Close-out:** with-code

**Implementation authorization:** granted by explicit user instruction

**Scope:**

Remove dangling metadata CSV records that contain no `\w` character before
validation consumes the rows. Apply the same repair to both the P0 validator
and the input-validation web service.

Preserve rows containing any word character so partially populated rows still
receive the normal missing value or format error. Do not change coverage CSV
validation, FASTA content sanitisation, or unrelated API error handling.

**Source material:**

- Issue #361 and its acceptance examples.
- `scripts/p0_validation.py` (`main()`, `validate_inputs()`,
  `_validate_metadata`).
- `services/input_validation/api/main.py` and
  `services/input_validation/api/utils.py`.
- `modules/validate/input/main.nf`.
- `scripts/tests/test_validation.py` and `.vscode/launch.json`.
- `spec/python/p0-validation.md`, `spec/services/input-validation.md`,
  `spec/tests.md`, and `spec/README.md`.
- No Spec Kit feature directory is used; this brief uses the repository's
  existing `spec/` documents and source files directly.
- `tasks/todo.md` was read; no existing item is covered by this task and no
  new out-of-scope spin-off was identified.

## Overview

P0 currently treats blank CSV records as real metadata rows. The example in
issue #361 contains two such records, so validation reports missing metadata
instead of ignoring the dangling rows. The browser validation service has an
earlier failure point: it reads headers and may create a temporary FASTA
before P0 runs, so it must apply the same sanitation before those steps.

The fix adds one clearly defined metadata-row repair, uses it in both entry
paths, and verifies that the example leaves the two valid records intact.

## Preconditions

- Work from the current branch after checking `git branch --show-current`;
  this brief was generated on `main` at the current checkout on 2026-12-22.
- Preserve the user's existing modification to `.vscode/launch.json`.
- Before running Python, run `source scripts/venv/bin/activate`.
- Do not modify `test/` nf-test snapshots, flag baselines, or Selenium
  fixtures unless later evidence shows this input change affects them and the
  user explicitly approves that scope.
- Implementation is not authorized by task planning; wait for an explicit
  implementation instruction.

## Objective

For metadata CSV input only:

1. Parse the CSV using its existing encoding-normalisation order.
2. Drop a data row when none of its fields contains a word character matched
   by Python's `\w` regular-expression class. Empty fields, whitespace-only
   fields, and comma-only rows such as `,,,,,` therefore count as dangling.
3. Keep a row if any field contains a `\w` character, even if required fields
   are missing. Such rows must continue through the existing validators and
   produce their existing validation error.
4. Rewrite the input file only when rows were removed, preserving the original
   header, remaining row order, CSV quoting, and UTF-8 newline behaviour used
   by the existing auto-fixes. Log that rows were removed and identify the
   number of discarded data rows.
5. Run this repair before `_autofix_multi_locus_sample_ids`, FASTA validation,
   and metadata validation in both P0 entry paths. In the web service, run it
   before header inspection and before `create_fasta_from_csv_sequence()`.
6. The issue's example must validate successfully in both paths, with the two
   valid records preserved and no blank records in returned or staged
   metadata.

## Implementation

Follow the writing standards in `AGENTS.md`: new Python functions need
docstrings, comments are only for genuinely non-obvious logic, and avoid
unrelated cleanup.

### Phase 1 — Shared P0 repair

- In `scripts/p0_validation.py`, add a documented helper for removing
  dangling metadata rows. Keep the helper independent of FASTA validation so
  it can be called before a FASTA is created in sequence-column mode.
- Call the helper from both `main()` and `validate_inputs()` immediately after
  `_autofix_metadata_encoding()` and before other metadata/FASTA auto-fixes.
- Preserve the current distinction between the CLI and programmatic paths:
  this repair is safe in both paths, while the existing space and duplicate
  FASTA fixes remain programmatic-only.
- Add the issue's two valid rows and blank rows as an in-memory or temporary
  CSV test case in `scripts/tests/test_validation.py`. Assert the repaired
  CSV content and successful validation, not merely that no exception occurs.
  Include a partially populated row to prove that only rows with no `\w`
  character are removed.

### Phase 2 — Web service entry path

- In `services/input_validation/api/main.py` or a shared utility imported by
  it, invoke the same sanitation semantics after `normalise_csv_encoding()`
  and before `csv.reader` reads headers or
  `create_fasta_from_csv_sequence()` reads data.
- Prefer one shared implementation over two subtly different regular
  expressions. If the service cannot import the P0 helper cleanly, document
  the dependency boundary and keep the equivalent implementation covered by
  the manual handoff below.
- Ensure successful `/validate` responses return the repaired metadata, with
  the `sequence` column removed only by the existing
  `remove_sequence_from_csv()` behaviour.
- Do not add a new service test suite in this task: the user chose automated
  P0 assertions plus manual review of the service path.

### Phase 3 — Specification and close-out preparation

- Keep the implementation aligned with the new P0 and service requirements
  listed in `## Close-out`; do not edit those specification files during
  implementation unless the user invokes the `close-out` step.
- Review the final diff against `AGENTS.md` and this brief. Do not change
  unrelated metadata normalisation, CSV quoting, or client behaviour.

## Configuration

No new workflow parameters, environment variables, or reference data are
needed. The `\w` rule is part of metadata sanitation and must not be exposed
as a configurable threshold.

## Testing decision

Recorded 2026-12-22 by the user for issue #361:
**mixed approach — agent-owned P0 assertions and existing checks; user-owned
input-validation service review and expected-result changes.**

- **Affected automated suite:** `scripts/tests/test_validation.py`.
- **New assertions:** the implementer writes or modifies the P0 unit tests,
  including the issue example, blank/whitespace/comma-only rows, row order,
  and preservation of a partially populated row.
- **Checks:** the implementer runs the existing unit discovery command from
  `.vscode/launch.json` and the focused validation test command.
- **Service review:** the user manually checks `POST /validate` for both
  uploaded `metadata_csv` and edited `metadata_text` when applicable,
  including sequence-column mode. The user reviews any API response or
  workflow-output drift.
- **Expected results and baselines:** no automatic snapshot, flag-baseline,
  or Selenium-fixture update is authorized. The user decides whether any
  unexpected output change is intended and may approve a separate change.
- **Manual review completed:** the user exercised the uploaded `metadata_csv`
  path in sequence-column mode and supplied the successful response evidence
  in the task handoff.

## Validation

Run from the repository root after activating the required environment:

```bash
source scripts/venv/bin/activate
python -m unittest scripts.tests.test_validation -v
python -m unittest discover -s scripts/tests -p 'test*.py' -b
```

The implementer must record the commands actually run and their outcomes,
including failures or unavailable dependencies. Expected evidence includes:

- The issue CSV is repaired to exactly the two valid data rows, in original
  order.
- Empty, whitespace-only, and comma-only rows are removed.
- A row containing a word character but missing a required field is retained
  and raises the existing row-specific validation error.
- The repair is idempotent and does not alter headers or valid field values.
- The existing full unit suite remains green, or every failure is classified
  as an implementation bug, an incorrect expectation, or an environment/data
  issue.
- A final diff review confirms no application, fixture, baseline, or unrelated
  `.vscode/launch.json` edits were made outside this task's scope.

If a Nextflow file is changed despite this brief's preferred Python/service
scope, run `nextflow lint <changed-file>` and record the result. No Nextflow
lint is expected for the planned implementation.

## Test impact and manual review

### Automated paths

- `scripts/tests/test_validation.py`: add focused assertions for the new
  metadata repair. Use a temporary CSV or a narrowly scoped fixture; derive
  expected rows from the issue input and the stated `\w` rule, not by calling
  the production sanitizer to construct expectations.
- `scripts/tests/test-data/validation/`: no checked-in fixture is required
  unless the implementer finds that the existing test style needs one. If a
  fixture is added, review its complete membership and ordering and document
  its purpose.
- No current nf-test snapshot, flag baseline, Selenium report, or expected
  output is expected to change because the existing checked-in workflow
  fixtures do not contain the issue's dangling metadata rows. Treat any such
  diff as evidence to investigate, not as an automatic promotion.

### Service handoff

The user should manually exercise the service using the issue's CSV through
`services/input_validation/api/main.py`'s `POST /validate` endpoint, once with
an uploaded `metadata_csv` and, if the UI sends edited content, once with
`metadata_text`. For sequence-column mode, inspect the returned
`metadata_csv` and `query_fasta`:

- both valid input records remain in the original order;
- blank records are absent;
- the returned FASTA has only the valid sample ids;
- a partially populated row is reported as an error rather than silently
  discarded; and
- the response shape and existing error classifications are unchanged.

Record the input text, service commit, response status/body, and any output
files outside Git or in the review handoff. Separate intended removal of
blank rows from reference-data drift or unrelated API failures. Manual
acceptance is recorded separately from the automated unit suite.

## Close-out

- [x] `spec/python/p0-validation.md` P0-052: document the metadata sanitation
  rule, its position after encoding repair and before validation, the exact
  `\w` criterion, preservation of partially populated rows, and rewrite/log
  behaviour.
- [x] `spec/services/input-validation.md` SVC-009: document that both uploaded
  and edited metadata are sanitized before header inspection, sequence-column
  FASTA creation, and P0 validation, with the repaired CSV returned on
  success.
- [x] `spec/defects.md`: remove None — issue #361 is not currently listed as a
  defect row; no defect-row removal is planned.
- [x] `docs/README.md` / `README.md`: None — this is an internal validation
  repair with no new user-facing command or workflow parameter.
- [x] `tasks/changelog.md`: Metadata CSV validation now drops dangling rows
  with no word characters in both pipeline and web-service validation
  (task 24_sanitize_metadata_csv, #361).
- [x] Task status: done, brief moved to
  `tasks/completed/24_sanitize_metadata_csv.md`, removed from
  `tasks/active.md`.

Close-out is scheduled **with-code**. It must update the spec, applicable
documentation decision, changelog, and lifecycle status together after the
implementation checks pass. The manual service review must still be recorded;
automated checks alone do not mark it accepted.

## Completion criteria

- [x] The issue example succeeds through P0 and the web service, with only
  valid records retained.
- [x] The repair runs before all consumers that currently fail on dangling
  rows and uses one consistent `\w` rule.
- [x] Partially populated rows remain visible to normal validation.
- [x] Automated assertions are added or updated in
  `scripts/tests/test_validation.py` and the agreed unit checks are recorded.
- [x] User-owned service review is completed and its evidence is recorded.
- [x] No expected-output or baseline change is made without explicit review.

## Outcomes

- Added one shared `sanitize_metadata_csv()` helper in `scripts/p0_validation.py`.
  It runs after encoding repair in both P0 entry paths, removes only data rows
  with no `\w` character, rewrites only when rows are removed, and logs the
  discarded count.
- Reused the helper from the input-validation service before header inspection,
  sequence FASTA creation, and P0 validation. The service returns the repaired
  CSV through its existing response paths.
- Added P0 tests covering the issue shape, empty/whitespace/comma-only rows,
  row order, CSV quoting, idempotence, successful validation, and retention of
  a partially populated row with its normal locus error.
- Validation run from the task worktree with the repository environment at
  `/mnt/data/taxodactyl-daisy/scripts/venv` and explicit task-worktree
  `PYTHONPATH`:
  - `python -m flake8 --isolated scripts/p0_validation.py
    scripts/tests/test_validation.py services/input_validation/api/main.py
    services/input_validation/api/utils.py`: passed.
  - `python -m unittest scripts.tests.test_validation -v`: 32 passed, 1
    pre-existing environment error because `/tmp/citations.dmp` was not
    writable.
  - The two new tests alone: 2 passed.
  - `python -m unittest discover -s scripts/tests -p 'test*.py' -b`: 315 ran,
    2 pre-existing config-path failures, 1 pre-existing `/tmp` permission
    error, and 2 skipped tests.
  - `git diff --check`: passed.
- The service import smoke check was initially unavailable because `fastapi`
  was not installed in the P0 environment. The user subsequently ran the
  service in its own environment and manually checked `POST /validate` with
  the uploaded metadata CSV in sequence-column mode. It returned HTTP 200,
  `ok: true`, two metadata records in their original order, and a FASTA with
  exactly `LC438549.1` and `ON075825.1`; dangling rows were absent. The
  no-sequence-column request returned the expected 400 FASTA-required error.
- The successful service response exposed the pre-existing CSV quoting defect
  for the host value `fishing, net` (`SVC-D-001`); it was not changed because
  it is outside task 24's scope.
- Refactored the new P0 assertions to use checked-in CSV fixtures:
  `metadata_dangling_rows.csv`, `metadata_dangling_rows_expected.csv`, and
  `metadata_partial_row.csv`. The focused task tests passed after the fixture
  refactor. The full suite still has only the same environment-related two
  config failures and one `/tmp` permission error, with two skipped tests.
- [x] Every `## Close-out` item is ticked or has its stated reason recorded;
  close-out runs before the task is marked done.
- [x] Implementation authorization is separately granted by an explicit user
  instruction; planning alone does not authorize code changes.
