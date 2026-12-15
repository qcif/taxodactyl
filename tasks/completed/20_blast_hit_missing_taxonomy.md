# Task 20 — Clear the selected-hit taxonomy when a BLAST hit has none

**Status:** done
**Priority:** medium (wrong taxonomy can be shown next to a hit; four core
samples fail their Selenium selected-hit checks because of it)
**Issue:** [#386 — Selecting a BLAST hit with missing taxonomy shows the previous hit’s taxonomy](https://github.com/qcif/taxodactyl/issues/386)
**Close-out:** with-code
**Implementation authorization:** pending explicit user instruction
**Scope:** Fix the click handler of the report's "All BLAST hits" modal so
that selecting any hit updates the alignment, the row highlight and all
eight taxonomy ranks. A hit with no taxonomy record shows `No data` for
every rank. Out of scope (user decision 2026-12-16): the same unguarded
lookup in the candidate taxonomy modal (`showCandidateTaxonomy` in
`scripts/src/report/templates/components/content-tabs.html`), recorded in
`tasks/todo.md`; Python changes to how `hits_taxonomy` is built; any change
to Selenium fixtures, reference reports or other test expectations.
**Source material:**
- Issue #386 and its comments. The affected core samples are
  `MP23-0432_matK`, `Scenario_04`, `512503_1_Andrew` and
  `barcode84_contig1_PE250203-B_REP1_KAPA`. These samples hit accessions
  that have no taxonomy.
- `tasks/todo.md` item "Clear or explicitly mark the selected-hit taxonomy
  unavailable when `TAXONOMY[hit.accession]` is null…" (from task 16, #380).
  This brief takes the item on, and it was removed from `tasks/todo.md` when
  the brief was written.
- `spec/python/p6-report.md` §2a.2 (Tab 3 row: `1a-blast-hits-modal.html`)
  and the context table row `hits_taxonomy` ("`taxonomy.csv` row per hit
  accession (or `None`)").
- `spec/tests.md` TST-041 ("Missing taxonomy must show `No data`").
- `test/selenium/README.md` § "Known selected-hit taxonomy regression" and
  `test/selenium/coverage.md` ("Null taxonomy is an explicit regression
  contract…").
- Spec Kit fallback: there is no Spec Kit feature directory. This brief
  uses the `spec/` documents above and the source files directly.

## Overview

The HTML report has a "BLAST search results" pop-up (Candidates → All BLAST
hits). Clicking a row should show that hit's alignment and its taxonomy
(domain to species).

Some hits have no taxonomy: in the report data, `TAXONOMY[accession]` is
`null`. The click handler `showBlastHit` reads
`TAXONOMY[hit.accession][rank]`. When the record is `null` this throws a
JavaScript error. The handler draws the alignment first, so the alignment
changes. It then stops before the taxonomy cells and the row highlight are
updated. The previous hit's taxonomy stays on screen, which suggests the
wrong species for the selected hit.

The fix is to treat a missing record as "no data for every rank". Every
taxonomy cell must then be filled in on each click, and the highlight must
move. The existing Selenium fixtures already expect `No data`. Once reports
are regenerated with the fix, those failing checks should pass without any
fixture change.

No decisions are outstanding.

## Preconditions

- Work on a task branch/worktree created by `speckit-implement`, not on
  `main`. Check the current branch first (`AGENTS.md`).
- Run `source scripts/venv/bin/activate` before any Python command.
- Read `AGENTS.md` "Writing standards" before editing.

## Objective

In every generated BLAST-mode report, selecting any row in the All BLAST
hits modal:

1. shows that hit's alignment (unchanged behaviour);
2. sets every cell of `#selectedHitTaxonomy` to the hit's value for that
   rank, or `No data` when the rank is empty or the hit has no taxonomy
   record at all;
3. moves the `active` highlight to the clicked row;
4. throws no JavaScript error.

The report's first hit is shown on page load (`showBlastHit(0)`). If that
hit has no taxonomy, every rank shows `No data`, and the rest of the page
script carries on running.

## Implementation

Follow "Writing standards" in `AGENTS.md` (no comments that repeat the code
or describe history).

1. `scripts/src/report/templates/components/results/1a-blast-hits-modal.html`,
   function `showBlastHit(index)`:
   - Look up the hit's record once, treating a `null`/missing record as an
     empty object, e.g. `const taxonomy = TAXONOMY[hit.accession] || {};`.
   - Fill each `td[data-rank]` with `taxonomy[rank] || 'No data'`.
   - Keep `showBlastAlignment(hit)` and the `active` row handling, so that
     no step can be skipped by an exception from another. The order of the
     steps may stay as it is once the lookup cannot throw.
   - Do not change the table markup, the `No data` text or the rank list.
     The Selenium collector (`test/selenium/lib/complete.py`,
     `collect_hits`) reads `#selectedHitTaxonomy tr` cells as they are.
2. Do **not** change `scripts/src/report/report.py`. `hits_taxonomy`
   legitimately maps an accession to `None` (spec P6 context table), and
   `tree_accessions` relies on that to label it `Unknown`.
3. Do **not** change `showCandidateTaxonomy` in
   `scripts/src/report/templates/components/content-tabs.html` (out of
   scope, see `tasks/todo.md`).
4. `test/selenium/README.md` § "Known selected-hit taxonomy regression":
   reword it in plain language. Reports generated by the fixed code show
   `No data` for a hit without taxonomy. The historical reference reports in
   `test/selenium/expected/reports/` and the 2026-11-23 run still contain
   the old handler, so they still show stale values. The check stays strict:
   do not accept stale values, skip those hits or mark the check as an
   expected failure. Remove the sentence saying the fix is tracked in
   `tasks/todo.md`. Also update the matching sentence in
   `test/selenium/coverage.md` ("The separate rendering defect is recorded
   in `tasks/todo.md`.") to say that reports from the fixed code render
   `No data`. These are documentation edits only. Do not touch any
   `test/selenium/expected/*.yaml`, `hit_selection.json` or reference HTML.

## Testing decision

Recorded 2026-12-16 by the user for the scope of task 20 (issue #386):
**no new tests**.

- **Affected suites:** Selenium report UI (`test/selenium/test_assertions.py`,
  selected-hit taxonomy under TST-041) for `1_512503_1_Andrew`,
  `12_MP23-0432_matK`, `16_Scenario_04` and
  `7_barcode84_contig1_PE250203-B_REP1_KAPA`. Unit tests
  (`scripts/tests`) don't cover report JavaScript and should be
  unaffected.
- **New assertions:** none. The agent writes no new or changed automated
  tests. The existing Selenium fixtures already require `No data` and serve
  as the regression check.
- **Who runs checks:** the agent runs the existing unit tests and the local
  patched-copy check below (an existing suite run on scratch copies, with
  no test changes). The user runs nf-test core + Selenium in CI (add the
  `nf-test` label to the PR).
- **Who reviews drift:** the user.
- **Who may update expected results:** the user only. The agent must not
  run `testkit.py promote`/`ingest` or edit Selenium fixtures, reference
  reports, core expectations or flag baselines.

## Validation

Record each check actually run and its outcome, including failures and
checks that were skipped or unavailable.

1. **Unit tests** (existing, `.vscode/launch.json` "Unit tests"):
   ```bash
   source scripts/venv/bin/activate
   GENBANK_CONCURRENCY_TEST=0 PYTHONPATH=scripts \
     python -m unittest discover -s scripts/tests -p 'test*.py' -b
   ```
   Expect no change from the result on `main`. Compare with a run on
   `main` if anything fails.
2. **Lint:** no Python or Nextflow file changes, so neither flake8 nor
   `nextflow lint` is needed. If a Python file is touched after all, run
   `/home/cameron/.local/envs/claude/bin/flake8` on it, before and after.
3. **Local patched-copy check** (existing Selenium suite, scratch copies
   only, kept outside Git):
   - Copy the four affected reference reports from
     `test/selenium/expected/reports/` (`1_512503_1_Andrew.html`,
     `12_MP23-0432_matK.html`, `16_Scenario_04.html`,
     `7_barcode84_contig1_PE250203-B_REP1_KAPA.html`) into a scratch
     directory.
   - In each copy, replace the inlined `showBlastHit` function with the
     fixed one from the template. Do not change anything else.
   - From `test/selenium/` (using its venv, per `test/selenium/README.md`):
     `pytest test_assertions.py -v --dir <scratch dir>`.
   - Expected: the selected-hit taxonomy differences (stale ranks where
     `No data` is expected) are gone for these four samples. Other legacy
     differences may remain. List them, but don't fix them or accept them.
   - As a control, run the same command on unpatched copies and confirm
     those taxonomy differences are present. This shows the check detects
     the bug.
4. **Manual browser check** (agent, optional, scratch copy): open the
   patched `1_512503_1_Andrew.html` and follow the issue's steps (KM612076
   → PP920074 → KP085376 → PP920074). PP920074 must show `No data` for all
   eight ranks and the highlight must move. The console must show no errors.
5. **Diff review:** the final diff touches only
   `scripts/src/report/templates/components/results/1a-blast-hits-modal.html`,
   `test/selenium/README.md`, `test/selenium/coverage.md` and the close-out
   files. Check it against `AGENTS.md` writing standards, with no
   unrelated cleanup.

## Test impact and manual review

- **Expected change:** in reports regenerated with the fix, selected hits
  without taxonomy show `No data` for every rank. The selected-hit taxonomy
  expectations already in `test/selenium/expected/1_512503_1_Andrew.yaml`,
  `12_MP23-0432_matK.yaml`, `16_Scenario_04.yaml` and
  `7_barcode84_contig1_PE250203-B_REP1_KAPA.yaml` (e.g. `PP920074` in
  `1_512503_1_Andrew.yaml`) should then pass. **No fixture change is
  expected.**
- **Possible change, needing evidence:** if a hit selected after a
  no-taxonomy hit previously showed correct values, nothing changes for it.
  Any other Selenium difference in the CI run is not caused by this task
  (e.g. reference-data drift, or the known multi-HSP display difference
  described in `test/selenium/README.md`). Review it separately.
- **Not affected:** nf-test core assertions (`test/core/`; TST-036 leaves
  displayed values to Selenium), flag baselines, unit tests, BOLD reports
  (`1b-bold-hits-modal.html` does not use `TAXONOMY`).
- **Handoff to the user (manual review, pending):**
  1. Add the `nf-test` label to the PR. This runs `.github/workflows/nf-test.yml`
     with the branch image (taxdump `2026-05-08`, subset BLAST DB
     `2026-07-29`, pinned API cache).
  2. In the Selenium summary and `review.html` artifact, confirm the
     selected-hit taxonomy failures for the four samples are gone.
  3. Classify any remaining differences as intended change, reference-data
     drift or suspected regression. Only the user may promote fixtures.

## Close-out

Close-out runs with the code (`**Close-out:** with-code`).

- [x] `spec/python/p6-report.md`: add requirement **P6-007** under the §2a.2
  requirement table: "Selecting a row in the BLAST hits modal MUST show
  that hit's alignment, highlight the row and set all eight taxonomy ranks.
  A rank with no value, or a hit whose `hits_taxonomy` entry is `None`,
  shows `No data`. Taxonomy from a previously selected hit MUST NOT remain
  on screen." Extend the Tab 3 row's `1a-blast-hits-modal.html` description
  to cite P6-007.
- [x] `docs/` / `README.md`: None. `docs/automated_testing.md` already says
  missing taxonomy reads `No data`, and `docs/output.md` does not describe
  the hits modal.
- [x] `spec/defects.md`: None. This defect was never recorded there. It was
  tracked in `tasks/todo.md`, and that item was removed when this brief was
  written.
- [x] `tasks/changelog.md`: "In the report's BLAST hits list, selecting a
  hit with no taxonomy now shows `No data` instead of the previous hit's
  taxonomy (task 20_blast_hit_missing_taxonomy, #386)"
- [x] Task status: done, brief moved to `tasks/completed/`, removed from
  `tasks/active.md`.

## Completion criteria

- `showBlastHit` cannot throw for a hit whose taxonomy record is missing.
  Every rank shows `No data` for such a hit, and the highlight moves.
- Unit tests show no change from `main`. The patched-copy Selenium check
  shows the four samples' selected-hit taxonomy differences resolved, and
  the unpatched control shows them present. Results are recorded in the PR.
- No Selenium fixture, reference report, core expectation or flag baseline
  changed.
- `test/selenium/README.md` and `test/selenium/coverage.md` no longer point
  to `tasks/todo.md` for this fix.
- Every `## Close-out` item is ticked or has a reason.
- The user's CI Selenium review stays **pending** until the user reports
  it. Automated checks don't replace it.

## Risks

- The checked-in reference reports and historical runs keep the old
  handler, so Selenium runs against them keep failing these checks. Only
  regenerated reports show the fix.

## Outcomes

Implemented 2026-12-16 on branch `task-20-blast-hit-missing-taxonomy`.

### Completed work

- `scripts/src/report/templates/components/results/1a-blast-hits-modal.html`:
  `showBlastHit` now looks up the hit's record once as
  `TAXONOMY[hit.accession] || {}` and fills each rank with
  `taxonomy[rank] || 'No data'`. The lookup can no longer throw, so the
  alignment, all eight taxonomy cells and the `active` highlight are all
  updated on every click, including the first hit on page load. Table
  markup, rank list and `No data` text are unchanged.
- `test/selenium/README.md` § "Known selected-hit taxonomy regression"
  reworded in plain language: current reports show `No data`; the
  reference reports and 2026-11-23 run predate the fix and still fail the
  strict check, which stays strict. The pointer to `tasks/todo.md` is gone.
- `test/selenium/coverage.md`: the `tasks/todo.md` sentence now says
  reports made after the fix (#386) show `No data` for these ranks.
- Not changed, as agreed: `report.py`, `showCandidateTaxonomy`, Selenium
  fixtures, `hit_selection.json`, reference HTML, core expectations and
  flag baselines.

### Validation

1. **Unit tests** (`GENBANK_CONCURRENCY_TEST=0 PYTHONPATH=scripts python -m
   unittest discover -s scripts/tests -p 'test*.py' -b`): 302 run, OK
   (1 skipped). The worktree venv was created with `uv` from
   `scripts/requirements.txt` and `test/selenium/requirements.txt`.
2. **Lint:** no Python or Nextflow files changed, so flake8 and
   `nextflow lint` were not needed. `git diff --check`: clean.
3. **Patched-copy check.** Deviation from the brief: the brief named
   `test_assertions.py`, but that suite only tests the framework's failure
   semantics and passed (163) on both sets without opening the reports. The
   selected-hit checks run in `test_reports.py`, so that suite was used:
   `pytest test_reports.py -q --dir <scratch>/{unpatched,patched}`, on
   scratch copies of the four reference reports outside Git. The patch
   replaced only the inlined `showBlastHit` (two-line diff per report).
   - Unpatched control: all four fail, with 31 differences in total, every
     one a stale rank where `No data` is expected: `512503_1_Andrew`
     PP920074 (8), `MP23-0432_matK` PZ226531 (8), `Scenario_04` PV944215
     (7), `barcode84_contig1_PE250203-B_REP1_KAPA` PX804145 (8).
   - Patched: all four **pass**, with no other legacy differences.
   - The other 16 fixtures failed in both runs only with "No HTML report
     for sample_id … found", since their reports were not in the scratch
     directory.
4. **Manual browser check** (optional): not done separately. The Selenium
   run above clicks each selected hit in Chrome and reads every rank cell.
5. **Diff review:** the diff touches only the template and the two Selenium
   docs (plus close-out files). No comments added; no unrelated cleanup.

### Pending

- User: add the `nf-test` label to the PR and review the CI Selenium
  results (selected-hit taxonomy failures for the four samples should be
  gone). Only the user may promote fixtures.

### CI image fix (added after the first nf-test run)

The first nf-test run on PR #397 tested `neoformit/taxodactyl:main`, not
the fix: its `512503_1_Andrew` report still contained the old
`showBlastHit`. `build-pr.yml` built a branch image only when `.py`,
`Dockerfile`, `requirements.txt` or `config/` files changed, so a
template-only PR fell back to `:main` (log: `Tag for nf-test: main`).
`build-main.yml` used the same paths, so after merge `:main` would not
have been rebuilt and production reports would have kept the bug.

By user decision (2026-12-16), this was fixed on the task branch, outside
the brief's original file scope:

- `.github/workflows/build-pr.yml`: rebuild when any changed file is under
  `scripts/` but not `scripts/tests/` or `scripts/dev/` (the two folders
  `scripts/.dockerignore` leaves out of the image).
- `.github/workflows/build-main.yml`: the same rule as `paths` filters.
- Checked locally: both files parse as YAML; the detection snippet returns
  `true` for this branch, a template change and a `.py` change, and `false`
  for tests-only and docs-only changes. `git diff --check` clean.
- Close-out re-run: DEP-024 and DEP-D-014 (`spec/deployment.md`,
  `spec/defects.md`), TST-024 (`spec/tests.md`), `docs/customise.md` and a
  second changelog line.
- Pending: re-add the `nf-test` label; `build` should now print the branch
  tag and build an image.

### Follow-ups

- Added to `tasks/todo.md`: `test/selenium/README.md` names
  `test_assertions.py` as the comparison suite. Report comparisons run in
  `test_reports.py` (see the deviation under Validation, item 3).
