# Task 16 — Complete Selenium report-value assertions

**Status:** active
**Issue:** [#380 — Add selenium tests to replace nf-test assertions](https://github.com/qcif/taxodactyl/issues/380)
**Close-out:** after-code-review
**Implementation authorization:** sections 7–10 authorised on 2026-12-08; sections 11 and 12 explicitly authorised on 2026-12-10 through speckit-implement.
**Scope:** Add Selenium assertions for values exposed by the HTML workflow reports for all 20 core samples, complementing existing Selenium and core nf-test checks. Use assertions, not snapshots. Add new-field expectations from the supplied November 23 reports. Preserve existing Selenium assertion values, including blanks, except the explicitly superseded related/country chart assertions in section 6. For those charts, check complete unordered species membership and up to three fixed species counts with the existing ±10% integer tolerance.

## Overview

The 2026-12-10 promotion follow-up adds section 12. Six reported differences
are new chart keys, not individual added species. Read-only inspection of the
task branch confirms each key is absent from both baseline maps. Promotion
currently refuses these keys as requiring reviewed ingest, then excludes chart
assertions from generic promotion. Add an explicit reviewed path to accept a
new chart's membership and sampled counts together. No real fixture promotion
is authorised by this planning request. Implementation authorization: explicitly granted on 2026-12-10. The agent
writes/runs tests on temporary copies; the user approves real fixture changes.

The 2026-12-10 addition requests a short Selenium result summary on the GitHub
Actions run page, appended to `$GITHUB_STEP_SUMMARY` by
`.github/workflows/nf-test.yml`, alongside the existing core assertion summary.
Section 11 defines this scope. Implementation authorization: explicitly granted
on 2026-12-10 through speckit-implement. The agent will write and run focused tests;
the user will review the summary and any unexpected drift.

The 2026-12-08 revision adds reviewed replacement of vanished chart selections,
species and column labels in differences, a 10% margin for verified live database
record counts in tables, and a CSV alongside the Selenium review HTML. Sections
7–10 define these additions and supersede earlier blanket preservation rules
only for their explicitly named comparison changes. Existing expected numeric
values remain unchanged. Testing ownership for the added scope is recorded below;
issue #380 and close-out after code review remain unchanged.

The implementation in sections 1–12 is complete in the pre-rebase task branch.
Latest local validation: 127 assertion tests and 3 workflow tests passed. The
five reported samples were promoted on temporary copies; all six new chart
pairs persisted, and repeat runs found no drift. Real-fixture acceptance,
manual review and close-out after code review remain pending. Historical
browser failures and their classifications remain in Outcomes; these local
checks do not establish a new full-suite or remote CI pass.

This brief is authoritative on the task branch. During the current paused
rebase it describes the completed branch-tip work, including commits still
waiting to be replayed. Resolving this document does not complete the rebase.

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

- Implementation of sections 1–12 has been authorised. Obtain a new instruction
  for additional scope; real fixture/reference promotion remains user-reviewed.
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
| `1.flag`, `2.flag`, `7.flag` | Exact displayed flag codes for every sample, including explicit NA states. Keep existing flag assertions, including blanks. Add only missing flags under the existing subject/section; do not add a second aggregate flag assertion. |
| `4.flag`, `aggregated_sources.json` | Per-candidate flag 4 and complete displayed source accession groups, preserving which accession belongs to which publication/source. Include available publication metadata; retain existing source counts. |
| Coverage in issue #380 (not stored as readable values in the scenario snapshot) | Exact PMI/TOI/candidate target membership, flags 5.1/5.2/5.3, target/related/country states and messages, displayed record counts, all related and in-country species membership plus fixed sampled counts (section 6), map presence and no-map explanation. |
| `candidates_phylogeny.nwk`, `candidates_phylogeny.fasta` | Complete displayed leaf accession/label mapping and query leaf, plus explicit no-tree outcome. Keep title/minimum-node checks. |
| `candidates_identity_boxplot.png` | Check the report's image/plot availability and alternative message where applicable; do not snapshot pixels or infer hidden scientific values from the image. |
| `all_hits.fasta`, `candidates.fasta`, other raw/intermediate files | Keep raw-file integrity and relationships in core. Do not reproduce file hashes as browser assertions. |

Audit other exposed report sections (input metadata/sequence, result explanations, error/NA messages and analysis summaries) and add missing meaningful value checks. Do not snapshot whole HTML, volatile timestamps, CSS or embedded image bytes. For data not rendered, record the visibility limit and existing core responsibility rather than inventing a browser expectation.

### 2. Add strict assertion support without changing legacy baselines

Extend `test/selenium/lib/report.py` and `test/selenium/lib/schema.py` with explicit exact scalar/collection comparison as needed. Existing `list` means substring membership, allows extra items, and parses an empty list as no expectation; `drifted()` ignores an unobserved value. These semantics cannot enforce the new contract.

- New collection fields must detect missing, additional, duplicate and changed entries. Coverage-chart species membership uses the order-independent contract in section 6; count checks there cover only its fixed selections. Compare ordered rows where presentation order is meaningful; for unordered collections, normalize order while retaining multiplicity. Keep species/count and source/accession associations intact.
- Distinguish an expected empty list from an absent expectation, and a legitimate absent UI section from a collector that did not run. Missing new required expectations/observations must fail with sample, component, role/taxon and field context.
- Preserve existing assertion values, types and tolerances. Do not globally tighten legacy `list` behavior to disguise a baseline migration. Add only missing checks in the existing components. Do not shadow partial or blank legacy assertions with a duplicate complete assertion; retain their existing values and semantics.
- New exact fields must not inherit the existing ±10% GenBank count tolerance by accident. Section 6 explicitly applies that tolerance to sampled related/country species counts; retain the other existing tolerances and exact fields.
- Ensure new structured values survive YAML parsing, serialization and `test-report.json`/review rendering. Update `test/selenium/lib/render.py` and `test/selenium/lib/templates/review.html.j2` only if needed for readable differences. Avoid introducing a separate fixture framework.

### 3. Extend existing collectors

- `test/selenium/lib/candidate.py`: extract every row in `#blastHitsModal`, not just the first. The template `scripts/src/report/templates/components/results/1a-blast-hits-modal.html` loops over all `hits`; verify the global modal is unfiltered before extraction. Exercise alignment/taxonomy details only for the fixed per-sample selection below (20 hits, or all when fewer exist), retaining full table membership/order checks. Collect complete source groups from each publication modal, including flag 4. Read the tree's `leafNames` mapping through the browser after opening the tree modal, and verify the displayed tree or its explicit absence.
- `test/selenium/lib/database_coverage.py`: enumerate every role/target row, including NA rows with no modal button. Add flag 5.3 from `dbCovCountry-*`, and enumerate all related/country chart species, checking their membership and fixed sampled counts as specified in section 6. Read actual displayed section messages for target, related and country states; do not guess raw JSON states from ambiguous messages. Validate map loading/presence and the displayed fallback caption rather than filenames.
- `test/selenium/lib/overview.py`, `test/selenium/lib/toi.py` and `test/selenium/lib/sample_metadata.py`: add missing complete fields found by the inventory, retaining current expectations and collectors.
- `test/selenium/lib/collect.py` and `test/selenium/test_reports.py`: ensure all required new fields are collected and asserted for all 20 samples. Use stable sample/role/taxon keys and explicit waits for modals/charts, not fixed sleeps. No sample-specific exceptions that silently omit coverage.

The supplied Scenario_01 HTML visibly includes flags 1B, 2A, 7NA, 4A, 4B, 5.1A, 5.2B and 5.3A (across different subjects). This confirms visibility, not the per-subject baseline: determine the subject of each value before adding it. Relevant templates are `scripts/src/report/templates/macros/db-coverage-target-modal.html`, `scripts/src/report/templates/components/results/3-source-diversity-modal.html` and `scripts/src/report/templates/components/results/1c-distance-tree-modal.html`. Read them to understand selectors; no production report changes are planned.

### 4. Add expectations and apply the scoped chart migration

Merge missing assertion fields into the existing sections of the 20 files in `test/selenium/expected/*.yaml`, using the user-designated HTML run. Review source HTML independently of the collector before accepting values; do not derive expectations with production scientific logic or copy a failing test's actual value merely to obtain a pass. Preserve pre-existing keys and values, even blanks, outside the explicitly superseded chart fields in section 6. Do not regenerate whole fixtures, run bulk promotion, replace reference HTMLs or edit `test/core/expected/*.yaml`, `test/core/flags/*.flag` or scenario snapshots.

Record per-field provenance for the additions without replacing existing fixture dates/provenance. Update `test/selenium/README.md` during implementation with the new assertion semantics, historical source, additive-only procedure outside section 6, and the scoped chart migration (this test README is outside the close-out skill's editable paths).

Dependency order: inventory → strict comparison support → collectors → new expectations → validation and review → close-out after code review. After shared schema decisions, hit/tree/source collectors and coverage collectors can be developed independently; no parallel agents are required. All 20 samples and all identified visible gaps are the minimum completion scope, not a subset of sample fixtures.

### 5. Consolidate the existing implementation into established sections

The earlier implementation in `.worktrees/task-16-complete-selenium-report-assertions/` added `test/selenium/lib/complete.py` and a `report_values` fixture component. This consolidation was implemented before the 2026-12-07 revision; retain its result and inspect it read-only during planning. Its contract is: do not retain `report_values` in fixtures, observed results, provenance grouping or review output. Helpers in `lib/complete.py` may remain if useful, but observations belong to the original components and their collectors.

| Current `report_values` field | Destination in `test/selenium/expected/*.yaml` |
|---|---|
| `input_sequence`, `input_metadata` | `input_sequence_modal` (add missing metadata fields here) |
| `overview` | `overview_tab` |
| `candidates` | `candidate_tab` summaries and `candidate_tab_table` rows |
| `toi` | `toi_tab` summaries and `toi_table` rows |
| `hits`, `hit_details` | `blast_modal` |
| `publications` | `publication_modal`, keyed by candidate/source |
| `coverage` | `database_coverage`, keyed by role/target and existing group |
| `tree` | `tree_modal` |
| `candidate_plot` | `candidate_tab` |

Merge by semantic subject and field, not just spelling. For example, `overview.flags` duplicates `overview_tab.conclusion_flag`, `toi_flag` and `preliminary_flag`: keep those original assertions and values, and discard the duplicate list. Apply the same rule to flags 4/5.1/5.2/5.3 and to flags embedded in aggregate messages/tables. Split aggregates into missing fields rather than retaining a second assertion over values already covered. Existing assertions in distinct original UI sections stay; remove only duplication introduced by the new portion.

Outside the explicit coverage-chart replacement in section 6, where an existing expected value differs from a new value, **the existing value wins**, including empty values, types and tolerances. Do not copy historical values over it or retain a contradictory duplicate. Move only genuinely new data from the new portion. Preserve complete membership/order checks where they add missing coverage, but avoid reasserting overlapping legacy cell values in an aggregate. Document the field-to-component mapping and each discarded conflicting duplicate in review evidence.

Validation must establish: no `report_values` component remains; every unique new check has a destination; existing assertion values/types/tolerances outside section 6 are unchanged; duplicate flags are gone; each sample has exactly the listed detail selection (20, except the two-hit sample); every available missing-rank pattern is represented. Use selected non-first hits for negative detail mutations, plus an unselected row for the full membership check. Do not weaken unrelated assertions to make the consolidation pass.

### 6. Compare coverage species by membership and sample counts by name (2026-12-07)

This section supersedes earlier requirements for ordered coverage-chart arrays,
all per-species count checks and first/max-bar assertions. It applies to every
related-species and country-species chart for every PMI, TOI and candidate
target in all 20 reports. Other report sections, including the fixed BLAST
hit selections, retain their current contracts.

**Baseline and selection.** Use only
`/mnt/data/tests-wf-2/tests/2026-11-23_052042/tests/a6b58f1ab761dd04d3bfb3044ca4834/output/reports`.
Match files by `sample_id`, and confirm source SHA-256 digests independently.
For each chart, read its displayed species/count pairs and select its first,
middle and last species once. For `n` displayed rows, use zero-based positions
`0`, `(n - 1) // 2`, and `n - 1`, deduplicated; this chooses the earlier middle
row for an even-sized chart. Use all rows for one or two species and an explicit
empty selection for zero species. Confirm the chart's displayed order rather
than assuming Plotly's raw array order equals its visual order (axis reversal
can change that). Record source position, species name, expected count and
source path/digest for each selection in the fixture provenance and coverage
inventory. Never choose new first/middle/last species from a report under test.

**Species membership.** Collect every species in each chart. Compare the
complete expected and observed name sets without regard to order, reporting
one grouped result per sample/role/target/section/chart with sorted
`missing = expected - observed` and `unexpected = observed - expected` lists.
Use the diagnostic style of `sameSet` in `test/core/CoreAssertions.groovy` as
reference, without changing core. Check duplicate species separately before
building a map or set; do not silently overwrite or deduplicate a broken chart.
Keep names exact apart from existing whitespace normalization; do not silently
merge case differences or taxonomic synonyms. Distinguish missing/uncollected
sections from valid empty charts. Never combine different target, role,
related/country or chart identities into one comparison. If a section contains
multiple charts, use stable DOM identifiers or semantic chart labels rather
than their runtime ordinal positions.

**Sampled counts.** Store expected counts keyed by the selected species names.
For each observed chart, resolve each fixed species to its row and compare
that species' count. A row added before it, a sort change, or another species
becoming the largest bar must not retarget the check. A missing selected species
fails membership and is reported as an unavailable selected count, never
replaced with another row or interpreted as zero. Check only these up-to-three
per-species counts in each chart; an unselected count change alone is outside
this sampled contract. Keep independent existing aggregate, state, percentage,
flag and map assertions, which may still detect changes to their own values.

Reuse the existing `Assertion._within_flex` integer bounds in
`test/selenium/lib/report.py`: for non-negative expected integer count `e`,
accept observed count `a` when `floor(e - 0.1*e) <= a <= ceil(e + 0.1*e)`.
This intentionally matches existing rounding: `0` accepts only `0`, `1` accepts
`0..2`, `5` accepts `4..6`, and `100` accepts `90..110`. Reject missing,
negative or malformed counts; do not apply this tolerance to names or unrelated
exact values. Set the 0.1 tolerance in code and preserve it in YAML/JSON review
serialization, as for other count fields. Report count failures by species,
with expected, observed and allowed interval; do not emit an indexed diff for
every unchanged row. Keep the existing strict review/promotion behavior able
to show count differences within tolerance without automatically accepting them.

**Implementation and migration paths.** Extend the existing Selenium framework:
`test/selenium/lib/schema.py`, `lib/report.py`, `lib/database_coverage.py`,
`lib/complete.py` and `lib/additions.py`; keep observations in
`database_coverage`. Introduce explicit membership and species-keyed sampled
count assertions rather than hiding a tolerant comparison inside an `exact`
aggregate. Adapt `test/selenium/conftest.py`, `lib/render.py` and
`lib/templates/review.html.j2` where necessary so JSON and HTML show grouped
missing/unexpected names, duplicates, and named count failures. Do not globally
change legacy list matching or exact-field comparison semantics.

Migrate only the superseded chart portions of
`test/selenium/expected/*.yaml`: `details.related.species_order`,
`details.related.counts`, `details.country.species`, and positional
`first_bar_species` / `first_bar_count` checks. Replace the chart
`min_bar_count` check where full membership now covers cardinality, so it
cannot cause duplicate count-only noise. Do not retain old exact count arrays,
first/max-bar count checks, or order-sensitive species arrays alongside their
replacements: that would defeat this explicitly requested contract. This is a
scoped user-requested expectation change, not permission to refresh unrelated
baselines. Preserve `record_count`, `species_count`, `species_total`, flags,
messages, percentages, map results, target membership and non-coverage fields.
Record every removed/replaced field and its replacement in
`test/selenium/coverage.md` and `test/selenium/consolidation.json`; update
`test/selenium/README.md` and per-field fixture provenance. Keep reference HTMLs,
core expectations, flag baselines and snapshots unchanged.

**Order and validation.** First audit chart identity/order and baseline species;
then define the typed membership/count contract, add comparison tests, adapt
collectors/rendering, migrate the scoped fixture fields, and run validation.
After the shared contract is settled, rendering and fixture audit can proceed
independently; no parallel agents or new suites are required. Full coverage of
all 20 samples and both chart sections is the minimum scope.

Extend `test/selenium/test_assertions.py` and
`test/selenium/test_report_mutations.py` with the following evidence, using the
existing commands in Validation and disposable HTML copies:

- Pure row reordering passes membership and sampled counts. Insert an unexpected
  species before a selected row: report only the new membership problem while
  still comparing the fixed selected species' counts correctly.
- Remove one species and add another: show their names once in missing and
  unexpected lists, with no cascade of positional differences. Detect duplicates
  and wrong role/target/section associations independently.
- Exercise each first/middle/last selected species in both related and country
  charts. Reorder rows before changing a selected count beyond tolerance; the
  diagnostic must still name the selected species. Check exact lower/upper
  bounds and one integer outside each, including counts 0, 1 and 5.
- Changing an unselected count alone does not fail sampled-count assertions.
  Removing a selected species does fail, as does a missing chart/observation or
  missing expectation. Verify zero-, one-, two- and three-species selection cases.
- Round-trip membership, named count expectations and 0.1 tolerance through
  YAML, JSON and review HTML; show empty missing/unexpected lists clearly.
- Run the full source and reference suites separately for all 20 samples and
  retain JSON/HTML review artifacts. Verify that the only baseline changes are
  the scoped chart migration, and all unrelated preserved drift and the known
  selected-hit taxonomy regression remain visible.

### 7. Promote accepted chart membership and reselect sampled species (2026-12-08)

Extend `test/selenium/lib/promote.py`, `lib/chart_assertions.py` and
`lib/report.py`. In the existing task worktree, `selected_counts_for_yaml`
serializes a missing selected species as `None`; accepting that value currently
leaves an invalid count baseline. Replace this promotion path with an explicit,
chart-scoped reviewed operation, not runtime reselection.

- Keep ordinary test runs fixed to the accepted species names. Missing selected
  species must still fail membership and report an unavailable count.
- When chart membership drift is accepted, offer reselection from the newly
  accepted chart's displayed first, earlier-middle and last rows, using section
  6's deduplicated positions. Show old/new membership, selections and counts
  together, including changed selections whose counts would otherwise pass.
  Use all rows for one/two species and an empty selection for a valid empty chart.
- Accept membership and its requested reselection together per chart. Declining
  reselection when the old selection is no longer valid leaves that chart's
  membership/count baseline unchanged, with a clear unresolved-drift message.
  Cancellation must not partially update that chart. Preserve unrelated charts
  and assertions. Never write null counts or treat disappearance as zero.
- Refuse reselection from missing/uncollected charts, duplicate species or
  malformed counts. A genuinely empty collected chart is different from an
  unavailable chart. Ordinary count-only promotion retains fixed selections.
- Record accepted source report path/digest, displayed positions and species in
  existing fixture provenance. Preserve backups and explain existing reference
  HTML replacement in the CLI/docs. Implementing this capability does not
  authorise promotion of checked-in fixtures or replacement of reference HTMLs.
  A noninteractive accept-all flag must not silently authorise reselection;
  require an explicit reselection choice for this operation.

### 8. Show meaningful row and column names (2026-12-08)

Extend `test/selenium/lib/complete.py`, `lib/additions.py`, `lib/report.py`,
`lib/schema.py`, `conftest.py`, `lib/render.py` and
`lib/templates/review.html.j2` as needed. Audit existing structured table
differences, starting with `overview_tab.summary_rows` and
`overview_tab.target_rows`. The former already stores species in the first
cell; the latter stores `taxon`. The current difference formatter only uses
`title`/`accession` dictionary keys as row labels.

Collect table role/title and actual column headers alongside observations,
handling heading rows with colspan separately from column names. Name each
changed cell by component, table/role, species or other row identity, and column
heading, retaining a stable raw path/index for disambiguation. Include both old
and new identities where a row changes; do not attach an old species name to a
different observed row. Use meaningful non-species labels where available and
indices as a fallback. Do not assume every first cell is a species. Preserve
membership, duplicate and order assertions; this diagnostic enhancement must
not make reordered or missing rows pass. Keep legacy fixture values intact;
metadata needed for labels must not introduce duplicate assertions. JSON,
HTML, CLI diagnostics and CSV must use the same field labels.

### 9. Apply 10% tolerance to verified table database counts (2026-12-08)

`scripts/src/report/templates/components/conclusions/pmi-table.html` and
`scripts/src/report/templates/components/conclusions/toi-table.html` confirm
that the third original cell is **DB records**, sourced from
`db_coverage.summary[role][taxon].target`. After `overview_additions` removes
the taxon and match cells, this is
`overview_tab.target_rows[table_index][row_index].cells[0]`. Cover every PMI
and TOI row, not only row zero.

Audit other collected table cells for the same live database record-count
meaning and document exact component/path/header/source mappings in
`test/selenium/coverage.md`. Apply the same tolerance to verified equivalents;
do not infer it from a numeric value or the word “count” alone. Hit counts,
identities, percentages, membership/cardinality, flags, names and unrelated
values keep their existing contracts. In particular, do not apply tolerance
to all `summary_rows` or to entire structured aggregates.

Add an explicit schema/comparator policy for these numeric leaves in
`test/selenium/lib/schema.py` and `lib/report.py`, with extraction/mapping in
`lib/additions.py` and `lib/complete.py` as needed. Use section 6's integer
floor/ceil bounds and 0.1 tolerance. Accept displayed non-negative integer
counts with documented display formatting; reject malformed/negative values.
Keep valid NA/blank markers exact and distinguish them from missing collection
and zero. Missing rows/columns still fail. Preserve expected count values;
only the comparison policy and necessary typed metadata may migrate in
`test/selenium/expected/*.yaml`. Remove any overlapping exact comparison of
the same count leaf that would defeat its tolerance, while retaining exact
checks on the other cells. Record each scoped contract change and mapping in
`test/selenium/consolidation.json`. Strict review/promotion continues to show
differences within tolerance; normal pytest uses the tolerance. Display the
allowed interval and tolerance in diagnostics.

### 10. Render and publish a CSV of Selenium differences (2026-12-08)

Extend `test/selenium/lib/render.py` and `test/selenium/testkit.py` so the
existing `render` invocation writes `review.csv` alongside `review.html` from
the same `test-report.json`, without rerunning Selenium or changing fixtures.
For a custom HTML `--out`, default the CSV to the same path with suffix `.csv`;
allow an explicit `--csv-out` override and report both output paths.

Use exactly these columns, in this order:

| Sample | Field | Type | Expected | Observed |
| --- | --- | --- | --- | --- |

Write one row per difference shown in the HTML review, in deterministic sample
and field order. `Sample` is `sample_id`; `Field` includes section/role, row
species and column labels from section 8; `Type` names the assertion type and
applicable tolerance (for example, a count with ±10%). Preserve grouped chart
membership diagnostics and named selected-count rows. Serialize structured
values deterministically as JSON in the cells, retaining null, empty and
missing distinctions. Use a standard CSV writer, UTF-8 and correct quoting
for commas, quotes and newlines. Emit a header-only CSV for a clean review.
For sample collection errors, include an explicit error row with `Type=error`
and the observed error message rather than implying that no differences means
success. Keep ordinary CSV contents aligned with the JSON/HTML failure view;
within-tolerance changes remain visible through the strict review/promotion
path, not newly classified as test failures.

Extend `.github/workflows/nf-test.yml` to upload `test/selenium/review.csv`
with `if: always()` alongside its existing HTML/JSON artifacts and copy it
to `$RUNNER_TEMP/nf-test/` wherever HTML is copied. Preserve matrix runner
selection, the existing core invocation and Selenium failure propagation.
Rendering must attempt both artifacts after assertion failures when JSON is
available; missing/malformed input must report failure rather than produce a
misleading empty success report. No new workflow/scenario is needed.

Dependency order for sections 7–10: audit semantic field/header mappings →
define selection and leaf-tolerance contracts → implement promotion and named
differences → reuse differences in CSV → publish artifacts → validate and hand
off manual review. CSV plumbing and promotion can proceed independently after
shared serialization decisions; no parallel agents are required.

### 11. Publish a short Selenium Actions summary (2026-12-10)

Extend `test/selenium/lib/render.py` and `test/selenium/testkit.py` to render
a compact Markdown summary from the current run's `test-report.json`, using
the existing per-result `sample_id` and `outcome` fields. Add a `--summary-out`
option to `render`; CI writes `test/selenium/selenium-summary.md`. Keep the
HTML/CSV review as the detailed difference view; do not duplicate all its rows
in the Actions summary or rerun Selenium to produce the summary.

- Show a `Selenium report tests` heading, the pytest exit status, and totals
  for recorded passed, failed, errored and skipped report tests. Label these
  as report-test counts, not individual assertion counts. List failed/errored
  sample IDs compactly and point readers to `review.html`, `review.csv` and
  `test-report.json` in the run artifacts. Escape Markdown-sensitive text.
- In `.github/workflows/nf-test.yml`, append this Markdown with
  `cat ... >> "$GITHUB_STEP_SUMMARY"` after the Selenium attempt, retaining
  the core summary. Publish on both success and failure under `if: always()`.
  Preserve pytest's captured exit status and the existing missing-reports
  failure. Summary or review rendering must never turn a test failure into
  success or prevent the fallback summary from being attempted.
- Missing reports, absent/malformed JSON, an empty results list or a rendering
  failure must produce an explicit unavailable/incomplete summary, never a
  zero-failure success claim. The JSON hook currently records call-phase
  results only: a nonzero pytest exit with partial or apparently passing
  results must remain visibly failed/incomplete (including setup/collection
  failures). Use the captured pytest status as authority; do not infer suite
  success from JSON totals. Remove stale generated summary/JSON before this
  run so persistent runner files cannot masquerade as current evidence.
- Copy `selenium-summary.md` into `$RUNNER_TEMP/nf-test/` for inspection on
  the self-hosted runner. Retain the HTML/JSON artifacts and section 10's CSV
  publication. No scientific expectations, fixtures or tolerance changes
  are part of section 11.

Follow `AGENTS.md` writing standards. Dependency order: agree summary fields
→ extend existing renderer/CLI → wire workflow and fallback → focused tests
→ user review. Coordinate with section 10's renderer/artifact work; there is
no need for parallel agents or a new workflow/browser scenario.

### 12. Promote newly observed chart pairs (2026-12-10)

Source: the user's six remaining `species_membership` absent/present rows
following promotion against `/mnt/data/tests-wf-2/tests/2026-11-27/reports`.
Read-only inspection used the existing task worktree. `membership_differences`
in `test/selenium/lib/chart_assertions.py` emits absent/present for a whole
chart key; species-set changes within an existing chart use missing/unexpected
lists instead. `test/selenium/lib/promote.py:promote_charts` rejects keys absent
from either expected map with “chart has no paired baseline; requires reviewed
ingest”. `promote_yaml` then skips all chart assertions in the generic loop.
This explains the reported unpromotable shape; the user's original interactive
answers and full promotion logs have not been captured or reproduced.

| Fixture under `test/selenium/expected/` | Role / target | Missing chart key |
| --- | --- | --- |
| `3_barcode_59_1906-01_AB_Apple_hammerhead_viroid_cluster_0_RC3653.yaml` | candidate / Pelamoviroid malleusmali | `related/dbcov-plot-related-candidate-65651de9f7` |
| `4_barcode_71_RID8937-1_MOL-016_cluster_14_RC424.yaml` | PMI / Tospovirus | `related/dbcov-plot-related-pmi-764f0d4b14` |
| `4_barcode_71_RID8937-1_MOL-016_cluster_14_RC424.yaml` | TOI / Tospovirus | `related/dbcov-plot-related-toi-764f0d4b14` |
| `6_barcode_83_P59_Potyviridae_cluster_0_RC205.yaml` | candidate / Potyvirus batataplumei | `related/dbcov-plot-related-candidate-265b810a14` |
| `8_barcode_86_BMP24-003_QA240001575_X_citri_cluster_0_RC199.yaml` | candidate / Xanthomonas sp. WG16 | `related/dbcov-plot-related-candidate-a387d04d65` |
| `9_barcode_90_Bljuzgavac_Grapevine_vitivirus_cluster_4_RC263.yaml` | candidate / Vitivirus etavitis | `related/dbcov-plot-related-candidate-df3b1a5788` |

Follow `AGENTS.md` writing standards. Extend the existing chart-promotion path
in `test/selenium/lib/promote.py`; reuse comparison/serialization support in
`test/selenium/lib/chart_assertions.py` and `test/selenium/lib/report.py` only
as needed. Retain `test/selenium/lib/additions.py`'s full chart observations.

1. Distinguish a new chart (key absent in both expected maps, valid paired
   observations) from a corrupt half-baseline (key present in only one map),
   missing observations and an old chart no longer observed. Do not silently
   repair half-baselines, remove old charts or treat renamed keys as equivalent.
2. For a new chart, show sample, role, target, chart key, complete membership
   and proposed first/middle/last counts. Require explicit confirmation of the
   initial count selection, even after accept-all/`--yes`, consistent with
   section 7's selection review. Select unique positions 0, floor((n-1)/2),
   n-1; fewer than three rows yield all rows. A valid empty chart may have
   explicit empty membership/count maps; missing evidence must not become empty.
3. On acceptance, add both maps together and record source path/SHA-256,
   selected species/counts/positions and chart identity in promotion provenance.
   On rejection, cancellation or invalid evidence, leave both maps unchanged.
   Preserve unrelated charts, fields, roles, tolerances and numeric baselines.
   Reject duplicate species and malformed/negative counts using existing rules.
4. Save through the existing backup/write path, then reload the YAML. Validate
   the new pair against the same collected evidence. A second promotion against
   the same evidence must not offer that pair again. Keep unresolved charts
   explicitly visible in the CLI even if other fields were successfully saved.
   Do not claim a completely reconciled fixture just because some writes occurred.
5. Reconcile the provenance consistency contract: current promotions append
   `provenance.chart_promotions`, while the existing fixture-selection test reads
   `provenance.database_coverage.chart_selection`. Define how the current
   reviewed selection is resolved without erasing original provenance; extend
   the existing check to verify current membership/count pairing and provenance,
   rather than removing the assertion or accepting stale metadata. The earlier
   Plantago mismatch is related evidence, not permission to rewrite real fixtures.
6. Update `test/selenium/README.md` with new-chart acceptance, selection prompts,
   unresolved chart messages and the re-run procedure during implementation.

Dependency order: reproduce with controlled paired maps → specify the prompt
and provenance contract → implement paired acceptance → save/reload regression
checks → validate temporary copies of the reported samples → user review.
No new suite, workflow or parallel agents are needed.

## Testing decision

**2026-12-10 section 12: agreed.** The user explicitly chose agent-written/run
regression tests and browser validation on temporary copies of the five samples.
The user reviews drift and approves real fixture/reference changes. No actual
fixture promotion, snapshot acceptance or flag-baseline replacement is
included. Implementation is explicitly authorised through speckit-implement.

**2026-12-10 section 11: agreed.** The user chose “Agent writes/runs focused
tests; I review the summary and any unexpected drift.” After implementation
is authorised, the agent extends summary-rendering checks in
`test/selenium/test_assertions.py` and workflow regression checks in
`scripts/tests/test_nf_test_workflow.py`, and runs those checks. The user owns
manual review of the displayed Actions summary and unexpected output drift.
No snapshot, flag baseline or Selenium fixture updates are authorised by this
addition; unexpected expected-result changes require user review and approval.
This decision covers section 11; sections 7–10 retain their separately recorded
agreed testing allocation. Implementation authorization: explicitly granted
on 2026-12-10 through speckit-implement.

| Scope / decision date | Agent responsibility | User responsibility / baseline limits |
| --- | --- | --- |
| Original checks and consolidation, 2026-12-04/06 | Write assertions; run focused and browser checks; add missing expectations from the designated reports. | Review new expectations and drift. Preserve legacy values outside explicitly agreed migrations. |
| Coverage charts, 2026-12-07 | Implement full membership and fixed sampled-count checks; perform the scoped chart migration against designated November reports. | Review selected species, migrated expectations and drift. No core snapshot, flag or reference-HTML promotion is implied. |
| Sections 7–10, 2026-12-08 | Write/run promotion, named-difference, tolerance, CSV, browser-mutation and CI-artifact checks. | Review drift and approve real promotions. Section 9 changes comparison policy only, preserving expected numbers. |
| Actions summary, section 11, 2026-12-10 | Write/run renderer and workflow regression tests. | Review the summary and unexpected drift; no fixture changes are part of this scope. |
| New chart pairs, section 12, 2026-12-10 | Write/run regression tests and real-browser validation on temporary copies of the five reported samples. | Approve real fixture/reference changes and review drift. Temporary test acceptance is not real-baseline approval. |

Manual acceptance remains pending until the user supplies evidence. No test
failure authorises automatic snapshot acceptance, flag-baseline replacement
or Selenium fixture/reference promotion. Existing user-made promotion commits
are preserved; this cleanup does not treat them as blanket approval of all
remaining differences.

## Validation

1. Capture existing fixture assertions before edits and compare them semantically afterward. Every original sample/component/group/row/assertion value, type and tolerance outside section 6 must remain unchanged. Audit the explicit related/country chart replacements separately against the designated source reports. Remove the superseded duplicate `report_values` component after moving its unique coverage into the established sections; compare legacy preservation against the pre-task fixtures, not against the duplicate additions. Verify that snapshots, core expectations, flag files and reference HTMLs have no diff.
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
5. Run the existing CI-gate regression test from the repository root after activation: `PYTHONPATH=scripts python -m unittest discover -s scripts/tests -p 'test_nf_test_workflow.py' -b`. `.github/workflows/nf-test.yml` already exits with pytest's status and runs core on the self-hosted runner; section 10 adds CSV retention/publication while preserving that behavior.
6. Run the existing `pytest test_reports.py -v --dir expected/reports/` compatibility check, preserving its artifacts separately from the source-run artifacts. Older reference HTMLs may lack new fields or differ: report those failures; do not refresh reports to hide them.
7. Core workflow validation, when a configured environment is available, uses `nf-test test test/core/taxodactyl.assertions.nf.test --ci --junitxml <run-dir>/nf-test.xml`, with `CORE_REPO_ROOT`, `CORE_ASSERTIONS_OUTPUT` and path settings prepared per `test/core/README.md`. Use the existing CI route for full workflow evidence rather than creating a new scenario. Record any unavailable run; do not claim core passed from reading its code.

Record every check actually run, failures, skipped/unavailable checks and whether each failure is an implementation defect, old expectation drift or an environment/data problem. Apply only sections 6 and 9's explicitly requested count contracts and 10% tolerance. Do not weaken unrelated assertions, broaden other tolerances, skip samples or mock away browser behavior to obtain green results.

### Additional validation for sections 7–10

Extend existing `test/selenium/test_assertions.py` and
`test/selenium/test_report_mutations.py`, rather than introducing a new suite.
Run them from `test/selenium/` after activation with
`pytest test_assertions.py test_report_mutations.py -v --dir <source-reports-directory>`.
Use the source directory specified above and retain source/reference run
artifacts separately, including `review.csv`. Derive controlled test
expectations independently; do not calculate expected values with the
production comparison/selection helper under test.

- Promotion: disappearing selected species, accepted/rejected/cancelled
  reselection, unchanged selections for count-only promotion, odd/even chart
  sizes, zero/one/two/three rows, duplicate species, missing charts and invalid
  counts. Use temporary fixtures/reference copies and assert no real baseline
  is touched. Verify chart-level consistency, provenance and round trips;
  no acceptance writes null counts or silently replaces selections.
- Labels: species in list rows and `taxon` dictionaries, PMI versus TOI,
  duplicate names across roles, changed row identities, non-species rows,
  colspan/missing headers, missing/extra/reordered rows and column values.
  Preserve detection while checking readable labels across JSON/HTML/CSV.
- Tolerance: every mapped DB-record cell, bounds and one integer outside,
  expected 0/1/5/100, formatted counts, NA/blank versus zero, invalid/missing
  values, and strict review of within-tolerance changes. A changed neighboring
  percentage/name still fails exactly. Verify expected numbers are unchanged.
- CSV: exact header/order, deterministic rendering, structured values,
  Unicode species, commas/quotes/newlines, missing observations, collection
  errors, header-only clean output, custom paths and malformed input. Compare
  CSV rows to the same HTML/JSON review differences; rendering changes no
  assertions or fixtures.
- Extend `scripts/tests/test_nf_test_workflow.py` stubs to emit CSV and verify
  retention/upload wiring while retaining its existing pytest failure and
  missing-report assertions. Run the command in validation step 5; inspect
  artifact conditions without launching an unrequested full workflow run.

For this revision, baseline-preservation instructions above permit only
section 9's explicit comparison-policy/metadata migration in addition to
section 6's prior chart migration. Actual drift promotion remains a separate
user-reviewed action. Report implementation status and manual acceptance
separately; unresolved drift must remain visible.

## Test impact and manual review

Section 12 validation (agent tests temporary copies; user approves real changes): extend existing tests in
`test/selenium/test_assertions.py` for new paired keys, both acceptances,
decline/cancel, accept-all requiring selection confirmation, empty and 1/2/3/
odd/even row charts, duplicate names, invalid counts, half-baselines and missing
observations. Check original chart preservation, exact independently specified
selections, current provenance, YAML save/reload and repeat-promotion idempotence.
Use temporary fixtures/reference directories; exercise `promote_yaml`'s actual
save path as well as `promote_charts`. Do not derive expected values with the
helper under test or remove existing bug-detection assertions.

After activating `scripts/venv/bin/activate`, run from `test/selenium/`:
`pytest test_assertions.py -v --dir /mnt/data/tests-wf-2/tests/2026-11-27/reports`.
Prepare disposable copies of the five exact YAML paths listed in section 12,
with their corresponding `expected/reports/<fixture-stem>.html` references.
Run the real promotion path on those copies against the November 27 source,
record each answer, reload, and compare to the same source again. Use
`pytest test_reports.py -v --dir /mnt/data/tests-wf-2/tests/2026-11-27/reports`
with a verified temporary-fixture selection mechanism; never redirect validation
writes into the checked-in fixture directory. Record source hashes and any
available run/reference-data metadata; unknown versions stay unknown.

Handoff includes before/after temporary YAML, promotion transcript, provenance,
JSON/HTML/CSV review and second-run evidence. Confirm the six reported chart
keys disappear from differences only after acceptance; unrelated differences
remain visible. The user must review proposed memberships, selected counts,
fixture/reference changes and any unexpected drift before real promotion.
No nf-test snapshots, `test/core/expected/*.yaml` or `test/core/flags/*.flag`
changes are planned. The agent runs these checks; the user owns acceptance of real expected-result
changes under the section 12 testing decision. Baseline promotion is not part
of this planning change.

Section 11 additionally extends `test/selenium/test_assertions.py` with small,
independently specified JSON examples: passing, mixed outcomes, errors/skips,
empty/missing/malformed input and Markdown-sensitive sample IDs. Extend
`scripts/tests/test_nf_test_workflow.py` to supply a temporary
`GITHUB_STEP_SUMMARY` prefilled with a core-summary sentinel; assert append
behavior, exact totals, failed IDs, fallback visibility, retained pytest exit
status, missing reports and render failures. Check nonzero pytest status with
partial/all-passing JSON and stale-file removal. Do not weaken the existing
failure-gate checks. Run the focused commands in Validation steps 3 and 5
after activating the environment; no full workflow run is required for these
focused checks. Record actual outcomes and unavailable checks.

For section 11's user handoff, retain `selenium-summary.md`, the input
`test-report.json`, captured pytest status and rendered HTML/CSV. Provide the
Actions run URL when CI evidence exists, otherwise the local Markdown preview
and an explicit pending CI review. The user compares counts and failed IDs
against JSON and pytest status, checks the core summary remains visible, and
checks the fallback on unavailable results. Reference-data versions are not
needed for synthetic summary tests; actual run evidence retains the existing
provenance requirements. No changes are expected in
`test/selenium/expected/*.yaml`, `test/selenium/expected/reports/*.html`,
`test/core/expected/*.yaml`, `test/core/flags/*.flag` or scenario snapshots
from this addition. Any unexpected drift stays pending manual user review.

Sections 7–10 additionally affect `test/selenium/test_assertions.py`,
`test/selenium/test_report_mutations.py`, `test/selenium/test_reports.py`,
`scripts/tests/test_nf_test_workflow.py` and the Selenium artifact steps in
`.github/workflows/nf-test.yml`. `test/selenium/expected/*.yaml` may need scoped
typed comparison metadata for verified table count leaves, but no changed
numeric expectations. Publication adds `test/selenium/review.csv`; existing
JSON/HTML keep their roles. Update `test/selenium/README.md` during implementation
with promotion/reselection examples, tolerance mappings and CSV invocation.
Existing source/reference paths and provenance requirements still apply.
No nf-test snapshots, core expected values or flag baselines are expected to
change; any unexpected differences require manual user review and are not
authorised updates. User handoff includes CSV/HTML/JSON, mapping inventory,
separate comparison-policy and value diffs, and proposed old/new selections
before any real promotion. Testing/review ownership follows
the accepted 2026-12-08 decision above.

Expected changes include the scoped related/country chart migration in section 6 within `test/selenium/expected/*.yaml`, corresponding schema/collector/comparison support and focused assertion tests. Existing `test/selenium/expected/reports/*.html` and `test/selenium/expected/test/` remain unchanged. `test/scenario_01/taxodactyl.workflow.nf.test.snap` is audit material only; other scenario snapshots, `test/core/expected/*.yaml` and `test/core/flags/*.flag` have no planned changes. Core keeps every rule check, sequence fingerprint and map filename check.

The handoff to the user includes source report paths/digests, available historical reference-data versions (unknowns explicitly marked), a fixture diff separating section 6's scoped replacements from preserved/additional assertions, full sample/field coverage inventory, Selenium JSON/HTML review output and separate old/new assertion failure lists. Inspect complete lists and taxon associations, explicit empty/NA outcomes, source groups, map presence and tree labels. Distinguish intended added coverage from live-data drift and suspected regressions. All new expectations and unresolved old-baseline differences require **manual user review**; no automated pass substitutes for it.

## Close-out

- [ ] `spec/tests.md` TST-031/TST-033: document explicitly reviewed new chart
  pairs, initial sampled-count confirmation, current provenance resolution and
  unresolved-chart reporting; retain exact membership and 10% count tolerance.
- [ ] `docs/automated_testing.md` and `docs/nf-tests.md`: explain how to accept a
  newly observed chart and verify it on a repeat run. `README.md`: None — no
  top-level invocation changes.
- [ ] `spec/defects.md`: None for section 12 — no matching defect ID identified;
  the promotion gap is tracked by this task and #380.
- [ ] `tasks/changelog.md`: “Allow reviewed promotion of new Selenium coverage
  charts with paired membership and sampled counts (#380).”

- [ ] `spec/tests.md` TST-040: document Selenium's appended Actions summary,
  report-test outcome counts, pytest-status authority and unavailable-result
  fallback; TST-024: add retained `selenium-summary.md` to run evidence.
- [ ] `docs/automated_testing.md` and `docs/nf-tests.md`: explain where to find
  the Selenium summary on the Actions run page and the detailed review artifacts.
- [ ] `tasks/changelog.md`: add “Show a short Selenium result summary on the
  GitHub Actions run page alongside core assertions (#380).”
- [ ] `spec/tests.md` TST-031: document reviewed chart reselection, named row/column diagnostics and CSV schema/default paths; TST-033: add explicitly mapped table DB-record leaf tolerance and strict promotion behavior; TST-040: document CSV artifact retention without changing Selenium's CI gate.
- [ ] `docs/automated_testing.md` and `docs/nf-tests.md`: explain accepting legitimate disappearance, reviewing new first/middle/last selections, reading named tolerant differences, and locating/downloading `review.csv` beside HTML. No README change is needed for these test-tool additions.
- [ ] `tasks/changelog.md`: include “Add reviewed coverage species reselection, named table differences, tolerant database record counts and a Selenium review CSV (#380)” in this task's release note.

- [ ] `spec/tests.md` TST-030/TST-031: document report-value assertions in existing components, the fixed diverse 20-hit-per-sample detail limit (all if fewer), exact collection semantics, explicit empty/missing handling and per-field provenance. TST-033: document the same rounded ±10% tolerance for species-keyed sampled related/country counts. TST-030/TST-031: document fixed baseline first/middle/last selection, full unordered species membership, duplicate detection and grouped missing/unexpected diagnostics; preserve exact semantics elsewhere. TST-036: confirm the existing core/Selenium responsibility split. Remove TST-G-011 only when the coverage inventory and accepted validation evidence establish it is resolved; otherwise narrow it accurately.
- [ ] `docs/automated_testing.md` and `docs/nf-tests.md`: explain how to run the report checks, inspect grouped missing/unexpected species and named tolerant counts, and review the scoped chart migration without replacing unrelated expected values. `README.md`: None — no workflow invocation or user-facing output contract change.
- [ ] `spec/defects.md`: None — TST-G-011 is tracked in `spec/tests.md`, with no corresponding defect row found. Do not remove unrelated defects such as P3-D-008.
- [ ] `tasks/changelog.md`: “Expand Selenium checks for complete report values across all core samples while preserving existing assertion baselines (#380).”
- [ ] Task status: after accepted code review and close-out, mark done and move to `tasks/completed/16_complete_selenium_report_assertions.md`; remove its entry from `tasks/active.md` if activated. Before close-out, completed code remains `awaiting-close-out` in the active index.

- [ ] `spec/tests.md` TST-030/TST-031: document report-value coverage in existing
  components, fixed diverse 20-hit detail selections (all when fewer), strict
  collection/empty/missing semantics, full unordered chart membership, named
  diagnostics, reviewed chart reselection and new paired-chart promotion,
  provenance resolution, and HTML/CSV schema/default paths.
- [ ] `spec/tests.md` TST-033: document fixed first/middle/last count selections,
  rounded ±10% chart and explicitly mapped table-count tolerance, and strict
  promotion review. Preserve exact comparisons elsewhere.
- [ ] `spec/tests.md` TST-036: retain core/Selenium responsibilities. Remove
  TST-G-011 only when the inventory and accepted evidence establish complete
  coverage; otherwise narrow it accurately.
- [ ] `spec/tests.md` TST-024/TST-040: document CSV and
  `selenium-summary.md` retention, appended Actions summary counts, pytest-status
  authority and unavailable-results fallback, preserving CI failure propagation.
- [ ] `docs/automated_testing.md` and `docs/nf-tests.md`: explain running checks,
  reading named differences and tolerant counts, locating HTML/CSV/JSON and the
  Actions summary, reviewing chart migrations/reselection/new pairs, and
  verifying accepted changes on repeat runs without replacing unrelated values.
  `README.md`: None — no top-level workflow invocation change.
- [ ] `spec/defects.md`: None — TST-G-011 is tracked in `spec/tests.md`; no
  matching promotion defect ID was identified. Preserve unrelated defects,
  including P3-D-008 and the selected-hit taxonomy spin-off in `tasks/todo.md`.
- [ ] `tasks/changelog.md`: “Expand Selenium report checks across all core
  samples; add stable coverage comparisons, reviewed chart promotion, named
  tolerant differences, CSV review and an Actions summary (#380).”
- [ ] Task status: after required manual acceptance, code review and close-out,
  mark done, move the brief to
  `tasks/completed/16_complete_selenium_report_assertions.md`, and remove its
  entry from the task worktree's `tasks/active.md`. Keep the current active
  status until outstanding required review is resolved; implementation success
  alone does not establish manual acceptance.

Close-out never commits or pushes. The user reviews, commits and pushes those
edits, then adds the `closed-out` PR label.

## Completion criteria

- Section 12 allows explicitly accepted new chart pairs to survive save/reload
  and pass against unchanged observations; repeat promotion is a no-op for those
  pairs. Rejected/invalid evidence remains unresolved without partial writes.
  Current selection provenance is consistent and unrelated baselines remain
  intact. Automated evidence and manual acceptance are recorded separately.

- Section 11 appends a concise Selenium summary without overwriting core
  assertions; counts and sample IDs match current evidence, missing/incomplete
  results are explicit, and existing CI failure propagation is preserved.
  Focused test evidence and the user's summary/drift review are recorded
  separately; manual acceptance remains pending until supplied.
- Sections 7–10 are implemented and validated under the recorded testing allocation: reviewed chart reselection cannot produce invalid/partial baselines; row/column labels identify changes; only verified DB-count leaves gain tolerance; render produces and CI retains the specified CSV alongside HTML.
- The 2026-12-08 testing allocation is recorded; manual drift acceptance remains separate from implementation and automated validation.

- All 20 samples have explicit coverage of the report-visible fields in the inventory, including valid empty and unavailable outcomes; no missing extractor or absent expectation silently passes.
- New values come only from the designated reports with traceable provenance and user review; only section 6's superseded chart baselines are replaced, and core checks remain unchanged.
- Every related/country chart has complete unordered species membership and up to three fixed species-keyed count checks using the existing rounded 10% tolerance. Reordering does not retarget counts; review output groups missing/unexpected names and identifies count failures by species.
- Full-hit-table membership/order, selected-hit detail checks and negative validation demonstrate detection of changes beyond the first row/bar and of missing/extra data.
- Validation outcomes and unresolved legacy drift are disclosed, and manual user acceptance is recorded separately.
- Every close-out item is ticked or has a reason; close-out takes place after code review.

## Risks and limits

- Historical source HTMLs and checked-in reference HTMLs can differ from both each other and current code. Preserve the distinction in evidence and never refresh legacy baselines to reconcile it.
- Some internal coverage states may share a visible message. Assert the visible contract and document ambiguity rather than asserting hidden JSON through Selenium. If a value is not exposed, do not modify production templates without a separate scope decision.
- Some source states may not occur in the 20 reports. Record that limit and test comparison failure behavior with controlled inputs; do not invent a source-derived baseline for an absent case.
- Validation uses the task worktree environment at `scripts/venv/bin/activate`.
  Test results are dated in Outcomes; this document-only cleanup reruns no suites.

## Selected hit details (2026-12-04 revision)

Select **20 hits per sample**, or every available hit when fewer than 20 exist. These are fixed accession/rank selections from the designated historical reports, not a fresh runtime sample. Continue checking the full hit-table membership and order for every sample; the cap applies only to opening alignment/taxonomy detail panes. Preserve the legacy first-hit assertion separately.

Selection prioritises every available missing-rank pattern, then new species, HSP counts, strand combinations and gapped/ungapped alignments, then numeric spread in identity, query coverage, alignment length, bitscore and subject length. Start with the first hit and representatives of each missing-rank pattern; fill remaining slots by maximum new categorical coverage, breaking ties by maximum minimum normalised numeric distance from selected hits, then original rank. This is a reproducible diversity heuristic, not a claim of a unique mathematical optimum. The tables give a reason and source measurements for each selection. Identity and coverage below are percentages.

`Missing ranks: none` means all eight displayed taxonomy ranks are populated. Partial missing ranks should display `No data` for those ranks. `all` means the source has no populated displayed ranks; inspect the browser outcome rather than assuming it renders successfully. The historical template indexes `TAXONOMY[accession][rank]` directly, so a null record can raise a JavaScript error. Record that as an unavailable/broken detail state with evidence; do not manufacture a populated taxonomy or silently skip the selected hit. Any production fix needs separately authorised scope.

For each selected hit, assert its accession, all displayed HSP alignments and metrics, and all eight displayed taxonomy ranks (including literal `No data` where rendered). Key by accession and verify original row rank; do not select by rank alone after sorting. The source values below justify selection; they do not replace independently reviewed fixture expectations.


### Scenario_01

Source: `query_001_Scenario_01/report_Scenario_01_2026-11-23_04_32_25.html`. SHA-256: `ce0390d99eab5f758bd2fa631c39690047c65a6e248659f7cd317d1f2e3cf9ca`.

20 selected from 500 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `OR347106` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | first-hit anchor; length 659, bitscore 1296.89, subject length 15365 |
| 5 | `OL539304` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 658 |
| 7 | `OR347078` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 15362 |
| 17 | `MK492950` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 669 |
| 34 | `MT881730` | Spodoptera exigua; none | 99.80% / 100.00% | 1 | new species; length 659, bitscore 1296.89, subject length 702 |
| 68 | `MK492966` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 675 |
| 72 | `MK493020` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 689 |
| 76 | `MK493019` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 684 |
| 82 | `MT881754` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 694 |
| 98 | `OR145095` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 663 |
| 105 | `MK493021` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 680 |
| 112 | `MN068212` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 2508 |
| 161 | `MW666000` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 1536 |
| 195 | `PP230561` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 15386 |
| 300 | `OR347176` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 15400 |
| 316 | `XM_050707708` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 3490 |
| 333 | `MT679546` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 15390 |
| 407 | `MT180097` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 713 |
| 416 | `OQ068443` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 709 |
| 466 | `MN427930` | Spodoptera frugiperda; none | 99.80% / 100.00% | 1 | numeric spread; length 659, bitscore 1296.89, subject length 15377 |

### Scenario_02

Source: `query_002_Scenario_02/report_Scenario_02_2026-11-23_04_32_25.html`. SHA-256: `22eea50784f897253e4ce5e3272ad2914384c486a424f1615910046ea62b112d`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `KF919088` | Phyllocnistinae sp. BOLD:ABZ3983; genus | 100.00% / 100.00% | 1 | first-hit anchor; length 658, bitscore 1304.82, subject length 658 |
| 7 | `KT704097` | Phyllocnistis ampelopsiella; none | 97.90% / 87.40% | 1 | additional missing-rank pattern; length 575, bitscore 1045.14, subject length 579 |
| 43 | `KT142446` | Phyllocnistis sp. BOLD-2016; none | 96.40% / 83.30% | 1 | new species; length 548, bitscore 928.191, subject length 549 |
| 44 | `KF919100` | Phyllocnistinae sp. BOLD:ABV1053; genus | 95.40% / 99.80% | 1 | new species; length 657, bitscore 1064.97, subject length 658 |
| 46 | `MG469366` | Phyllocnistinae sp. BIOUG26649-D08; genus | 95.20% / 89.40% | 1 | new species; length 588, bitscore 944.049, subject length 588 |
| 51 | `KT700339` | Phyllocnistis vitegenella; none | 94.80% / 81.60% | 1 | new species; length 537, bitscore 842.954, subject length 540 |
| 81 | `KF919102` | Phyllocnistinae sp. BOLD:AAI3014; genus | 94.40% / 99.80% | 1 | new species; length 657, bitscore 1009.46, subject length 658 |
| 82 | `KR447786` | Phyllocnistis sp. BOLD:AAI3014; none | 94.40% / 92.90% | 1 | new species; length 611, bitscore 942.067, subject length 611 |
| 110 | `MG362844` | Phyllocnistis sp. BIOUG24400-D02; none | 94.30% / 85.60% | 1 | new species; length 563, bitscore 862.776, subject length 567 |
| 133 | `MG464849` | Phyllocnistis sp. BIOUG22738-D02; none | 93.20% / 91.20% | 1 | new species; length 600, bitscore 864.759, subject length 603 |
| 134 | `MG464443` | Phyllocnistis sp. BIOUG26729-C06; none | 93.20% / 88.90% | 1 | new species; length 585, bitscore 842.954, subject length 588 |
| 242 | `MW213046` | Phyllocnistis labyrinthella; none | 92.70% / 99.80% | 1 | new species; length 657, bitscore 922.244, subject length 658 |
| 248 | `MW211910` | Phyllocnistis xenia; none | 92.70% / 98.00% | 1 | new species; length 645, bitscore 906.386, subject length 647 |
| 314 | `KT142090` | Phyllocnistis populiella; none | 92.60% / 92.10% | 1 | new species; length 606, bitscore 844.936, subject length 606 |
| 327 | `KM539667` | Phyllocnistis sp. BOLD:AAF6337; none | 92.50% / 95.30% | 1 | new species; length 627, bitscore 870.706, subject length 629 |
| 388 | `MG358368` | Phyllocnistis sp. BIOUG23799-G05; none | 92.30% / 94.20% | 1 | new species; length 620, bitscore 848.901, subject length 621 |
| 400 | `MG362489` | Phyllocnistis sp. BIOUG23799-H07; none | 92.20% / 99.10% | 1 | new species; length 652, bitscore 888.546, subject length 652 |
| 435 | `MG363961` | Phyllocnistis sp. BIOUG22383-B12; none | 92.10% / 96.70% | 1 | new species; length 636, bitscore 866.741, subject length 636 |
| 466 | `HQ955692` | Lepidoptera sp. BOLD:AAD7979; family, genus | 91.60% / 99.80% | 1 | additional missing-rank pattern; length 657, bitscore 866.741, subject length 658 |
| 481 | `NC_053760` | Phyllocnistis citrella; none | 91.50% / 100.00% | 1 | new gaps, species; length 658, bitscore 860.794, subject length 15416 |

### Scenario_03

Source: `query_003_Scenario_03/report_Scenario_03_2026-11-23_04_32_25.html`. SHA-256: `8ea9b108bbcc74898ba9965b54bf33e7d613944a85a3b80a3fa2a702b2312289`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `MW499644` | Leptidea sinapis; none | 100.00% / 100.00% | 1 | first-hit anchor; length 652, bitscore 1292.93, subject length 658 |
| 106 | `GU669777` | Erebia pandrose; none | 99.80% / 99.50% | 1 | new species; length 649, bitscore 1279.05, subject length 652 |
| 250 | `GU676968` | Lepidoptera sp. BOLD:AAA6298; family, genus | 98.50% / 100.00% | 1 | additional missing-rank pattern; length 652, bitscore 1215.62, subject length 658 |
| 260 | `EF599642` | Leptidea reali; none | 97.40% / 94.30% | 1 | new species, strand; length 615, bitscore 1092.72, subject length 640 |
| 288 | `PX875799` | Leptidea darvazensis; none | 97.20% / 86.80% | 1 | new species; length 566, bitscore 995.588, subject length 569 |
| 346 | `MZ627290` | Leptidea juvernica; none | 97.00% / 90.80% | 1 | new species; length 592, bitscore 1031.27, subject length 595 |
| 407 | `JF512719` | Leptidea lactea; none | 95.90% / 100.00% | 1 | new species; length 652, bitscore 1090.74, subject length 658 |
| 436 | `NC_022686` | Leptidea morsei; none | 94.60% / 100.00% | 1 | new species; length 652, bitscore 1015.41, subject length 15122 |
| 441 | `FJ663711` | Leptidea amurensis; none | 94.60% / 84.80% | 1 | new species; length 553, bitscore 858.812, subject length 556 |
| 445 | `HM390547` | Noctuidae sp. BOLD:AAG6136; genus | 89.10% / 99.80% | 1 | additional missing-rank pattern; length 651, bitscore 727.983, subject length 658 |
| 447 | `OQ518947` | Ticherra acte; none | 89.00% / 100.00% | 1 | new species; length 652, bitscore 722.036, subject length 667 |
| 448 | `NC_080336` | Graphium eurous; none | 89.00% / 99.80% | 1 | new species; length 651, bitscore 720.054, subject length 15222 |
| 460 | `HQ949729` | Crioa hades; none | 88.80% / 100.00% | 1 | new species; length 652, bitscore 706.178, subject length 658 |
| 462 | `KM540173` | Chionodes occlusa; none | 88.80% / 97.10% | 1 | new species; length 633, bitscore 692.302, subject length 636 |
| 480 | `OQ064103` | Lophoptera huma; none | 88.70% / 97.50% | 1 | new species; length 636, bitscore 690.32, subject length 640 |
| 483 | `OQ199890` | Lophoptera sp.; none | 88.60% / 100.00% | 1 | new species; length 652, bitscore 698.249, subject length 658 |
| 484 | `KX843668` | Echeta rhodoptera; none | 88.60% / 99.20% | 1 | new species; length 647, bitscore 696.266, subject length 658 |
| 493 | `MF102892` | Datana angusii; none | 88.50% / 99.80% | 1 | new species; length 651, bitscore 696.266, subject length 658 |
| 497 | `MW549197` | Graphium mullah; none | 88.50% / 99.80% | 1 | new species; length 651, bitscore 696.266, subject length 15240 |
| 499 | `JN271143` | Scrobipalpa vasconiella; none | 88.40% / 100.00% | 1 | new species; length 652, bitscore 690.32, subject length 658 |

### Scenario_04

Source: `query_004_Scenario_04/report_Scenario_04_2026-11-23_04_32_25.html`. SHA-256: `a407e98c6c5aeba360f0d21dba56b1f75c37499686fa3edeff721c48ca43008b`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `PV031759` | Bruchophagus muli; none | 98.50% / 100.00% | 1 | first-hit anchor; length 650, bitscore 1211.65, subject length 675 |
| 2 | `HM573979` | Neochrysocharis chlorogaster; none | 85.90% / 66.60% | 1 | new species; length 433, bitscore 375.14, subject length 701 |
| 4 | `MF905679` | Eurytomidae sp. BIOUG21119-G11; genus | 85.70% / 99.70% | 1 | additional missing-rank pattern; length 648, bitscore 549.579, subject length 652 |
| 6 | `PQ313193` | Torymidae sp.; genus | 85.50% / 92.20% | 1 | new species; length 599, bitscore 492.093, subject length 652 |
| 12 | `PV031744` | Aximopsis sp. 4 YMZ-2025a; none | 85.10% / 73.40% | 1 | new species; length 477, bitscore 383.069, subject length 487 |
| 15 | `MG483470` | Eulophidae sp. BIOUG03060-G07; genus | 85.10% / 59.70% | 1 | new gaps, species; length 388, bitscore 309.725, subject length 457 |
| 16 | `MG376356` | Pteromalidae sp. BIOUG23059-D12; genus | 84.90% / 86.00% | 1 | new species; length 559, bitscore 436.59, subject length 606 |
| 21 | `KM825924` | Eupodidae sp. BOLD:ACJ7499; genus | 84.80% / 24.80% | 1 | new species; length 161, bitscore 123.392, subject length 556 |
| 29 | `KM560460` | Hymenoptera sp. BOLD:ACC3882; family, genus | 84.50% / 99.70% | 1 | additional missing-rank pattern; length 648, bitscore 488.129, subject length 652 |
| 123 | `MF956372` | Didactyliocerus dispar; none | 84.00% / 94.60% | 1 | new species; length 615, bitscore 436.59, subject length 1380 |
| 154 | `MH928724` | Mymaridae sp. INDOBIOSYS-CCDB25313-H04; genus | 84.00% / 78.20% | 1 | new species; length 508, bitscore 365.228, subject length 554 |
| 163 | `PV944215` | unavailable; all | 83.90% / 99.70% | 1 | additional missing-rank pattern; length 648, bitscore 454.43, subject length 679 |
| 226 | `OQ302715` | Tetramesa sp. 12 CVS-2023a; none | 83.80% / 67.10% | 1 | new species; length 436, bitscore 301.796, subject length 447 |
| 337 | `KR805667` | Eulophidae sp. BOLD-2016; genus | 83.10% / 90.30% | 1 | new species; length 587, bitscore 373.158, subject length 594 |
| 426 | `NC_082111` | Blastothrix speciosa; none | 82.40% / 100.00% | 1 | new species, strand; length 650, bitscore 379.104, subject length 17160 |
| 439 | `KR792764` | Copidosoma floridanum; none | 82.40% / 81.70% | 1 | new species; length 531, bitscore 311.707, subject length 588 |
| 458 | `JQ756569` | Seres solweziensis; none | 82.10% / 96.20% | 1 | new species; length 625, bitscore 353.335, subject length 1451 |
| 480 | `MZ384697` | Tetrastichus argutus; none | 81.60% / 86.50% | 1 | new species; length 562, bitscore 291.885, subject length 590 |
| 483 | `MG337772` | Eulophidae sp. BIOUG25531-B07; genus | 81.40% / 99.70% | 1 | new species; length 648, bitscore 327.565, subject length 652 |
| 499 | `KM563236` | Mymaridae sp. BOLD:ABV2812; genus | 81.10% / 93.10% | 1 | new species; length 605, bitscore 291.885, subject length 610 |

### Scenario_05

Source: `query_005_Scenario_05/report_Scenario_05_2026-11-23_04_32_25.html`. SHA-256: `28e8945aa14c36495f5045fa5c7affadec3aeb4b90e5ef187fa38ea3cdea5b10`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `MW664762` | Aedes malayensis; none | 97.90% / 90.20% | 1 | first-hit anchor; length 618, bitscore 1122.45, subject length 618 |
| 6 | `AB738126` | Aedes riversi; none | 97.50% / 95.00% | 1 | new species; length 651, bitscore 1164.08, subject length 658 |
| 47 | `OQ908965` | Aedes scutellaris; none | 96.80% / 69.50% | 1 | new species; length 476, bitscore 825.113, subject length 681 |
| 55 | `AB738096` | Aedes daitensis; none | 96.40% / 96.10% | 1 | new species; length 658, bitscore 1114.52, subject length 658 |
| 56 | `MW664782` | Aedes polynesiensis; none | 95.00% / 90.20% | 1 | new species; length 618, bitscore 979.73, subject length 618 |
| 83 | `KX052476` | Culicidae sp. sc_05960; genus | 94.70% / 88.00% | 1 | additional missing-rank pattern; length 603, bitscore 942.067, subject length 605 |
| 113 | `KX052496` | Culicidae sp. sc_00010; genus | 94.30% / 94.20% | 1 | new species; length 645, bitscore 989.641, subject length 647 |
| 115 | `JQ235743` | Toxorhynchites amboinensis; none | 94.10% / 97.10% | 1 | new species; length 665, bitscore 1009.46, subject length 669 |
| 143 | `PV474101` | Aedes katherinensis; none | 93.20% / 89.80% | 1 | new species; length 615, bitscore 886.564, subject length 615 |
| 149 | `PX499749` | Aedes vittatus; none | 91.30% / 98.50% | 1 | new species; length 675, bitscore 870.706, subject length 675 |
| 169 | `NC_050044` | Aedes flavopictus; none | 91.10% / 100.00% | 1 | new species; length 685, bitscore 874.67, subject length 16060 |
| 176 | `KJ940591` | Aedes mcintoshi; none | 91.00% / 94.50% | 1 | new species; length 647, bitscore 823.131, subject length 1448 |
| 184 | `PQ788195` | Aedes lineatopennis; none | 90.90% / 96.40% | 1 | new species; length 660, bitscore 833.043, subject length 663 |
| 201 | `KU543671` | Phagomyia cogilli; none | 90.90% / 93.10% | 1 | new species, strand; length 638, bitscore 805.291, subject length 638 |
| 265 | `KC250445` | Aedes cretinus; none | 90.70% / 95.30% | 1 | new species; length 653, bitscore 811.238, subject length 658 |
| 481 | `PX852270` | Heizmannia lii; none | 90.20% / 99.90% | 1 | new species; length 684, bitscore 825.113, subject length 15449 |
| 482 | `MW321937` | Aedes annandalei; none | 90.10% / 98.80% | 1 | new species; length 677, bitscore 821.149, subject length 677 |
| 485 | `MZ230356` | Aedes galloisi; none | 90.10% / 96.10% | 1 | new species; length 658, bitscore 789.433, subject length 658 |
| 492 | `NC_028025` | Haemagogus janthinomys; none | 89.70% / 100.00% | 1 | new gaps, species; length 685, bitscore 795.38, subject length 15698 |
| 496 | `XR_009995791` | Aedes albopictus; none | 89.60% / 100.00% | 1 | new species; length 685, bitscore 795.38, subject length 2802 |

### barcode_57_1916-01_Grapevine_virus_E_cluster_0_RC2300

Source: `query_006_barcode_57_1916-01_Grapevine_virus_E_cluster_0_RC2300/report_barcode_57_1916-01_Grapevine_virus_E_cluster_0_RC2300_2026-11-23_04_32_25.html`. SHA-256: `282bd6cd90fd25ad995f860715c71d7e406e99ef92726236d2940e01a49ee5e5`.

20 selected from 170 hits. All hits have at least one missing rank; no fully populated example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `LC746750` | Vitivirus epsilonvitis; domain | 100.00% / 100.00% | 1 | first-hit anchor; length 195, bitscore 387.033, subject length 7546 |
| 2 | `JX570675` | Vitivirus epsilonvitis; domain | 100.00% / 100.00% | 1 | numeric spread; length 195, bitscore 387.033, subject length 992 |
| 3 | `LT860202` | Vitivirus epsilonvitis; domain | 100.00% / 73.30% | 1 | numeric spread; length 143, bitscore 283.956, subject length 269 |
| 4 | `KF588030` | Vitivirus epsilonvitis; domain | 100.00% / 19.50% | 1 | numeric spread; length 38, bitscore 75.8181, subject length 600 |
| 31 | `KF029751` | Vitivirus epsilonvitis; domain | 99.10% / 57.40% | 1 | numeric spread; length 112, bitscore 214.576, subject length 1101 |
| 41 | `AB432911` | Vitivirus epsilonvitis; domain | 99.00% / 100.00% | 1 | numeric spread; length 195, bitscore 371.175, subject length 3228 |
| 47 | `MT324251` | Vitivirus epsilonvitis; domain | 98.90% / 46.20% | 1 | numeric spread; length 90, bitscore 170.967, subject length 765 |
| 61 | `MW309646` | Vitivirus epsilonvitis; domain | 98.50% / 100.00% | 1 | numeric spread; length 195, bitscore 363.246, subject length 6446 |
| 74 | `KR062097` | Vitivirus epsilonvitis; domain | 97.90% / 100.00% | 1 | numeric spread; length 195, bitscore 355.317, subject length 676 |
| 75 | `ON236628` | Vitivirus epsilonvitis; domain | 97.50% / 62.60% | 1 | numeric spread; length 122, bitscore 218.541, subject length 294 |
| 76 | `MW309653` | Vitivirus epsilonvitis; domain | 97.40% / 100.00% | 1 | numeric spread; length 195, bitscore 347.388, subject length 7615 |
| 77 | `LT960629` | Vitivirus epsilonvitis; domain | 97.40% / 19.50% | 1 | numeric spread; length 38, bitscore 67.889, subject length 600 |
| 79 | `OP893978` | Vitivirus GVL; domain | 95.90% / 37.90% | 1 | numeric spread; length 74, bitscore 123.392, subject length 7615 |
| 81 | `MH681991` | Vitivirus GVL; domain | 95.00% / 41.00% | 1 | numeric spread; length 80, bitscore 127.357, subject length 7584 |
| 87 | `MK017719` | Vitivirus GVL; domain | 94.20% / 44.10% | 1 | numeric spread; length 86, bitscore 131.321, subject length 271 |
| 97 | `PX438521` | Vitivirus GVL; domain | 93.10% / 44.60% | 1 | numeric spread; length 87, bitscore 125.375, subject length 7636 |
| 160 | `MW309647` | Vitivirus epsilonvitis; domain | 91.90% / 44.10% | 1 | numeric spread; length 86, bitscore 115.463, subject length 6229 |
| 168 | `MT456280` | Vitivirus GVL; domain | 89.10% / 51.80% | 1 | numeric spread; length 101, bitscore 113.481, subject length 260 |
| 169 | `MW309783` | Vitivirus GVL; domain | 87.80% / 62.60% | 1 | new gaps, species; length 122, bitscore 123.392, subject length 7645 |
| 170 | `OP893977` | Vitivirus GVL; domain | 86.10% / 62.60% | 1 | numeric spread; length 122, bitscore 107.534, subject length 7546 |

### barcode_59_1906-01_AB_Apple_hammerhead_viroid_cluster_0_RC3653

Source: `query_007_barcode_59_1906-01_AB_Apple_hammerhead_viroid_cluster_0_RC3653/report_barcode_59_1906-01_AB_Apple_hammerhead_viroid_cluster_0_RC3653_2026-11-23_04_32_25.html`. SHA-256: `7dabe0a63d08ce91b9c7c958658e5a8ac07238cd98ecb9bab8a1b8a09d61ff34`.

20 selected from 173 hits. All hits have at least one missing rank; no fully populated example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `OR889801` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 96.20% / 71.40% | 1 | first-hit anchor; length 130, bitscore 218.541, subject length 434 |
| 2 | `PP915795` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 96.20% / 71.40% | 1 | new strand; length 130, bitscore 218.541, subject length 433 |
| 6 | `MG662374` | Apple hammerhead viroid-like RNA; domain, kingdom, phylum, class, order, family, genus | 95.40% / 71.40% | 1 | additional missing-rank pattern; length 130, bitscore 210.612, subject length 434 |
| 11 | `MF402931` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 95.10% / 100.00% | 1 | numeric spread; length 182, bitscore 289.902, subject length 433 |
| 26 | `OR043664` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 94.10% / 100.00% | 1 | numeric spread; length 182, bitscore 274.044, subject length 327 |
| 34 | `MW316936` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 93.10% / 71.40% | 1 | numeric spread; length 130, bitscore 186.825, subject length 364 |
| 43 | `MK188687` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 91.40% / 100.00% | 1 | numeric spread; length 182, bitscore 234.399, subject length 434 |
| 47 | `PQ683320` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 91.20% / 61.50% | 1 | numeric spread; length 112, bitscore 143.215, subject length 434 |
| 50 | `OR020603` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 90.90% / 100.00% | 1 | numeric spread; length 182, bitscore 226.47, subject length 214 |
| 83 | `ON593772` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 89.30% / 95.60% | 1 | numeric spread; length 174, bitscore 194.754, subject length 388 |
| 120 | `MW316932` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 88.60% / 94.50% | 1 | numeric spread; length 172, bitscore 182.86, subject length 220 |
| 123 | `ON593776` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 88.50% / 61.50% | 1 | numeric spread; length 112, bitscore 119.428, subject length 383 |
| 136 | `ON972813` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 88.10% / 100.00% | 1 | numeric spread; length 182, bitscore 186.825, subject length 458 |
| 145 | `ON593767` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 88.10% / 100.00% | 1 | numeric spread; length 182, bitscore 186.825, subject length 308 |
| 147 | `MH049333` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 88.10% / 90.10% | 1 | numeric spread; length 164, bitscore 167.002, subject length 406 |
| 156 | `LC899177` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 87.00% / 86.80% | 1 | numeric spread; length 158, bitscore 147.18, subject length 288 |
| 163 | `ON593774` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 86.30% / 85.70% | 1 | numeric spread; length 156, bitscore 135.286, subject length 391 |
| 169 | `ON593765` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 85.40% / 90.10% | 1 | numeric spread; length 164, bitscore 129.339, subject length 433 |
| 171 | `MG662375` | Apple hammerhead viroid-like RNA; domain, kingdom, phylum, class, order, family, genus | 84.70% / 73.60% | 1 | numeric spread; length 134, bitscore 99.6052, subject length 419 |
| 173 | `PP133247` | Pelamoviroid malleusmali; domain, kingdom, phylum, class, order | 83.80% / 97.80% | 1 | numeric spread; length 178, bitscore 117.446, subject length 437 |

### barcode_71_RID8937-1_MOL-016_cluster_14_RC424

Source: `query_008_barcode_71_RID8937-1_MOL-016_cluster_14_RC424/report_barcode_71_RID8937-1_MOL-016_cluster_14_RC424_2026-11-23_04_32_25.html`. SHA-256: `db12d232844dbd70a5a19ed4bcd6aa542f60a66d9380bb3c7c3c49f8bc18640d`.

2 selected from 2 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `XM_070154973` | Nicotiana sylvestris; none | 100.00% / 14.20% | 1 | first-hit anchor; length 38, bitscore 75.8181, subject length 1251 |
| 2 | `XM_070160998` | Nicotiana sylvestris; none | 83.60% / 59.60% | 1 | numeric spread; length 159, bitscore 109.517, subject length 1776 |

### barcode_73_rid8934-1-1_MOL-025_cluster_7_RC62

Source: `query_009_barcode_73_rid8934-1-1_MOL-025_cluster_7_RC62/report_barcode_73_rid8934-1-1_MOL-025_cluster_7_RC62_2026-11-23_04_32_25.html`. SHA-256: `369ba1970e9b82f205908bd45a467234b43bb196a525237c3ffa80a355e01c32`.

20 selected from 500 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `CP089924` | Lysobacter sp. 5GHs7-4; none | 91.40% / 46.60% | 1 | first-hit anchor; length 326, bitscore 424.696, subject length 4709885 |
| 2 | `CP072597` | Lysobacter sp. K5869; none | 90.70% / 46.10% | 1 | new species; length 322, bitscore 400.909, subject length 5968034 |
| 8 | `CP042218` | Luteimonas granuli; none | 89.70% / 41.50% | 1 | new species; length 290, bitscore 337.477, subject length 2917404 |
| 16 | `CP117873` | Lysobacter enzymogenes; none | 88.80% / 46.10% | 1 | new species; length 322, bitscore 353.335, subject length 6363714 |
| 17 | `CP064002` | Xanthomonas translucens; none | 88.60% / 46.80% | 2 | new species, strand; length 327, bitscore 393.4723, subject length 4626215 |
| 57 | `CP061714` | Luteimonas sp. MC1825; none | 87.90% / 56.70% | 3 | new hsp_count, species, strand; length 396, bitscore 487.1304, subject length 2915489 |
| 60 | `CP076250` | Xanthomonas graminis; none | 87.70% / 46.80% | 2 | new species, strand; length 327, bitscore 363.73850000000004, subject length 4792655 |
| 61 | `CP170548` | Pseudoxanthomonas sp. UC29_72; none | 87.60% / 100.00% | 1 | new species; length 699, bitscore 692.302, subject length 4316600 |
| 67 | `LC919038` | Xanthomonas sp.; none | 87.40% / 46.40% | 1 | new species; length 324, bitscore 317.654, subject length 865 |
| 74 | `CP060820` | Agrilutibacter terrestris; none | 87.10% / 43.30% | 1 | new species; length 303, bitscore 291.885, subject length 3148097 |
| 234 | `CP022263` | Xanthomonas citri; none | 86.60% / 47.40% | 1 | new species; length 331, bitscore 299.814, subject length 5446452 |
| 239 | `AY055110` | Xanthomonas oryzae; none | 86.60% / 43.30% | 1 | new species, strand; length 303, bitscore 276.027, subject length 100258 |
| 245 | `CP083376` | Pseudoxanthomonas sp. X-1; none | 86.40% / 100.00% | 1 | new species; length 699, bitscore 628.869, subject length 4517037 |
| 437 | `KY432568` | Xanthomonas sacchari; none | 85.70% / 52.80% | 1 | new species; length 369, bitscore 311.707, subject length 2463 |
| 449 | `CP071517` | Lysobacter arenosi; none | 85.70% / 45.90% | 1 | new species; length 321, bitscore 272.062, subject length 3947892 |
| 450 | `CP134270` | Lysobacter capsici; none | 85.50% / 55.80% | 1 | new species; length 390, bitscore 321.619, subject length 6331540 |
| 492 | `EU498974` | Xanthomonas vasicola; none | 85.40% / 46.80% | 1 | new species; length 327, bitscore 268.098, subject length 865 |
| 497 | `CP019797` | Stenotrophomonas acidaminiphila; none | 85.20% / 51.50% | 1 | new species; length 360, bitscore 285.938, subject length 3660864 |
| 499 | `CP003093` | Pseudoxanthomonas spadix; none | 84.40% / 100.00% | 2 | new gaps, hsp_count, species, strand; length 699, bitscore 536.1947, subject length 3452554 |
| 500 | `CP002446` | Pseudoxanthomonas suwonensis; none | 84.30% / 61.10% | 1 | new species; length 427, bitscore 307.743, subject length 3419049 |

### barcode_83_P59_Potyviridae_cluster_0_RC205

Source: `query_010_barcode_83_P59_Potyviridae_cluster_0_RC205/report_barcode_83_P59_Potyviridae_cluster_0_RC205_2026-11-23_04_32_25.html`. SHA-256: `ebc39c354c346282e026be6aa528501a0d628f055a5acef0bd833218b36942e7`.

20 selected from 500 hits. All hits have at least one missing rank; no fully populated example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `FJ597646` | Potyvirus batataplumei; domain | 100.00% / 18.00% | 1 | first-hit anchor; length 327, bitscore 648.692, subject length 327 |
| 7 | `AJ781776` | Potyvirus batataplumei; domain | 98.80% / 100.00% | 1 | numeric spread; length 1813, bitscore 3427.82, subject length 1814 |
| 10 | `PP887958` | Potyvirus batataplumei; domain | 98.70% / 54.30% | 1 | numeric spread; length 984, bitscore 1847.96, subject length 984 |
| 54 | `AM050890` | Potyvirus batataplumei; domain | 98.10% / 74.60% | 1 | numeric spread; length 1353, bitscore 2480.3, subject length 1356 |
| 61 | `MG656422` | Potyvirus batataplumei; domain | 98.00% / 99.70% | 2 | new strand; length 1808, bitscore 3378.7616000000003, subject length 10892 |
| 114 | `OR829289` | Potyvirus batataplumei; domain | 96.30% / 87.30% | 1 | numeric spread; length 1583, bitscore 2670.6, subject length 10585 |
| 124 | `ON055393` | Potyvirus duobatatae; domain | 95.70% / 29.70% | 2 | new species; length 538, bitscore 885.0740000000001, subject length 10731 |
| 130 | `KR605478` | Potyvirus batataplumei; domain | 95.50% / 41.50% | 1 | numeric spread; length 753, bitscore 1223.55, subject length 777 |
| 142 | `AJ515378` | Potyvirus batataplumei; domain | 95.00% / 89.60% | 1 | numeric spread; length 1624, bitscore 2597.26, subject length 1627 |
| 155 | `MT270381` | Potyvirus gebatatae; domain | 94.60% / 46.30% | 4 | new hsp_count, species, strand; length 839, bitscore 1308.2794, subject length 10738 |
| 174 | `EF990654` | Potyvirus batataplumei; domain | 94.20% / 26.60% | 1 | numeric spread; length 483, bitscore 735.912, subject length 483 |
| 290 | `AB509460` | Potyvirus batataplumei; domain | 91.80% / 64.80% | 1 | numeric spread; length 1175, bitscore 1568.46, subject length 1176 |
| 346 | `MN728808` | Ipomoea batatas potyvirus; domain | 91.50% / 99.40% | 1 | new species; length 1802, bitscore 2359.39, subject length 11004 |
| 434 | `AB438224` | Potyvirus batataplumei; domain | 90.60% / 98.10% | 1 | numeric spread; length 1778, bitscore 2200.8, subject length 1781 |
| 439 | `AJ010699` | Potyvirus batataplumei; domain | 90.50% / 51.40% | 1 | numeric spread; length 931, bitscore 1142.28, subject length 945 |
| 443 | `MT270351` | Potyvirus cebatatae; domain | 89.90% / 81.50% | 2 | new gaps, hsp_count, species, strand; length 1477, bitscore 1739.427, subject length 10823 |
| 452 | `JQ073713` | Potyvirus cebatatae; domain | 87.80% / 34.70% | 1 | numeric spread; length 630, bitscore 638.781, subject length 1107 |
| 463 | `EF155977` | Potyvirus batataplumei; domain | 86.70% / 42.60% | 1 | numeric spread; length 773, bitscore 716.089, subject length 4332 |
| 493 | `MH023309` | Potyvirus cebatatae; domain | 86.10% / 41.10% | 1 | numeric spread; length 746, bitscore 654.639, subject length 9827 |
| 500 | `AF439637` | Potyvirus batataplumei; domain | 85.30% / 56.50% | 1 | numeric spread; length 1025, bitscore 827.096, subject length 1265 |

### barcode_86_BMP24-003_QA240001575_X_citri_cluster_0_RC199

Source: `query_011_barcode_86_BMP24-003_QA240001575_X_citri_cluster_0_RC199/report_barcode_86_BMP24-003_QA240001575_X_citri_cluster_0_RC199_2026-11-23_04_32_25.html`. SHA-256: `5f14e9b74ccc65476045897551a94e8252108c77285b39a9255909a35947f876`.

20 selected from 244 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `AE008923` | Xanthomonas citri; none | 100.00% / 100.00% | 1 | first-hit anchor; length 491, bitscore 973.783, subject length 5175554 |
| 4 | `CP062255` | Xanthomonas sp. WG16; none | 100.00% / 100.00% | 1 | new species; length 491, bitscore 973.783, subject length 5174971 |
| 33 | `CP186118` | Xanthomonas citri; none | 100.00% / 100.00% | 1 | numeric spread; length 491, bitscore 973.783, subject length 5377088 |
| 120 | `CP072265` | Xanthomonas citri; none | 99.40% / 100.00% | 1 | numeric spread; length 491, bitscore 948.014, subject length 5506719 |
| 150 | `CP195182` | Xanthomonas citri; none | 99.20% / 100.00% | 1 | numeric spread; length 491, bitscore 940.085, subject length 4807373 |
| 169 | `CP090568` | Xanthomonas citri; none | 99.00% / 100.00% | 1 | numeric spread; length 491, bitscore 932.156, subject length 5300758 |
| 172 | `CP079709` | Xanthomonas citri; none | 98.60% / 100.00% | 1 | numeric spread; length 491, bitscore 916.298, subject length 5088472 |
| 187 | `CP023294` | Xanthomonas citri; none | 97.50% / 99.60% | 2 | new hsp_count, strand; length 489, bitscore 1745.376, subject length 5182257 |
| 203 | `CP020992` | Xanthomonas citri; none | 97.50% / 99.60% | 1 | numeric spread; length 489, bitscore 872.688, subject length 4998005 |
| 217 | `CP167230` | Xanthomonas axonopodis; none | 97.30% / 99.60% | 1 | new species; length 489, bitscore 864.759, subject length 5327482 |
| 219 | `CP167834` | Xanthomonas axonopodis; none | 96.90% / 100.00% | 1 | numeric spread; length 491, bitscore 852.865, subject length 5172825 |
| 220 | `CP167863` | Xanthomonas sp. NCPPB 1068; none | 90.60% / 99.40% | 1 | new species; length 488, bitscore 601.118, subject length 4863901 |
| 221 | `CP051651` | Xanthomonas campestris; none | 89.70% / 100.00% | 1 | numeric spread; length 491, bitscore 569.402, subject length 4955824 |
| 222 | `CP018728` | Xanthomonas hortorum; none | 87.00% / 70.50% | 1 | numeric spread; length 346, bitscore 329.548, subject length 5158913 |
| 225 | `CP107241` | Xanthomonas hortorum; none | 86.30% / 71.30% | 1 | numeric spread; length 350, bitscore 313.69, subject length 5620549 |
| 226 | `CP168190` | Xanthomonas hortorum; none | 85.40% / 71.30% | 1 | numeric spread; length 350, bitscore 287.92, subject length 5733109 |
| 230 | `LR990730` | Xanthomonas hydrangeae; none | 85.40% / 71.30% | 1 | new species; length 350, bitscore 287.92, subject length 5359476 |
| 232 | `CP168173` | Xanthomonas hortorum; none | 85.40% / 70.50% | 1 | new gaps, species, strand; length 346, bitscore 283.956, subject length 5461665 |
| 234 | `LR877303` | Xanthomonas arboricola; none | 84.80% / 98.60% | 1 | new species; length 484, bitscore 371.175, subject length 4987644 |
| 239 | `CP155964` | Xanthomonas campestris; none | 84.00% / 98.60% | 1 | new species; length 484, bitscore 337.477, subject length 4959504 |

### barcode_90_Bljuzgavac_Grapevine_vitivirus_cluster_4_RC263

Source: `query_012_barcode_90_Bljuzgavac_Grapevine_vitivirus_cluster_4_RC263/report_barcode_90_Bljuzgavac_Grapevine_vitivirus_cluster_4_RC263_2026-11-23_04_32_25.html`. SHA-256: `7aefc79f7dbf354a67db4010e49a1ec5a20dba0ef734d70736067461b4c69b7f`.

20 selected from 101 hits. All hits have at least one missing rank; no fully populated example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `OR031870` | Vitivirus etavitis; domain | 99.50% / 95.30% | 1 | first-hit anchor; length 182, bitscore 353.335, subject length 7214 |
| 3 | `OR031875` | Vitivirus etavitis; domain | 99.50% / 95.30% | 1 | numeric spread; length 182, bitscore 353.335, subject length 7495 |
| 5 | `NC_040545` | Vitivirus etavitis; domain | 99.50% / 95.30% | 1 | numeric spread; length 182, bitscore 353.335, subject length 7446 |
| 6 | `OR031860` | Vitivirus etavitis; domain | 99.50% / 95.30% | 1 | numeric spread; length 182, bitscore 353.335, subject length 7405 |
| 13 | `OR031882` | Vitivirus etavitis; domain | 98.90% / 95.30% | 1 | numeric spread; length 182, bitscore 345.406, subject length 7442 |
| 15 | `MW309673` | Vitivirus etavitis; domain | 98.90% / 95.30% | 1 | numeric spread; length 182, bitscore 345.406, subject length 7506 |
| 20 | `OR031905` | Vitivirus etavitis; domain | 98.90% / 95.30% | 1 | numeric spread; length 182, bitscore 345.406, subject length 7475 |
| 21 | `PX501548` | Vitivirus etavitis; domain | 98.90% / 95.30% | 1 | numeric spread; length 182, bitscore 345.406, subject length 7407 |
| 22 | `OR031862` | Vitivirus etavitis; domain | 98.90% / 93.70% | 1 | numeric spread; length 179, bitscore 339.459, subject length 7497 |
| 24 | `OR031863` | Vitivirus etavitis; domain | 98.40% / 95.30% | 1 | numeric spread; length 182, bitscore 337.477, subject length 7475 |
| 30 | `MW309674` | Vitivirus etavitis; domain | 98.40% / 95.30% | 1 | numeric spread; length 182, bitscore 337.477, subject length 7498 |
| 39 | `OR031898` | Vitivirus etavitis; domain | 98.40% / 95.30% | 1 | numeric spread; length 182, bitscore 337.477, subject length 7385 |
| 43 | `MW309699` | Vitivirus etavitis; domain | 98.40% / 95.30% | 1 | numeric spread; length 182, bitscore 337.477, subject length 7435 |
| 70 | `MW309694` | Vitivirus etavitis; domain | 97.80% / 95.30% | 1 | numeric spread; length 182, bitscore 329.548, subject length 7497 |
| 71 | `MW309680` | Vitivirus etavitis; domain | 97.80% / 95.30% | 1 | numeric spread; length 182, bitscore 329.548, subject length 7327 |
| 73 | `OQ079124` | Vitivirus etavitis; domain | 97.80% / 95.30% | 1 | numeric spread; length 182, bitscore 329.548, subject length 7612 |
| 77 | `OQ079123` | Vitivirus etavitis; domain | 97.80% / 95.30% | 1 | numeric spread; length 182, bitscore 329.548, subject length 7471 |
| 88 | `OR031915` | Vitivirus etavitis; domain | 97.80% / 95.30% | 1 | numeric spread; length 182, bitscore 329.548, subject length 7427 |
| 98 | `OR031916` | Vitivirus etavitis; domain | 97.30% / 95.30% | 1 | numeric spread; length 182, bitscore 321.619, subject length 7489 |
| 101 | `MW309683` | Vitivirus etavitis; domain | 96.70% / 95.30% | 1 | numeric spread; length 182, bitscore 313.69, subject length 7495 |

### SME25-218

Source: `query_013_SME25-218/report_SME25-218_2026-11-23_04_32_25.html`. SHA-256: `7b1bd0b36069ea4471b5cba28c415fed6e8847c71e5fc69ad2ebf8025b18fe1a`.

20 selected from 500 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `AF200841` | Drosophila simulans; none | 100.00% / 96.50% | 1 | first-hit anchor; length 682, bitscore 1352.4, subject length 14946 |
| 65 | `HM630761` | Drosophila mauritiana; none | 100.00% / 72.00% | 1 | new species; length 509, bitscore 1009.46, subject length 560 |
| 96 | `M57908` | Drosophila sechellia; none | 96.30% / 96.50% | 1 | new species; length 682, bitscore 1154.17, subject length 2528 |
| 187 | `PP145070` | Drosophila hydei; none | 94.30% / 91.40% | 1 | new species; length 646, bitscore 987.659, subject length 654 |
| 189 | `OK380915` | Drosophila melanogaster; none | 94.30% / 89.70% | 1 | new species; length 634, bitscore 971.801, subject length 635 |
| 195 | `OR732280` | Eucampsipoda madagascarensis; none | 94.30% / 79.20% | 1 | new species; length 560, bitscore 856.83, subject length 562 |
| 274 | `NC_028518` | Drosophila formosana; none | 94.10% / 96.50% | 1 | new species; length 682, bitscore 1035.23, subject length 16100 |
| 303 | `MT806963` | Drosophila sp. DKU Bio203L.S20.PC3C; none | 94.10% / 88.10% | 1 | new species; length 623, bitscore 942.067, subject length 623 |
| 318 | `OR131588` | Drosophila ananassae; none | 94.00% / 80.20% | 1 | new species; length 567, bitscore 854.847, subject length 567 |
| 321 | `KM383863` | Hetaerina titia; none | 93.90% / 93.10% | 1 | new species; length 658, bitscore 987.659, subject length 658 |
| 327 | `EU567206` | Rhopalosoma nearcticum; none | 93.80% / 91.70% | 1 | new species; length 648, bitscore 967.836, subject length 648 |
| 330 | `MG605150` | Drosophila biarmipes; none | 91.80% / 96.20% | 1 | new species; length 680, bitscore 904.404, subject length 680 |
| 331 | `KF312635` | Drosophila suzukii; none | 91.80% / 89.50% | 1 | new species; length 633, bitscore 842.954, subject length 633 |
| 368 | `MK659835` | Drosophila pandora; none | 91.30% / 96.50% | 1 | new species; length 682, bitscore 884.581, subject length 15826 |
| 370 | `LC194107` | Hirtodrosophila quadrivittata; none | 91.30% / 96.30% | 1 | new species; length 681, bitscore 882.599, subject length 685 |
| 375 | `KJ500313` | Drosophila subpulchrella; none | 91.30% / 95.60% | 1 | new species, strand; length 676, bitscore 872.688, subject length 676 |
| 462 | `JQ679121` | Drosophila erecta; none | 91.10% / 96.50% | 1 | new species; length 682, bitscore 868.723, subject length 1501 |
| 487 | `MK659841` | Drosophila serrata; none | 90.90% / 96.50% | 1 | new gaps, species; length 682, bitscore 860.794, subject length 16288 |
| 491 | `LC057191` | Drosophila pseudotakahashii; none | 90.80% / 95.80% | 1 | new species; length 677, bitscore 850.883, subject length 1451 |
| 494 | `JX887679` | Leucophenga sp. HWC-2012n; none | 90.60% / 96.50% | 1 | new species; length 682, bitscore 844.936, subject length 715 |

### SME25-221

Source: `query_014_SME25-221/report_SME25-221_2026-11-23_04_32_25.html`. SHA-256: `ef5b7c6d425d2b1b29eb766990698228470e46decf7aa5f78eed12e5e6f146ae`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `MG314115` | Eupodidae sp. BIOUG24235-D06; genus | 86.20% / 90.90% | 1 | first-hit anchor; length 621, bitscore 549.579, subject length 658 |
| 5 | `JX836859` | Eupodidae sp. BOLD:AAM8013; genus | 86.00% / 95.20% | 1 | new species; length 650, bitscore 567.419, subject length 658 |
| 7 | `JX834440` | Eupodidae sp. BOLD:ABV1856; genus | 85.90% / 81.30% | 1 | new species; length 555, bitscore 474.253, subject length 658 |
| 41 | `MN680519` | Eupodes sp. BOLD:AAF9196; none | 85.00% / 95.60% | 1 | additional missing-rank pattern; length 653, bitscore 509.934, subject length 654 |
| 43 | `MF750056` | Eupodidae sp. BIOUG19504-C10; genus | 85.00% / 85.70% | 1 | new species; length 585, bitscore 462.359, subject length 585 |
| 59 | `MF752372` | Eupodidae sp. BIOUG20090-G02; genus | 84.90% / 61.80% | 1 | new species; length 422, bitscore 329.548, subject length 426 |
| 69 | `KR099879` | Eupodidae sp. BOLD:ACL5277; genus | 84.80% / 79.50% | 1 | new species; length 543, bitscore 418.75, subject length 543 |
| 71 | `MG513057` | Eupodidae sp. BIOUG12113-A06; genus | 84.80% / 68.40% | 1 | new gaps, species; length 467, bitscore 363.246, subject length 513 |
| 100 | `KR069979` | Eupodidae sp. BOLD:ACI9912; genus | 84.50% / 90.30% | 1 | new species; length 617, bitscore 462.359, subject length 658 |
| 190 | `KR097886` | Eupodidae sp. BOLD:ACM5248; genus | 84.10% / 74.70% | 1 | new species; length 510, bitscore 369.193, subject length 540 |
| 205 | `KR070725` | Arachnida sp. BOLD:AAZ6679; order, family, genus | 84.00% / 85.10% | 1 | additional missing-rank pattern; length 581, bitscore 414.785, subject length 585 |
| 321 | `KM832352` | Eupodidae sp. BOLD:ACF9533; genus | 83.70% / 95.60% | 1 | new species; length 653, bitscore 446.501, subject length 654 |
| 340 | `KM838969` | Trombidiformes sp. BOLD:ACF7347; family, genus | 83.70% / 86.10% | 1 | additional missing-rank pattern; length 588, bitscore 404.874, subject length 589 |
| 351 | `OZ286025` | Hydrotaea similis; none | 83.70% / 83.50% | 1 | new species, strand; length 570, bitscore 385.051, subject length 20272 |
| 439 | `KR103096` | Eupodidae sp. BOLD:ACO2247; genus | 83.30% / 82.10% | 1 | new species; length 561, bitscore 367.211, subject length 561 |
| 471 | `MG508641` | Eupodidae sp. BIOUG12114-E02; genus | 83.00% / 77.30% | 1 | new species; length 528, bitscore 333.512, subject length 528 |
| 475 | `KM834051` | Eupodidae sp. BOLD:AAF9191; genus | 82.80% / 89.50% | 1 | new species; length 611, bitscore 371.175, subject length 613 |
| 494 | `MG742171` | Anopheles funestus; none | 82.60% / 82.90% | 1 | new species; length 566, bitscore 337.477, subject length 15355 |
| 496 | `MG315963` | Eupodidae sp. BIOUG24229-C09; genus | 82.50% / 95.80% | 1 | new species; length 654, bitscore 385.051, subject length 658 |
| 499 | `KR099814` | Eupodidae sp. BOLD:ACM7100; genus | 82.40% / 85.20% | 1 | new species; length 582, bitscore 337.477, subject length 582 |

### barcode84_contig1_PE250203-B_REP1_KAPA

Source: `query_015_barcode84_contig1_PE250203-B_REP1_KAPA/report_barcode84_contig1_PE250203-B_REP1_KAPA_2026-11-23_04_32_25.html`. SHA-256: `f19b987cf0b8770133d054a998c887bc7d2d8b3dc532bb169c72087a33e0ecc5`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `GQ129020` | Euchrysops cnejus; none | 100.00% / 100.00% | 1 | first-hit anchor; length 665, bitscore 1318.7, subject length 2238 |
| 23 | `KJ402179` | Lycaenidae sp. SSG-2014a; genus | 99.80% / 89.80% | 1 | additional missing-rank pattern; length 597, bitscore 1175.97, subject length 597 |
| 40 | `MN053284` | Euchrysops osiris; none | 93.10% / 92.00% | 1 | new species; length 612, bitscore 880.617, subject length 622 |
| 44 | `MT726863` | Pseudophilotes sp. 2 AOA-2020; none | 92.40% / 92.90% | 1 | new species; length 618, bitscore 852.865, subject length 625 |
| 45 | `ON437090` | Oboronia punctata; none | 92.10% / 98.60% | 1 | new species; length 656, bitscore 888.546, subject length 656 |
| 54 | `OP712337` | Glaucopsyche laetifica; none | 91.70% / 97.60% | 1 | new species; length 649, bitscore 858.812, subject length 653 |
| 58 | `PP124922` | Iolana lessei; none | 91.70% / 95.50% | 1 | new species; length 635, bitscore 838.989, subject length 645 |
| 61 | `GQ129016` | Castalius rosimon; none | 91.60% / 100.00% | 1 | new species; length 665, bitscore 874.67, subject length 2237 |
| 85 | `JX678154` | Aricia anteros; none | 91.50% / 98.80% | 1 | new species; length 657, bitscore 858.812, subject length 657 |
| 88 | `JX093480` | Aricia vandarbani; none | 91.50% / 98.60% | 1 | new species; length 656, bitscore 856.83, subject length 2223 |
| 94 | `LT628574` | Euchrysops subpallida; none | 91.40% / 100.00% | 1 | new species; length 665, bitscore 866.741, subject length 676 |
| 98 | `FR990065` | Glaucopsyche alexis; none | 91.40% / 99.40% | 1 | new species, strand; length 661, bitscore 858.812, subject length 15228 |
| 157 | `PV033868` | Deudorix epijarbas; none | 91.40% / 96.40% | 1 | new species; length 641, bitscore 835.025, subject length 657 |
| 206 | `FJ664038` | Scolitantides orion; none | 91.30% / 98.00% | 1 | new species; length 652, bitscore 840.972, subject length 658 |
| 222 | `MK567821` | Pseudophilotes bavius; none | 91.20% / 99.40% | 1 | new species; length 661, bitscore 850.883, subject length 1474 |
| 312 | `GQ128942` | Agriades glandon; none | 91.00% / 100.00% | 1 | new species; length 665, bitscore 842.954, subject length 2238 |
| 407 | `MN140031` | Aricia cramera; none | 90.90% / 98.80% | 1 | new species; length 657, bitscore 831.06, subject length 658 |
| 414 | `MN829476` | Azanus ubaldus; none | 90.90% / 98.80% | 1 | new species; length 657, bitscore 827.096, subject length 2251 |
| 462 | `OY751454` | Phengaris arion; none | 90.80% / 99.40% | 1 | new species; length 661, bitscore 827.096, subject length 15700 |
| 494 | `PX804145` | unavailable; all | 90.70% / 100.00% | 1 | additional missing-rank pattern; length 665, bitscore 827.096, subject length 684 |

### MG220521_3

Source: `query_016_MG220521_3/report_MG220521_3_2026-11-23_04_32_25.html`. SHA-256: `39e39addc250fab58c3b00cf995296d1bd7185467d6391926c9ce84bf5246dcf`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `MG866190` | Pseudococcus longispinus; none | 97.70% / 70.00% | 1 | first-hit anchor; length 476, bitscore 856.83, subject length 689 |
| 31 | `HM474390` | Pseudococcus nr. longispinus DSPKJ168-09; none | 95.20% / 95.40% | 1 | new species; length 649, bitscore 1041.18, subject length 649 |
| 32 | `KY372505` | Pseudococcus sp. MJMB-00146; none | 95.00% / 93.50% | 1 | new species; length 636, bitscore 1007.48, subject length 636 |
| 33 | `HM474389` | Pseudococcus nr. longispinus DSPKJ169-09; none | 94.90% / 97.80% | 1 | new species; length 665, bitscore 1049.11, subject length 690 |
| 36 | `KP771957` | Delottococcus aberiae; none | 93.40% / 95.30% | 1 | new species; length 648, bitscore 948.014, subject length 648 |
| 83 | `KP692537` | Trionymus multivorus; none | 92.80% / 98.70% | 1 | new species; length 671, bitscore 949.996, subject length 671 |
| 111 | `PV056704` | Paracoccus marginatus; none | 92.70% / 86.50% | 1 | new species; length 588, bitscore 825.113, subject length 591 |
| 113 | `KY373114` | Pseudococcidae sp. MJMB-00R16; genus | 92.60% / 92.60% | 1 | additional missing-rank pattern; length 630, bitscore 876.652, subject length 638 |
| 116 | `KY372910` | Pseudococcus comstocki; none | 92.50% / 88.50% | 1 | new species; length 602, bitscore 837.007, subject length 602 |
| 119 | `KP771953` | Delottococcus confusus; none | 92.30% / 99.60% | 1 | new species; length 677, bitscore 934.138, subject length 678 |
| 187 | `MT707324` | Pseudococcus cryptus; none | 91.90% / 97.60% | 1 | new species; length 664, bitscore 888.546, subject length 664 |
| 244 | `KX015100` | Planococcus minor; none | 91.80% / 95.10% | 1 | new species, strand; length 647, bitscore 862.776, subject length 650 |
| 255 | `OP425690` | Ferrisia dasylirii; none | 91.80% / 90.10% | 1 | new species; length 613, bitscore 821.149, subject length 615 |
| 431 | `KP771955` | Paracoccus burnerae; none | 91.40% / 99.60% | 1 | new species; length 677, bitscore 886.564, subject length 678 |
| 453 | `HM474188` | Hemiptera sp. DSPKJ161-09; family, genus | 91.30% / 93.20% | 1 | additional missing-rank pattern; length 634, bitscore 821.149, subject length 638 |
| 454 | `OX465514` | Planococcus citri; none | 91.20% / 100.00% | 2 | new hsp_count, species, strand; length 680, bitscore 1745.376, subject length 30900 |
| 462 | `LC278435` | Ferrisia virgata; none | 91.10% / 97.40% | 1 | new species; length 662, bitscore 844.936, subject length 1485 |
| 478 | `KX966396` | Pseudococcus orchidicola; none | 90.90% / 95.30% | 1 | new species; length 648, bitscore 817.184, subject length 650 |
| 488 | `KP692520` | Crisicoccus matsumotoi; none | 90.60% / 98.70% | 1 | new species; length 671, bitscore 831.06, subject length 671 |
| 500 | `PP442574` | Maconellicoccus hirsutus; none | 90.20% / 100.00% | 1 | new species; length 680, bitscore 817.184, subject length 696 |

### VE24-1351_COI

Source: `query_017_VE24-1351_COI/report_VE24-1351_COI_2026-11-23_04_32_25.html`. SHA-256: `a594af5ee65933f415ecc39c7e4eac8b8460259422abd60568ee88d0d2c206a1`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `PQ008449` | Lycoriella ingenua; none | 100.00% / 100.00% | 1 | first-hit anchor; length 660, bitscore 1308.79, subject length 672 |
| 12 | `AF319784` | Lycoriella mali; none | 100.00% / 61.50% | 1 | new species; length 406, bitscore 805.291, subject length 406 |
| 34 | `MG157231` | Lycoriella sp. BIOUG22033-E01; none | 92.90% / 77.30% | 1 | new species; length 510, bitscore 726.0, subject length 519 |
| 35 | `MG291853` | Lycoriella sp. BIOUG21999-A03; none | 92.70% / 82.60% | 1 | new species; length 545, bitscore 763.663, subject length 552 |
| 37 | `MG296988` | Lycoriella sp. BIOUG22055-D06; none | 92.30% / 86.40% | 1 | new species; length 570, bitscore 781.504, subject length 576 |
| 42 | `MT745825` | Lycoriella sp. F192; none | 91.20% / 99.70% | 1 | new species; length 658, bitscore 844.936, subject length 658 |
| 43 | `KM972210` | Sciaridae sp. BOLD:ACC2269; genus | 90.10% / 95.00% | 1 | additional missing-rank pattern; length 627, bitscore 751.77, subject length 630 |
| 51 | `KT623716` | Lycoriella sp. BOLD:ACG9235; none | 89.70% / 88.60% | 1 | new species; length 585, bitscore 688.337, subject length 588 |
| 64 | `MF847087` | Lycoriella sp. BIOUG20940-A02; none | 89.40% / 82.70% | 1 | new species; length 546, bitscore 622.923, subject length 546 |
| 71 | `KR238677` | Sciaridae sp. BOLD:ACL2692; genus | 87.30% / 78.90% | 1 | new species; length 521, bitscore 509.934, subject length 525 |
| 72 | `KR254266` | Sciaridae sp. BOLD:AAH3915; genus | 87.20% / 88.50% | 1 | new species; length 584, bitscore 563.455, subject length 591 |
| 89 | `KR770852` | Lycoriella sp. BOLD-2016; none | 86.90% / 99.70% | 1 | new species; length 658, bitscore 622.923, subject length 658 |
| 102 | `KM910312` | Sciaridae sp. BOLD:ABA6454; genus | 86.60% / 93.60% | 1 | new species; length 618, bitscore 567.419, subject length 618 |
| 126 | `MW807243` | Lycoriella sativae; none | 86.30% / 84.80% | 1 | new gaps, species; length 560, bitscore 500.022, subject length 567 |
| 159 | `KP046975` | Sciaridae sp. BOLD:ACC3902; genus | 86.00% / 96.40% | 1 | new species; length 636, bitscore 555.526, subject length 636 |
| 230 | `KR253424` | Sciaridae sp. BOLD:ACL3431; genus | 85.80% / 87.60% | 1 | new species; length 578, bitscore 496.058, subject length 582 |
| 327 | `OM596857` | Sciaridae sp.; genus | 85.60% / 99.70% | 1 | new species; length 658, bitscore 553.543, subject length 658 |
| 427 | `MG155008` | Sciaridae sp. BIOUG25595-F09; genus | 85.40% / 90.50% | 1 | new species; length 597, bitscore 496.058, subject length 597 |
| 455 | `KJ092370` | Sciaridae sp. BOLD:ABV1324; genus | 85.20% / 95.00% | 1 | new species; length 627, bitscore 505.969, subject length 627 |
| 493 | `MK861017` | Bradysia impatiens; none | 84.70% / 98.90% | 1 | new species, strand; length 653, bitscore 502.005, subject length 692 |

### FungusB_Btub

Source: `query_018_FungusB_Btub/report_FungusB_Btub_2026-11-23_04_32_25.html`. SHA-256: `1b72d3520256246ed2d27dfc9a6f44020c182dc48c1bedb5ec6a09bb75cc505e`.

20 selected from 500 hits. All hits have populated taxonomy; no missing-rank example exists.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `GU251879` | Neofusicoccum australe; none | 100.00% / 75.20% | 1 | first-hit anchor; length 489, bitscore 969.819, subject length 489 |
| 87 | `MT592740` | Neofusicoccum stellenboschiana; none | 99.50% / 100.00% | 1 | new species; length 650, bitscore 1265.18, subject length 660 |
| 92 | `KX505930` | Neofusicoccum cryptoaustrale; none | 99.50% / 67.80% | 1 | new species; length 441, bitscore 858.812, subject length 459 |
| 220 | `JF271781` | Neofusicoccum luteum; none | 99.30% / 62.00% | 1 | new species; length 403, bitscore 775.557, subject length 403 |
| 344 | `MT592699` | Neofusicoccum mangroviorum; none | 99.00% / 75.80% | 1 | new species; length 493, bitscore 938.102, subject length 900 |
| 359 | `MT592685` | Neofusicoccum lumnitzerae; none | 98.60% / 65.70% | 1 | new species; length 427, bitscore 799.344, subject length 433 |
| 370 | `KX505922` | Neofusicoccum vitifusiforme; none | 98.00% / 67.80% | 1 | new species; length 441, bitscore 803.309, subject length 459 |
| 373 | `KX465010` | Neofusicoccum sp. CBS 118100; none | 97.90% / 65.80% | 1 | new species; length 428, bitscore 777.539, subject length 434 |
| 374 | `MT592745` | Neofusicoccum ursorum; none | 97.80% / 100.00% | 1 | new species; length 650, bitscore 1177.96, subject length 660 |
| 387 | `GU251836` | Neofusicoccum mediterraneum; none | 97.50% / 75.20% | 1 | new species; length 489, bitscore 874.67, subject length 489 |
| 390 | `MT592724` | Neofusicoccum protearum; none | 97.50% / 68.00% | 1 | new species; length 442, bitscore 789.433, subject length 1182 |
| 401 | `MW890133` | Neofusicoccum mystacidii; none | 97.30% / 90.30% | 1 | new species; length 587, bitscore 1037.22, subject length 587 |
| 403 | `FJ238525` | Neofusicoccum parvum; none | 97.30% / 67.80% | 1 | new strand; length 441, bitscore 779.521, subject length 459 |
| 430 | `KY435929` | Neofusicoccum mangiferae; none | 97.10% / 95.40% | 1 | new species; length 620, bitscore 1084.79, subject length 646 |
| 443 | `PV221998` | Neofusicoccum sp. RB-2023b; none | 96.90% / 99.80% | 1 | new species; length 649, bitscore 1128.4, subject length 649 |
| 450 | `OP066357` | Neofusicoccum sp.; none | 96.90% / 89.40% | 1 | new species; length 581, bitscore 1009.46, subject length 1322 |
| 480 | `GU251809` | Neofusicoccum arbuti; none | 96.50% / 75.20% | 1 | new species; length 489, bitscore 835.025, subject length 489 |
| 490 | `MT592679` | Neofusicoccum batangarum; none | 96.00% / 100.00% | 1 | new species; length 650, bitscore 1082.81, subject length 660 |
| 499 | `GU251786` | Neofusicoccum ribis; none | 95.50% / 75.20% | 1 | new species; length 489, bitscore 795.38, subject length 489 |
| 500 | `MN850331` | Neofusicoccum parvum; none | 95.20% / 99.40% | 1 | new gaps, species; length 646, bitscore 1035.23, subject length 647 |

### MP23-0432_matK

Source: `query_019_MP23-0432_matK/report_MP23-0432_matK_2026-11-23_04_32_25.html`. SHA-256: `f8b18460e1463baae31261d32cc0e934e74d736c2e82d95bc494cfe20f862cc3`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `MW628970` | Xanthosoma sagittifolium; none | 100.00% / 100.00% | 1 | first-hit anchor; length 738, bitscore 1463.4, subject length 165169 |
| 2 | `DQ401357` | Xanthosoma mafaffa; none | 100.00% / 100.00% | 1 | new species; length 738, bitscore 1463.4, subject length 1462 |
| 10 | `OQ290129` | Xanthosoma robustum; none | 100.00% / 96.10% | 1 | new species; length 709, bitscore 1405.92, subject length 732 |
| 16 | `NC_051873` | Xanthosoma helleborifolium; none | 99.10% / 100.00% | 1 | new species; length 738, bitscore 1407.9, subject length 164418 |
| 19 | `JQ586657` | Xanthosoma wendlandii; none | 98.90% / 97.30% | 1 | new species; length 718, bitscore 1360.32, subject length 778 |
| 23 | `AM920611` | Syngonium auritum; none | 98.40% / 100.00% | 1 | new species; length 738, bitscore 1368.25, subject length 1753 |
| 36 | `NC_068801` | Caladium lindenii; none | 98.20% / 100.00% | 1 | new species; length 738, bitscore 1360.32, subject length 168888 |
| 38 | `AM920618` | Zomicarpella amazonica; none | 98.20% / 98.50% | 1 | new species; length 727, bitscore 1338.52, subject length 1761 |
| 39 | `KX783790` | Syngonium podophyllum; none | 98.20% / 96.70% | 1 | new species; length 714, bitscore 1312.75, subject length 779 |
| 56 | `KU523413` | Amorphophallus angulatus; none | 97.50% / 92.40% | 1 | new species; length 682, bitscore 1217.6, subject length 689 |
| 81 | `AF387408` | Amorphophallus napalensis; none | 97.30% / 99.60% | 1 | new species; length 735, bitscore 1298.87, subject length 1733 |
| 82 | `PZ226531` | unavailable; all | 97.30% / 99.60% | 1 | additional missing-rank pattern; length 735, bitscore 1298.87, subject length 152492 |
| 109 | `KU523427` | Amorphophallus cicatricifer; none | 97.20% / 95.30% | 1 | new species; length 703, bitscore 1239.41, subject length 741 |
| 159 | `MH551903` | Peltandra virginica; none | 97.00% / 98.50% | 1 | new species; length 727, bitscore 1267.16, subject length 753 |
| 265 | `EU886588` | Protarum sechellarum; none | 96.60% / 100.00% | 1 | new species; length 738, bitscore 1263.19, subject length 2435 |
| 270 | `PX683778` | Amorphophallus ochroleucus; none | 96.60% / 99.60% | 1 | new species; length 735, bitscore 1259.23, subject length 172779 |
| 281 | `MH332517` | Amorphophallus paeoniifolius; none | 96.60% / 96.50% | 1 | new species; length 712, bitscore 1221.57, subject length 780 |
| 311 | `MW035336` | Amorphophallus commutatus; none | 96.30% / 97.70% | 1 | new gaps, species, strand; length 721, bitscore 1215.62, subject length 738 |
| 461 | `JQ238825` | Alocasia culionensis; none | 95.90% / 99.60% | 1 | new species; length 735, bitscore 1219.58, subject length 2418 |
| 472 | `PV231679` | Arisaema thunbergii; none | 95.80% / 100.00% | 1 | new species; length 738, bitscore 1217.6, subject length 173154 |

### 512503_1_Andrew

Source: `query_020_512503_1_Andrew/report_512503_1_Andrew_2026-11-23_04_32_25.html`. SHA-256: `66a3e748e36373609ec39e40354e5cfcdab0a21d001783f660151a72c4065461`.

20 selected from 500 hits. Both populated and missing-rank taxonomy available.

| Rank | Accession | Species; missing ranks | Identity / coverage | HSPs | Selection justification |
|---|---|---|---|---|---|
| 1 | `KP117235` | Bulimulus aff. sporadicus ASHB-2015; none | 98.60% / 100.00% | 1 | first-hit anchor; length 653, bitscore 1223.55, subject length 654 |
| 8 | `OP459706` | Coleoptera sp.; family, genus | 92.20% / 17.80% | 1 | additional missing-rank pattern; length 116, bitscore 159.073, subject length 318 |
| 17 | `MG120203` | Agromyzidae sp. BIOUG23528-B03; genus | 91.20% / 19.10% | 1 | additional missing-rank pattern; length 125, bitscore 161.055, subject length 658 |
| 72 | `OZ219097` | Leptotes pirithous; none | 91.00% / 18.70% | 1 | new species, strand; length 122, bitscore 155.109, subject length 15408 |
| 181 | `MW059094` | Poecilosclerida sp. 5 JV-2020; family, genus | 88.50% / 23.90% | 1 | new species; length 156, bitscore 167.002, subject length 1122 |
| 203 | `EU512135` | Glossodoris sp. 7 SU-2008; none | 85.70% / 28.90% | 1 | new species; length 189, bitscore 161.055, subject length 588 |
| 204 | `MN241305` | Otala xanthodon; none | 84.30% / 38.90% | 1 | new species; length 254, bitscore 186.825, subject length 660 |
| 214 | `PP920074` | unavailable; all | 83.30% / 99.20% | 1 | additional missing-rank pattern; length 648, bitscore 428.661, subject length 668 |
| 219 | `LN515537` | Stagnicola montenegrinus; order | 83.10% / 44.40% | 1 | additional missing-rank pattern; length 290, bitscore 186.825, subject length 626 |
| 230 | `MT357166` | Haploptychius sp. 2 TS-2020; none | 82.30% / 84.80% | 1 | new species; length 554, bitscore 321.619, subject length 657 |
| 250 | `AF199086` | Gyraulus chinensis; order | 82.20% / 53.60% | 1 | new species; length 350, bitscore 194.754, subject length 579 |
| 273 | `PV176515` | Parmarion martensi; none | 82.00% / 78.90% | 1 | new species; length 515, bitscore 283.956, subject length 601 |
| 274 | `MW532815` | Anguispira nimapuna; none | 82.00% / 68.80% | 1 | new species; length 449, bitscore 248.275, subject length 449 |
| 320 | `MK858439` | Cryptozona siamensis; none | 81.60% / 91.70% | 1 | new species; length 599, bitscore 307.743, subject length 602 |
| 388 | `MG421953` | Mediappendix sp. BIOUG27664-D10; none | 80.70% / 73.50% | 1 | new species; length 480, bitscore 214.576, subject length 577 |
| 394 | `KY904741` | Succinea sp. voucher 2279; none | 80.50% / 100.00% | 1 | new species; length 653, bitscore 279.991, subject length 667 |
| 429 | `KT602776` | Poeycoptis lituus; none | 80.10% / 85.60% | 1 | new species; length 559, bitscore 228.452, subject length 1256 |
| 449 | `NC_026043` | Gastrocopta cristata; none | 79.80% / 100.00% | 1 | new gaps, species; length 653, bitscore 240.346, subject length 14060 |
| 458 | `OR661217` | Acusta redfieldi; none | 79.50% / 78.70% | 1 | new species; length 514, bitscore 178.896, subject length 517 |
| 499 | `MN807147` | Platevindex luteus; none | 78.40% / 96.50% | 1 | new species; length 630, bitscore 170.967, subject length 630 |

## Outcomes

### Current state and historical evidence

Implementation authorization is recorded in the header and Testing decision.
The dated entries below preserve what was implemented, tested and blocked at
each stage. Their past status, authorization and push statements are historical;
the Overview and header describe the current state. In particular, the later
new-chart revision resolves the stale Plantago provenance-check failure noted
in the Actions-summary entry. Manual drift acceptance and close-out remain
pending. No additional implementation or baseline acceptance is implied by
this cleanup.

### Consolidation and report coverage, 2026-12-06

The revised brief was authorised on 2026-12-06 and implemented in the existing
`task-16-complete-selenium-report-assertions` branch and worktree. It builds on
implementation commit `c683fab` and retains the two pre-existing local fixes
that resolve fixture paths relative to the test files.

- Removed the aggregate component from fixtures, collector orchestration,
  observations, schema and provenance. New fields now belong to the original
  input, overview, candidate, BLAST, publication, coverage, tree and TOI
  components. The field mapping and excluded overlaps are in
  `test/selenium/coverage.md`.
- Preserved every pre-task assertion value, type, tolerance, date and row.
  Additions were inserted into the original YAML text; original assertions
  were not regenerated. `test/selenium/consolidation.json` records the
  authoritative legacy assertions and discarded overlapping values,
  including differences within legacy tolerances and blank values.
- Recorded the brief's fixed selections in `test/selenium/hit_selection.json`.
  All 20 samples have exactly 20 selected hits except the two-hit sample.
  Every source missing-rank pattern is represented. Browser selection uses
  accession identity; expected detail records also verify original rank.
  Complete accession membership/order and later row values remain checked.
  Legacy first-hit cell and taxonomy assertions remain authoritative.
- Kept new source associations, flag 4, coverage membership and unavailable
  states, flag 5.3, chart series, displayed percentages, map outcomes and tree
  leaves in their established components. Added named publication rows for
  five samples with empty legacy groups, covering their empty source lists.
  New observations are associated with candidate or coverage target names.
- Verified all 20 source SHA-256 digests and compared new source values with
  the independent HTML audit. The audit treats equivalent decimal/scientific
  E-value notation numerically; literal browser expectations are unchanged.
  No core fixtures, flag files, snapshots, reference HTMLs or nested Selenium
  test fixtures changed. No production report code changed.
- Added grouped-field serialization/missing-field tests and selection guards.
  Browser mutations cover selected non-first alignment and taxonomy, an
  unselected hit accession, source accession, flags 4/5.3, a later country
  chart bar, a tree leaf, a missing section and an extra target.

Validation results are recorded below. Manual
user review of the new expectations and preserved drift remains pending.
Every close-out checklist item above is deferred under the brief's
`after-code-review` decision; no spec, public documentation, defect or
changelog close-out edits were made.

Final focused validation: 26 assertion/selection tests and all 10 browser
mutation tests passed. Both CI-gate regression tests passed. Python syntax,
new helper docstrings and `git diff --check` passed. The source suite completed
all 20 samples: 7 passed and 13 failed, with no collector errors. Its failures
are 102 preserved legacy differences and 31 selected-hit taxonomy differences
across four samples. No other new field differs from its audited source.
The known null-taxonomy rendering defect remains a failing regression by the
prior user decision; no sample, rank or check is skipped or marked xfail.

Full core nf-test remains unavailable locally: `nf-test.config` and
`test/core/nextflow.config` still contain `CUSTOMISE` paths, and
`test/core/refdata` is absent. Core validation needs the configured CI route.
No Nextflow files were edited. No extension hooks are configured.

Source evidence is in `/tmp/task16-final-source-validation/`; reference
evidence is retained separately in `/tmp/task16-final-reference-validation/`.
Each contains per-part pytest logs and merged JSON/HTML review artifacts.
`test/selenium/test-report.json` and `test/selenium/review.html` contain the
final source results, rendered with `python testkit.py render`.
Mutation evidence is in `/tmp/task16-final-mutations/`.
Earlier `/tmp/task16-revision-*` results are intermediate validation, not the
final evidence. New expectations and unresolved legacy drift still require
manual acceptance.

Final reference compatibility: all 20 samples completed, 1 passed and 19
failed, with no collector errors. Every legacy assertion passed against its
reference HTML. All 26,937 leaf differences belong to new fields derived from
the designated November reports; reference files were not refreshed. Each
validation directory also contains `summary.json` and
`classified-differences.json`, separating legacy, selected-taxonomy and other
new-field differences. Implementation and required available local validation
are complete; manual acceptance and close-out remain pending.

Implementation revision commit: `368367b`. Close-out is deferred until code
review is accepted. The PR close-out check will fail until close-out is done.

Push remains pending explicit user approval. Automatic approval review
rejected `git push -u origin task-16-complete-selenium-report-assertions` to
`https://github.com/qcif/taxodactyl.git`: it requires explicit approval for
exporting the branch's project contents and did not accept the invoked
skill's handoff text as destination/push authorization. No push or PR
creation occurred. The user has been asked to approve this concrete branch.


### coverage-chart revision, 2026-12-07

The user authorised implementation of the newest brief on 2026-12-07. The
planning brief was committed on main as `1b8fe12` and merged into the existing
task branch as `ece4781`. Implementation and these outcomes are in the task
worktree; main's planning brief remains unchanged by this implementation.

Related-species and country charts now compare complete species membership
without depending on row order. Review output groups missing, unexpected and
duplicate species per chart. Each chart checks up to three fixed species,
selected once from the baseline's displayed first, middle and last rows.
Runtime observations resolve these species by name. Counts use the existing
rounded ±10% interval, including the existing small-count rounding behavior.

All 20 fixtures were migrated from the designated November report directory.
Independent HTML extraction verified displayed order and recorded selected
species, positions, counts and source digests. A semantic audit against
`de3d360` verified that only the superseded chart assertions and corresponding
provenance changed. Existing aggregate counts, flags, percentages, messages,
maps and BLAST selections remain intact. Core fixtures, reference HTML,
production code and CI configuration were not changed.

Validation:

- All 59 focused assertion/fixture tests passed, following an initial failing
  test run. All 18 browser mutation cases and both CI-gate tests passed.
- All 20 source reports completed without collector errors: 7 passed and 13
  failed. There are zero new chart failures and zero other exact differences.
  Remaining failures comprise 83 preserved legacy differences and the 31
  known selected-hit taxonomy differences. The reduction from 102 legacy
  differences comes solely from replacing 19 positional chart checks.
- All 20 reference reports completed without collector errors: 1 passed and
  19 failed. Every retained legacy assertion passed. The November-derived
  expectations produce 31 selected-taxonomy, 53 grouped membership, 29 sampled
  count and 283 other exact differences against these older reports.
- Source and reference results are separate in
  `/tmp/task16-chart-source-validation/` and
  `/tmp/task16-chart-reference-validation/`, including per-part pytest logs,
  merged JSON/HTML reviews, summaries and classified differences.
  `/tmp/task16-chart-mutations/` contains negative-case review artifacts.
  The canonical `test/selenium/test-report.json` and `review.html` show the
  source run. Baseline-preservation audit: `/tmp/task16-chart-audit.json`.
- Full core nf-test remains unavailable locally because its configurations
  contain `CUSTOMISE` paths and `test/core/refdata` is absent. Configured CI
  remains necessary for core validation. No Nextflow files were edited.
  No extension hooks are configured.

Implementation and available local validation are complete. Manual review of
expectations and existing drift remains pending. Close-out is deferred until
code review; no spec, public documentation, defect or changelog close-out edits
were made. The close-out check will fail until close-out is done.

Push remains blocked by the previously recorded automatic approval rejection;
this revision did not retry the push. Explicit approval to push the concrete
branch to `https://github.com/qcif/taxodactyl.git` is still required. No PR was
created and the branch has not been merged into main.

Coverage-chart implementation commit: `892a497`. Status: awaiting close-out
after code review.

## Outcomes — review and promotion revision, 2026-12-08

The user authorised implementation of sections 7–10 and chose implementer-run
and implementer-written automated checks, with user review of drift and
approval of baseline promotion. The planning revision was committed on main
as `e7976b4`; implementation reused the existing task branch/worktree.

Implemented:

- Chart-level membership review and explicit first/earlier-middle/last
  reselection. Declining required reselection preserves both chart baselines;
  accept-all cannot silently resample. Missing/duplicate/malformed observations
  cannot produce null count baselines. Count-only promotion preserves species.
  Provenance distinguishes retained expected counts from newly observed counts.
- Overview row/column diagnostics use DOM table titles and headers and show
  both old/new row identities. Generic structured diagnostics also recognise
  taxon fields. Raw indexes remain for unambiguous identification.
- A dedicated `target_rows` comparison policy gives only PMI/TOI DB-record
  leaves the existing rounded ±10% interval. Neighboring cells stay exact.
  All 20 top-level fixture edits were independently compared to branch HEAD:
  only the `target_rows` type changed; every expected value and provenance
  entry stayed unchanged. `coverage.md` records why other table counts do not
  receive this tolerance.
- `testkit.py render` writes named differences to both HTML and CSV, supports
  custom CSV paths, rejects malformed input and includes explicit error rows.
  Browser fixture setup failures are retained as errors too. CI uploads/copies
  CSV with HTML, preserves pytest failures, and now fails on render errors if
  pytest succeeded. Test-tool documentation and artifact ignore rules updated.

Validation:

- 95 focused comparison, promotion, serialization and rendering checks passed.
  The initial TDD run failed on the newly required behavior; a boundary test
  caught and corrected outward rounding caused by floating-point multiplication.
- 21 browser mutation checks passed, including real overview count boundaries,
  exact neighboring percentages, and species/header labels. One harmless pytest
  cache warning occurred because `/mnt/data/.pytest_cache` was unwritable.
- All 3 CI-gate/artifact regression tests passed. Python parsing, new-function
  docstrings, fixture-value preservation and `git diff --check` passed.
- All 20 source reports completed: 7 passed, 13 failed, no collector errors.
  Failures are 81 preserved legacy coverage differences plus 31 known selected
  taxonomy differences. No new source failure category appeared. Two previous
  blank TOI observations for the X. citri sample did not recur; those assertions
  and their collector were not changed. This is recorded as non-reproduced
  prior observation drift, not a newly claimed fix.
- The first browser attempt omitted the locally provisioned browser overrides,
  producing 15 setup errors before interruption. The successful browser checks
  use Chrome/driver 158.0.8127.107 from `/tmp/task16-browser/`, with
  `SELENIUM_CHROME_BINARY`, `SELENIUM_CHROMEDRIVER` and
  `SELENIUM_NO_SANDBOX=1`, as in prior task validation.

Logs: `/tmp/task16-dec08-focused.log`, `/tmp/task16-dec08-mutations.log`,
`/tmp/task16-dec08-ci.log`. Source/reference runs retain separate per-part
pytest logs and merged reviews under `/tmp/task16-dec08-source-validation/`
and `/tmp/task16-dec08-reference-validation/`.

No real fixture promotion, reference HTML replacement, core expected-value,
flag-baseline or snapshot update occurred. Full core nf-test was not rerun:
its local reference-data/configuration limitations recorded above remain;
no Nextflow or scientific production code changed. No feature checklist or
extension hooks apply. Public spec/docs/changelog close-out remains deferred
until code review; manual drift acceptance is still owned by the user.

Final reference compatibility: all 20 reports completed, 2 passed and 18
failed, with no collector errors. Five target DB-record leaves now pass within
the agreed tolerance (independent audit:
`/tmp/task16-dec08-reference-tolerance-audit.json`); this is the sole reduction
from the preceding reference review. Remaining differences: 13 summary-table,
25 target-table, 230 coverage-detail, 53 chart-membership, 29 chart-count and
41 selected-hit-detail rows. These are retained historical baseline differences,
not accepted expectations. All other reference failure categories are unchanged.

The real render CLI generated the canonical source artifacts at
`test/selenium/test-report.json`, `test/selenium/review.html` and
`test/selenium/review.csv`. Source CSV contains 112 differences; reference CSV
contains 391. Both CSV row counts were checked against their JSON review
records. Reference artifacts remain separate under
`/tmp/task16-dec08-reference-validation/`. HTML and CSV share sorted named
field records; browser mutations demonstrate the new labels and tolerance.

Implementation and available local validation are complete. Status is
awaiting-close-out, with manual drift review still pending. No spec, public
docs, defects or changelog close-out was performed. The earlier automatic
approval rejection of pushing this branch still requires explicit permission
to export it to `https://github.com/qcif/taxodactyl.git`; no push was retried
and no PR was created for this revision. The close-out check will fail until
close-out is done after code review.


## Outcomes — Actions summary, 2026-12-10

Section 11 was explicitly authorised and implemented in the existing task
worktree. Sections 7–10 were already implemented. The renderer accepts
`--summary-out` and `--pytest-status`, validates saved evidence, and writes
compact recorded report-test totals and escaped failed/errored sample IDs.
The workflow appends the summary to `GITHUB_STEP_SUMMARY`, retains it under
`$RUNNER_TEMP/nf-test/`, removes stale generated evidence before testing, and
publishes a fallback when reports or rendering are unavailable. Pytest failure
takes precedence; a render failure still fails an otherwise passing step.
No production workflow report or scientific output changed.

Validation:
- Test-first run: all 12 new tests failed before implementation, as expected.
- `pytest test_assertions.py -q --dir expected/reports -k actions_summary`:
  12 passed.
- Full `test_assertions.py` run: 106 passed, 1 failed. The failure in
  `test_coverage_fixture_selections_are_complete_and_fixed` is reproduced with
  the unmodified HEAD version of that test against the existing edited
  fixtures. Selected Plantago species disagree with recorded provenance.
  User-staged and unstaged fixtures/reference HTMLs were left untouched and
  excluded from the implementation commit. This failure remains unresolved.
- `PYTHONPATH=scripts python -m unittest discover -s scripts/tests -p
  'test_nf_test_workflow.py' -b`: 3 passed, including append preservation,
  fallback, stale evidence removal, retained summary and failure propagation.
- Real render CLI generated synthetic review examples at
  `/tmp/task16-summary-preview/selenium-summary.md`, `review.html`,
  `review.csv` and `test-report.json`. These are controlled examples, not a
  new browser or CI run. Manual summary/drift review remains pending.
- No browser, full Nextflow or remote CI run was needed for this renderer and
  CI plumbing change. No snapshot, flag or fixture acceptance was performed.

The latest planning addition was transferred from main without overwriting
prior task outcomes or accepted testing decisions. No extension hooks or
feature checklists apply. Close-out remains after code review. Task status
stays active while the existing fixture consistency failure and manual review
remain unresolved. The earlier recorded push rejection remains in force;
no push was retried. Explicit permission to push is still needed.


## Outcomes — new chart promotion, 2026-12-10

Section 12 was authorised through speckit-implement. The user explicitly
approved agent-written/run tests and browser validation on temporary copies,
retaining approval of real fixture changes. Planning commit on main:
`b8c5696`; implementation uses the existing task-16 worktree and branch.

`promote_charts` now distinguishes new paired chart keys from corrupt
half-baselines. New charts require membership acceptance and explicit initial
count-selection confirmation even with accept-all. Both entries are saved
only after acceptance. Declines, cancellation and malformed data remain
unresolved without partial writes. Prompts identify sample, role, target and
chart. Existing charts and tolerances are preserved.

Current selection validation resolves the latest matching
`provenance.chart_promotions` record, falling back to original
`database_coverage.chart_selection` only for unpromoted charts. The original
history remains intact. This fixes the stale-provenance test interpretation
behind the earlier Plantago failure without modifying any fixture or weakening
count/membership/position assertions.

Validation:
- Test-first regression run: 7 new-chart tests failed on the old code and
  5 rejection/half-baseline checks passed, confirming the missing behavior.
- Final `pytest test_assertions.py -q --dir expected/reports`: 127 passed.
- `PYTHONPATH=scripts python -m unittest discover -s scripts/tests -p
  test_nf_test_workflow.py -b`: 3 passed.
- Real browser validation uses Chrome/driver 158.0.8127.107 under
  `/tmp/task16-browser/`, with the documented binary overrides and
  `SELENIUM_NO_SANDBOX=1`. Source reports are the user's November 27 directory;
  external reference-data versions are not inferred from its date. Source
  hashes and selected count provenance are retained in each temporary fixture.
- No checked-in YAML, reference HTML, core expectation, flag baseline or
  snapshot was changed. No production report rendering or Nextflow code
  changed; a new p6 workflow report is not applicable.

Temporary fixtures, copied references, backups and machine-readable audit:
`/tmp/task16-newcharts-validation/`. Full affirmative-answer transcript:
`/tmp/task16-newcharts-validation.log`. These approvals apply to disposable
validation copies only. No automatic real-fixture promotion was performed.

No feature checklist or extension hooks apply. Public spec/docs/changelog
close-out remains deferred until code review. Task status remains active while
manual acceptance is outstanding. The prior push rejection is unchanged;
no push or PR creation was attempted without the required explicit permission.


All five real-browser promotion/reload/repeat checks completed successfully.
Samples 3/4/6/8/9 wrote respectively 2/4/2/2/2 assertion entries (the six
reported chart pairs); each second run reported no drift and wrote zero
updates. Independent audit verifies every pre-existing assertion value and
flex tolerance is unchanged. The six new paired keys exactly match the user's
reported failures. The temporary fixture changes are reviewable in
`/tmp/task16-newcharts-validation/fixture-review.html`, `.csv` and `.json`;
these show baseline additions, not a pytest result. Actual browser repeat-run
outcomes are in `results.json` and the transcript. Real fixture acceptance and
remote CI remain pending; implementation and available local validation are
complete.


### Initial implementation evidence, 2026-12-04

Implementation authorized and performed on 2026-12-04 in
`.worktrees/task-16-complete-selenium-report-assertions`, branch
`task-16-complete-selenium-report-assertions`.

- Removed the aggregate component from fixtures, collector orchestration,
  observations, schema and provenance. New fields now belong to the original
  input, overview, candidate, BLAST, publication, coverage, tree and TOI
  components. The field mapping and excluded overlaps are in
  `test/selenium/coverage.md`.
- Preserved every pre-task assertion value, type, tolerance, date and row.
  Additions were inserted into the original YAML text; original assertions
  were not regenerated. `test/selenium/consolidation.json` records the
  authoritative legacy assertions and discarded overlapping values,
  including differences within legacy tolerances and blank values.
- Recorded the brief's fixed selections in `test/selenium/hit_selection.json`.
  All 20 samples have exactly 20 selected hits except the two-hit sample.
  Every source missing-rank pattern is represented. Browser selection uses
  accession identity; expected detail records also verify original rank.
  Complete accession membership/order and later row values remain checked.
  Legacy first-hit cell and taxonomy assertions remain authoritative.
- Kept new source associations, flag 4, coverage membership and unavailable
  states, flag 5.3, chart series, displayed percentages, map outcomes and tree
  leaves in their established components. Added named publication rows for
  five samples with empty legacy groups, covering their empty source lists.
  New observations are associated with candidate or coverage target names.
- Verified all 20 source SHA-256 digests and compared new source values with
  the independent HTML audit. The audit treats equivalent decimal/scientific
  E-value notation numerically; literal browser expectations are unchanged.
  No core fixtures, flag files, snapshots, reference HTMLs or nested Selenium
  test fixtures changed. No production report code changed.
- Added grouped-field serialization/missing-field tests and selection guards.
  Browser mutations cover selected non-first alignment and taxonomy, an
  unselected hit accession, source accession, flags 4/5.3, a later country
  chart bar, a tree leaf, a missing section and an extra target.

Validation results are recorded below. Manual
user review of the new expectations and preserved drift remains pending.
Every close-out checklist item above is deferred under the brief's
`after-code-review` decision; no spec, public documentation, defect or
changelog close-out edits were made.

Final focused validation: 26 assertion/selection tests and all 10 browser
mutation tests passed. Both CI-gate regression tests passed. Python syntax,
new helper docstrings and `git diff --check` passed. The source suite completed
all 20 samples: 7 passed and 13 failed, with no collector errors. Its failures
are 102 preserved legacy differences and 31 selected-hit taxonomy differences
across four samples. No other new field differs from its audited source.
The known null-taxonomy rendering defect remains a failing regression by the
prior user decision; no sample, rank or check is skipped or marked xfail.

Full core nf-test remains unavailable locally: `nf-test.config` and
`test/core/nextflow.config` still contain `CUSTOMISE` paths, and
`test/core/refdata` is absent. Core validation needs the configured CI route.
No Nextflow files were edited. No extension hooks are configured.

Source evidence is in `/tmp/task16-final-source-validation/`; reference
evidence is retained separately in `/tmp/task16-final-reference-validation/`.
Each contains per-part pytest logs and merged JSON/HTML review artifacts.
`test/selenium/test-report.json` and `test/selenium/review.html` contain the
final source results, rendered with `python testkit.py render`.
Mutation evidence is in `/tmp/task16-final-mutations/`.
Earlier `/tmp/task16-revision-*` results are intermediate validation, not the
final evidence. New expectations and unresolved legacy drift still require
manual acceptance.

Final reference compatibility: all 20 samples completed, 1 passed and 19
failed, with no collector errors. Every legacy assertion passed against its
reference HTML. All 26,937 leaf differences belong to new fields derived from
the designated November reports; reference files were not refreshed. Each
validation directory also contains `summary.json` and
`classified-differences.json`, separating legacy, selected-taxonomy and other
new-field differences. Implementation and required available local validation
are complete; manual acceptance and close-out remain pending.
