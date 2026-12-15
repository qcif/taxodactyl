# Task 16 — Complete Selenium report-value assertions

**Status:** done
**Issue:** [#380 — Add selenium tests to replace nf-test assertions](https://github.com/qcif/taxodactyl/issues/380)
**Pull request:** [#396](https://github.com/qcif/taxodactyl/pull/396) (draft)
**Close-out:** after-code-review
**New scope (2026-12-14):** Section 18 checks first-hit taxonomy exactly.
**Implementation authorization:** Section 18 requested via speckit-implement. Leave changes uncommitted.
**Implementation authorization:** Section 17 requested through speckit-implement. Do not commit.
**Implementation authorization:** Section 16 implementation requested via speckit-implement. Leave changes uncommitted.
**Implementation authorization:** section 14 authorised on 2026-12-14 through speckit-implement. The user accepted the proposed fixture migration and requested the repeated-target change.
**Implementation authorization:** sections 1–4 authorised on 2026-12-04; section 5 on 2026-12-06; section 6 on 2026-12-07; sections 7–10 on 2026-12-08; sections 11 and 12 on 2026-12-10 through speckit-implement.
**Scope:** Add Selenium assertions for values exposed by the HTML workflow reports for all 20 core samples, complementing existing Selenium and core nf-test checks. Use assertions, not snapshots. Add new-field expectations from the supplied November 23 reports. Preserve existing Selenium assertion values, including blanks, except the explicitly superseded related/country chart assertions in section 6. For those charts, check complete unordered species membership and up to three fixed species counts with the existing ±10% integer tolerance.

## Overview

**The problem (#380).** The old scenario nf-test checked workflow results by
comparing file hashes. When a hash changed, nobody could see *what* changed.
The workflow's HTML report shows those same results in readable form, so the
plan is to check the report instead, using the Selenium browser tests.

**The fix.** For each of the 20 core test samples, the Selenium tests now
check every value the report displays: hit tables, candidates, flags,
publication sources, database coverage and tree labels. Coverage charts
change whenever the live databases change. For those, the tests check which
species appear, and the counts of three chosen species with a ±10% margin.
When a test fails, it writes a review page and a spreadsheet (CSV) naming each
differing field, plus a short summary in GitHub Actions. A promotion tool lets
the user accept reviewed changes into the expected values. Core nf-test keeps
its workflow-rule and raw-file checks.

**Where it stands.** Sections 1–13 are implemented and the code is on draft
PR #396. The user has reviewed and promoted drift from the November 27 reports
into the expected values. Remaining: code review, a CI run of the Selenium
suite, review of browser differences and close-out after code review.
Sections 14–15 are recorded in Outcomes.

This brief is the authoritative copy on the task branch.

**Requested addition (2026-12-10).** Include brief reasons beside failed or
errored sample IDs in the Selenium Actions summary, so the reader can quickly
recognise a familiar difference or identify something needing investigation.
Section 13 implements this addition; validation evidence is recorded in Outcomes.

## Source material

- User-supplied review, 2026-12-14: imports, declarative schema, shared
  comparisons, unexplained positions, default flake8, incomplete CI summary,
  missing hit-selection diagnostics, and oversized audit/fixture files.
- Testing and fixture-size decisions, 2026-12-14: implementer writes/runs
  automated checks; user reviews drift and approves fixture changes. Plan
  selected-hit detail plus full membership/order and counts, subject to
  review of the exact coverage tradeoff.

- Issue #380, read through the GitHub REST API on 2026-12-04 (`gh` unavailable). Its proposed removal of core ownership logic and CI failure propagation have already been implemented; do not repeat that work.
- `spec/tests.md`: TST-005, TST-024, TST-030–033, TST-035–040 and gap TST-G-011.
- `test/scenario_01/taxodactyl.workflow.nf.test.snap` and `test/scenario_01/taxodactyl.workflow.nf.test`: historical coverage inventory, not an expected-value source. The snapshot contains file hashes, not readable scientific expectations.
- `test/core/schema.yaml`, `test/core/CoreAssertions.groovy`, `test/core/taxodactyl.assertions.nf.test`, `test/core/expected/*.yaml` and `test/core/README.md`.
- `test/selenium/test_reports.py`, `test/selenium/conftest.py`, `test/selenium/lib/*.py`, `test/selenium/expected/*.yaml` and `test/selenium/README.md`.
- `.github/workflows/nf-test.yml`, `.github/workflows/build-pr.yml`, `scripts/tests/test_nf_test_workflow.py` and `.vscode/launch.json`.
- Source reports, two runs:
  - **November 23 (original source):** `/mnt/data/tests-wf-2/tests/2026-11-23_052042/tests/a6b58f1ab761dd04d3bfb3044ca4834/output`. Individual files are in `query_*/report_<sample_id>_2026-11-23_04_32_25.html`; the flat `reports/` directory is suitable for Selenium's `--dir`. Sections 4–6 and the hit selections derived their added expectations from this run.
  - **November 27 (current baseline):** `/mnt/data/tests-wf-2/tests/2026-11-27/reports`. The user's reviewed promotions (2026-12-09/10) accepted drift from this run into `test/selenium/expected/*.yaml` and `test/selenium/expected/reports/*.html`. Validation runs use this directory.
- Takes on the `tasks/todo.md` item from task 12 / PR #368 dated 2026-12-04: extend Selenium checks for every core sample, including flags 4/5.3, source accessions, coverage taxa/states/species and tree leaves. Remove that item when creating this brief.
- Planning uses existing repository specs and source directly: no configured feature directory was found on `main`. No synthetic feature documents are needed. `.specify/memory/constitution.md` applies; `.specify/extensions.yml` is absent, so there are no pre/post hooks.

## Preconditions

- Implementation of sections 1–15 has been authorised. Obtain a new instruction
  for additional scope; real fixture/reference promotion remains user-reviewed.
- Check the current branch and follow the isolated-worktree process when implementing. Follow `AGENTS.md`, including its writing standards and docstrings for new Python functions.
- Before Python commands, run `source scripts/venv/bin/activate`. This environment is absent in the planning checkout; prepare the documented environment before validation and record any unavailable checks. Selenium also needs the dependencies in `test/selenium/requirements.txt` and Chrome/driver support described in `test/selenium/README.md`.
- Verify exactly one source report matches each of the 20 top-level fixtures by `sample_id`; never match query numbering to fixture numbering. Preserve `test/selenium/expected/test/*.yaml`. Reference HTMLs in `test/selenium/expected/reports/` change only through a promotion the user has reviewed; the agent never replaces them.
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
`test/selenium/coverage.md` and its historical audit archive; update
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
the historical audit linked in `test/selenium/coverage.md`. Strict review/promotion continues to show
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

### 13. Explain failed samples briefly in the Actions summary (2026-12-10)

Extend `render_summary` in `test/selenium/lib/render.py`, using the saved
`drifted` records and `error_message` already present in
`test/selenium/test-report.json`. Build on section 11's summary and section
8's named diagnostics. Follow the writing standards in `AGENTS.md`.

- For each listed failed sample, show the affected component/assertion and
  available subject (table row/column, taxon, chart or selected hit), plus a
  short description of the mismatch. Distinguish membership changes, count
  differences outside tolerance, changed values and missing observations
  when the saved evidence supports that description.
- Reuse the existing diagnostic identities (`field_name`) rather than raw
  array positions alone. A suitable illustrative line is
  `sample_A: failed — coverage chart, taxon X: species membership changed`.
  Do not label a difference as a known issue or accepted drift automatically;
  the description helps the user make that judgement.
- Keep each sample to one compact bullet: at most three distinct reasons,
  each at most 180 characters before Markdown escaping. Show `+N more`
  when reasons are omitted. Preserve the current 20-sample limit and its
  omitted-sample count. Keep ordering deterministic, collapse line breaks,
  and escape sample names and reason text for Markdown/HTML.
- For errored samples, show a bounded first meaningful error line, without
  a traceback. For missing diagnostic details say `reason unavailable; see
  detailed artifacts`; do not invent a cause or omit the failed sample.
- Do not print full expected/observed structures, lists or long strings.
  Keep the complete evidence in `review.html`, `review.csv` and
  `test-report.json`, with the existing artifact pointer in the summary.
- Preserve counts, pytest status, incomplete-run warnings, artifact retention
  and append behavior in `.github/workflows/nf-test.yml`. The existing
  `test/selenium/testkit.py render --summary-out` interface is sufficient;
  no new browser collection or CLI option is required.

Dependency: existing saved diagnostics → concise renderer reasons → focused
verification → user review. No parallel work or new browser scenario is needed.

### 14. Address code review and reduce fixture duplication (2026-12-14)

The following scope was authorised on 2026-12-14. Follow `AGENTS.md`
writing standards and give every new Python function a docstring. Preserve
scientific values, legacy assertion behavior and existing tolerance bounds.
The fixture proposal below is the only proposed reduction in coverage;
its exact tradeoff and real fixture edits require user review.

1. **Break import cycles.** Move `open_tab`, `close_modal` and
   `coverage_subject` into a small dependency-light shared module, proposed
   `test/selenium/lib/report_helpers.py`. Update top-level imports in
   `test/selenium/lib/report.py`, `complete.py`, `candidate.py`, `additions.py`,
   `database_coverage.py`, `overview.py` and `toi.py` (all under
   `test/selenium/lib/`). The shared module must not import the report model
   or collectors. Move standard-library imports (`json`, `Path`, `hashlib`,
   `csv`, `io`) to module level wherever used in the scoped Python files.
   Retain a local import only with a concrete dependency reason.
2. **Declare schema policies directly.** In `test/selenium/lib/schema.py`,
   put added fields and their types directly in the component dictionaries.
   Declare `overview_tab.target_rows` as `target_rows` from the outset;
   remove the post-definition `setdefault` loop and reassignment. Verify
   the resulting schema has exactly the same keys and policies.
3. **Share comparison primitives.** Extract or reuse leaf traversal and
   row identity from `test/selenium/lib/table_assertions.py` in
   `test/selenium/lib/report.py:exact_differences`. Put `COUNT_FLEX`, the
   integer floor/ceil bounds and whitespace normalization in a shared,
   dependency-light module, proposed `test/selenium/lib/comparison.py`.
   Use it in `report.py`, `table_assertions.py`, `chart_assertions.py` and
   `test/selenium/conftest.py:_drift_records`. Replace repeated inline
   whitespace joins with a scalar helper; retain `names()` collection
   behavior. Preserve strict mode, missing/type/duplicate handling, row
   identities and the existing subtraction/addition rounding calculation.
4. **Explain table structure.** In `test/selenium/lib/additions.py`, name
   role-specific state columns and minimum row lengths in `coverage_targets`;
   relate them to actual report headers/templates and retain NA-row behavior.
   Explain that `overview_additions` omits the first TOI match because the
   legacy assertion already owns it, verifying that ownership before keeping
   the exception. In `test/selenium/lib/table_assertions.py:field_label`,
   replace the unexplained `+ 2` with a named offset for the taxon and match
   columns omitted from `cells`. Prefer shared layout constants where the
   projection and diagnostic label must stay aligned.
5. **Fix default lint findings.** Install and run flake8 with default rules:
   after root-level activation, run `python -m flake8 --isolated
   test/selenium scripts/tests/test_nf_test_workflow.py`. `--isolated` prevents
   repository/user configuration from relaxing the defaults. Fix long lines
   to 79 characters, unused imports (`SIMPLE_COMPONENTS` in
   `test/selenium/test_assertions.py`, `exact_differences` in
   `test/selenium/test_report_mutations.py`) and indentation/spacing findings.
   Do not add ignores, blanket `noqa`, or change assertions to satisfy lint.
6. **Account for every test in the Actions summary.** The existing command
   in `.github/workflows/nf-test.yml` runs `test_reports.py`,
   `test_assertions.py` and `test_report_mutations.py`, but
   `test/selenium/conftest.py` only saves results with a report fixture.
   Extend saved evidence and `test/selenium/lib/render.py` so the summary
   distinguishes report outcomes from assertion-tool and mutation outcomes,
   with node IDs and bounded reasons for non-report failures/errors. Avoid
   counting setup/call/teardown phases as separate tests; preserve teardown
   errors, collection errors, skips and incomplete-run visibility. A 20/20
   report table must never imply the entire pytest run passed when another
   test failed. Keep pytest status authoritative, old evidence readable,
   unavailable details explicit, Markdown escaped, and existing append,
   artifact retention and renderer-failure behavior. Adjust
   `test/selenium/testkit.py` and workflow artifact wiring only if needed.
7. **Explain missing hit selections.** In
   `test/selenium/lib/complete.py:hit_selection`, replace the bare `KeyError`
   with an actionable error naming the sample, the resolved
   `test/selenium/hit_selection.json` path and the documented procedure in
   `test/selenium/hit_selection.md` for adding a reviewed fixed selection.
   Do not silently sample hits or return an empty selection. Distinguish
   a missing sample entry from malformed JSON or an unreadable file.
8. **Retire bulky historical audit storage.** Repository search finds
   `test/selenium/consolidation.json` referenced by documentation and this
   brief, not runtime code. Plan its removal after preserving any unique
   source hashes, migration decisions and coverage evidence in fixture
   provenance or a concise `test/selenium/coverage.md` inventory. Explain
   where historical evidence can be recovered from Git. Update live links
   in `test/selenium/README.md`, `test/selenium/coverage.md` and this brief;
   historical Outcomes may explicitly describe the former artifact. Verify
   all consumers before deletion. There is no runtime need established for
   committing the full 23k-line audit as a maintained fixture.
9. **Propose compact fixtures without silently weakening coverage.** For
   `test/selenium/expected/*.yaml`, preserve full ordered hit accession
   membership (including duplicate detection), total row count, the existing
   first-hit assertions, and detailed rows/modal bodies for the reviewed
   fixed selections in `test/selenium/hit_selection.json`. Include first and
   last boundaries explicitly if they are not already selected; never
   silently reseed existing selections. Replace exhaustive `later_rows`
   values with selected rows only after the user reviews the proposal.
   State the lost detection precisely: changes to non-selected row cells
   would no longer fail unless another assertion covers them. Full membership,
   ordering, counts and selected-row values still fail on changes.
   For publication accession lists, retain complete source-to-accession
   associations; first-five or first/last sampling alone would lose that
   contract. Remove redundant representations or use compact serialization
   only where the same membership/association coverage survives. Any further
   accession sampling is a separate decision, not implied by this approval.
   Coordinate `test/selenium/lib/additions.py`, `complete.py`, `schema.py`,
   `promote.py`, `test/selenium/coverage.md` and serialization in `report.py`.
   Prepare temporary fixture proposals with per-sample size/line counts,
   retained selection IDs, coverage before/after and semantic diffs. Do not
   promote observed drift while changing representation. The user approved these edits on 2026-12-14. Preserve `expected/test/*.yaml` and reference
   HTMLs. This proposal supersedes sections 1/3/4's all-row-value requirement
   only after coverage-tradeoff acceptance, not merely a passing test run.

Dependency order: shared helpers/schema → collector/comparison cleanup →
focused regression validation; full-suite summary and missing-selection
messages can be developed independently. Fixture audit/proposal → user
coverage review → approved migration → browser and mutation validation.
These are implementation opportunities, not instructions to spawn agents.

### 15. Repeated related charts (2026-12-14)

The user accepted section 14’s proposal and asked for full species checks
only on the first related chart for the same target. Within each report use
PMI, TOI, candidate order and match target names ignoring case and whitespace
differences. Later `related/dbcov-plot` charts keep their own selections,
count tolerances and required presence. Keep all country memberships.
This supersedes earlier exhaustive hit-cell and related-chart requirements.
Test missing, duplicate and changed selected values, ignored unselected
changes, distinct targets, first occurrence and promotion round trips.
Close-out should reflect these limits in TST-030/031/033 and testing docs.

### 16. Review chart totals and source history (2026-12-14)

The user invoked speckit-implement and speckit-tasks for this review.
The user decided to remove `provenance.chart_promotions` completely.
This supersedes section 12's history requirement and the earlier section 16
proposal to keep a promotion log. The subsequent review also removes `chart_selection` entirely.
Store repeat lengths in `chart_species` and fixed counts in `chart_counts`.
Only file paths and digests belong in per-chart source overrides. Use Git
for history.

1. Keep section 15's order and target matching. In
   `test/selenium/lib/report.py` and `test/selenium/lib/chart_assertions.py`,
   check the exact number of plotted rows on each repeat using its own last
   reviewed membership length. During migration only, use the original
   recorded rows when no promotion exists. Retain the three fixed species/count pairs (all when smaller), chart
   presence, duplicate selected-name failures and existing count tolerance.
   An equal-size replacement of an unselected name may pass on repeats.
   Preserve full country and first-related membership. Keep the displayed
   species_total comparison separate with its existing tolerance.
2. In `test/selenium/lib/promote.py`, make a changed repeat total reviewable
   without requiring membership comparison or reseeding the selections.
   Keep explicit reselection if a selection disappears. A decline must leave
   the baseline intact. Report missing total evidence with sample and chart.
3. Remove `chart_promotions` from all `test/selenium/expected/*.yaml`
   fixtures and stop creating or consulting it in `test/selenium/lib/promote.py`
   and `test/selenium/lib/chart_assertions.py`. Keep the promotion command.
   Before removal, resolve the latest accepted selection for each role,
   target and chart. Keep current counts and exact repeat row totals in
   assertions. Discard selection positions and duplicated count metadata.
   Preserve
   partial updates without attributing unrelated fields to the latest HTML.
   Use Git for history. Do not introduce a replacement log. Update
   `test/selenium/test_assertions.py` to check current state and verify
   save/reload and repeat promotion never recreate the key. Review sharing
   identical active lists independently from any reduction in checks.
   Preserve separate country assertions and independent fixture ownership.
   The source registry remains a proposal. No automatic drift acceptance.
4. Total handling and source storage can be investigated independently.
   Verify their interaction before migration. Follow AGENTS.md and the
   existing validation and manual review boundaries.

### 17. Check hit count and existing selections (2026-12-14)

The user requested removal of the full ordered BLAST accession comparison.
This supersedes earlier hit membership and ordering requirements throughout
the brief, including section 14 and the historical selection notes. A change
confined to unselected interior accessions can pass if the count and checked
hits stay unchanged. Publication source accession lists remain exhaustive.

1. Follow AGENTS.md. Verify each existing row count, selected rank and
   accession against the fixture before removing the list. Preserve
   `test/selenium/hit_selection.json`, legacy first-hit checks, last row,
   selected cells, rank, alignment and taxonomy. Never reselect hits.
2. In `test/selenium/lib/additions.py` and `test/selenium/lib/schema.py`
   remove only `blast_modal.accessions`. Keep exact `row_count` based on all
   unfiltered rows. Remove that assertion and its provenance field from
   `test/selenium/expected/*.yaml`. Verify all other values are unchanged.
3. Validation in `test/selenium/test_assertions.py` and
   `test/selenium/test_report_mutations.py` covers count drift, selected
   and boundary changes, and same-size unselected replacements. Use
   disposable copies of Scenario_01 from `test/selenium/expected/reports/`.
   Update `test/selenium/README.md` and `test/selenium/coverage.md`.
   Run isolated flake8 on test/selenium before and after, review the
   semantic diff and run git diff --check. No reference HTML, nf-test
   snapshot, flag or publication baseline changes. No drift promotion.

### 18. Check first-hit taxonomy like every selected hit (2026-12-14)

This supersedes the separate first-hit taxonomy checks. Keep the first
row's other fields and alignment checks. Follow AGENTS.md.

1. Verify rank 1 and the accession against each of the 20 fixtures in
   `test/selenium/expected/*.yaml`. Move all eight original taxonomy values
   in displayed order into the rank-one `blast_modal.selected_details`
   record. Keep literal `No data`, fixed selections and all other values.
2. Remove the standalone taxonomy fields from `test/selenium/lib/schema.py`
   and their collector in `test/selenium/lib/candidate.py`. In
   `test/selenium/lib/additions.py` retain the complete details provided by
   `test/selenium/lib/complete.py` for every selection.
3. Validation in `test/selenium/test_assertions.py` and
   `test/selenium/test_report_mutations.py` checks all fixtures and proves
   that appending text to a rank-one value fails exact comparison using
   a temporary Scenario_01 copy. Review semantic diffs and run
   `python -m flake8 --isolated test/selenium` before and after and
   `git diff --check`. Preserve reference HTML and `expected/test/`.
   No changes to production rendering, nf-test snapshots or flags.

### 19. Make review failures readable (2026-12-14)

Implementation authorised through speckit-implement. Preserve the existing
leave-uncommitted instruction and after-code-review close-out decision.

- In `test/selenium/lib/render.py` and
  `test/selenium/lib/templates/review.html.j2`, omit the duplicate pytest
  call message only when it represents the displayed structured drift.
  Keep genuine setup, call and teardown errors visible and JSON unchanged.
- Display durations to three decimal places. Wrap field identities over
  multiple lines in `test/selenium/lib/static/review.css` and the template,
  reserving readable widths for expected and observed values.
- Render failed samples in a Markdown table with separate sample, outcome
  and reasons columns; separate individual reasons with line breaks.
- Explain assertion-tool, mutation and report suite counts beside the
  complete-run table, retaining every suite and authoritative exit status.
- Extend `test/selenium/test_assertions.py` for duplicate suppression,
  retained real errors, duration formatting, escaped field wrapping and
  summary layout. Run the assertion-tool suite and before/after
  `python -m flake8 --isolated test/selenium/lib/render.py
  test/selenium/test_assertions.py`, after activating the repository venv.
  Run `git diff --check` and inspect the complete change.
- Render saved `/tmp/task16-review-source/test-report.json` to
  `/tmp/task16-review-readability/review.html`, `review.csv` and `summary.md`
  using `test/selenium/testkit.py render`. No workflow report changes or
  browser collection changes; no p6 report regeneration is needed.
- Acceptance: one structured drift display, genuine errors retained,
  millisecond precision, readable field/value columns and summary rows.
  User reviews output and scientific drift; manual acceptance remains pending.
  No fixtures, reference HTMLs, flags or nf-test snapshots change.

### 20. Consolidate summary counts and failures (2026-12-14)

Implementation authorised through speckit-implement. This refines section 19
using the same approved renderer/summary automated-test allocation; user
reviews output and drift. Leave changes uncommitted. Issue #380 and
close-out after code review remain unchanged.

In `test/selenium/lib/render.py`, show one suite-count table and one failed
sample table. Suppress a repeated report failure only when its node ID and
outcome match a sample actually displayed in the sample table. Preserve
unmatched report failures, incomplete cases, helper/mutation failures and
collection errors in an additional-failures table. Omit empty sections.
When run evidence is absent/empty, explain that evidence is unavailable;
show recorded sample counts only as an explicitly labelled fallback, never
claim complete-run success or fabricate passing/zero-count suites.

Extend `test/selenium/test_assertions.py` for report-only and mixed-suite
runs, matching/unmatched failures, the 20-sample display limit, empty/missing
run evidence and retained nonzero status. Use section 19 lint/test commands
and regenerate `/tmp/task16-review-readability/summary.md` from the saved
20-sample source JSON. No fixture or scientific expected-value changes.
Close-out: extend section 19's `spec/tests.md` TST-040 and
`tasks/changelog.md` wording to cover consolidated counts and failures;
no new docs or defect edits required. Manual acceptance remains pending.

### 21. PR #396 collector review (2026-12-15)

Implementation authorised via speckit-implement. Extend the TST-036 plan in
spec/tests.md at close-out to cover actual tree membership, no-source alerts
and distinct match and coverage states. Follow AGENTS.md. First exercise
Newick-only changes, missing or swapped icons and fresh publication ingestion
in `test/selenium/test_report_mutations.py`. In `test/selenium/lib/complete.py`
observe parsed leaves including QUERY and encode the status SVGs. In
`test/selenium/lib/additions.py` append missing taxa without reordering
legacy rows and retain the empty-source alert. Compare only verified icon
and alert changes in `test/selenium/expected/*.yaml` against matching
`test/selenium/expected/reports/*.html`. Preserve all other baselines.
Run scoped default flake8 before and after, assertion and browser tests
with --dir expected/reports, review semantic differences and git diff --check.

## Testing decision

Section 21 (2026-12-15) — Agent writes and runs Selenium checks and updates
only verified icon and no-data expectations. User reviews drift. No HTML,
flag or nf-test snapshot updates.

Section 19: on 2026-12-14 the user chose agent-written/running automated
renderer and summary tests, with user review of rendered output and drift.
No scientific expected-value changes or baseline promotions are authorised.


Section 18 (2026-12-14) — The renewed implementation request covers the
specified migration of existing values and local assertion and browser
checks. The user retains review of drift and any new expected values.

Section 17 (2026-12-14) — The user authorised the implementer to remove
only the full BLAST lists and their field references from the 20 fixtures,
update the Selenium tests and run assertion and browser checks. The user
owns drift review and approval of any other expected-result changes.

For section 16 (2026-12-14), the implementation request covers local
assertion and mutation checks and verification of the equivalent fixture
migration. The user reviews drift and authorises changes to scientific
expectations. Leave the implementation uncommitted.

The agreed allocation for sections 1–12 below is unchanged. The renewed
implementation instruction covers section 13 and its focused validation.
Manual review and fixture acceptance remain with the user.

| Scope / decision date | Agent responsibility | User responsibility / baseline limits |
| --- | --- | --- |
| Original checks and consolidation, 2026-12-04/06 | Write assertions; run focused and browser checks; add missing expectations from the designated reports. | Review new expectations and drift. Preserve legacy values outside explicitly agreed migrations. |
| Coverage charts, 2026-12-07 | Implement full membership and fixed sampled-count checks; perform the scoped chart migration against designated November reports. | Review selected species, migrated expectations and drift. No core snapshot, flag or reference-HTML promotion is implied. |
| Sections 7–10, 2026-12-08 | Write/run promotion, named-difference, tolerance, CSV, browser-mutation and CI-artifact checks. | Review drift and approve real promotions. Section 9 changes comparison policy only, preserving expected numbers. |
| Actions summary, section 11, 2026-12-10 | Write/run renderer and workflow regression tests. | Review the summary and unexpected drift; no fixture changes are part of this scope. |
| New chart pairs, section 12, 2026-12-10 | Write/run regression tests and real-browser validation on temporary copies of the five reported samples. | Approve real fixture/reference changes and review drift. Temporary test acceptance is not real-baseline approval. |
| Review fixes, section 14, 2026-12-14 | Implementer writes/modifies and runs assertion, mutation, summary and CI regression checks; default flake8 audit explicitly requested now. | User reviews drift, exact fixture coverage tradeoff and proposed fixture changes; no automatic baseline promotion. Implementation authorised; fixture acceptance remains separate. |
| Brief failure reasons, section 13, 2026-12-10 | Write/run focused renderer and existing workflow checks with implementation. | Review summaries and drift. No fixture or expected-result updates are required or authorised. |

The user's reviewed promotions on 2026-12-09/10 (`02e22bd`, `d1c9b84`,
`02f8679`) are the manual acceptance of drift from the November 27 reports.
No test failure authorises automatic snapshot acceptance, flag-baseline
replacement or Selenium fixture/reference promotion. Those commits are not
blanket approval of differences found in later runs.

## Validation

Section 16, subject to testing decision. Activate the environment at the root
with `source scripts/venv/bin/activate`. Before and after edits run
`python -m flake8 --isolated test/selenium scripts/tests/test_nf_test_workflow.py`.
From `test/selenium/`, proposed checks are
`pytest test_assertions.py test_report_mutations.py --dir expected/reports`
and `pytest test_reports.py -k X_citri --dir expected/reports`. Use independent
inputs for added/removed unselected bars, a same-length substitution,
changed/duplicate/missing selected values, distinct targets, the first chart
and country charts. Test accepted/declined total changes and mixed-source
save/reload. Check semantic equivalence, sizes, default lint and git diff --check.

For section 13, once testing ownership and implementation are authorised:
extend existing `actions_summary` cases in `test/selenium/test_assertions.py`
to cover named mismatch reasons, multiple reasons and truncation, collection
errors, absent details, multiline/escaped text, deterministic output and
unchanged totals/status. Use independently constructed saved-result examples;
assert that large expected/observed payloads and tracebacks are absent.
Do not weaken existing failure or content assertions to obtain a passing run.

Activate `source scripts/venv/bin/activate` from the repository root, then run
`pytest test_assertions.py -q --dir expected/reports -k actions_summary` from
`test/selenium/`. From the root run
`PYTHONPATH=scripts python -m unittest discover -s scripts/tests -p 'test_nf_test_workflow.py' -b`.
Render controlled saved JSON examples with the existing CLI and retain input
JSON plus Markdown/HTML/CSV under `/tmp/task16-failure-summary-review/` for
manual inspection. Label these as synthetic evidence, not a browser or CI run.
The user should check that reasons identify recognisable fields, remain brief,
and lead to the full artifact evidence. Record manual review separately.

1. Capture existing fixture assertions before edits and compare them semantically afterward. Every original sample/component/group/row/assertion value, type and tolerance outside section 6 must remain unchanged. Audit the explicit related/country chart replacements separately against the designated source reports. Remove the superseded duplicate `report_values` component after moving its unique coverage into the established sections; compare legacy preservation against the pre-task fixtures, not against the duplicate additions. Verify that snapshots, core expectations and flag files have no diff, and that reference HTML changes come only from user-reviewed promotion commits.
2. Run all 20 reports after activating the repository environment and installing Selenium prerequisites. Use the current baseline (November 27); earlier dated Outcomes record runs against the November 23 source.

   ```bash
   source scripts/venv/bin/activate
   cd test/selenium
   pytest test_reports.py -v --dir /mnt/data/tests-wf-2/tests/2026-11-27/reports
   python testkit.py render
   ```

   Retain `test/selenium/test-report.json`, `test/selenium/review.html`, test output and the sample-by-field inventory for review. Existing assertion differences against this historical run may remain; classify and report them without changing baselines. New assertions must validate against independently reviewed source values.
3. Add focused regression tests in `test/selenium/test_assertions.py` for exact collection comparison, empty versus missing values, duplicate/extra/missing rows, wrong taxon associations and serialization. Run from `test/selenium/` with `pytest test_assertions.py -v --dir <source-reports-directory>` (the suite's conftest requires `--dir`). Use small controlled inputs; these tests verify failure behavior, not a second copy of extraction logic.
4. Demonstrate negative browser checks using disposable report copies under `/tmp`: change a non-first hit accession, one source accession, flag 4/5.3, a selected species' count in a related or country chart, and a tree leaf; remove a required section and add an unexpected target row. Each mutation must fail the appropriate new assertion and appear in the review output. Do not mutate source or reference reports.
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

### Review-fix validation for section 14

After implementation authorization, run from `test/selenium/` after activating
`scripts/venv/bin/activate` at the root:
`pytest test_assertions.py test_report_mutations.py -v --dir expected/reports`.
Run the workflow unit command in Validation above and the default flake8
command in section 14. Extend existing suites for shared tolerance boundaries
(0/1/5/100, bounds and one outside), strict/exact comparisons, type/missing
values, schema equivalence, row labels and missing-selection diagnostics.
Use independently specified expectations, not helpers under test.

Exercise actual pytest evidence collection with controlled passing report
cases plus a failing assertion test, a failing mutation test, setup/teardown
errors, collection failure, skipped tests and interrupted/missing evidence.
Verify totals, failing node IDs/reasons and authoritative nonzero status in
saved JSON and rendered Markdown. Retain workflow regression coverage for
append preservation, stale evidence cleanup, artifacts and render failure.
Save controlled previews under `/tmp/task16-review-summary/` for user review.

For approved compact-fixture proposals, use disposable copies to prove
extra/missing/duplicate/reordered accessions, wrong source associations,
changed selected/boundary row values and row-count changes are detected.
Explicitly demonstrate and document the non-selected-cell coverage loss.
Run all 20 source reports against the November 27 directory and checked-in
references separately, using the existing browser commands above. Record
browser/reference versions and unavailable runs. Retain semantic fixture
before/after comparisons and JSON/HTML/CSV evidence under
`/tmp/task16-review-fixtures/`; manual acceptance remains separate from passes.

## Test impact and manual review

Section 16 affects `test/selenium/test_assertions.py`,
`test/selenium/test_report_mutations.py` and possibly the 20 top-level
`test/selenium/expected/*.yaml` files. Inspect original and promoted sources,
resolved chart lists, selected values and exact totals in temporary comparisons
under `/tmp/task16-review-provenance/`. Compare JSON/HTML/CSV against section
15 evidence. Historical versions remain as recorded. No nf-test snapshot,
flag, core fixture or reference HTML changes. Leave new drift for review.

Section 14 affects the existing assertion-tool, browser-mutation and workflow
regression suites named above. Fixture proposals affect hit-row representation
in `test/selenium/expected/*.yaml` only after review; membership, provenance
and scientific expected values must remain accounted for. No changes are
planned to `test/selenium/expected/reports/*.html`, `test/core/expected/*.yaml`,
`test/core/flags/*.flag` or scenario nf-test snapshots. Unexpected drift in
any of these remains for manual user review, not automatic acceptance.

Section 13 affects summary output from `test/selenium/lib/render.py` and
focused tests in `test/selenium/test_assertions.py`; existing publication and
failure-propagation checks are in `scripts/tests/test_nf_test_workflow.py`.
The self-hosted `.github/workflows/nf-test.yml` already renders and appends
`test/selenium/selenium-summary.md`. No new workflow execution is needed to
generate a summary from saved evidence. No change is expected in
`test/selenium/expected/*.yaml`, `test/selenium/expected/reports/*.html`,
`test/core/expected/*.yaml`, flag baselines or scenario snapshots. Any newly
observed scientific drift remains for manual user review, without automatic
promotion. Automated checks are recorded below; manual summary review remains pending.

Expected changes include the scoped related/country chart migration in section 6 within `test/selenium/expected/*.yaml`, corresponding schema/collector/comparison support and focused assertion tests. `test/selenium/expected/test/` remains unchanged; `test/selenium/expected/reports/*.html` change only through user-reviewed promotion. `test/scenario_01/taxodactyl.workflow.nf.test.snap` is audit material only; other scenario snapshots, `test/core/expected/*.yaml` and `test/core/flags/*.flag` have no planned changes. Core keeps every rule check, sequence fingerprint and map filename check.

The handoff to the user includes source report paths/digests, available historical reference-data versions (unknowns explicitly marked), a fixture diff separating section 6's scoped replacements from preserved/additional assertions, full sample/field coverage inventory, Selenium JSON/HTML review output and separate old/new assertion failure lists. Inspect complete lists and taxon associations, explicit empty/NA outcomes, source groups, map presence and tree labels. Distinguish intended added coverage from live-data drift and suspected regressions. All new expectations and unresolved old-baseline differences require **manual user review**; no automated pass substitutes for it.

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

## Close-out

- [x] Sections 20–21. Document summary layout, parsed leaf membership,
  named no-data alerts and distinct icon states in TST-040–042 and
  `docs/automated_testing.md`. TST-043 covers chart promotion.

- [x] Section 19: update `spec/tests.md` TST-040 with readable failure
  summaries, suite explanations and retained error evidence; review layout documented
  in `docs/automated_testing.md` because the close-out skill excludes
  `test/selenium/README.md`. No tracked defect is resolved.
  Add a `tasks/changelog.md` entry for readable Selenium reviews (#380).
  Task lifecycle remains subject to existing review/close-out criteria.

- [x] Section 18. Document uniform exact taxonomy checks in
  `spec/tests.md` TST-030/031 and `docs/automated_testing.md`.
  Include in `tasks/changelog.md` (#380). No root README or tracked defect
  change applies. Keep the existing after-code-review handoff.

- [x] Section 17. Update `spec/tests.md` TST-030/031 and
  `docs/automated_testing.md` to describe exact hit totals and existing
  selected and boundary checks. Record the coverage change in
  `tasks/changelog.md` (#380). No defect or root README change applies.

- [x] Section 16. Document removal of the promotion log, total checks and provenance in
  `spec/tests.md` TST-030/031/033, `docs/automated_testing.md` and
  `tasks/changelog.md` (#380). `spec/defects.md` and root `README.md` —
  none, no tracked defect or invocation change. Use existing task handoff.

Close-out requested on 2026-12-15 after code review.

- [x] Section 14: update `spec/tests.md` TST-030/TST-031 with the accepted
  membership/selected-row coverage contract and its non-selected-cell limit;
  update TST-024/TST-040 with all-suite outcomes and failure diagnostics.
  Update `docs/automated_testing.md` with reading suite-specific failures and
  reviewing compact fixtures. Include review fixes in `tasks/changelog.md`
  (#380). `spec/defects.md`: None — no separate tracked defect identified.

- [x] Section 13: extend `spec/tests.md` TST-024/TST-040 with bounded,
  named per-sample failure/error reasons and full-artifact pointers; explain
  how to read them in `docs/automated_testing.md`. Add concise failure reasons
  to the task's `tasks/changelog.md` release note (#380). `spec/defects.md`:
  None — this addition does not establish a separately tracked defect fix.

- [x] `spec/tests.md` TST-030/TST-031: document report-value coverage in existing
  components, fixed diverse 20-hit detail selections (all when fewer), strict
  collection/empty/missing semantics, full unordered membership for first related and all country charts, named
  diagnostics, reviewed chart reselection and new paired-chart promotion,
  provenance resolution, and HTML/CSV schema/default paths.
- [x] `spec/tests.md` TST-033: document fixed first/middle/last count selections,
  rounded ±10% chart and explicitly mapped table-count tolerance, and strict
  promotion review. Preserve exact comparisons elsewhere.
- [x] `spec/tests.md` TST-036: retain core/Selenium responsibilities. Remove
  TST-G-011 only when the inventory and accepted evidence establish complete
  coverage; otherwise narrow it accurately.
- [x] `spec/tests.md` TST-024/TST-040: document CSV and
  `selenium-summary.md` retention, appended Actions summary counts, pytest-status
  authority and unavailable-results fallback, preserving CI failure propagation.
- [x] `docs/automated_testing.md` and `docs/nf-tests.md`: explain running checks,
  reading named differences and tolerant counts, locating HTML/CSV/JSON and the
  Actions summary, reviewing chart migrations/reselection/new pairs, and
  verifying accepted changes on repeat runs without replacing unrelated values.
  `README.md`: None — no top-level workflow invocation change.
- [x] `spec/defects.md`: None — TST-G-011 is tracked in `spec/tests.md`; no
  matching promotion defect ID was identified. Preserve unrelated defects,
  including P3-D-008 and the selected-hit taxonomy spin-off in `tasks/todo.md`.
- [x] `tasks/changelog.md`: “Expand Selenium report checks across all core
  samples; add stable coverage comparisons, reviewed chart promotion, named
  tolerant differences, CSV review and an Actions summary (#380).”
- [x] Task status: after code review and close-out, mark done, move the brief
  to `tasks/completed/16_complete_selenium_report_assertions.md`, and remove
  its entry from the task worktree's `tasks/active.md`.

Close-out never commits or pushes. The user reviews, commits and pushes those
edits, then adds the `closed-out` PR label.

## Completion criteria

- Section 16. Repeat charts enforce exact row totals and fixed selections.
  No fixture or promotion writes `chart_promotions`. Partial promotions
  preserve source attribution. No unrelated changes in
  resolved baselines. Record validation and pending manual review separately.

- Section 14: no import-cycle workarounds without a documented reason;
  declarative schema and shared comparisons preserve behavior; default lint
  passes; all-suite CI failures have actionable reasons; missing selections
  have actionable errors. The compact fixture coverage tradeoff and any real
  migration have explicit user acceptance. Historical audit evidence has a
  documented home. Record automated results and pending manual checks separately.

- Section 13 shows concise, meaningful reasons for failed/errored samples
  without dumping full comparisons; limits, escaping, missing-detail behavior
  and unchanged run status are verified under the agreed testing allocation.
  Implementation and manual review status are recorded separately. Implementation is complete; manual summary review remains pending.

- All 20 samples have explicit coverage of the report-visible fields in the inventory, including valid empty and unavailable outcomes; no missing extractor or absent expectation silently passes.
- New values come only from the designated reports with traceable provenance and user review; only section 6's superseded chart baselines are replaced, and core checks remain unchanged.
- Every related/country chart has complete unordered species membership and up to three fixed species-keyed count checks using the existing rounded 10% tolerance. Reordering does not retarget counts; review output groups missing/unexpected names and identifies count failures by species.
- Full-hit-table membership/order, selected-hit detail checks and negative validation demonstrate detection of changes beyond the first row/bar and of missing/extra data.
- Validation outcomes and unresolved legacy drift are disclosed, and manual user acceptance is recorded separately.
- Sections 7–10 are implemented and validated under the recorded testing allocation: reviewed chart reselection cannot produce invalid/partial baselines; row/column labels identify changes; only verified DB-count leaves gain tolerance; render produces and CI retains the specified CSV alongside HTML.
- The 2026-12-08 testing allocation is recorded; manual drift acceptance remains separate from implementation and automated validation.

- Section 11 appends a concise Selenium summary without overwriting core
  assertions; counts and sample IDs match current evidence, missing/incomplete
  results are explicit, and existing CI failure propagation is preserved.
  Focused test evidence and the user's summary/drift review are recorded
  separately.

- Section 12 allows explicitly accepted new chart pairs to survive save/reload
  and pass against unchanged observations; repeat promotion is a no-op for those
  pairs. Rejected/invalid evidence remains unresolved without partial writes.
  Current selection provenance is consistent and unrelated baselines remain
  intact. Automated evidence and manual acceptance are recorded separately.

- Every close-out item is ticked or has a reason; close-out takes place after code review.

## Risks and limits

- Historical source HTMLs and checked-in reference HTMLs can differ from both each other and current code. Preserve the distinction in evidence and never refresh legacy baselines to reconcile it.
- Some internal coverage states may share a visible message. Assert the visible contract and document ambiguity rather than asserting hidden JSON through Selenium. If a value is not exposed, do not modify production templates without a separate scope decision.
- Some source states may not occur in the 20 reports. Record that limit and test comparison failure behavior with controlled inputs; do not invent a source-derived baseline for an absent case.
- Validation uses the task worktree environment at `scripts/venv/bin/activate`.
  Test results are dated in Outcomes.
- Evidence directories cited in Outcomes (`/tmp/task16-*`) are temporary and
  may not survive a reboot. The checked-in record is the Outcomes text,
  `test/selenium/coverage.md` (including its Git archive recovery command) and fixture
  provenance.

## Selected hit details (2026-12-04 revision)

Select **20 hits per sample**, or every available hit when fewer than 20 exist. These are fixed accession/rank selections from the designated historical reports, not a fresh runtime sample. Continue checking the full hit-table membership and order for every sample; the cap applies only to opening alignment/taxonomy detail panes. Preserve the legacy first-hit assertion separately.

Selection prioritises every available missing-rank pattern, then new species, HSP counts, strand combinations and gapped/ungapped alignments, then numeric spread in identity, query coverage, alignment length, bitscore and subject length. Start with the first hit and representatives of each missing-rank pattern; fill remaining slots by maximum new categorical coverage, breaking ties by maximum minimum normalised numeric distance from selected hits, then original rank. This is a reproducible diversity heuristic, not a claim of a unique mathematical optimum. `test/selenium/hit_selection.md` gives a reason and source measurements for each selection.

`Missing ranks: none` means all eight displayed taxonomy ranks are populated. Partial missing ranks should display `No data` for those ranks. `all` means the source has no populated displayed ranks; inspect the browser outcome rather than assuming it renders successfully. The historical template indexes `TAXONOMY[accession][rank]` directly, so a null record can raise a JavaScript error. Record that as an unavailable/broken detail state with evidence; do not manufacture a populated taxonomy or silently skip the selected hit. Any production fix needs separately authorised scope.

For each selected hit, assert its accession, all displayed HSP alignments and metrics, and all eight displayed taxonomy ranks (including literal `No data` where rendered). Key by accession and verify original row rank; do not select by rank alone after sorting. The source values in `test/selenium/hit_selection.md` justify selection; they do not replace independently reviewed fixture expectations.

The per-sample selections, with source digests, measurements and the reason for each pick, are in `test/selenium/hit_selection.md`. The fixed accession/rank list the tests use is `test/selenium/hit_selection.json`.

## Outcomes

### Current state and historical evidence

Implementation authorization is recorded in the header and Testing decision.
The dated entries below preserve what was implemented, tested and blocked at
each stage. Their past status, authorization and push statements are historical;
the Overview, header and the latest entry describe the current state. In
particular, the later new-chart revision resolves the stale Plantago
provenance-check failure noted in the Actions-summary entry.

The branch was rebased onto main on 2026-12-10, so some commit IDs in the
older entries no longer exist. Their rebased equivalents:

| Cited in older entry | Now | Commit |
| --- | --- | --- |
| `c683fab` | `7433c71` | Initial exact Selenium assertions (2026-12-04) |
| `368367b` | `c613522` | Consolidation and diverse hit selection (2026-12-06/07) |
| `de3d360` | `edfee5c` | Branch head before the coverage-chart revision |
| `892a497` | `7179396` | Coverage charts by species with sampled counts |
| `ece4781` | none | Merge of main; removed by the rebase |

### Consolidation and report coverage, 2026-12-06

Initial implementation was authorised and performed on 2026-12-04 in the
task branch and worktree. The following consolidation retains that work.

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


### Coverage-chart revision, 2026-12-07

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

### Review and promotion revision, 2026-12-08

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


### Actions summary, 2026-12-10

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


### New chart promotion, 2026-12-10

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


### Reviewed promotions, push and PR, 2026-12-09/10

The user reviewed and promoted drift from the November 27 reports
(`/mnt/data/tests-wf-2/tests/2026-11-27/reports`) into the real fixtures.
This is the manual acceptance the earlier entries record as pending:

- `02e22bd` (2026-12-09): `test/selenium/expected/1_512503_1_Andrew.yaml`.
- `d1c9b84` (2026-12-10): 19 fixtures in `test/selenium/expected/*.yaml` and
  19 reference HTMLs in `test/selenium/expected/reports/`.
- `02f8679` (2026-12-10): 7 fixtures, including the six new chart pairs from
  section 12 (samples 3, 4, 6, 8 and 9). All six chart keys are now in the
  real fixtures.

The branch is pushed to `origin/task-16-complete-selenium-report-assertions`
and is draft PR [#396](https://github.com/qcif/taxodactyl/pull/396). The earlier
push-approval blocker no longer applies. Status set to `awaiting-close-out`
by user decision on 2026-12-10. The current validation baseline is the
November 27 run.

Checks on 2026-12-10, after the promotions:

- `pytest test_assertions.py -q --dir expected/reports`: 127 passed, including
  the fixture-selection provenance check against the promoted fixtures.
- `PYTHONPATH=scripts python -m unittest discover -s scripts/tests -p
  'test_nf_test_workflow.py' -b`: 3 passed.
- No diff against main in `test/core/`, scenario snapshots, `spec/`, `docs/`,
  `scripts/src/` or `tasks/changelog.md`.
- `git diff --check` reports trailing whitespace in promoted reference HTMLs
  (for example `16_Scenario_04.html`). These are generated files; left as is.
- PR checks on `02f8679`: build and Python tests passed; `nf-test` was skipped
  (draft PR); `close-out` fails as expected until close-out is done.

Not yet run: the full browser suite against the November 27 reports after the
promotions, and the Selenium suite in CI. Both are needed before code review
can rely on a clean or fully classified run.

The per-sample hit-selection tables moved from this brief to
`test/selenium/hit_selection.md` unchanged.


### Brief failure reasons, 2026-12-10

Implemented section 13 following the user’s renewed instruction to implement
the Selenium failure summary in nf-test. The existing render CLI and workflow
append/retention paths already publish the summary; no workflow YAML change
was necessary. Failed samples now show named mismatch reasons, with at most
three distinct reasons of 180 characters each and an omitted-reason count.
Collection errors show a bounded meaningful line. Missing details stay visible;
Markdown/HTML escaping and the existing 20-sample limit are preserved.

Validation:
- Test-first run: 5 new cases failed and the existing 12 summary cases passed.
- Focused summary tests: 17 passed. Full assertion-tool suite: 132 passed.
- Existing nf-test workflow regression checks: 3 passed, covering append,
  artifact retention and failure propagation.
- Synthetic saved JSON rendered through the real CLI into Markdown, HTML and
  CSV under `/tmp/task16-failure-summary-review/`. This is synthetic evidence,
  not a browser or remote CI run.

No fixture/reference promotion or production report change was needed.
Manual summary review and the previously recorded browser/CI validation remain
pending. No extension hooks apply. Close-out remains after code review; the
task stays awaiting-close-out and the close-out check will fail until then.

### Review planning and lint audit, 2026-12-14

Section 14 added from the user's review. Testing allocation: implementer
writes/runs automated checks; user reviews drift and approves fixture changes.
User approved planning a selected-hit detail reduction with full membership,
order, associations and counts, subject to reviewing the exact coverage
tradeoff. Implementation authorization remains pending explicit instruction.
Only this task brief changed; no code, workflow, fixture or baseline was edited.
Task is active and already listed in `tasks/active.md`; no index change or
new out-of-scope item is needed. Close-out remains after code review.

Installed flake8 7.5.0 into the activated repository environment using
`uv pip install --python scripts/venv/bin/python flake8`; `python -m pip`
was unavailable. Ran default rules with
`python -m flake8 --isolated test/selenium scripts/tests/test_nf_test_workflow.py`.
Exit 1: 415 findings (407 E501, 2 F401, 2 E128, 2 E306, 1 E127, 1 E303).
These are whole-scope findings, not a count of newly introduced violations.
Full log: `/tmp/task16-review-flake8.log`. No automated tests/browser suite
was run for this planning-only revision. `.specify/extensions.yml` remains
absent, so no pre/post hooks apply. No commit or push was made.


### Review fixes and repeated targets, 2026-12-14

The user accepted the temporary compact fixture proposal and requested
selection-only checks for repeated related targets. The earlier full-row
requirement now applies to first, last and selected rows. Of 8,190 rows,
20 keep first-row checks and 374 keep full later-row values. Changes only to
non-accession cells on the other 7,796 rows may pass. All ordered accessions,
row counts, 382 fixed modal selections and source associations are retained.
No boundary-only modal selections were added.

Full related membership is checked on 32 first occurrences. The remaining
13 related charts use their own selections only. Non-selected species
changes in these charts can pass. The 21 country charts retain full
membership. Targets are local to each report, matched case-insensitively
after collapsing whitespace in PMI, TOI and candidate order. Both collection
and promotion retain fixed species and the original rounded count bounds.
No actual observed differences were promoted.

The 20 YAMLs went from 4,567,359 bytes and 133,932 lines to 2,774,221 bytes
and 68,204 lines. An independent comparison with HEAD confirmed only the
approved projections, hit field provenance and 13 membership markers changed.
All source and reference files matched uniquely by sample ID. Nineteen pairs
are byte-identical. SME25-221 differs. File sizes, paths and SHA-256 digests
are in /tmp/task16-review-fixtures/migration.csv. The proposal and exact
removed accessions remain in proposal.json there. No core, reference HTML,
test-only YAML or snapshot changes. The historical audit (23,235 lines)
is recoverable using the Git command in test/selenium/coverage.md. That
inventory retains the source digests, missing ranks and migration decisions.

Shared helpers remove collector import cycles. Shared traversal, row
identities, layout constants, scalar normalization and count bounds replace
duplicate logic. Verified first TOI match ownership in OverviewCollector.
The declarative schema matched all original keys and policies before the
approved hit-field changes. Missing selections identify the sample, file
and documented repair. The run summary keeps per-node phase evidence,
suite outcomes, collection errors and incomplete tests, with pytest status
authoritative. Older JSON still renders. No production report change or
Nextflow edit was required.

Validation after activating scripts/venv/bin/activate:

- Default lint with python -m flake8 --isolated test/selenium
  scripts/tests/test_nf_test_workflow.py went from 415 findings to zero.
  git diff --check passed. No lint exceptions were added.
- 146 assertion tests and 22 real browser mutation tests passed. The
  combined run included 145 assertion tests and 21 mutations. The final
  assertion run includes an additional promotion round trip, and a separate
  browser test changed selected, last and unselected cells together.
- Three test_nf_test_workflow.py unittest checks passed. Real subprocess
  tests verified mixed outcomes, setup/teardown, collection failure,
  skips, interruption and fail-fast. Controlled JSON, Markdown, CSV and
  HTML are under /tmp/task16-review-summary/test_all_suite_evidence0/.
- The approved reduction and repeat policy each failed focused tests before
  implementation. The policy applies on parsing and serialization, and a
  first chart incorrectly marked selections_only fails with context.
- Chrome and ChromeDriver 158.0.8127.107 from /tmp/task16-browser/ were used
  with explicit binary overrides and SELENIUM_NO_SANDBOX=1. External data
  versions for November 27 were not inferred. Remote CI and manual review
  remain separate. No feature checklist or extension hooks apply.

Full browser results against the November 27 source directory and checked-in
references separately were identical. Each run returned pytest status 1
with 15 passes, 5 failures and no collector errors. The source run also
reported two pytest cache write warnings. Evidence is in
/tmp/task16-review-source/ and /tmp/task16-review-reference/ (test-report.json,
review.html, review.csv, summary.md and pytest.log).

For all five failures, the original code and fixtures from 98a4102 reproduced
every retained difference against reference HTML identical to the source.
Compared individual JSON difference records with the controls under
/tmp/task16-review-original/ (first-two.json and test-report.json). Each run
has 48 differences, all previously present. Only the repeated TOI Pseudococcus
membership difference disappeared. MG220521_3 has 13 coverage differences
including absent country charts. Scenario_04 has 4 coverage and 7 selected
detail differences. MP23-0432_matK, 512503_1_Andrew and
barcode84_contig1_PE250203-B_REP1_KAPA each have 8 selected detail differences.
No selected row, accession, count-of-hit-rows or publication regression.

Full comparisons ran with the migrated fixtures. Subsequent changes shared
existing collector layout constants and added parse/save policy enforcement.
The final focused tests exercised parsing all 20 fixtures and the extra
browser boundary mutation used the final hit projection. The full runs were
not repeated after those changes. Task remains active pending drift review.
No automatic promotion, push, merge or close-out. PR #396 remains a draft.


### Section 16 review, 2026-12-14

Read-only audit of 4755983. Sample 8 checks all 43 Xanthomonas citri names
for PMI. TOI and candidate use selections_only with three counts each.
The legacy displayed total has ±10% tolerance. It cannot stand in for exact
chart length. For 12 of 13 repeats, chart_promotions supplies the reviewed
length. The remaining MG220521_3 TOI chart records 187 original rows but
the separate displayed total expects 191. Preserve both meanings.

Across 20 fixtures, 229 source records resolve to 35 distinct pairs within
fixtures. Fifteen fixtures use multiple sources. All 37 latest promoted
lists with full live assertions match their corresponding lists in order.
Including historical promotion entries, 102 lists have 29 distinct ordered
values within fixtures. Source references and shared identical lists can
remove duplication without deleting promotion history. Default pre-edit
flake8 passed. No extension hooks configured. Testing allocation pending.

Sample 8 clarification. The same ordered 43-name list appears five times
in chart_promotions and three more times in active chart_species assertions.
All five charts describe the genus Xanthomonas. The later removal decision below supersedes the proposal to
share all eight occurrences. The current full comparisons are for PMI X. citri, candidate
X. sp. WG16 and candidate X. axonopodis. Sharing storage does not itself
reduce those three checks. If the intended comparison unit is the reviewed
list across targets, use the first chart as its owner and check exact totals
and selected counts on the remaining four. Never decide which checks to skip
by comparing observed values or by assuming genus alone implies identical lists.


### Membership duplication audit and decision, 2026-12-14

The user requested removal of `chart_promotions` and a repository-wide audit.
This is a planning record. The YAML and test code at `4755983` are unchanged.
All 76 tracked YAML and YML files were parsed, including all 23 Selenium
fixtures. Compared whole lists after collapsing whitespace and ignoring
order while retaining multiplicity. Every matching group was also identical
in literal spelling and order. No list contained a duplicate name.

The 102 lists contain 22,293 name entries and represent 28 distinct lists
globally (29 if counted separately per fixture). All 49 promotion lists
have active equivalents. Removing the log eliminates 12,617 name entries.
The 53 active lists contain 9,676 entries. Within files, 24 remaining
copies repeat another active list, representing 4,462 redundant entries.
One more copy matches across files. The 13 selections_only markers are
excluded from the list counts. They still require reviewed row totals.

Every repeated list is shown below. Numbers are fixture filename prefixes.
The two count columns distinguish historical copies from actual assertions.
The role column follows the active charts in fixture order. A repeated
role means separate targets. Files 2 and 9 share the same 22-name related
list, with three active copies in 2 and one in 9.

| Fixture | Chart | Names | Promotion copies | Active copies | Active roles |
| --- | --- | ---: | ---: | ---: | --- |
| 1 | related | 72 | 3 | 2 | pmi, candidate |
| 2, 9 | related | 22 | 5 | 4 | pmi, candidate, candidate, candidate |
| 3 | related | 3 | 3 | 2 | pmi, candidate |
| 4 | related | 6 | 2 | 1 | pmi |
| 6 | related | 216 | 1 | 1 | candidate |
| 7 | related | 30 | 1 | 1 | candidate |
| 8 | related | 43 | 5 | 3 | pmi, candidate, candidate |
| 11 | country | 27 | 0 | 2 | pmi, toi |
| 12 | related | 245 | 1 | 1 | pmi |
| 12 | related | 113 | 1 | 1 | toi |
| 13 | related | 35 | 4 | 2 | pmi, candidate |
| 13 | country | 9 | 0 | 4 | pmi, toi, candidate, candidate |
| 14 | country | 25 | 1 | 1 | toi |
| 14 | related | 497 | 1 | 1 | toi |
| 16 | country | 22 | 5 | 5 | pmi, toi, toi, toi, candidate |
| 16 | related | 182 | 5 | 4 | pmi, toi, toi, toi |
| 17 | related | 991 | 2 | 1 | pmi |
| 17 | country | 1 | 0 | 2 | pmi, toi |
| 18 | related | 1702 | 4 | 3 | pmi, toi, candidate |
| 20 | related | 119 | 3 | 2 | toi, candidate |
| 20 | country | 24 | 1 | 1 | candidate |
| 20 | related | 598 | 1 | 1 | candidate |
| 20 | country | 5 | 0 | 3 | toi, candidate, candidate |

Five lists occur only once. They have 187 names in fixture 11, 13 and 3
in fixture 12, and two distinct single names in fixture 7. No other
species membership groups were found. The separate core map filename
membership checks repeat only an empty list in fixtures 5, 9 and 10.
Each is a valid independent absence check. No core change is proposed.
The temporary per-occurrence inventory is `/tmp/task16-membership.csv`.

### Section 16 implementation and validation, 2026-12-14

Repeated related charts now require their own exact plotted row count and
fixed selections. This applies to 13 charts. All 32 first related charts
and 21 country charts retain full membership checks. Replacing an unselected
name on a repeat can pass if the total stays unchanged. The displayed total
keeps its separate tolerance. MG220521_3 retains 187 plotted rows and a
displayed baseline of 191.

Migrated all 49 reviewed records into the current coverage selections and
removed the promotion log. Each record retains its source, digest, counts
and positions converted to one-based indexing. Promotion updates only the
reviewed chart. A row total change requires review and a missing selected
species requires explicit reselection. Ingest records totals for new charts.

Compared all 20 report fixtures with 4755983. All parsed component values
match. Verified every migrated selection, total and source against the old
record. Sixteen files changed. YAML aliases remove 24 duplicate lists
within files, reducing the corpus from 2,774,221 to 2,288,049 bytes including
log removal. Loading gives each chart an independent list. Sample 8 stores
the 43-name list once. Its three distinct targets retain full checks and
the two X. citri repeats each check 43 rows and three selected counts.

Local checks passed. The combined run passed 148 assertion tests and 23
browser mutations. The expanded assertion suite passed all 151 tests.
The X. citri report passed on the final code. After correcting the test
helper's role label, reran the TOI mutation and verified its JSON identifies
the TOI row. Evidence is under /tmp/task16-review-provenance/ in regression,
final.log, final-citri and role. Default isolated flake8 and git diff --check
passed. No extension hooks apply.

The full 20-report browser run was not repeated for this revision. The
earlier five reports with drift remain for manual review. No scientific
expectations or reference reports were promoted. Task 16 remains active
and uncommitted. Close-out follows code review.


### Section 16 follow-up — remove selection metadata, 2026-12-14

The user removed the requirement to store selections in provenance.
This supersedes the intermediate migration above. Removed `chart_selection`
from all 20 fixtures, including empty entries. All 13 repeated charts now
use a `rows` mapping in `chart_species`. Only `chart_counts` stores selected
species and counts. No position, observed count or promotion flag remains
in chart provenance.

Charts inherit the coverage component source. The `chart_sources` mapping
overrides the source separately for membership and counts when needed.
A partial update preserves the source of the untouched field. Verified the
effective file path and SHA-256 for both fields of all 66 charts. Compared
the complete YAML documents before and after the migration, allowing only
the changed source structure and repeat length representation. All values
matched. The 20 fixtures now occupy 2,252,370 bytes.

All 151 assertion tests passed, including a repeat check with provenance
removed. Four focused Chrome tests passed for X. citri and mutations of
first-related, country and repeated-related charts. Logs are in
/tmp/task16-flat/tests.log and /tmp/task16-review-flat/browser/pytest.log.
Isolated flake8 and git diff --check passed. No drift was accepted and
nothing was staged or committed.


### Section 17 preflight, 2026-12-14

On fdf8012 all 20 BLAST row counts matched the full lists, covering 8,190
rows. Every selected row and detail matched its recorded rank and accession.
The 382 existing detail selections and separately checked boundaries can
stay fixed. Pre-edit `python -m flake8 --isolated test/selenium` passed.
No extension hooks or feature checklist apply.

### Section 17 implementation and validation, 2026-12-14

Removed the BLAST accession array from the projection, schema, 20 report
fixtures and their field inventories. Compared parsed fixtures after dropping
only those two entries from each original. All other values matched. Size
fell from 2,252,370 to 2,128,221 bytes. The exact count, first and last hits,
382 fixed detail selections and publication source associations remain.
Unselected interior accessions can change without detection if the count and
checked values stay unchanged.

The new compact-hit test first failed on the extra accession array. All
151 assertion tests then passed. Six focused Chrome checks passed against
the checked-in Scenario_01 report and disposable mutations covering row
removal, selected alignment and taxonomy, source accession, and selected,
unselected and last-row edits. Evidence is under /tmp/task16-review-hits/
in assertions.log, pytest.log, review.html, review.csv and summary.md.
The full browser suite was not rerun. Prior drift remains for user review.

Reviewed the diff. Post-edit python -m flake8 --isolated test/selenium
and git diff --check passed. No hooks applied. No drift promotion, staging,
commit or close-out. Task 16 stays active pending review.


### Section 18 preflight, 2026-12-14

All 20 fixtures at 14ab83a select rank 1 with the same accession as the
original first row. All eight values are available in each fixture. The
three examples under expected/test remain outside the migration. Pre-edit
isolated flake8 passed. No extension hooks or feature checklists apply.

### Section 18 implementation and validation, 2026-12-14

Moved 160 original taxonomy values into the first selected detail in
20 fixtures. All selected hits now use the exact comparison for taxonomy.
Removed the separate substring fields, collector helper and rank-one
exception. The first row's other checks and fixed selections are unchanged.
Compared the parsed fixtures against 14ab83a and verified all moved values
and all remaining data. Total size fell from 2,128,221 to 2,125,661 bytes.

Both new regression checks failed before implementation. All 152 assertion
tests and five focused Chrome tests then passed, including the Scenario_01
mutation appending text to the first species. A separate browser audit
matched the rank, accession and eight taxonomy values for the first hit in
each of the 20 checked-in reference reports. Evidence is in
/tmp/task16-review-taxonomy/ (assertions.log, pytest.log, first-hits.log
and rendered review artifacts). The full report suite was not repeated.

Reviewed the diff. python -m flake8 --isolated test/selenium and
git diff --check passed. No hooks applied. No drift promotion, reference
HTML or example changes. Task 16 remains active for manual review and
after-code-review close-out. Changes are uncommitted.


### Section 19 implementation and validation, 2026-12-14

Implemented the presentation changes in `lib/render.py`, the review template
and CSS. Duplicate drift messages are suppressed only for failed outcomes
with structured differences and the recognised drift message format. Genuine
errors, including teardown failures alongside drift, remain visible. JSON
and CSV evidence are unchanged. Durations display three decimal places;
field paths wrap at separators and component/subject boundaries. Field,
expected and observed columns each receive 30% of the table width.
Failed samples now use a table with line breaks between reasons. The full-run
summary explains assertion tools, mutations and reports as test-case counts.

Validation:
- Before/after `python -m flake8 --isolated test/selenium/lib/render.py
  test/selenium/test_assertions.py`: clean final result; introduced line-length
  finding corrected. Repository venv activated for Python commands.
- `pytest test_assertions.py -q --dir expected/reports` from `test/selenium`:
  **158 passed**. Log: `/tmp/task16-readability-tests.log`. Six new cases
  cover duplicate suppression, real errors, escaping, wrapping, duration and
  summary explanations/layout. Existing summary expectations changed only
  for the requested table layout. Initial test invocation used an unsupported
  JSON option; rerun with supported arguments. A table-cell extraction mistake
  in a test was corrected before the passing run.
- Rendered `/tmp/task16-review-source/test-report.json` using
  `python test/selenium/testkit.py render` with `--pytest-status 1`,
  `--out /tmp/task16-review-readability/review.html` and
  `--summary-out /tmp/task16-review-readability/summary.md`.
  Outputs: `review.html`, `review.csv`, `summary.md` in that directory.
  Saved evidence records 20 samples, 15 passing and 5 failing. This is a
  presentation rerender, not a new scientific/browser collection run.
  The initially selected taxonomy JSON contained a later one-sample run;
  used the full source-run evidence instead. Created the output directory
  after the first render reported it missing.
- Viewed the preview in local Chrome 158.0.8127.107 with explicit browser and
  driver overrides under `/tmp/task16-browser/` and no-sandbox mode. Default
  Chrome discovery was unavailable. Screenshot: `review.png` beside the
  preview. First drift row column widths: 331/110/331/331 pixels at a
  1280-pixel viewport, with no cell overflow. Zero duplicate error boxes.
- Reviewed the full diff for escaping, genuine-error retention and unchanged
  comparison/fixture semantics. `git diff --check` passed. No hooks configured.

No scientific expectations, reference reports, snapshots or flags changed.
Manual output/drift acceptance remains pending. Task stays active for the
existing review and after-code-review close-out requirements. Changes remain
uncommitted as instructed; no push, PR update or merge performed.

Reviewer description for this follow-up to draft PR #396:

**What changed and why**: Make Selenium failure reviews readable by removing
repeated drift messages, formatting durations, wrapping long field names and
putting failed samples in a table. Explain the full-run suite counts.

**Main files**: `test/selenium/lib/render.py` (summary and duplicate handling),
`test/selenium/lib/templates/review.html.j2` and `lib/static/review.css`
(layout), `test/selenium/test_assertions.py` (regression coverage).

**How it was tested**: 158 assertion-tool cases pass; scoped default flake8
and diff checks pass. Rendered saved full-run evidence and inspected in Chrome.

**Review focus**: Check preview readability and retained genuine errors.
Scientific drift remains for user review; no expected values changed.

Closes #380


### Section 20 implementation and validation, 2026-12-14

The summary now has one suite-count table, followed by one failed-sample
table. Additional failures use a separate table only when needed. A report
failure is omitted there only when the exact node ID and outcome already
appear among the displayed sample rows. Unmatched/different report outcomes,
incomplete tests, helper/mutation failures and collection errors stay visible.
Only suites actually present receive explanatory text. Empty sections are
omitted. Missing/empty run evidence gets an explicit diagnostic naming
`test-report.json` and asking for a rerun. Available legacy sample counts
are labelled as recorded samples only; they cannot imply a complete-run pass.
The captured pytest status is retained unchanged.

Validation after activating `scripts/venv/bin/activate`:
- Added five cases in `test/selenium/test_assertions.py`; all five failed
  against the prior implementation, demonstrating duplicate/missing-evidence
  defects. Updated two legacy-summary assertions for the agreed unavailable
  evidence contract, retaining the CLI success check for valid rendering.
- From `test/selenium`, `pytest test_assertions.py -q --dir expected/reports`:
  **163 passed**. Log: `/tmp/task16-clean-summary-tests.log`.
- `PYTHONPATH=scripts python -m unittest discover -s scripts/tests
  -p 'test_nf_test_workflow.py' -b`: **3 passed**. Log:
  `/tmp/task16-clean-summary-workflow.log`.
- Before/after `python -m flake8 --isolated test/selenium/lib/render.py
  test/selenium/test_assertions.py`: clean. `git diff --check`: clean.
- Regenerated `/tmp/task16-review-readability/summary.md` (plus HTML/CSV)
  through `test/selenium/testkit.py render`, using saved
  `/tmp/task16-review-source/test-report.json` with captured status 1.
  Inspected output: one reports count row (20 total, 15 passed, 5 failed),
  five sample rows, no redundant node-ID list or empty additional section.
  This is saved-run presentation evidence, not a new browser/scientific run.
- Reviewed the diff: common table rendering avoids duplicated count layout;
  identity-based suppression preserves unrelated failure diagnostics;
  escaping, incomplete evidence and exit-status handling remain covered.
  No extension hooks configured. No snapshots, scientific fixture values,
  flags or reference reports changed.

Implementation is complete for this refinement. User review of output/drift
and task-wide code review remain pending; task 16 stays active with close-out
after review. Leave changes uncommitted under the existing instruction.
No main tracking update needed; the existing entry is correct.

Updated PR #396 follow-up description (not published):

**What changed and why**: Consolidate Selenium summaries into one suite-count
table and one failed-sample table. Show additional errors only when they
are not already represented, and explain unavailable run evidence.

**Main files**: `test/selenium/lib/render.py` controls summary presentation;
`test/selenium/test_assertions.py` covers deduplication and missing evidence.

**How it was tested**: 163 assertion-tool and 3 CI workflow checks pass;
scoped default flake8 and diff checks pass. Saved 20-sample summary rendered
at `/tmp/task16-review-readability/summary.md`.

**Review focus**: Readability and preservation of incomplete/extra failures.
Scientific expectations remain unchanged; manual output/drift review pending.

Closes #380


### Section 20 follow-up — summary headings, 2026-12-14

At the user's request, added level-three Markdown headings beneath the main
summary heading: Test counts, Failed or errored sample reports, Additional
failures/errors/incomplete tests (when present), and Review artifacts.
Missing-evidence cases have Run evidence and Available counts headings.
Counts and failure handling are unchanged. Extended existing summary tests
for the headings; all **163 assertion-tool tests passed** (log:
`/tmp/task16-summary-headings-tests.log`). Scoped default flake8 passed after
wrapping one introduced long line; `git diff --check` passed. Regenerated
`/tmp/task16-review-readability/summary.md` from the same saved source run.
Manual review remains pending; changes remain uncommitted.

### Section 21 outcomes — PR #396 collector review, 2026-12-15

- Phylocanvas supplies the leaf IDs and display labels after layout. Keep
  every non-query occurrence and require exactly one QUERY. Missing lookup
  entries use the label actually rendered. No tree baselines changed.
- Publication collection adds unrepresented taxa once, after legacy rows.
  Fresh ingestion of the five affected reports matched all 51 named
  no-source messages, including 19 in Scenario_05 (/tmp/t16pub.log).
- Preserve crosses, warning circles, danger triangles and unavailable dashes
  separately. The first TOI green-tick check only tests for a positive icon.
  Keep that check and assert an explicit cross for negative cases too.
- Verified role, taxon, cell and modal against reference HTML. For SME25-221
  the numbered reference is absent and the August HTML is stale. Used the
  November 23 provenance report and cross-checked the overview against
  /mnt/data/tests-wf-2/tests/2026-11-27/reports/. Chrome 158 checks of
  tree, targets and overview across all 20 samples showed no differences
  (/tmp/t16audit.log and /tmp/t16matches.log). These focused checks do
  not constitute a full test_reports.py run.
- The 20 YAMLs grew from 2,125,661 to 2,130,349 bytes. Reversing just the
  verified icon and no-data fields in memory restored the entire parsed
  HEAD fixtures. HTML, flags, core snapshots and tolerances are unchanged.
- Five new tests failed before implementation and passed after it. A sixth
  browser regression verified that removing the first Scenario_02 TOI
  cross produces drift. Logs are /tmp/t16{red,green,negative}.log.
- After source scripts/venv/bin/activate, python -m flake8 --isolated
  test/selenium/{lib/{complete,additions},test_report_mutations}.py was
  clean before and after edits. Wrapped one new long call. Reviewed the
  diff for legacy ordering, shared subject parsing and fixture scope.
- From test/selenium with Chrome and driver overrides, python -m pytest
  -q --dir expected/reports test_report_mutations.py test_assertions.py
  passed 192 checks (/tmp/t16checks.log). The subsequent first-negative
  case passed separately, for 193 distinct checks. git diff --check passed.
  No extension hooks configured. Task remains active and uncommitted pending
  user drift review and code review on PR #396. Close-out follows review.


### Close-out — 2026-12-15

Closed at the user's request on the task branch. Updated spec/tests.md
TST-024, TST-030, TST-031, TST-033, TST-036 and TST-040, added TST-041
through TST-043 and narrowed TST-G-011 to the remaining sampling limits.
Updated both testing guides and the release note for #380. No tracked
defect was resolved. The selected-hit taxonomy follow-up remains in
tasks/todo.md. The stale brief reference under test/ is recorded there too.
The checks above remain the implementation evidence. Close-out did not
rerun the workflow or establish independent manual acceptance of drift.
