# Task 21 — Show database coverage errors as a yellow warning

**Status:** done
**Priority:** medium (an analyst can skip a coverage check that only
partly ran, because the button looks "not applicable")
**Issue:** [#376 — Db coverage: 5.1 flag assessed + 5.2/5.3 not assessed (ERR) shows cumulative db coverage as greyed out](https://github.com/qcif/taxodactyl/issues/376)
**Close-out:** with-code
**Implementation authorization:** granted 2026-12-21 (user invoked speckit-implement 21)
**Scope:** Change how summary Flag 5 is worked out from flags 5.1, 5.2 and
5.3 (FLG-013) so that any `ERR` sub-flag gives a new summary value `5ERR`:
level 2 (yellow, `warning`) with the tooltip "The analysis could not be
completed due to errors". `ERR` always wins, even over a danger sub-flag
(user decision 2026-12-21). Out of scope: the levels of `5.1ERR`, `5.2ERR`
and `5.3ERR` themselves (they stay level 0, grey, inside the coverage
modal); the wider level-0 aggregation question in decision D-16 /
FLG-D-002 (e.g. 5.1C + 5.3C), which stays open; report template changes;
Selenium fixture updates (user-owned).
**Source material:**
- Issue #376 and its comments (a reviewer suggested orange/warning,
  like the "no locus" `5B` case).
- Example report from the user:
  `/home/cameron/Downloads/wf2-nftest-20261216/report_Scenario_02_2026-12-15_22_07_28.html`.
  In tab "Candidates", the database coverage button for candidate
  *Phyllocnistinae sp. BOLD:ABZ3983* (the issue text says
  "Phyllocnistidae", but the report's taxon is Phyllocnistinae) is
  `btn btn-secondary` with title "The analysis could not be completed
  because an error occurred". Its modal shows 5.1 green (A), 5.2 and 5.3
  grey (ERR).
- `spec/python/modules/flags.md` §2 (catalogue) and FLG-013;
  `spec/decisions.md` D-16; `spec/defects.md` FLG-D-002.
- No Spec Kit feature directory is used; this brief is based on `spec/`
  and the source files directly. `tasks/todo.md` has no item for this.

## Overview

Each database coverage target (candidate, preliminary ID or taxon of
interest) has three checks: 5.1, 5.2 and 5.3. The report rolls these up
into one coloured button, "Flag 5", which opens the coverage details.

Today, if any check has level 0 (grey), the roll-up picks the *lowest*
level. An error (`ERR`) is level 0, so one failed check turns the whole
button grey, the same colour as "not applicable". Users then don't open
it, even though 5.1 may have a useful result and the errors need reading.

The fix: if any of 5.1/5.2/5.3 is `ERR`, Flag 5 becomes a new value
`5ERR`, which is yellow (warning), with the tooltip "The analysis could
not be completed due to errors". This is a small change in
`scripts/src/utils/flags.py` plus one new row in `scripts/config/flags.csv`.
No template changes are needed: the buttons already take their colour,
icon and tooltip from the summary flag.

Decided: `ERR` wins even when another check is danger (red). Still open,
and not part of this task: the general level-0 rule (D-16 / FLG-D-002).

## Preconditions

- Check the current branch first (`git branch --show-current`); don't
  assume `main`. Work on a task branch/worktree as speckit-implement sets
  up.
- `source scripts/venv/bin/activate` before running Python.
- Implementation must not start until the user explicitly asks for it.

## Objective

For every target type (`candidate`, `pmi`, `toi`) and in both report modes
(per-query report and database coverage mode report, P6-051), the summary
Flag 5 for a target is:

1. `5ERR` (level 2, `warning`) if **any** of 5.1, 5.2, 5.3 has value
   `ERR`, regardless of the other two values.
2. Otherwise, the current rule, unchanged: highest level of the three, or
   the lowest if any is level 0; then `5B` if the chosen level is < 2, the
   query has no locus, and not all three are `NA`.

Expected examples (independent of the code, derived from the rule):

| 5.1 | 5.2 | 5.3 | Locus? | Flag 5 | Level / class |
|---|---|---|---|---|---|
| A | ERR | ERR | yes | 5ERR | 2 / warning |
| ERR | ERR | ERR | yes | 5ERR | 2 / warning |
| ERR | ERR | ERR | no | 5ERR | 2 / warning |
| C | ERR | A | yes | 5ERR | 2 / warning |
| A | ERR | NA | yes | 5ERR | 2 / warning |
| A | A | A | no | 5B | 2 / warning (unchanged) |
| NA | NA | NA | no | 5NA | 0 / secondary (unchanged) |
| A | A | NA | no | 5B | 2 / warning (unchanged) |

## Implementation

Follow "Writing standards" in `AGENTS.md` (docstrings for new functions,
no history comments, comments only where the logic is not obvious) and the
Python style in the user's global instructions (79-character lines,
constants for magic values, no trailing whitespace).

