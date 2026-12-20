# Selenium Tests

End-to-end tests that load generated HTML workflow reports in a browser and assert that the UI renders the expected content. Fixtures live in [expected/](expected/) as one YAML per report; the collector code that extracts values from each rendered report lives in [lib/](lib/).

## Setup

From this directory (`test/selenium/`), create and activate a virtual environment, then install dependencies:

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

All the commands below assume this venv is active and the working directory is `test/selenium/`.


## Quick start

Brief summary of round-trip:

1. Run full Taxodactyl (Nextflow) on ./inputs/ input data with default params (and ideally with frozen test DBs)
1. Copy all outputs reports to /path/to/my/html_reports/
1. ```bash
   pytest test_reports.py -v --dir /path/to/my/html_reports/
   ```
1. `./testkit.py render`
1. Open the `review.html` produced - this is a nice overview of diffs for failed tests
1. Compare/view HTML docs to identify diffs that indicate bug(s)
1. Fix the bugs and repeat, until tests pass, or all diffs look like drift (e.g. sequence records published since last run)
1. If there is drift (no bugs), promote the fixtures:
   `./testkit.py promote <N> -d /path/to/my/html_reports/`

## Running the tests

First, generate a fresh set of workflow reports (input data lives in [inputs/](inputs/)). Then point the pytest runner at the directory containing the generated HTMLs:

```bash
pytest test_reports.py -v --dir /path/to/my/html_reports/
```

`--dir` (long form: `--reports-dir`) is **required** — the framework won't run without an explicit reports directory. This forces you to state whether you're validating fresh workflow output or self-testing the framework itself.

To self-test the screen-mode checks against the checked-in reference reports:

```bash
pytest test_reports.py -v -k "not test_print_report" --dir expected/reports/
```

Each `.yaml` file in [expected/](expected/) is picked up automatically and run as a separate parametrised test case. Reports are matched to fixtures by `sample_id`, so timestamps and prefixes in the report filenames don't need to line up with the fixtures.

