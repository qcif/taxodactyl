# Task 18 — Don't treat a synonym's accepted record as a tie with itself

**Status:** active
**Priority:** low (the issue's label; the warning is misleading, but the chosen record is correct)
**Issue:** [#389 — Report says it both used and ignored the same Bruchophagus abnormis record](https://github.com/qcif/taxodactyl/issues/389)
**Close-out:** with-code
**Implementation authorization:** granted (user ran `/speckit-implement 18`, 2026-12-10)
**Scope:** Python database-coverage code only:
`RelatedTaxaGBIF._get_accepted_candidates` in
`scripts/src/gbif/relatives.py`, plus unit tests in
`scripts/tests/test_gbif.py`. No Nextflow, report template,
`scripts/config/flags.csv`, nf-test, Selenium or flag-baseline changes. Spec
and changelog updates are listed under `## Close-out`.
**Source material:**
- Issue #389 (sample Scenario_04, TOI *Bruchophagus abnormis*; attached
  report `report_Scenario_04_2026-11-23_04_32_25.html`).
- `spec/python/p5-db-coverage.md` P5-011 (same-name tie-break) and P5-013
  (tie-break error message).
- Completed task `tasks/completed/08_col_duplicate_name_tiebreak.md` (#351),
  which added the tie-break.
- No Spec Kit feature directory is configured, so this brief uses `spec/`,
  source and tests directly. No `tasks/todo.md` item covers this issue.

## Overview

When the workflow looks up a species in GBIF (the Catalogue of Life (COL)
names service), GBIF returns a short list of name suggestions. Sometimes two
suggestions share a name, so task 08 added a "tie-break" that picks one and
writes a warning in the report: "Using key A; ignoring key B".

For *Bruchophagus abnormis*, GBIF returns two suggestions:

| Key | Name | Status |
|---|---|---|
| 296496790 | *Bruchophagus abnormis* Zerova, 1984 | ACCEPTED |
| 296496792 | *Bruchophagus (Bruchophagus) abnormis* Zerova, 1984 | SYNONYM (points to 296496790) |

Both have the same search score, so GBIF can return them in either order.
When the synonym comes first, the code swaps it for its accepted record
(296496790). It then reaches the real accepted suggestion (also 296496790)
and counts it as a second, competing record. The report then says it used
296496790 and ignored 296496790.

**Fix:** when collecting tied records, skip any record whose key is already in
the list. The tie-break, and its warning, should only happen when at least two
*different* keys remain.

**Outstanding decisions:** none.

## Preconditions

- Check out a branch from `main` (baseline `b6e52eb`).
- Task 17 (`17_gbif_occurrence_taxon_ids`, branch
  `task-17-gbif-occurrence-taxon-ids`) also edits
  `scripts/src/gbif/relatives.py`, but only `for_country` and nearby code
  (around line 412 onward). This task edits `_get_accepted_candidates`
  (lines 215–278 on `main`). Expect at most a trivial merge, whichever
  merges first.
- Reproduce the GBIF data (checked 2026-12-10; today GBIF lists the accepted
  record first, so the live order does not show the bug):

  ```bash
  DS=7ddf754f-d193-4cc9-b351-99906754a03b
  curl -s "https://api.gbif.org/v1/species/suggest?q=Bruchophagus%20abnormis&limit=20&datasetKey=$DS" \
    | jq -c '.[] | {key, canonicalName, rank, status, acceptedKey, speciesKey}'
  # {"key":296496790,"canonicalName":"Bruchophagus abnormis","rank":"SPECIES","status":"ACCEPTED",...}
  # {"key":296496792,"canonicalName":"Bruchophagus abnormis","rank":"SPECIES","status":"SYNONYM","acceptedKey":null,"speciesKey":296496790}
  ```

  The suggest record for the synonym has `acceptedKey: null`, so
  `_get_synonym_key` falls back to `speciesKey` (296496790).

## Objective

1. In `_get_accepted_candidates`, a later accepted suggestion whose `key`
   equals the first accepted record's key, or the key of a tie already
   collected, is skipped. It is not a tie.
2. When only one distinct key remains, `_get_taxon_record` takes the
   single-candidate path: no `_resolve_tie`, `tie_break` stays `None`, no
   warning log, and no `DB_COVERAGE` tie-break error in the report.
3. `from_synonym` is still set when the first suggestion was a synonym, so the
   existing P5-013 synonym message is unchanged.
4. Genuine ties between different keys (e.g. *Drosophila* 298353264 vs
   314480147) behave exactly as before.
5. The chosen key never appears in `tie_break['rejected']`.

## Implementation

Follow "Writing standards" in `AGENTS.md` (docstrings, no history comments)
and `~/.claude/CLAUDE.md` Python style. Run
`source scripts/venv/bin/activate` before any Python.

1. `scripts/src/gbif/relatives.py`, `RelatedTaxaGBIF._get_accepted_candidates`:
   in the `if first is not None:` branch, after building `record` and
   before appending to `ties`, skip the record if `record.key` equals
   `first[0].key` or any key already in `ties`. A small set of seen keys,
   started when `first` is set, is the simplest way.
   - Keep the existing rule that synonyms after the first accepted record
     are skipped without resolving them (no new network calls).
   - Update the method docstring: later items are accepted, non-synonym
     suggestions with the same name and rank **and a different key**.
2. No change is needed to `_resolve_tie`, `_break_tie`, `tie_break_message`
   or `scripts/src/coverage/targets.py`. With duplicates removed, they only
   see distinct records.
3. Lint: `/home/cameron/.local/envs/claude/bin/flake8 scripts/src/gbif/relatives.py scripts/tests/test_gbif.py`.

## Testing decision

Recorded 2026-12-10 for task 18 scope (user answer to `/speckit-tasks`):
**mixed**.

| Suite | Implements new assertions | Runs checks | Reviews drift | May update expected results |
|---|---|---|---|---|
| Python unit tests (`scripts/tests/test_gbif.py`) | Agent | Agent | — | Agent, only for the new test(s) described below |
| flake8 | — | Agent | — | — |
| nf-test (`test/core`, snapshots) | — | User | User | User only |
| Selenium (`test/selenium/expected/16_Scenario_04.yaml`, expected reports) | — | User | User | User only |

The agent must not change nf-test snapshots, flag baselines or Selenium
fixtures.

## Validation

Automated (agent):

1. Add tests to `TestDuplicateNameTieBreak` in `scripts/tests/test_gbif.py`,
   using new module-level fixtures for *Bruchophagus abnormis* built from the
   real GBIF fields above (keys 296496790 and 296496792; synonym suggest
   record with `acceptedKey: None`, `speciesKey: 296496790`; the
   `name_usage` mock returns the accepted record for key 296496790). Follow
   the existing `_setup` / `DROSOPHILA_SUGGEST` pattern.
   - `test_synonym_then_its_accepted_record_is_not_a_tie`: suggest order
     `[synonym 296496792, accepted 296496790]`. Assert `taxon.key ==
     296496790`, `taxon.tie_break is None`, and `taxon.from_synonym ==
     'Bruchophagus abnormis'`.
   - `test_accepted_then_its_synonym_is_not_a_tie`: order
     `[accepted, synonym]`. Assert the same key, `tie_break is None` and
     `from_synonym is None` (this is today's live order; it guards the
     existing behaviour).
   - `test_repeated_key_with_a_real_tie_is_listed_once`: suggest order
     `[DROSOPHILA_EMPTY_KEY, DROSOPHILA_KEY, DROSOPHILA_KEY]`. Assert
     `tie_break['rejected'] == [(DROSOPHILA_EMPTY_KEY, ...)]` and the
     message says "GBIF returned 2 accepted records". Each key is enriched
     once (`mock_name_usage.call_count == 2`).
   - Expected values come from the GBIF data above and the agreed behaviour,
     not from running the new code. Do not change or weaken the existing
     `TestDuplicateNameTieBreak` or `TestBreakTie` assertions.
2. Confirm the first new test **fails on `main`** before the fix (it should
   produce a tie-break with 296496790 as both chosen and rejected), then
   passes after.
3. Run the full unit suite (as in `.vscode/launch.json` "Unit tests" and
   `.github/workflows/unit-tests.yml`):

   ```bash
   source scripts/venv/bin/activate
   PYTHONPATH=scripts GENBANK_CONCURRENCY_TEST=0 \
     python -m unittest discover -s scripts/tests -p 'test*.py' -b
   ```

4. Run flake8 on the changed files (see Implementation step 3).

Record each check that was run, and its result, in `## Outcomes`, including
failures or skipped checks.

## Test impact and manual review

- `scripts/tests/test_gbif.py`: new tests only. Existing tie-break tests are
  expected to pass unchanged: their fixtures have no repeated keys.
- `scripts/tests/test_coverage_targets.py` (tie-break error tests): not
  affected; they set `tie_break` directly.
- `test/selenium/expected/16_Scenario_04.yaml`: has no tie-break warning,
  which is already the fixed behaviour. No change expected. Before the fix,
  Scenario_04 could show the warning when GBIF listed the synonym first, a
  possible cause of flaky Selenium failures. After the fix it should never
  appear.
- nf-test core assertions (`test/core/CoreAssertions.groovy`): do not check
  the tie-break text. No snapshot change expected.
- Expected reports with real tie-break warnings
  (`test/selenium/expected/reports/18_SME25-218.html`,
  `test/selenium/expected/reports/2_barcode_57_1916-01_Grapevine_virus_E_cluster_0_RC2300.html`)
  list two **different** keys and must not change.

**Manual handoff (user):** if you run nf-test or Selenium for this branch,
check that the Scenario_04 report has no "GBIF returned … accepted records
named 'Bruchophagus abnormis'" warning. Also check that the *Drosophila*
(SME25-218) and *Vitivirus* (Grapevine virus E) warnings still name two
different keys. Coverage percentage changes for Scenario_04 are outside this
task (the issue says so) and come from live reference-data drift, not this
fix. Manual review status: **pending**. It is not required for task
completion unless you run those suites.

## Close-out

- [ ] `spec/python/p5-db-coverage.md` P5-011: in the "Same-name tie-break"
      sentence, say tied records must have a **different key** from the
      first accepted record and from each other. A later suggestion with the
      same key (for example the accepted record a leading synonym resolved
      to, *Bruchophagus abnormis* 296496790, #389) is not a tie.
- [ ] `spec/python/p5-db-coverage.md` P5-013: add "The chosen key never
      appears among the ignored keys."
- [ ] `spec/python/p5-db-coverage.md` test list (the `tests/test_gbif.py`
      bullets near line 246 and line 252): add "a synonym and its own
      accepted record are not a tie, and a repeated key is counted once
      (P5-011)".
- [ ] `docs/` / `README.md`: none. No user-facing docs describe the
      tie-break warning.
- [ ] `spec/defects.md`: none. This defect was never recorded there.
- [ ] `tasks/changelog.md`: "The database coverage section no longer warns
      that GBIF returned several records when the same record was listed
      twice, once under an alternative name (e.g. *Bruchophagus abnormis*)
      (task 18_tie_break_duplicate_key, #389)"
- [ ] Task status: done, brief moved to `tasks/completed/`, removed from
      `tasks/active.md`.

## Completion criteria

- Objectives 1–5 hold, shown by the new unit tests.
- The new synonym-first test failed on `main` and passes on the branch; the
  full unit suite and flake8 pass, or failures are reported with output.
- No nf-test snapshot, flag baseline or Selenium fixture changed.
- Every `## Close-out` item is ticked or has a reason.
- `## Outcomes` records the checks run and their results. Manual review
  stays **pending** unless the user reports evidence.

## Risks

- GBIF's order for equal-score suggestions changes over time, so the live
  bug can't be reproduced on demand. The mocked suggest order in the unit
  tests is the regression guard.

## Outcomes

Implemented 2026-12-10 on branch `task-18-tie-break-duplicate-key`
(worktree `.worktrees/task-18-tie-break-duplicate-key`).

**Completed work**

- `scripts/src/gbif/relatives.py`, `_get_accepted_candidates`: keeps a set
  of seen keys, started with the first accepted record's key. A later
  accepted suggestion whose key is already in the set is skipped, so it is
  not a tie. Synonyms after the first accepted record are still skipped
  without any lookup. Docstring updated. `_resolve_tie`, `_break_tie`,
  `tie_break_message` and `scripts/src/coverage/targets.py` are unchanged.
- `scripts/tests/test_gbif.py`: new *Bruchophagus abnormis* fixtures
  (`BRUCHOPHAGUS_SUGGEST`, `BRUCHOPHAGUS_USAGE`) built from the live GBIF
  suggest and `/v1/species/296496790` records, and three new tests in
  `TestDuplicateNameTieBreak`:
  - `test_synonym_then_its_accepted_record_is_not_a_tie`
  - `test_accepted_then_its_synonym_is_not_a_tie`
  - `test_repeated_key_with_a_real_tie_is_listed_once`

  Existing tie-break tests are unchanged.

Objectives 1–5 are covered: duplicates are skipped (1); with one distinct
key there is no tie-break (2); `from_synonym` is still set when the synonym
comes first (3); the existing *Drosophila* tie tests pass unchanged (4); the
chosen key is not in `rejected` (5).

**Validation**

- Before the fix: `test_synonym_then_its_accepted_record_is_not_a_tie`
  failed with `tie_break` `{'chosen': (296496790, ...), 'rejected':
  [(296496790, ...)], ...}`, reproducing #389.
  `test_repeated_key_with_a_real_tie_is_listed_once` also failed (298353264
  was listed as both chosen and rejected). The accepted-first test passed,
  as expected.
- After the fix: full unit suite (`python -m unittest discover -s
  scripts/tests -p 'test*.py' -b`, `GENBANK_CONCURRENCY_TEST=0`): 288 tests,
  OK (1 skipped).
- flake8 on both changed files: clean.
- No nf-test snapshot, flag baseline or Selenium fixture was changed.
- No workflow report was rendered: GBIF currently lists the accepted record
  first, so a live run can't show the before/after difference. The mocked
  suggest order in the unit tests is the regression guard.

**Deviations**

- `scripts/venv` does not exist in the main checkout or this worktree. The
  tests were run with the task 17 worktree's venv
  (`.worktrees/task-17-gbif-occurrence-taxon-ids/scripts/venv`), with
  `PYTHONPATH` pointing at this worktree's `scripts/`.

**Manual review:** pending (nf-test and Selenium are user-run; see "Test
impact and manual review").

**Follow-ups:** none.