1. **`scripts/config/flags.csv`** — add a row for flag `5`, value `ERR`,
   after the existing `5,…,B` row:
   - id `5`, name `Database coverage`, value `ERR`
   - explanation: `One or more database coverage analyses could not be
     completed. Please see error messages displayed in the Database
     Coverage report`
   - outcome: `The analysis could not be completed due to errors`
   - level `2`
   Quote fields that contain commas. This row also appears automatically
   in the report's "Flag definitions" modal
   (`scripts/src/report/templates/components/flags-modal.html`).
2. **`scripts/src/utils/flags.py`**, in `Flag.read`, the loop that builds
   `processed_flags[FLAGS.DB_COVERAGE_ALL][ttype][target]` (currently
   around lines 230–290):
   - Before the min/max selection, check whether any of `flag_5_1`,
     `flag_5_2`, `flag_5_3` has value `FLAGS.ERROR` (read `['value']`
     when `as_json`, else `.value`, as the existing `all_na` check does).
   - If so, set `repr_flag = Flag(FLAGS.DB_COVERAGE_ALL,
     value=FLAGS.ERROR, target=target, target_type=ttype, query=query)`,
     converted with `.to_json()` when `as_json` (as `null_flag` is), and
     skip the min/max and `5B` logic for that target.
   - Otherwise keep the existing logic. The `repr_value != FLAGS.ERROR`
     term in `needs_special_flag` becomes unreachable once errors are
     handled first; remove it and update the neighbouring comment so it
     no longer mentions errors. Keep the `all_na` exclusion.
   - Keep the change small. Don't refactor the surrounding merge code.
3. **Templates:** no change. Confirm by reading
   `scripts/src/report/templates/components/results/1-candidate-species.html`
   (line ~227), `components/results/2-taxa-of-interest.html`,
   `components/results/toi-modals.html`,
   `components/conclusions/toi-table.html`,
   `components/conclusions/pmi-table.html` and
   `macros/db-coverage-target-modal.html`: all use `flag.bs_class`,
   `flag.outcome` and `flag.level` from `flags['5']`, so they pick up the
   new value. `render_level_icon(2)` shows the exclamation-circle icon.
