# Task 16 — Complete Selenium report-value assertions

**Status:** awaiting-close-out
**Issue:** [#380 — Add selenium tests to replace nf-test assertions](https://github.com/qcif/taxodactyl/issues/380)
**Close-out:** after-code-review
**Implementation authorization:** authorized by user via speckit-implement on 2026-12-04
**Scope:** Add Selenium assertions for values exposed by the HTML workflow reports for all 20 core samples, complementing existing Selenium and core nf-test checks. Use assertions, not snapshots. Add new-field expectations from the supplied November 23 reports. Preserve every existing Selenium assertion value, including blank values and values that differ from those reports.

## Overview

Core now checks workflow rules and file relationships, but leaves report values to Selenium. Selenium checks some of these only partially, and others not at all. Add complete checks of the report's tables, flags, source records, coverage results and tree labels. Keep the existing core checks and Selenium baselines. A failure against an old baseline remains evidence for review; it is not permission to update that baseline.

The user chose implementer-run validation and user review of drift and new expectations on 2026-12-04. Implementation authorized on 2026-12-04. Close-out happens after code review.

## Source material

- Issue #380, read through the GitHub REST API on 2026-12-04 (`gh` unavailable). Its proposed removal of core ownership logic and CI failure propagation have already been implemented; do not repeat that work.
- `spec/tests.md`: TST-005, TST-030–033, TST-035–040 and gap TST-G-011.
- `test/scenario_01/taxodactyl.workflow.nf.test.snap` and `test/scenario_01/taxodactyl.workflow.nf.test`: historical coverage inventory, not an expected-value source. The snapshot contains file hashes, not readable scientific expectations.
- `test/core/schema.yaml`, `test/core/CoreAssertions.groovy`, `test/core/taxodactyl.assertions.nf.test`, `test/core/expected/*.yaml` and `test/core/README.md`.
- `test/selenium/test_reports.py`, `test/selenium/conftest.py`, `test/selenium/lib/*.py`, `test/selenium/expected/*.yaml` and `test/selenium/README.md`.
- `.github/workflows/nf-test.yml`, `.github/workflows/build-pr.yml`, `scripts/tests/test_nf_test_workflow.py` and `.vscode/launch.json`.
- Source HTML root: `/mnt/data/tests-wf-2/tests/2026-11-23_052042/tests/a6b58f1ab761dd04d3bfb3044ca4834/output`. Individual files are in `query_*/report_<sample_id>_2026-11-23_04_32_25.html`; the flat `reports/` directory is suitable for Selenium's `--dir`.
- Takes on the `tasks/todo.md` item from task 12 / PR #368 dated 2026-12-04: extend Selenium checks for every core sample, including flags 4/5.3, source accessions, coverage taxa/states/species and tree leaves. Remove that item when creating this brief.
- Planning uses existing repository specs and source directly: no configured feature directory was found on `main`. No synthetic feature documents are needed. `.specify/memory/constitution.md` applies; `.specify/extensions.yml` is absent, so there are no pre/post hooks.

## Preconditions

- Obtain explicit implementation instruction before modifying tests or expectations.
- Check the current branch and follow the isolated-worktree process when implementing. Follow `AGENTS.md`, including its writing standards and docstrings for new Python functions.
- Before Python commands, run `source scripts/venv/bin/activate`. This environment is absent in the planning checkout; prepare the documented environment before validation and record any unavailable checks. Selenium also needs the dependencies in `test/selenium/requirements.txt` and Chrome/driver support described in `test/selenium/README.md`.
- Verify exactly one source report matches each of the 20 top-level fixtures by `sample_id`; never match query numbering to fixture numbering. Preserve `test/selenium/expected/test/*.yaml` and existing reference HTMLs.
- Record source HTML paths, SHA-256 digests and available run/reference-data metadata for new fields. Do not label the supplied historical run as using today's pinned API cache without evidence. Current core CI uses taxdump `2026-05-08`, BLAST subset `2026-07-29` and the cache version pinned in `test/core/README.md`; these are not proof of the historical run's provenance.

## Objective

Every report-visible result identified by issue #380, the historical snapshot channels and an inventory of the supplied reports has either an existing adequate assertion or a new explicit Selenium assertion, for every applicable core sample. Missing sections and valid empty results must be checked explicitly. Preserve core's rule checks, hit sequence fingerprints and map filename expectations.

## Implementation

### 1. Audit and define the browser contract

Create a sample-by-field coverage inventory in the implementation evidence. Map each snapshot family to the browser surface or an existing core rule:

| Historical files / issue area | Browser assertions to retain or add |
|---|---|
| `all_hits.json`, `query_title.txt` | Input identity and all displayed hit rows; exact full accession membership and displayed order, plus row values and per-hit details exposed by the modal. Existing first-hit checks remain. |
| `candidates.csv`, `candidates.json`, `candidates_count.txt`, `assigned_taxonomy.csv`, `taxa_of_concern_detected.csv` | Overview, candidate and TOI tables: complete rows, species/taxa, displayed counts/identities and match results. Audit existing checks before adding missing fields. |
| `1.flag`, `2.flag`, `7.flag` | Exact displayed flag codes for every sample, including explicit NA states. Existing blank or partial legacy expectations remain unchanged; use new complete fields where needed. |
| `4.flag`, `aggregated_sources.json` | Per-candidate flag 4 and complete displayed source accession groups, preserving which accession belongs to which publication/source. Include available publication metadata; retain existing source counts. |
| Coverage in issue #380 (not stored as readable values in the scenario snapshot) | Exact PMI/TOI/candidate target membership, flags 5.1/5.2/5.3, target/related/country states and messages, displayed record counts, all related and in-country species/count pairs, map presence and no-map explanation. |
| `candidates_phylogeny.nwk`, `candidates_phylogeny.fasta` | Complete displayed leaf accession/label mapping and query leaf, plus explicit no-tree outcome. Keep title/minimum-node checks. |
| `candidates_identity_boxplot.png` | Check the report's image/plot availability and alternative message where applicable; do not snapshot pixels or infer hidden scientific values from the image. |
| `all_hits.fasta`, `candidates.fasta`, other raw/intermediate files | Keep raw-file integrity and relationships in core. Do not reproduce file hashes as browser assertions. |

Audit other exposed report sections (input metadata/sequence, result explanations, error/NA messages and analysis summaries) and add missing meaningful value checks. Do not snapshot whole HTML, volatile timestamps, CSS or embedded image bytes. For data not rendered, record the visibility limit and existing core responsibility rather than inventing a browser expectation.

### 2. Add strict assertion support without changing legacy baselines

Extend `test/selenium/lib/report.py` and `test/selenium/lib/schema.py` with explicit exact scalar/collection comparison as needed. Existing `list` means substring membership, allows extra items, and parses an empty list as no expectation; `drifted()` ignores an unobserved value. These semantics cannot enforce the new contract.

- New collection fields must detect missing, additional, duplicate and changed entries. Compare ordered rows where presentation order is meaningful; for unordered collections, normalize order while retaining multiplicity. Keep species/count and source/accession associations intact.
- Distinguish an expected empty list from an absent expectation, and a legitimate absent UI section from a collector that did not run. Missing new required expectations/observations must fail with sample, component, role/taxon and field context.
- Preserve existing assertion values, types and tolerances. Do not globally tighten legacy `list` behavior to disguise a baseline migration. Add separately named complete fields for previously partial or blank checks.
- New exact fields must not inherit the existing ±10% GenBank count tolerance by accident. Keep legacy tolerance fields untouched; use explicit expectations for new displayed values and report drift.
- Ensure new structured values survive YAML parsing, serialization and `test-report.json`/review rendering. Update `test/selenium/lib/render.py` and `test/selenium/lib/templates/review.html.j2` only if needed for readable differences. Avoid introducing a separate fixture framework.

### 3. Extend existing collectors

- `test/selenium/lib/candidate.py`: extract every row in `#blastHitsModal`, not just the first. The template `scripts/src/report/templates/components/results/1a-blast-hits-modal.html` loops over all `hits`; verify the global modal is unfiltered before extraction. Exercise displayed per-hit alignment/taxonomy details as applicable. Collect complete source groups from each publication modal, including flag 4. Read the tree's `leafNames` mapping through the browser after opening the tree modal, and verify the displayed tree or its explicit absence.
- `test/selenium/lib/database_coverage.py`: enumerate every role/target row, including NA rows with no modal button. Add flag 5.3 from `dbCovCountry-*`, and full related/country chart series instead of the first plot/first bar. Read actual displayed section messages for target, related and country states; do not guess raw JSON states from ambiguous messages. Validate map loading/presence and the displayed fallback caption rather than filenames.
- `test/selenium/lib/overview.py`, `test/selenium/lib/toi.py` and `test/selenium/lib/sample_metadata.py`: add missing complete fields found by the inventory, retaining current expectations and collectors.
- `test/selenium/lib/collect.py` and `test/selenium/test_reports.py`: ensure all required new fields are collected and asserted for all 20 samples. Use stable sample/role/taxon keys and explicit waits for modals/charts, not fixed sleeps. No sample-specific exceptions that silently omit coverage.

The supplied Scenario_01 HTML visibly includes flags 1B, 2A, 7NA, 4A, 4B, 5.1A, 5.2B and 5.3A (across different subjects). This confirms visibility, not the per-subject baseline: determine the subject of each value before adding it. Relevant templates are `scripts/src/report/templates/macros/db-coverage-target-modal.html`, `scripts/src/report/templates/components/results/3-source-diversity-modal.html` and `scripts/src/report/templates/components/results/1c-distance-tree-modal.html`. Read them to understand selectors; no production report changes are planned. Complete observations are implemented in `test/selenium/lib/complete.py`, invoked before the unchanged legacy collectors, so the original extraction behavior and expectations remain intact.

### 4. Add only new expectations

Append new assertion fields to the 20 files in `test/selenium/expected/*.yaml`, using the user-designated HTML run. Review source HTML independently of the collector before accepting values; do not derive expectations with production scientific logic or copy a failing test's actual value merely to obtain a pass. Preserve all pre-existing keys and values, even blank ones. Do not regenerate whole fixtures, run bulk promotion, replace reference HTMLs or edit `test/core/expected/*.yaml`, `test/core/flags/*.flag` or scenario snapshots.

Record per-field provenance for the additions without replacing existing fixture dates/provenance. Update `test/selenium/README.md` during implementation with the new assertion semantics, historical source and additive-only procedure (this test README is outside the close-out skill's editable paths).

Dependency order: inventory → strict comparison support → collectors → new expectations → validation and review → close-out after code review. After shared schema decisions, hit/tree/source collectors and coverage collectors can be developed independently; no parallel agents are required. All 20 samples and all identified visible gaps are the minimum completion scope, not a subset of sample fixtures.

## Testing decision

Decision dated **2026-12-04**, scoped to issue #380:

- The implementer writes the additional automated Selenium assertions and runs Selenium plus relevant existing checks after implementation is authorized.
- Follow-up decision 2026-12-04: retain a failing per-hit regression check for null taxonomy and document the production defect; require explicit No data instead of the previous hit's taxonomy. Production rendering remains outside this task.
- The user reviews output drift and new-field expectations. Manual review remains pending until the user supplies evidence of acceptance.
- The implementer may add new-field values from the specified reports as part of authorized implementation. Neither drift nor a failing old assertion authorizes changing any existing baseline. Snapshot acceptance, flag-baseline replacement, core expectation promotion and Selenium reference-report replacement are outside scope.
- Existing core nf-test rule checks remain intact; implementation status and manual-validation status are reported separately.

## Validation

1. Capture existing fixture assertions before edits and compare them semantically afterward. Every original sample/component/group/row/assertion value, type and tolerance must remain unchanged; only new assertions/provenance may be added. Verify that snapshots, core expectations, flag files and reference HTMLs have no diff.
2. Run all 20 reports after activating the repository environment and installing Selenium prerequisites:

   ```bash
   source scripts/venv/bin/activate
   cd test/selenium
   pytest test_reports.py -v --dir /mnt/data/tests-wf-2/tests/2026-11-23_052042/tests/a6b58f1ab761dd04d3bfb3044ca4834/output/reports
   python testkit.py render
   ```

   Retain `test/selenium/test-report.json`, `test/selenium/review.html`, test output and the sample-by-field inventory for review. Existing assertion differences against this historical run may remain; classify and report them without changing baselines. New assertions must validate against independently reviewed source values.
3. Add focused regression tests in `test/selenium/test_assertions.py` for exact collection comparison, empty versus missing values, duplicate/extra/missing rows, wrong taxon associations and serialization. Run from `test/selenium/` with `pytest test_assertions.py -v --dir <source-reports-directory>` (the suite's conftest requires `--dir`). Use small controlled inputs; these tests verify failure behavior, not a second copy of extraction logic.
4. Demonstrate negative browser checks using disposable report copies under `/tmp`: change a non-first hit accession, one source accession, flag 4/5.3, a later chart bar and a tree leaf; remove a required section and add an unexpected target row. Each mutation must fail the appropriate new assertion and appear in the review output. Do not mutate source or reference reports.
5. Run the existing CI-gate regression test from the repository root after activation: `PYTHONPATH=scripts python -m unittest discover -s scripts/tests -p 'test_nf_test_workflow.py' -b`. `.github/workflows/nf-test.yml` already exits with pytest's status and runs core on the self-hosted runner; the existing CI step also runs the new comparison and mutation tests; its exit-status handling is preserved.
6. Run the existing `pytest test_reports.py -v --dir expected/reports/` compatibility check, preserving its artifacts separately from the source-run artifacts. Older reference HTMLs may lack new fields or differ: report those failures; do not refresh reports to hide them.
7. Core workflow validation, when a configured environment is available, uses `nf-test test test/core/taxodactyl.assertions.nf.test --ci --junitxml <run-dir>/nf-test.xml`, with `CORE_REPO_ROOT`, `CORE_ASSERTIONS_OUTPUT` and path settings prepared per `test/core/README.md`. Use the existing CI route for full workflow evidence rather than creating a new scenario. Record any unavailable run; do not claim core passed from reading its code.

Record every check actually run, failures, skipped/unavailable checks and whether each failure is an implementation defect, old expectation drift or an environment/data problem. Do not weaken assertions, broaden tolerances, skip samples or mock away browser behavior to obtain green results.

## Test impact and manual review

Expected changes are additional fields in `test/selenium/expected/*.yaml`, corresponding schema/collector/comparison support and focused assertion tests. Existing `test/selenium/expected/reports/*.html` and `test/selenium/expected/test/` remain unchanged. `test/scenario_01/taxodactyl.workflow.nf.test.snap` is audit material only; other scenario snapshots, `test/core/expected/*.yaml` and `test/core/flags/*.flag` have no planned changes. Core keeps every rule check, sequence fingerprint and map filename check.

The handoff to the user includes source report paths/digests, available historical reference-data versions (unknowns explicitly marked), an additions-only fixture diff, full sample/field coverage inventory, Selenium JSON/HTML review output and separate old/new assertion failure lists. Inspect complete lists and taxon associations, explicit empty/NA outcomes, source groups, map presence and tree labels. Distinguish intended added coverage from live-data drift and suspected regressions. All new expectations and unresolved old-baseline differences require **manual user review**; no automated pass substitutes for it.

## Close-out

- [ ] `spec/tests.md` TST-030/TST-031: document complete report-value assertions, exact collection semantics, explicit empty/missing handling and per-field provenance. TST-033: distinguish unchanged legacy count tolerances from new exact fields. TST-036: confirm the existing core/Selenium responsibility split. Remove TST-G-011 only when the coverage inventory and accepted validation evidence establish it is resolved; otherwise narrow it accurately.
- [ ] `docs/automated_testing.md` and `docs/nf-tests.md`: explain how to run the added report checks, inspect differences and add new expected fields without replacing old values. `README.md`: None — no workflow invocation or user-facing output contract change.
- [ ] `spec/defects.md`: None — TST-G-011 is tracked in `spec/tests.md`, with no corresponding defect row found. Do not remove unrelated defects such as P3-D-008.
- [ ] `tasks/changelog.md`: “Expand Selenium checks for complete report values across all core samples while preserving existing assertion baselines (#380).”
- [ ] Task status: after accepted code review and close-out, mark done and move to `tasks/completed/16_complete_selenium_report_assertions.md`; remove its entry from `tasks/active.md` if activated. Before close-out, completed code remains `awaiting-close-out` in the active index.

Close-out never commits or pushes. The user reviews, commits and pushes those edits, then adds the `closed-out` PR label.

## Completion criteria

- All 20 samples have explicit coverage of the report-visible fields in the inventory, including valid empty and unavailable outcomes; no missing extractor or absent expectation silently passes.
- New values come only from the designated reports with traceable provenance and user review; existing assertion baselines and core checks remain unchanged.
- Full-list and negative validation demonstrates detection of changes beyond the first row/bar and of missing/extra data.
- Validation outcomes and unresolved legacy drift are disclosed, and manual user acceptance is recorded separately.
- Every close-out item is ticked or has a reason; close-out takes place after code review.

## Risks and limits

- Historical source HTMLs and checked-in reference HTMLs can differ from both each other and current code. Preserve the distinction in evidence and never refresh legacy baselines to reconcile it.
- Some internal coverage states may share a visible message. Assert the visible contract and document ambiguity rather than asserting hidden JSON through Selenium. If a value is not exposed, do not modify production templates without a separate scope decision.
- Some source states may not occur in the 20 reports. Record that limit and test comparison failure behavior with controlled inputs; do not invent a source-derived baseline for an absent case.
- `scripts/venv/bin/activate` was unavailable during planning; no test execution is claimed for this planning-only change.


## Outcomes

Implementation authorized and performed on 2026-12-04 in
`.worktrees/task-16-complete-selenium-report-assertions`, branch
`task-16-complete-selenium-report-assertions`.

- Added 11 required exact fields for all 20 samples in the existing Selenium
  fixture framework. `test/selenium/lib/complete.py` collects full scientific
  tables, all hits and displayed hit details, source groups, coverage charts
  and states, map outcomes and tree labels. It restores the Inputs tab before
  the legacy collectors run. The legacy collectors remain unchanged.
- Added strict structured comparison, missing-field enforcement, typed YAML
  serialization and leaf-level drift diagnostics. The safe C YAML loader is
  used when available because the complete per-hit expectations are large.
- Appended source-derived fields and provenance to the existing 20 fixtures.
  Verified that each original file is a byte-for-byte prefix of its extended
  file; all existing values, types, tolerances and dates are preserved.
  Core expectations, flag baselines, scenario snapshots and reference HTMLs
  have no changes.
- Recorded the sample/field inventory in `test/selenium/coverage.md` and usage
  in `test/selenium/README.md`. The supplied run's parameter metadata confirms
  taxdump `2026-05-08` and BLAST `2026-07-29/subset_core_nt`; its API-cache
  version remains unknown. Parameter dumps and their potentially sensitive
  contents are not stored as assertion baselines.
- Added comparison and browser mutation tests to the existing CI pytest
  command in `.github/workflows/nf-test.yml`. Its pytest exit-status handling
  remains unchanged. This is a minimal test-selection change, not a workflow
  rewrite.
- User decision: keep the failing null-taxonomy regression. Source reports
  leave a preceding hit's taxonomy visible for some hits with null taxonomy.
  New expectations require No data for those unavailable ranks; the
  production fix is a separate `tasks/todo.md` item. Historical multi-HSP
  reports display only their last HSP; expectations cover that visible
  segment, not hidden segments.
- Prepared an ignored local virtual environment and temporary Chrome 158
  binaries under `/tmp/task16-browser`. Added optional explicit browser/driver
  paths and sandbox override to the existing driver factory; defaults remain
  unchanged.

Validation completed so far: 22 comparison tests and eight browser mutation
checks passed (30 total); both existing CI-gate tests passed; Python syntax
and `git diff --check` passed. Mutations test the injected value itself,
not just any unrelated baseline difference, and save differences plus review
HTML under `/tmp/task16-mutations-final`.

Initial full-suite attempts exposed two implementation errors: a missing
JSON-result initialization hook and failure to restore the Inputs tab before
legacy collection. Both were fixed. The full-sample smoke check then completed
without a collector error; its only failure was the preserved Fungi record
count expectation (0 versus 193873 in the source report).

Final source suite: all 20 reports completed, 7 passed and 13 failed, with
zero collector errors. Failures comprise 102 unchanged legacy-assertion
differences and 151 unavailable-taxonomy rank differences across four samples
(the user-approved regression). Every other new field matched its
independently audited source expectation. Reference compatibility: all 20 reports completed, 1 passed and 19 failed,
with zero collector errors. All original assertions passed against their
reference HTMLs; all 15129 reference differences belong to the new fields
whose expectations come from the designated November source reports. Validation uses disjoint pytest selections in isolated working
directories, with one merged result per sample. Evidence directories: `/tmp/task16-source-validation` and
`/tmp/task16-reference-validation`, each containing the merged
`test-report.json`, `review.html`, `summary.json` and per-selection logs.
The canonical `test/selenium/test-report.json` and `test/selenium/review.html`
also contain the final source-run results (ignored artifacts). Old interrupted-run evidence is explicitly
named `initial-*-error.*` and is not final validation evidence.

Full core nf-test was not run: `nf-test.config` and
`test/core/nextflow.config` retain CUSTOMISE paths and this checkout has no
`test/core/refdata` directory. Existing core checks were not changed. No
Nextflow files were edited, so Nextflow lint is not applicable. No extension
hooks are configured.

Manual user review of new expectations and output drift remains pending.
Close-out is deferred until after code review, as requested; spec, public
docs, defect index and changelog have not been closed out.

Implementation and required local validation are complete. Implementation
commit: `c683fab`. The task is awaiting close-out after code review; manual
review of new values and existing differences remains pending. The
intentionally failing taxonomy check is retained by explicit user decision,
not skipped or marked xfail. The PR close-out check will fail until the user
reviews, commits and pushes close-out changes and adds `closed-out`.

Push is pending explicit destination approval. Automatic approval review
rejected pushing this branch to `https://github.com/qcif/taxodactyl.git`
because it would export implementation and fixture data to an origin the
reviewer considered unverified. No push or PR creation has occurred.
