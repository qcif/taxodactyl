# Task 03 — Remove the obsolete metadata schema documentation

**Status:** done

**Priority:** P1

**Issue:** [#334 — `assets/schema_input.json` is no longer used but README and docs still present it as the metadata schema](https://github.com/qcif/taxodactyl/issues/334)

**Close-out:** with-code

**Implementation authorization: granted 2026-12-15**

**Scope:** Remove the unused file and correct documentation. Preserve validation behavior.

## Overview

The README sends people to a file that lists only seven accepted classifications.
Nextflow stopped using it in `3339050`. The Python input validator (P0) accepts
twelve values and shares this rule with coverage-only runs. Point readers to
the actual rules. Update the guides with the asset removal.

**Sources:** #334 and the 2026-12-15 review of `main` at `5dff60b`. No active
Spec Kit feature directory was configured. Use `spec/contracts/inputs.md`,
`spec/python/p0-validation.md`, source and tests below.

## Preconditions

- Run `git grep -nF schema_input` and inspect every match before deletion.
  At review, only the asset, two user guides, three spec files and this brief
  matched. Investigate any new executable reference before proceeding.
- Preserve `nextflow_schema.json` checks for an existing CSV file, including
  paths with spaces. The metadata parameter has no row-level `schema` key.
  Preserve staging as `input_metadata.csv` (NF-PR-012).

## Objective

A reader can find the valid values for either input mode without opening
source code. Blank classification is allowed. P0 trims whitespace and
lowercases nonblank input before checking these keys in
`scripts/src/utils/config/config.py` (`Config.HIGHER_CLASSIFICATIONS`):

`animalia`, `animal`, `animals`, `plantae`, `plant`, `plants`, `fungi`,
`chromista`, `bacteria`, `archaea`, `viruses`, `virus`.

## Implementation

1. Follow the writing standards in `AGENTS.md`. Compare
   `_validate_metadata_classification` in `scripts/p0_validation.py` with its
   caller in `scripts/p0_validation_coverage.py`. Check the key list in
   parallel with the reference audit.
2. Once dependencies are ruled out, delete only `assets/schema_input.json`.
   Keep both validators, the parameter schema and generated guides unchanged.
3. Apply the documentation and spec checklist at the agreed close-out stage.
   Complete the link repairs in the same change as deletion.

## Testing decision

**Confirmed 2026-12-15.** The agent runs existing checks only, with no new
assertions or test edits. The user reviews drift and exclusively owns expected
result changes. See Outcomes for validation results.

## Validation

- After deletion run `test ! -e assets/schema_input.json`. After close-out run
  `git grep -nE 'schema_input|metadata schema' -- README.md docs spec scripts test assets nextflow_schema.json`.
  Check for obsolete guidance and broken links, allowing clearly historical
  references only. Verify both published lists against all twelve keys.
- Confirm `git diff HEAD -- nextflow_schema.json scripts/p0_validation.py scripts/p0_validation_coverage.py`
  shows no task changes. Review the final diff against `AGENTS.md` and run
  `git diff --check`. No Python lint is needed for asset and prose changes.
- Run the regression check from the root, following `.vscode/launch.json`
  and the discovery layout in `.github/workflows/unit-tests.yml`:

  ```bash
  source scripts/venv/bin/activate
  PYTHONPATH=.:scripts python -m unittest scripts.tests.test_validation scripts.tests.test_validation_coverage -v
  ```

## Test impact and manual review

`scripts/tests/test_validation.py` covers metadata and FASTA checks.
`scripts/tests/test_validation_coverage.py` includes invalid classification
in coverage mode. Neither suite verifies the published list. Check the rendered
README and both guides manually, including relative links. No nf-test,
snapshot, flag or Selenium changes are expected because inputs and runtime
outputs are unchanged. Investigate any drift and record failures or unavailable
checks separately. Never copy observed values into expectations to pass a test.

## Close-out

- [x] `spec/contracts/inputs.md` §1 and provenance, `spec/python/p0-validation.md`
  P0-027 and P0-061. Preserve the correct twelve-key contract and the
  distinction between file and row validation. Remove stale asset and defect
  references. Keep the encoding history of `3339050` where useful.
- [x] `README.md` and `docs/params.md` give the full list and refer coverage
  users to the same rule. Replace the README schema link with a link to the
  new P0 section in `docs/detailed_tech.md`. Replace the obsolete section
  there with plain-language guidance linking to `scripts/p0_validation.py`
  and `spec/python/p0-validation.md`. Remove the instruction to edit the JSON.
- [x] Remove P0-D-015 from `spec/defects.md` and `spec/python/p0-validation.md`.
  P0-D-008 is absent. Preserve P0-D-011 and its decision D-24 in `spec/decisions.md`.
  They concern how a country value of `NA` is interpreted.
- [x] `tasks/changelog.md` — Removed the unused metadata schema and documented
  all accepted classification names (#334).
- [x] Set status to done, move to `tasks/completed/03_remove_obsolete_metadata_schema.md`
  and remove only this entry from `tasks/active.md`.

## Completion criteria

The obsolete file and live references are gone. Both guides match P0,
validation behavior is unchanged, agreed checks and manual link review have
recorded outcomes, and every close-out item is checked or has a reason.

## Outcomes

- Started from main at `1fb47a0` on a fresh branch as requested. The old
  implementation branch is unchanged. No runtime or test dependency on
  `assets/schema_input.json` appeared in the tracked reference audit.
- Removed the asset. Verified its absence and an unchanged parameter schema,
  Python implementation and tests. Both input modes use the same validator.
- Ran the two unittest modules in Validation using the main checkout's
  environment (`source ../../scripts/venv/bin/activate`) from this worktree.
  All 45 tests passed. No expected results changed.
- Reviewed the diff and ran `git diff --check HEAD` successfully. Python
  and Nextflow lint do not apply to the asset and Markdown changes.
- Rendered README and both guides with markdown2. Inspected the new links,
  heading targets and all 12 values against `Config.HIGHER_CLASSIFICATIONS`.
  The post-removal search found no stale schema references in the checked
  docs, spec, assets, code, tests or parameter schema.
- Updated P0-027 and verified P0-061 uses the same rule. Removed P0-D-015,
  retained P0-D-011 and D-24, and recounted the register because its summary
  was already stale. The remaining rows total 16 high, 69 medium and 60 low.
  No changes to fixtures or follow-up tasks were needed.