4. **Unit tests** (agent-owned, see Testing decision) in
   `scripts/tests/test_flags_coverage.py`, using the existing `_roll_up`
   helper:
   - Change `test_error_without_locus_stays_an_error` and
     `test_error_with_locus_is_neutral`: the agreed contract changed
     (#376), so they now expect `flag.value == 'ERR'`,
     `flag.flag_id == '5'`, `flag.level == 2`, `flag.bs_class ==
     'warning'` and `flag.outcome == 'The analysis could not be completed
     due to errors'`. Rename them to describe the new behaviour (e.g.
     `test_all_errors_without_locus_is_a_warning`,
     `test_all_errors_with_locus_is_a_warning`).
   - Add cases from the Objective table: `A, ERR, ERR` with locus (the
     issue's case); `C, ERR, A` with locus (`ERR` beats danger: value
     `ERR`, level 2, not 3); `A, ERR, NA` with locus (`ERR` beats a level-0
     `NA`).
   - Keep all other existing tests and assertions unchanged.
   - Write expected values from the table above, not by calling the
     production roll-up code.

## Testing decision

Recorded 2026-12-21 by the user for the scope of task 21 (issue #376):
**mixed**.

- **Affected suites:** unit tests `scripts/tests/test_flags_coverage.py`
  (2 tests change, ≥3 added); Selenium report checks
  `test/selenium/test_reports.py` via
  `test/selenium/expected/14_Scenario_02.yaml` and
  `test/selenium/expected/7_barcode84_contig1_PE250203-B_REP1_KAPA.yaml`
  (`database_coverage` → `targets` state).
- **New assertions:** the agent writes and changes the unit tests in
  `scripts/tests/test_flags_coverage.py` described above.
- **Who runs checks:** the agent runs the unit tests and flake8. The user
  runs nf-test core + Selenium in CI (`nf-test` label on the PR).
- **Who reviews drift:** the user reviews Selenium drift.
- **Who may update expected results:** the user only, for Selenium
  expected YAMLs and reference reports. The agent must not edit
  `test/selenium/expected/**`, run `testkit.py promote`/`ingest`, or
  change `test/*/flags` baselines or nf-test snapshots.

## Validation

Record each check actually run and its outcome, including failures and
checks that were skipped or unavailable.

1. **Unit tests** (`.vscode/launch.json` "Unit tests"), on `main` first
   for a baseline, then on the branch:
   ```bash
   source scripts/venv/bin/activate
   GENBANK_CONCURRENCY_TEST=0 PYTHONPATH=scripts \
     python -m unittest discover -s scripts/tests -p 'test*.py' -b
   ```
   And the focused file:
   ```bash
   cd scripts
   python -m unittest tests.test_flags_coverage -v
   ```
   Expect all `test_flags_coverage` cases to pass, and no new failures
   elsewhere compared with the `main` baseline. Before the code change,
   the new/changed tests must fail (this shows they detect the bug).
2. **Lint:** flake8 with default rules on the changed Python files,
   before and after, to separate existing findings from new ones:
   ```bash
   /home/cameron/.local/envs/claude/bin/flake8 --isolated \
     scripts/src/utils/flags.py \
     scripts/tests/test_flags_coverage.py
   ```
   No new findings. No Nextflow files change, so `nextflow lint` is not
   needed.
3. **CSV check:** `scripts/config/flags.csv` still loads: the unit tests
   load it through `Config.read_flag_details_csv`; a malformed level would
   raise `ValueError`.
4. **Optional local report check (agent):** if a query directory with
   flags is available locally (e.g. from an integration-test run), render
   a report with `p6_report.py` and confirm the target with `ERR`
   sub-flags shows `btn btn-warning` and the new tooltip. Otherwise skip
   and say so.
5. **Diff review:** the final diff touches only
   `scripts/config/flags.csv`, `scripts/src/utils/flags.py`,
   `scripts/tests/test_flags_coverage.py` and the close-out files. Check
   it against `AGENTS.md` writing standards, with no unrelated cleanup.

## Test impact and manual review

- **Expected change (Selenium, user review):** in reports regenerated with
  the fix, these coverage target states change from `'[unavailable]'` to
  `'[warning]'`:
  - `test/selenium/expected/14_Scenario_02.yaml`, `database_coverage` →
    `targets`: candidate *Phyllocnistinae sp. BOLD:ABZ3983* (5.2ERR,
    5.3ERR).
  - `test/selenium/expected/7_barcode84_contig1_PE250203-B_REP1_KAPA.yaml`,
    `database_coverage` → `targets`: candidate *Lycaenidae sp. SSG-2014a*
    (5.2ERR, 5.3ERR).
  These were found by scanning `test/selenium/expected/reports/*.html`
  for the ERR tooltip on summary buttons and the YAMLs for `5.xERR`; no
  other fixture has an `ERR` sub-flag. The reference reports in
  `test/selenium/expected/reports/` would also differ if regenerated.
- **Possible change, needing evidence:** live data may produce `ERR` for
  other targets in a CI run (e.g. GBIF API failures); those would also
  show `[warning]`. Classify them as reference-data drift, not as this
  task's change.
- **Not affected:** flag baselines `test/*/flags` and `bin/test_flags.py`
  (only 5.1/5.2/5.3 files are compared; summary Flag 5 is computed at
  read time and never written); nf-test core assertions and snapshots;
  sub-flag rows inside the coverage modal (5.xERR stays grey).
- **Handoff to the user (manual review, pending):**
  1. Add the `nf-test` label to the PR. This runs
     `.github/workflows/nf-test.yml` with the branch image.
  2. In the Selenium summary / `review.html` artifact, confirm the two
     candidates above now show `[warning]` and no other coverage state
     changed for reasons other than live-data drift.
  3. Update the two expected YAMLs (and reference reports if desired).
     Only the user may promote fixtures.
  4. Open the regenerated Scenario_02 report and check the
     *Phyllocnistinae sp. BOLD:ABZ3983* button is yellow with the tooltip
     "The analysis could not be completed due to errors".

## Close-out

- [x] `spec/python/modules/flags.md` §2 catalogue: row `5` is now
  `NA(0) B(2) ERR(2) — per target`.
- [x] `spec/python/modules/flags.md` FLG-013 / new FLG-015: the `ERR`
  rule is new behaviour, so it got a new ID, FLG-015 ("any `ERR`
  sub-flag gives `5ERR`, level 2, whatever the others"), instead of being
  folded into FLG-013. FLG-013 now applies when no sub-flag is `ERR`, and
  its `ERR` exception for `5B` was removed (unreachable).
- [x] `spec/python/modules/flags.md` FLG-D-002: noted that `ERR`
  sub-flags are handled first by FLG-015. `spec/defects.md` FLG-D-002 and
  `spec/decisions.md` D-16: unchanged, because the general level-0 rule
  stays open.
- [x] `spec/python/p6-report.md` P6-051: now cites FLG-013 and FLG-015
  (planned as "None"; added so the requirement points at the error rule
  too).
- [x] `docs/src/understanding-the-analysis.md` "Assessment of database
  coverage": added a plain-language paragraph; rendered into
  `docs/understanding-the-analysis.html` with `scripts/dev/render_docs.py`.
  The render also changed `docs/allowed-loci.html` (unrelated, stale
  against config); that was reverted and recorded in `tasks/todo.md`.
- [x] `docs/output.md` / `README.md`: None — they don't describe button
  colours.
- [x] `tasks/changelog.md`: line added (task 21_flag5_error_warning, #376).
- [x] Task status: done, brief moved to `tasks/completed/`, removed from
  `tasks/active.md`.

## Completion criteria

- `5ERR` row exists in `scripts/config/flags.csv` with level 2 and the
  agreed outcome text.
- `Flag.read` returns `5ERR` for every target with any `ERR` sub-flag,
  and is otherwise unchanged (Objective table).
- `scripts/tests/test_flags_coverage.py` covers the table rows; all unit
  tests pass with no new failures against `main`; flake8 shows no new
  findings.
- Diff limited to the files listed in Validation step 5.
- Every `## Close-out` item is ticked or has a reason.
- Implementation status and manual validation status are reported
  separately. The Selenium handoff stays **pending** until the user
  reports the CI result and updates the two expected YAMLs; it is never
  marked passed without user evidence.

## Risks

- `ERR` now outranks a danger result (e.g. 5.1C "not in database" + 5.2
  ERR shows yellow, not red). This was the user's choice; the danger is
  still visible inside the modal.
- The `as_json=True` path of `Flag.read` has no production caller; keep
  it consistent (`to_json()`) but it is only exercised if a test covers
  it.

## Outcomes

Implementation completed 2026-12-21 on branch `task-21-flag5-error-warning`
(worktree `.worktrees/task-21-flag5-error-warning`).

**Implementation status:** done. **Manual validation status:** done (user reviewed CI 2026-12-21; fixtures promoted)
(Selenium review below).

### Completed work

- `scripts/config/flags.csv`: new row `5ERR`, level 2, outcome "The
  analysis could not be completed due to errors". No quoting needed (no
  commas in fields).
- `scripts/src/utils/flags.py`: in `Flag._post_process_flags`, any `ERR`
  among 5.1/5.2/5.3 now gives summary `5ERR` (converted with `to_json()`
  when `as_json`). The existing highest/lowest-level rule and the `5B`
  "no locus" rule moved, unchanged apart from dropping the now-unreachable
  `ERR` exclusion, into a new classmethod
  `Flag._represent_assessed_coverage`. A local `get_value` helper reads a
  flag's value in both object and JSON form.
- `scripts/tests/test_flags_coverage.py`: the two all-`ERR` tests now
  expect `5ERR` warning (renamed to
  `test_all_errors_without_locus_is_a_warning` /
  `test_all_errors_with_locus_is_a_warning`); added
  `test_success_with_related_errors_is_a_warning` (A/ERR/ERR, the issue's
  case), `test_error_outranks_danger` (C/ERR/A) and
  `test_error_outranks_not_assessed` (A/ERR/NA). Each checks flag id,
  value, level, `bs_class` and outcome text. Other tests unchanged.
- Templates: unchanged, as planned.

### Deviations

- Brief step 2 said to keep the change inline. Adding the `ERR` branch
  inline would have nested the existing rule another level, past the
  79-character limit, so the non-error branch moved into
  `_represent_assessed_coverage`. Behaviour is the same: same flag order,
  and `min`/`max` still return the first flag on ties.
- The main checkout has no `scripts/venv`. Checks used
  `.worktrees/task-20-blast-hit-missing-taxonomy/scripts/venv` (a plain
  venv with no extra environment variables; dependencies are unchanged
  since task 20).

### Validation (checks actually run)

1. Unit tests, baseline on the branch before edits: 306 run, OK
   (1 skipped).
2. New/changed tests before the code change: 5 of 9 in
   `tests.test_flags_coverage` failed, as expected (they detect the bug).
3. After the change: `tests.test_flags_coverage` 9/9 OK; full suite
   (`GENBANK_CONCURRENCY_TEST=0 PYTHONPATH=scripts python -m unittest
   discover -s scripts/tests -p 'test*.py' -b`) 309 run, OK (1 skipped).
4. Lint: `/home/cameron/.local/envs/claude/bin/flake8 --isolated
   scripts/src/utils/flags.py scripts/tests/test_flags_coverage.py`, clean
   before and after (no pre-existing findings). `git diff --check` clean.
   No Nextflow changes, so no `nextflow lint`.
5. CSV check: `flags.csv` loads (covered by the unit tests).
6. Rendered report (Validation step 4): the database coverage mode
   fixture `scripts/tests/test-data/coverage_report` (target *Aphididiae*,
   5.1/5.2/5.3 all `ERR`) was rendered with `main` and with this branch,
   in scratch copies:
   - before: `/tmp/claude-1000/s/058672139577/scratchpad/render/before/report_coverage_2026-12-21_09_00_00.html`
   - after: `/tmp/claude-1000/s/058672139577/scratchpad/render/after/report_coverage_2026-12-21_09_00_00.html`
   The only differences: the *Aphididiae* button changes from
   `btn btn-secondary` (dash icon) to `btn btn-warning` (exclamation
   icon), and the flag definitions table gains the `5ERR` row. A
   per-query report (where the button tooltip shows the outcome text) was
   not rendered: no local per-query output with `ERR` flags exists, and
   the integration tests need live APIs. The tooltip text is covered by
   the unit tests' `outcome` assertion.
7. Diff review: changes limited to `scripts/config/flags.csv`,
   `scripts/src/utils/flags.py`, `scripts/tests/test_flags_coverage.py`
   and this brief; checked against `AGENTS.md` writing standards (new
   method and helper have docstrings; no history comments).

### Selenium review and fixture promotion

- 2026-12-21: the user ran nf-test on PR #402 (artifacts
  `~/Downloads/td-pr-402/`: `test-report.json`, `reports.zip`) and
  confirmed the results were as expected. Four fixtures failed, all with
  only `[unavailable]` → `[warning]` drift:
  - `14_Scenario_02` — candidate *Phyllocnistinae sp. BOLD:ABZ3983*
    (`database_coverage.targets`).
  - `7_barcode84_contig1_PE250203-B_REP1_KAPA` — candidate *Lycaenidae
    sp. SSG-2014a* (`database_coverage.targets`).
  - `5_barcode_73_rid8934-1-1_MOL-025_cluster_7_RC62` — PMI and TOI
    *Xanthomonas gyrase B* (`overview_tab.target_rows` and
    `database_coverage.targets`).
  - `9_barcode_90_Bljuzgavac_Grapevine_vitivirus_cluster_4_RC263` — PMI
    and TOI *Grapevine vitivirus* (same fields).
- Samples 5 and 9 were not predicted in the Test impact section. Their
  targets are in neither COL nor NCBI, so 5.1–5.3 are all `ERR` (the
  report says coverage "could not be evaluated"). The planning scan
  looked for the `ERR` tooltip on candidate/TOI result buttons and for
  `5.xERR` text in the YAMLs; PMI/TOI conclusion-table buttons carry no
  outcome tooltip, and these modals show no flag text, so both checks
  missed them. The drift is the intended behaviour.
- At the user's request, the agent promoted the four fixtures with
  `test/selenium/testkit.py promote <N> -d <unzipped reports>` (Selenium
  venv created at `test/selenium/venv`, gitignored). A `--yes` preview on
  a scratch copy listed every change first. Only the state changes were
  accepted at first. `14_Scenario_02` PMI *Diptera* DB record count
  1307256 → 1307226 (`overview_tab.target_rows` and
  `database_coverage.record_count`) is live-data drift within the
  ±10% tolerance; it was declined at first, then promoted at the
  user's request (2026-12-21). Promotion also bumped each fixture's `date:`, moved an
  unchanged `row_count` entry (schema round-trip), and replaced the four
  reference HTMLs in `test/selenium/expected/reports/` with the CI
  reports.
- After promotion, `pytest test_reports.py --dir <unzipped reports> -k
  "Scenario_02 or barcode_73 or barcode84 or barcode_90"`: 4 passed.
- After promoting the *Diptera* drift: `pytest test_reports.py --dir
  <unzipped reports> -k Scenario_02`: 1 passed.