Every pytest run writes a structured `./test-report.json` alongside the usual pytest output. Feed it to `testkit render` to get a review page (see [Reviewing failures](#reviewing-failures)).

### CLI options

Custom pytest options live under the **Selenium report-validation tests** group in `pytest --help`:

```bash
pytest --help
```

| Flag | Default | Purpose |
|------|---------|---------|
| `--dir <path>` / `--reports-dir <path>` | *required* | Directory to search for the HTML files to test. Reports are matched by `sample_id`. |
| `--watch` | off | Open a visible Chrome window instead of running headless. Useful for debugging individual tests. |

## Report ↔ fixture matching

Each fixture YAML declares a `sample_id:` at the top. Report filenames typically look like `report_{SAMPLE_ID}_{TIMESTAMP}.html` (or `{N}_report_{SAMPLE_ID}_{TIMESTAMP}.html` for the checked-in reference set). The runner extracts the `sample_id` from every `*.html` in `--dir` and links it to the fixture with the same id — timestamps and numeric prefixes are ignored.

The checked-in reference reports live in [expected/reports/](expected/reports/). When the review page shows "Open reference report", it links to the HTML in that directory whose `sample_id` matches the fixture.

## Reviewing failures

When drift is detected, the fastest review path is:

1. Run pytest as usual — this always writes `./test-report.json` containing every drifted assertion (all of them, not just the first per test) plus absolute paths to the observed and reference HTML reports.
2. Render the review page:
   ```bash
   python testkit.py render --open
   ```
   Defaults to reading `./test-report.json` and writing `./review.html`. `--open` launches the page in your default browser.

The page has a summary banner (total / passed / failed / errored), a results table, and an expanded card for each failing test showing the `component.field | type | expected | observed` matrix (rows for `database_coverage` and `publication_modal` name the target taxon, e.g. `database_coverage.min_bar_count (Homo sapiens)`) plus one-click "Open observed" / "Open reference" links to the two HTML reports.

For iterating on the review page itself, a sample JSON with drift is checked in at `.testkit-fixtures/test-report.sample.json`. Render straight from it to skip a pytest run:

```bash
python testkit.py render .testkit-fixtures/test-report.sample.json --out /tmp/review.html --open
```

Once you've inspected the reports and confirmed the drift is legitimate (e.g. new sequence records were deposited in the reference database), use `testkit promote` (below) to write the observed values back into the fixture.

## Ingesting and promoting fixtures — `testkit.py`

Two subcommands automate the two lifecycle operations that would otherwise be hand-editing:

```bash
python testkit.py --help
python testkit.py ingest  --help
python testkit.py promote --help
```

### `testkit ingest`

Extract values from a manually-verified HTML report and write a new `expected/*.yaml`:

```bash
python testkit.py ingest /path/to/report_VE24-1351_COI_2026-07-09_10_46_05.html
```

Copies the HTML into `expected/reports/`, extracts its `sample_id`, and writes the fixture with the next unused numeric prefix. Refuses to overwrite an existing fixture unless `--force` is passed. Spot-check the output before committing.

### `testkit promote`

When legitimate drift is observed (e.g. new sequence records were deposited in the reference database), re-open the HTML and prompt through each drifted assertion:

```bash
python testkit.py promote 1                        # numeric prefix — resolves to expected/1_*.yaml
python testkit.py promote 1_SME25-218.yaml         # full filename or bare stem
python testkit.py promote --all
python testkit.py promote --all -d /path/to/nf-test-output/
```

For each drifted field the CLI prints old vs. new and prompts `[y]es / [n]o / [a]ll / [q]uit`. Accepted drifts are written back to the same YAML preserving the schema layout. `--yes` skips prompts (accepts all). `-d` / `--reports` picks the directory to look up HTML reports by `sample_id` (default: `expected/reports/`).

Every successful promote:
- Bumps the fixture's `date:` to match the HTML report it was promoted against.
- Snapshots the previous YAML into `expected/.backups/{stem}.{timestamp}.yaml` and rotates so at most the **3 most recent backups** per fixture are kept. Backups are gitignored.

## Fixture YAML structure

```yaml
sample_id: SME25-218   # links this fixture to the HTML report with the same sample_id
date: '2025-12-11T07:30:03'   # timestamp of the HTML the fixture was last promoted against

components:
  - id: input_sequence_modal
    assertions:
      - id: sample_id
        type: contains
        value: SME25-218

  - id: database_coverage        # grouped component
    pmi:
      - name: Species Name
        assertions: [...]
    toi:
      - name: Species Name
        assertions: [...]
    candidate:
      - name: Species Name
        assertions: [...]

  - id: publication_modal        # grouped by candidate species
    candidates:
      - name: Species Name
        assertions: [...]
```

The set of components, the fields inside each, and each field's type are all declared centrally in [lib/schema.py](lib/schema.py). `testkit ingest` and `testkit promote` regenerate the YAML from that schema, so unused metadata fields (e.g. the old `rows:` counter on `candidate_tab_table`) get dropped on any round-trip.

### Assertion types

| Type | Behaviour |
|------|-----------|
| `contains` (or `''`) | Case-insensitive substring match with whitespace collapsed |
| `equals` | Exact equality (whitespace collapsed on both sides for strings) |
| `list` | Each expected item must appear as a substring in some observed item |
| `int` | Exact integer equality |
| `float` | Exact float equality |
| `bool` | Boolean equality (`TRUE` / `FALSE`) |
| `min` | Observed value must be `>=` expected value |

Whitespace (including newlines and leading indentation from HTML) is collapsed to single spaces before every string comparison and on YAML write, so cosmetic wrapping doesn't cause spurious drift.

Leave `value` empty (or omit it) to keep an assertion in the file without checking it.

### Tolerance (`flex`)

Fields that reflect a live, non-static resource (e.g. GenBank record counts under `database_coverage`) can drift slightly between workflow runs for reasons that aren't bugs. Those fields carry an optional `flex` key alongside `type`, a fraction (e.g. `0.1` for ±10%) within which a numeric `list`/`int`/`float` value is treated as a pass:

```yaml
- id: record_count
  type: list
  flex: 0.1
  value:
  - '495'
```

`flex` is **not** something to hand-edit in a fixture. It's declared once, in code, next to the collector that extracts the field (see `GENBANK_FLEX_FIELDS` in [lib/database_coverage.py](lib/database_coverage.py) and `COUNT_FLEX` in [lib/comparison.py](lib/comparison.py)), and is stamped onto the fixture by `testkit ingest`/`testkit promote` purely so reviewers can see the tolerance in effect. `testkit promote` always offers every value that differs from the observed report — including ones within tolerance — so a fixture never silently drifts out of sync with the real report; `flex` only relaxes pass/fail for `pytest`.

## Complete report values

The [coverage inventory](coverage.md) maps fields to all 20 samples.

New checks live in the existing report sections. They cover BLAST hit
counts and selected hits, source groups, coverage states and charts, map
captions, and tree labels. Hit details use the fixed selection in
[hit_selection.json](hit_selection.json): 20 hits per sample, or all hits for
the two-hit sample. [Selection notes](hit_selection.md) explain each choice.
The tests check the exact row count and cell values for the first row,
last row and all selected hits. Replacing or reordering accessions on other
rows can go undetected if the count and checked hits stay the same.
Every selected hit, including the first, must match all eight taxonomy
ranks exactly. A missing rank must display `No data`.
All publication groups retain their complete accession lists.

Lists retain their order and duplicates. Empty lists and false values are
checked; a missing expectation or observation fails. Exact fields have no count
tolerance. Coverage charts use the separate species membership and sampled-count
contract below. Other cells, flags, blank expectations and tolerances keep
their original meaning. Overlapping aggregate values are removed; only missing
checks and complete membership/order checks are added.

Failures identify the changed field inside a table or collection. The review
page shows only changed values and includes the accession or taxon where it
is available. The original assertions keep their existing values and rules.

The first values for these fields come from the reports in
`2026-11-23_052042/tests/a6b58f1ab761dd04d3bfb3044ca4834/output/reports`.
Each fixture records the source path, file digest and reference-data versions
under `provenance.<component>`, with the new fields listed. This historical run used taxdump
`2026-05-08` and the `2026-07-29/subset_core_nt` BLAST database. Its API-cache
version is unknown. Its values may differ from older reference HTMLs and
from a current workflow run.

When adding a field, inspect the source report independently of its collector.
Append only the new assertion and record its source. Preserve existing
assertions, including blanks, dates, types and tolerances, except for the
explicit coverage-chart migration described below. For task 16,
do not use `promote`, rewrite existing expectations or replace reference HTMLs
to make a run pass. Review legacy differences separately from new-field
failures.

Run the comparison tests and browser mutation checks from this directory:

```bash
pytest test_assertions.py -v --dir /path/to/reports
pytest test_report_mutations.py -v --dir /path/to/reports
```

The mutation checks need the Scenario_01 report. They change disposable copies
in pytest's temporary directory. They detect a removed hit row, changed
selected hit details or chart bars, wrong flags, missing sections and extra
rows. Each
case saves `differences.txt` and `review.html` next to its temporary report.
The source report stays unchanged.

To use locally installed browser binaries, set `SELENIUM_CHROME_BINARY` and
`SELENIUM_CHROMEDRIVER` to their full paths. Without overrides the existing
ChromeDriverManager setup is used. `SELENIUM_NO_SANDBOX=1` is an explicit
option for environments that cannot start Chrome's sandbox; it is off by
default. Activate the repository's `scripts/venv/bin/activate` before Python
commands, as required by `AGENTS.md`.

### Known selected-hit taxonomy regression

The per-hit check expects `No data` for each rank when a hit has no
taxonomy. Reports made by the current workflow show `No data` for such a hit.

Older reports had a bug: clicking a hit with no taxonomy left the previous
hit's taxonomy on screen. The reference reports in `expected/reports/` and
the 2026-11-23 run were made before the fix, so they still show these old
values, and this check fails for them. That failure is intended. Do not
accept the old values, skip those hits or mark this check as an expected
failure.

The supplied historical reports show only the last alignment segment for a
hit with multiple segments. Their new alignment expectations describe that
visible segment. Current reports can show all segments; differences from the
historical display need review, not automatic promotion.


## Coverage chart comparisons

The first related-species chart for each target in a report checks every
species name, in any order. The tests read preliminary ID, taxa of interest
and candidates in that order. They ignore case and extra spaces when matching
targets. Later related charts store just the row count in `chart_species`
(for example, `{rows: 72}`). They must show exactly the reviewed number of
plotted rows and their own selected species and counts. Replacing an unselected species can go undetected if the
row count stays the same. The displayed species total has its own tolerance.
Every country chart still checks all species names. Identical lists can share
a YAML anchor within one fixture. Each chart is checked independently.

Full checks report one set of missing and unexpected names per chart.
Duplicate names are a separate failure. For example, replacing species A with
species B reports `missing: [A], unexpected: [B]` instead of shifting every row.

Counts are checked for up to three fixed species in each chart. They were
selected once from the November 23 baseline's displayed first, middle and last
rows. For an even number of rows, the earlier middle row is used. Charts with
fewer than three species use all of them. The `chart_counts` assertion stores
each selected name and count. Later reports find those species by name, so
adding a species at the top does not change which counts are tested.

The `chart_species` assertion uses `species_membership`. The `chart_counts`
assertion uses `species_counts` with `flex: 0.1`. Counts use the existing rounded
integer bounds: 100 accepts 90–110, 5 accepts 4–6, 1 accepts 0–2, and 0 accepts
only 0. Missing selected species, malformed counts and duplicate species fail.
An unselected count change alone does not fail the sampled-count check.
Independent flags, summaries and percentages still check their own values.
Strict drift review can show changes within tolerance; nothing is accepted
automatically, and serializing observed counts retains the same selected names.

These fields replace ordered chart-species arrays, exhaustive per-species count
arrays, and the legacy `first_bar_species`, `first_bar_count`, `min_bar_count`
checks. Unrelated assertions and reference HTMLs remain unchanged. See
[coverage.md](coverage.md) and [the historical audit archive](coverage.md#historical-audit-archive) for the
migration evidence. The existing review renderer shows grouped membership
differences and named count failures with their allowed intervals.

### Review CSV and named table differences

`python testkit.py render` now writes both `review.html` and `review.csv` from
`test-report.json`. The CSV has one row per displayed difference, with columns
`Sample, Field, Type, Expected, Observed`. Collection errors have their own
`error` row. A clean run produces only the header. Lists and objects are JSON
inside CSV cells; quoted values and line breaks are preserved.

```bash
python testkit.py render test-report.json --out /tmp/review.html
python testkit.py render test-report.json --out /tmp/review.html --csv-out /tmp/differences.csv
```

The default CSV path follows the HTML path with a `.csv` suffix. CI uploads
both files and keeps both beside the runner's other review artifacts. A render
failure fails the CI step when tests pass; an existing pytest failure keeps
its own exit status. Browser setup failures appear as error rows too. The
CSV uses the same failure view as HTML; changes within tolerance are offered
by strict promotion but are not counted as test failures.

Overview differences include the table title, species or taxon, column heading
and original cell path. A changed row identity shows both names. For example,
`overview_tab.target_rows.[0][0].cells[0] (Preliminary ID / Drosophila / DB records)`
identifies the database record count, without requiring the reader to decode
the indexes. When a report has no usable header, the original path remains.

The `target_rows` assertion type checks every cell and allows ±10% only for
the **DB records** column in preliminary-ID and taxa-of-interest rows. Counts
use the same rounded bounds as coverage charts: 100 accepts 90–110, 5 accepts
4–6, and 0 accepts only 0. Names, percentages and other columns remain exact;
blank/NA markers do not become zero. Existing expected numbers are retained.

### Accepting a disappeared chart species

Run promotion only after inspecting the report and deciding that its changes
are legitimate:

```bash
python testkit.py promote 18 -d /path/to/reviewed/reports
```

For each changed coverage chart, promotion shows the old/new species membership
and fixed counts. After accepting membership it asks separately whether to
select the displayed first, middle and last species from the new chart. For
an even-sized chart it takes the earlier middle row; with fewer than three
species it takes every row. A valid empty chart gets an empty selection.

If a selected species disappeared, declining or quitting reselection leaves
both membership and counts for that chart unchanged. Missing charts, duplicate
species and invalid counts cannot be promoted. Accept-all does not answer the
reselection question. Count-only drift keeps the same species names. Later
test runs keep tracking the accepted names, even if chart order changes.

Accepted chart updates record their source HTML path and SHA-256 digest
in fixture provenance. As before, a successful promotion
backs up the YAML and replaces its reference HTML. Reviewing one chart does
not refresh other chart expectations; the replacement HTML can therefore
still differ from expectations that you declined. These commands are manual
review actions, never an automatic response to a failing test.


### GitHub Actions summary

The `nf-test.yml` run page shows a short Selenium summary beside the core
assertion summary. It lists recorded report-test outcomes and failed sample
names. Counts describe report tests, not individual assertions. A failed
pytest run stays failed even when its saved results are partial. Missing
reports or unavailable results are reported explicitly.

Download `review.html`, `review.csv` and `test-report.json` from the run's
artifacts for details. The self-hosted runner also retains
`selenium-summary.md` with the run files.

To render a saved result locally, pass the exit status from its pytest run:

```bash
python testkit.py render test-report.json --summary-out selenium-summary.md --pytest-status 1
```

Omit `--pytest-status` when it is unknown; the summary will say that the run
status is unavailable. Rendering does not change fixtures or test outcomes.


### Accepting a newly observed coverage chart

A chart marked `absent` → `present` has no saved chart baseline. `promote` now
shows its species list and proposes up to three count checks: first, middle
and last species. Accept the membership and then confirm the count selection.
Both entries are saved together. Even `--yes` still asks you to confirm the
selection. Declining either choice leaves the new chart unchanged.

For example, review sample 3 against your chosen report directory:

```bash
./testkit.py promote 3 -d /path/to/reports
```

Repeat the same command after saving. An accepted chart should no longer be
offered. Other differences may still need review. Missing observations,
duplicate species, invalid counts and half-written baseline pairs remain
explicitly unresolved; they are not accepted automatically. A valid empty
chart is different from unavailable chart data.

Review a changed row total separately. Accepting a new total keeps the
selected species. If a selected species disappears, confirm a new selection
to save that chart. Declining leaves the chart unchanged.

Charts inherit the database coverage source. When you accept a change,
`provenance.database_coverage.chart_sources` records the source file and
hash for the updated field. A row count update changes the source for
`chart_species`. The source for `chart_counts` stays the same until you
accept new counts. Use Git to inspect earlier versions.
