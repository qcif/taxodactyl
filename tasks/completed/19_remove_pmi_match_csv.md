# Task 19 — Stop writing the unused preliminary_id_match.csv

**Status:** done
**Priority:** low (no consumer reads the file; the issue is labelled `bug`
because of defect P3-D-008 and the red core check it causes)
**Issue:** [#377 — Remove generation of the unused preliminary_id_match.csv output](https://github.com/qcif/taxodactyl/issues/377)
**Close-out:** with-code
**Implementation authorization:** given by the user on 2026-12-16 (`speckit-implement 19`)
**Scope:** Stop P3 writing `preliminary_id_match.csv`. Remove the config key,
the Nextflow output and the report-channel wiring that exist only for it.
Remove the core nf-test check that validates it. Flag 7 (`7A`/`7B`/`7NA`)
and the report stay exactly the same. Out of scope: deleting files from old
runs, any replacement file, and any option to turn the CSV back on (all
excluded by the issue).
**Source material:**
- Issue #377 and its comment ("remove the output altogether, it has no
  downstream consumer").
- `spec/python/p3-assign-taxonomy.md` §7 (P3-050, P3-051, P3-052) and its
  defects table (P3-D-008).
- `spec/contracts/query-folder.md` §1 and §2 (file matrix row: "unread,
  `P3-D-008`").
- `spec/defects.md` P3-D-008.
- `spec/tests.md` TST-037 and the "Historical baseline evaluation
  (2026-11-24)" paragraph, which keep `C.pmi` failing "until a separate fix".
- `tasks/todo.md` item "Fix `_write_pmi_match` in
  `scripts/p3_assign_taxonomy.py` … (P3-D-008)" from task
  12_core_nf_test_assertions. This brief takes it on (the defect goes away
  with the file), so the item is removed from `tasks/todo.md`.
- No Spec Kit feature directory is configured, so this brief uses `spec/`,
  source and tests directly.

## Overview

**What happens now.** In step P3, Taxodactyl checks whether the sample's
preliminary ID (the identification the lab supplied in the metadata) matches
the taxonomy of the single assigned species. The result is Flag 7: `7A`
(match), `7B` (no match) or `7NA` (nothing to compare). On `7A`, P3 also
writes a small file, `preliminary_id_match.csv`. Nothing reads that file —
not the report, not any later step. It is also written wrongly: the header
and data row are run together on one line (defect P3-D-008). That makes the
core nf-test check `C.pmi` fail for two samples, so core CI is red.

**The fix.** Stop writing the file and delete everything that exists only to
name, collect or test it. Keep the Flag 7 logic and `7.flag` exactly as they
are. For the same input, a `7A` sample gets the same `7.flag` and the same
report, just without the CSV.

**Open decisions.** None. Testing and close-out timing were decided by the
user on 2026-12-16 (see below). The user authorised implementation on
2026-12-16.

## Preconditions

- Check the branch first (`git branch --show-current`); `speckit-implement`
  creates `task-19-remove-pmi-match-csv` in a worktree.
- `source scripts/venv/bin/activate` before running Python.
- Task 12 (core assertions) is complete; its `C.pmi` check exists in
  `test/core/CoreAssertions.groovy` and `test/core/schema.yaml`.

## Objective

1. `scripts/p3_assign_taxonomy.py` no longer creates
   `preliminary_id_match.csv` for any sample.
2. Flag 7 values are unchanged for every input: `7A` when the preliminary ID
   equals (case-insensitive) any taxonomy value of the single strict
   candidate species, `7B` when it doesn't, `7NA` when there is no taxonomic
   identification (P3-050, P3-051).
3. No config key, Nextflow `ext`, process output or channel refers to the
   file.
4. The HTML report for a `7A` sample is unchanged.
5. The core nf-test no longer has a `C.pmi` check, and a stray
   `preliminary_id_match.csv` in a candidate folder fails the existing
   "only known files" rule.

## Implementation

Follow "Writing standards" in `AGENTS.md` (no history comments, docstring on
every new Python function, header comment on any new Nextflow process) and
`~/.claude/CLAUDE.md` Python style. Make no other changes.

### Phase 1 — Python (P3 and config)

1. `scripts/p3_assign_taxonomy.py`, `_write_pmi_match` (around line 555):
   - Delete the `if match:` block that opens `config.pmi_match_csv` and
     writes the two `','.join(...)` lines.
   - Keep the comparison and both `Flag.write` calls unchanged. Since only
     the truth of `match` is now used, it may become `any(...)` over the
     taxonomy values; keep the case-insensitive equality exactly as is.
   - Rename the function to `_write_pmi_flag` and update its one call site
     (around line 339, after `_write_taxonomic_id`). Give it a docstring that
     says it writes Flag 7 and nothing else. (Renaming is optional; if kept,
     still fix the docstring.)
2. `scripts/src/utils/config/schema.py` (around line 255): delete the
   `pmi_match_csv` field.
3. `scripts/src/utils/config/mappings.py` (around line 231): delete the
   `'pmi_match_csv': StringMapping(... env_name='PMI_MATCH_CSV')` entry.
4. `scripts/config/default.yml` line 27: delete
   `pmi_match_csv: preliminary_id_match.csv`.
5. Confirm with `grep -rn pmi_match scripts/ --include=*.py` that nothing
   else reads `config.pmi_match_csv`. Leave the historical test fixtures
   `scripts/tests/test-data/params.json`,
   `scripts/tests/test-data/integration/blast/110/params_2025-05-28_23-17-49.json`
   and
   `scripts/tests/test-data/integration/blast/161/data/collected_outputs/report_context.json`
   untouched: they are recorded outputs of old runs.
6. Confirm a user config file that still sets `pmi_match_csv` is not
   rejected: `ConfigSchema` (`schema.py` line ~378) sets no `extra='forbid'`,
   so pydantic ignores unknown keys. Check this in the unit test (Phase 4)
   rather than assuming.

### Phase 2 — Nextflow wiring

1. `conf/filenames.config` line 24: delete the `ext.pmi_match_csv = ...` line.
2. `modules/extract/candidates/main.nf` lines 46–47: delete the
   `preliminary_id_match_files` output (the `tuple val(query_folder),
   path(... pmi_match_csv ...), optional: true, emit: ...` pair).
3. `workflows/taxodactyl.nf` line 200: delete
   `.mix(EXTRACT_CANDIDATES.out.preliminary_id_match_files)` from
   `ch_candidates_for_report`.
4. Grep for any other use: `grep -rn "preliminary_id_match_files\|pmi_match" modules workflows subworkflows conf main.nf nextflow.config`.
   Expect no hits.
5. Lint each edited `.nf` file with `nextflow lint <file>`
   (`modules/extract/candidates/main.nf`, `workflows/taxodactyl.nf`).
   `conf/filenames.config` is a config file; check it with
   `nextflow config -profile test .` or by a successful stub/real run.

### Phase 3 — Core nf-test (agent-owned edits, user-owned runs)

1. `test/core/CoreAssertions.groovy`:
   - Delete the `C.pmi` check block (lines ~565–579, starting
     `// Preliminary-ID match table`).
   - Remove `'preliminary_id_match.csv'` from the `allowed` list in the
     `C.content` check (line ~529). A leftover CSV then fails "only known
     files". Keep every other entry and assertion as is.
2. `test/core/schema.yaml`: delete the `C.pmi` entry (lines ~174–178) and
   remove `preliminary_id_match.csv` from the `files:` list of the candidate
   component (line ~131).
3. `test/core/contracts.test.groovy` lines ~188–197: delete the two `C.pmi`
   scenarios ("PMI CSV with joined lines explains itself in plain words",
   "well-formed PMI CSV passes"). Replace them with one scenario that adds a
   `preliminary_id_match.csv` to a candidate folder and asserts `C.content`
   fails with a diagnostic naming `preliminary_id_match.csv` under "only
   known files". Restore the folder afterwards as the old scenario did.
   Derive the expected diagnostic from the rule wording in
   `CoreAssertions.groovy`, not from copying actual output.
4. `test/core/README.md`: remove the `C preliminary_id_match.csv` row
   (line ~227), the "Known problems" bullet for `C.pmi` (lines ~254–259) and
   the "two malformed PMI files (P3-D-008)" bullet (line ~593). Rephrase the
   surrounding text so the historical evaluation still reads correctly
   (it was true of the 2026-11-23 run, which still contained the files).
5. Do **not** edit `test/core/expected/*.yaml` (no stored value refers to
   the PMI file; confirmed with `grep -ril pmi test/core/expected`), and do
   **not** edit `test/core/evidence-provenance.json` (it records what the
   2026-11-23 run contained).
6. `scripts/tests/test_nf_test_review.py` (line ~97) and
   `scripts/tests/test_nf_test_ingest.py` (lines ~82, ~91) use `C.pmi` /
   `preliminary_id_match.csv` only as sample strings to test rendering and
   ingest. Leave them unless a test fails; if one does, change only the
   sample name, not what is asserted.

### Phase 4 — Python unit test (agent-owned)

Add `scripts/tests/test_pmi_flag.py` (or extend an existing P3 test module
if one fits better). Build a temporary query folder and config the way
`scripts/tests/test_phylogeny_sampling.py` does. Derive every expected value
from the inputs written in the test, not from running the code under test.

- `7A`: taxonomy with `genus: Bruchophagus`, preliminary ID `bruchophagus`
  (different case). Assert `7.flag` holds `A` and that the folder contains
  no `preliminary_id_match.csv` (assert by the literal filename; the config
  key no longer exists).
- `7B`: taxonomy without the preliminary ID. Assert `B` and no CSV.
- `7NA`: `taxonomic_identity` is `None`. Assert `NA` and no CSV.
- A config YAML that still contains `pmi_match_csv: x.csv` loads without
  error (Phase 1 step 6).

Do not mock `Flag.write` or the comparison; those are the behaviour under
test.

## Configuration

Removed: config key `pmi_match_csv` (env var `PMI_MATCH_CSV`), Nextflow
`ext.pmi_match_csv`. Nothing is added. No `nextflow_schema.json` change
(it is not a workflow parameter).

## Testing decision

Decided by the user on 2026-12-16, for this task's whole scope ("Mixed"):

| Suite | New/changed assertions | Runs checks | Reviews drift | May update expected results |
|---|---|---|---|---|
| Python unit tests (`scripts/tests/`) | Agent (Phase 4) | Agent | — | n/a |
| Core nf-test (`test/core/CoreAssertions.groovy`, `schema.yaml`, `contracts.test.groovy`) | Agent (Phase 3) | Agent runs `contracts.test.groovy` offline; **user** runs the full core nf-test | User | User only (`testkit.py ingest`/`promote`; none expected) |
| Selenium (`test/selenium/`) | None | User | User | User only |
| Scenario snapshots (`test/scenario_02/…snap`, `test/scenario_04/…snap`) | None | User (not run in CI) | User | User decides whether to regenerate or retire them |
| Flag baselines | None | — | — | User only |

The agent must not change snapshots, Selenium fixtures, flag baselines or
`test/core/expected/`.

## Validation

Automated (agent):

1. Unit tests, from the repo root:
   ```
   source scripts/venv/bin/activate
   PYTHONPATH=scripts GENBANK_CONCURRENCY_TEST=0 \
     python -m unittest discover -s scripts/tests -p "test*.py" -b
   ```
   Record pass/fail counts before and after the change; any new failure must
   be explained.
2. Python lint, before and after, on changed files only:
   ```
   /home/cameron/.local/envs/claude/bin/flake8 \
     scripts/p3_assign_taxonomy.py \
     scripts/src/utils/config/schema.py \
     scripts/src/utils/config/mappings.py \
     scripts/tests/test_pmi_flag.py
   ```
   No new findings compared with the "before" run.
3. Nextflow lint: `nextflow lint modules/extract/candidates/main.nf` and
   `nextflow lint workflows/taxodactyl.nf`. No new findings.
4. Core contract scenarios (offline, no workflow run), as in
   `test/core/README.md` line ~540:
   `java -cp "$NFT_JAR" groovy.ui.GroovyMain test/core/contracts.test.groovy "$PWD"`.
   All scenarios pass, including the new stray-file scenario.
5. Repository grep: `grep -rn "pmi_match\|preliminary_id_match" --exclude-dir=.git --exclude-dir=.worktrees --exclude-dir=work .`
   Remaining hits are only: `tasks/completed/`, historical test-data JSON
   (Phase 1 step 5), the two sample strings in Phase 3 step 6 (if kept),
   `test/core/evidence-provenance.json`, scenario `.snap` files, the new
   negative assertions, and close-out spec/docs history wording.
6. Final diff review against `AGENTS.md` writing standards: no comments
   describing the change, no unrelated edits.

Manual (user): see the handoff below.

## Test impact and manual review

- **Core nf-test** (`.github/workflows/nf-test.yml`, `nf-test` label,
  `test/core/taxodactyl.assertions.nf.test`). Expected: `C.pmi` disappears
  from the review page; Scenario_04 and
  `barcode_83_P59_Potyviridae_cluster_0_RC205` no longer fail for P3-D-008;
  `C.content` passes for every sample. Because `CoreAssertions.groovy` and
  `schema.yaml` change, earlier evidence is stale (TST-037); a fresh run is
  needed before any ingest/promote. No stored values should change. Any
  other core failure is either reference/API drift or a regression and must
  be investigated, not accepted.
- **Selenium** (`test/selenium/`, run in the same CI job). Expected: no
  change; the report never read the CSV. Any difference in Flag 7 display is
  a suspected regression.
- **Scenario snapshots** `test/scenario_02/taxodactyl.workflow.nf.test.snap`
  (11 entries) and `test/scenario_04/taxodactyl.workflow.nf.test.snap`
  (11 entries) list `preliminary_id_match.csv:md5,…` inside
  `ch_candidates_for_report`. These will go stale (expected change). They are
  not run in CI and already drift with live data (TST-G-009). User decides
  whether to regenerate them; the agent does not edit them.
- **Python integration tests** (`scripts/tests/integration/`): no reference
  to the CSV; no change expected.

**Handoff to user** after implementation:

1. Add the `nf-test` label to the PR (core + Selenium on the self-hosted
   runner, pinned API cache).
2. In the `nf-test-review` artifact, check: no `C.pmi` row; no
   `preliminary_id_match.csv` in any candidate folder; all `7.flag` values
   valid; no new "possible drift" rows.
3. In Selenium results, confirm no Flag 7 differences.
4. Optionally spot-check one `7A` sample's report against a run from `main`:
   Flag 7 and the preliminary-ID section should be identical.
5. Decide about the scenario_02/04 snapshots.

Implementation status and manual validation status are reported separately.
Manual checks stay "pending" until the user reports them.

## Close-out

Runs with the code (`with-code`), via the `close-out` skill, after
implementation and automated checks.

- [x] `spec/python/p3-assign-taxonomy.md`: delete P3-052; delete the
      `preliminary_id_match.csv` row from the outputs table (line ~50); delete
      P3-D-008 from the defects table (line ~219). Optionally add to §7: "P3
      writes Flag 7 only; no match file is written."
- [x] `spec/contracts/query-folder.md`: remove `preliminary_id_match.csv`
      from the §1 unpublished-file list (line ~27) and its §2 matrix row
      (line ~46).
- [x] `spec/contracts/filenames.md` line ~25: remove the `pmi_match_csv` row.
- [x] `spec/python/modules/config.md` line ~143: remove the `pmi_match_csv`
      row.
- [x] `spec/nextflow/config-profiles.md` line ~18: remove `pmi_match_csv`
      from the list of `ext` filenames.
- [x] `spec/nextflow/processes.md` line ~158: remove the
      `preliminary_id_match_files` output row of EXTRACT_CANDIDATES.
- [x] `spec/nextflow/workflow.md`: check the `ch_candidates_for_report`
      description; remove any mention of the PMI-match output (none found at
      planning time). None — no mention found; the mixed
      definition it touched is dead code (NF-D-016).
- [x] `spec/tests.md`: TST-037 — drop the P3-D-008 `C.pmi` example (keep the
      rule that a failed check blocks only its own component). "Historical
      baseline evaluation (2026-11-24)" — note that the two PMI failures were
      resolved by removing the file (task 19, #377), not by fixing the writer.
- [x] `spec/defects.md`: remove P3-D-008 (fixed by removal).
- [x] `docs/environment.html` lines ~548–550: remove the
      `PMI_MATCH_CSV_FILENAME` row. (Check how this page is produced before
      editing; if generated, regenerate instead.) Hand-maintained (no
      template in `docs/src/`), edited directly.
- [x] `docs/output.md`, `README.md`: None — neither mentions the file
      (checked at planning time).
- [x] `docs/example_report.html`: None — its params table is a recorded
      example run (`pmi_match_csv_filename`), not current settings.
- [x] `tasks/changelog.md`: "The workflow no longer writes
      `preliminary_id_match.csv`, an unused and malformed file; Flag 7 and the
      report are unchanged (task 19_remove_pmi_match_csv, #377)"
- [x] Task status: done, brief moved to `tasks/completed/`, removed from
      `tasks/active.md`.

## Completion criteria

- [x] Phases 1–4 done; validation steps 1–6 run and their actual outcomes
      (including failures or skipped checks) recorded in this brief.
- [x] No new flake8 or `nextflow lint` findings.
- [x] `contracts.test.groovy` passes, including the stray-file scenario.
- [x] No snapshot, Selenium fixture, flag baseline or `test/core/expected/`
      file changed by the agent.
- [x] User handoff checks listed with status (pending until the user reports).
- [x] Every `## Close-out` item ticked or marked "None — <reason>".

## Risks

- A user's own `config.yml` or env var setting `pmi_match_csv` /
  `PMI_MATCH_CSV`: should be ignored silently (Phase 4 checks this). If it
  turns out to be rejected, stop and ask the user before adding any
  compatibility code.
- `candidates_files` (`[folder, *]`) collects the whole candidate folder.
  Once P3 stops writing the CSV it drops out of that channel too; nothing
  else needs changing.

## Outcomes

Implemented on branch `task-19-remove-pmi-match-csv`
(worktree `.worktrees/task-19-remove-pmi-match-csv`), 2026-12-16.

**Completed work**

- Phase 1: `_write_pmi_match` is now `_write_pmi_flag` in
  `scripts/p3_assign_taxonomy.py`. It writes Flag 7 only. The comparison is
  `any(...)` with the same case-insensitive equality. The CSV-writing block is
  gone. `pmi_match_csv` was removed from `schema.py`, `mappings.py` (env var
  `PMI_MATCH_CSV`) and `scripts/config/default.yml`. Historical test-data
  JSON is untouched.
- Phase 2: removed `ext.pmi_match_csv` (`conf/filenames.config`), the
  `preliminary_id_match_files` output of EXTRACT_CANDIDATES and its `.mix` into
  `ch_candidates_for_report`. The grep of `modules workflows subworkflows conf
  main.nf nextflow.config` finds no hits.
- Phase 3: removed the `C.pmi` check (`CoreAssertions.groovy`, `schema.yaml`)
  and `preliminary_id_match.csv` from the `C.content` allowed list and the
  candidate component's `files:`. The two `C.pmi` contract scenarios are
  replaced by "preliminary_id_match.csv in a candidate folder is an unknown
  file". It expects `candidate folder: only known files\nExpected: known
  files\nActual: ["preliminary_id_match.csv"]`, derived from `msg`/`show` and
  the `holds` call in `C.content`. `test/core/README.md`: removed the file-table
  row and the Known-problems bullet. Scenario count is now 22, the new scenario
  is listed, and the historical retained-view bullet is reworded so it still
  reads correctly. The example check ID in a `CoreAssertions.groovy` comment
  changed from `C.pmi` to `C.toi`. `test/core/expected/` and
  `evidence-provenance.json` were not changed.
- Phase 4: new `scripts/tests/test_pmi_flag.py`. It covers 7A (match in a
  different case), 7B and 7NA, and checks that no `preliminary_id_match.csv`
  is written in each case. A further test confirms that a user config YAML
  that still sets `pmi_match_csv: x.csv` loads, and that the attribute is
  gone. The test confirmed that pydantic ignores the unknown key, as expected
  (`ConfigSchema` has no `extra='forbid'`). Only `config.get_pmi_for_query`
  is patched. `Flag.write` and the comparison are real.

**Deviations**

- `scripts/tests/test_nf_test_review.py` (6 uses) and
  `scripts/tests/test_nf_test_ingest.py` (1 use) failed with
  `KeyError: 'C.pmi'` (7 errors), because the check ID is looked up in
  `schema.yaml`. As Phase 3 step 6 allows, the sample check ID became `C.toi`.
  It is in the same *candidates* component, so the ingest test still
  shows that a failure in another component does not block maps values. Three
  expected strings come from the schema entry for that ID, so they changed with
  it: the title (`Taxa of interest table`, twice) and the explanation
  fragment (`one row per taxon of interest`). What each test asserts is
  unchanged. The synthetic diagnostics (including the
  `preliminary_id_match.csv: header line…` text) were kept as they are.
- `config.get_pmi_for_query` is now called once before the comparison, not
  once per rank. It is now also called when a taxonomic identity has an
  empty taxonomy dict. `preliminary_id` is a required metadata column, so
  this changes nothing in practice.

**Validation (agent)**

1. Unit tests (`PYTHONPATH=scripts GENBANK_CONCURRENCY_TEST=0 python -m
   unittest discover -s scripts/tests -p "test*.py" -b`). Before: 302 run, OK
   (1 skipped). After: 306 run, OK (1 skipped). The 4 new tests are in
   `test_pmi_flag.py`. One intermediate run had 7 errors (the `C.pmi`
   `KeyError` above). It is resolved.
   The task venv was created at `scripts/venv` in the worktree with
   `uv venv` + `uv pip install -r scripts/requirements.txt`, because the main
   checkout has none.
2. flake8 (`/home/cameron/.local/envs/claude/bin/flake8`) on
   `p3_assign_taxonomy.py`, `schema.py`, `mappings.py` and
   `test_pmi_flag.py`: clean before and after. On
   `test_nf_test_review.py` and `test_nf_test_ingest.py`: 69 and 33 findings
   before and after. These are pre-existing (long lines), and none are new.
3. `nextflow lint modules/extract/candidates/main.nf workflows/taxodactyl.nf`:
   12 errors and 23 warnings before and after. All are pre-existing (for
   example `publishDir` output qualifiers and unused variables). Only line
   numbers shifted. `nextflow config -profile test .` parses (exit 0).
4. Core contract scenarios, with nf-test 0.9.5's jar
   (`java -cp ~/.nf-test/nf-test.jar groovy.ui.GroovyMain
   test/core/contracts.test.groovy "$PWD"`): 22 synthetic scenarios passed,
   including the new stray-file scenario. Mutation check: with
   `preliminary_id_match.csv` put back in the allowed list, the new scenario
   fails at `contracts.test.groovy:191`. The list was restored afterwards.
5. Repository grep: the remaining hits are only `tasks/` (this brief,
   `active.md`, `completed/`), the historical `params.json` fixtures,
   scenario_02/04 `.snap` files, `evidence-provenance.json`, the new negative
   assertions (`contracts.test.groovy`, `test_pmi_flag.py`), the kept
   synthetic diagnostic in `test_nf_test_review.py`, historical wording in
   `test/core/README.md`, and spec/docs items left for close-out
   (`spec/…`, `docs/environment.html`, `docs/example_report.html`).
6. `git diff --check`: clean. Diff reviewed against the `AGENTS.md` writing
   standards: no history comments, docstrings on the renamed function and on
   test helpers, and no unrelated edits.

No report render: the report does not read the file, and Objective 4 expects
no change. Python integration tests were not run, because they don't
reference the CSV (see "Test impact").

**Follow-ups**

- `tasks/todo.md`: regenerate or retire the scenario_02/04 snapshots, which
  still list `preliminary_id_match.csv` (user decision).

**Close-out** (with-code, 2026-12-16): spec, docs, defect P3-D-008,
changelog and task status updated; left uncommitted for user review.

**Manual (user), all pending**

1. Add the `nf-test` label to the PR (core + Selenium). Pending.
2. `nf-test-review`: there is no `C.pmi` row and no
   `preliminary_id_match.csv` in any candidate folder, all `7.flag` values
   are valid, and there are no new possible-drift rows. Pending.
3. Selenium: no Flag 7 differences. Pending.
4. Optional: spot-check a `7A` report against `main`. Pending.
5. Decide whether to regenerate or retire the scenario_02/04 snapshots.
   Pending.

No snapshot, Selenium fixture, flag baseline or `test/core/expected/` file
was changed.
