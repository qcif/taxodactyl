# Task 04 — Preserve all BLAST hits and select context in 500-hit blocks

**Status:** active

**Priority:** Unassigned; DAFF enhancement.

**Issue:** [#160 — Consider blast hits down to 93.5% identity for better context](https://github.com/qcif/taxodactyl/issues/160)

**Close-out:** after-code-review

**Implementation authorization: granted 16 December 2026, no close-out**

**Scope:** Rename the retrieval cap to `blast_max_target_seqs` (default 2000),
extract every XML hit into `all_hits.json`, then derive
separate `filtered_hits.json` / `filtered_hits.fasta` using 500-hit blocks.
Publish `filtered_hits.json` / `filtered_hits.fasta`; keep `all_hits.json` as internal workflow artifacts.
All downstream analysis and reporting use selected hits only. Complete hits
remain available internally for extraction/selection inspection.

## Overview

The report can describe a limit of 2000 while the search retrieves at most
500. Keep a complete internal record of what came back and show only the
selected context to analysts. P1 selects hits after saving the full extraction.
The independent `blast_context_min_identity` parameter controls when P1 stops
adding blocks. P3 still uses `min_identity` for candidate eligibility.

**Source material:** Existing issue discussion through 29 October 2025;
user correction on 3 November 2026 requiring complete extraction followed by
separate selection, and explicit confirmation to keep the 500-hit block rule;
`spec/python/p1-parse-blast.md`, `spec/contracts/hits.md`,
`spec/python/p3-assign-taxonomy.md`, `spec/python/p6-report.md`,
`spec/nextflow/processes.md`, and `spec/nextflow/params.md`.

## Preconditions

- Reviewed `main` at `5dff60b` on 2026-12-15. The worktree listed in
  `tasks/active.md` was absent from `git worktree list`. Check for separate
  work before starting. These instructions describe the main checkout.
- No active Spec Kit feature directory was configured. Use the existing
  `spec/` documents, source and tests. Follow `.specify/memory/constitution.md`
  v1, especially query independence, provenance and spec-first planning.
- Baseline `modules/blast/blastn/main.nf` uses `-max_target_seqs 500`,
  `-task megablast`, XML output (`-outfmt 5`), `-evalue 0.05`, `-reward 1`
  and `-penalty -3`. `conf/process.config` pins BLAST 2.16.0.
- Baseline P1 extracts all XML hits without coverage or identity filtering.
  `scripts/src/blast/parse_xml.py` computes aggregate identity and stably sorts
  JSON hits by it; FASTA records retain BLAST order.
- `blast_max_target_seqs_for_report` currently defaults to 2000 and is passed
  to P1, but does not control BLAST or parsing. P1's configuration changes do
  not propagate to the separately launched P6 process.

## Objective

The complete extraction is an inspectable record, independent of subsequent
selection. Never overwrite `all_hits.json` with a selected subset. This
internal JSON contains every hit present in the supplied XML, not every
database match. The downstream filenames `filtered_hits.json` / `filtered_hits.fasta` contain
all block-selected hits available for downstream evaluation, not all XML hits.

1. Run BLAST once with `-max_target_seqs` from `blast_max_target_seqs`
   (default 2000, integer >= 1). Leave `-perc_identity` unset.
2. Extract every retrieved hit and its HSP evidence. Calculate identity using
   the existing length-weighted aggregate, rounded to three decimals, and
   sort JSON hits descending with stable BLAST-order ties.
3. Write the complete `all_hits.json` before deriving a
   separate selected set. Coverage/length and identity eligibility filters
   must not remove records from the complete extraction.
4. Select an initial block of up to 500 hits in aggregate-identity order.
   If its last hit is above the effective stopping threshold (default 0.935),
   append another block, until the last retained identity is at or below the
   threshold or available hits/the configured cap are exhausted.
5. Keep the whole stopping block, including below-threshold hits. This is a
   block stopping condition, not a per-hit minimum-identity exclusion filter.
6. Use the selected set for every downstream consumer, including taxonomy,
   candidate evaluation and reporting. Keep the complete set and calculated
   identities internal to extraction/selection for inspection in work files.

For each query, after complete extraction and stable identity sorting:

```python
all_xml_hits = parsed_query["hits"]  # complete; never truncate or mutate membership
available = min(len(all_xml_hits), max_target_seqs)
end = min(500, available)
while end < available and all_xml_hits[end - 1]["identity"] > stopping_identity:
    end = min(end + 500, available)
all_hits = all_xml_hits[:end]  # downstream selected set
```

Replay XML may contain more hits than the cap. Preserve every one in
`all_hits.json`; apply the cap only to selection. This replay cap does not
reproduce which records a capped live BLAST search would retrieve.

## Output and consumer contracts

| Artifact | Membership and purpose |
|---|---|
| `blast_result.xml` | Complete raw retrieval evidence. |
| `query_*/all_hits.json` | Every XML hit, original top-level query schema and full HSP evidence, sorted by calculated identity. Internal, required output on `EXTRACT_HITS.out.all_xml_hits`; not published. |
| `query_*/filtered_hits.json` | Same query/hit schema, containing only block-selected hits, sorted by identity. Published. |
| `query_*/filtered_hits.fasta` | Corresponding selected records in relative BLAST order. Published. |
| `accessions.txt` | Unique union of selected-hit accessions across queries; the only accession list, used for downstream taxonomy lookup. |

Do not produce a separate selection-decision file or a complete-set accession
list. `accessions.txt` is generated after block selection and contains only
selected accessions. P1 writes this list in `EXTRACT_HITS`.

Selection must preserve an exact prefix of the stably identity-sorted complete
list. Validate this internally, using original hit positions to preserve
JSON/FASTA associations even when accessions repeat. Preserve the existing
complete JSON schema. Log complete/selected counts, effective cap/threshold
and termination reason in the P1 log. Do not add an audit artifact.

Every downstream BLAST consumer uses `filtered_hits.json` / `filtered_hits.fasta` or outputs derived
from it. P3 reads selected JSON/FASTA; P6 reads selected JSON for its BLAST
table. Taxonomy lookup uses the selected-only `accessions.txt`. Candidate
outputs remain based on P3's existing coverage/length, identity and
species-selection rules. A block-selected hit is not necessarily a candidate.

`all_hits.json` is internal to extraction and selection, not an input to P2/P3,
P4/P5, phylogeny or P6. Do not stage it to those processes or publish it.
Internal work files allow comparison of complete and selected hits; the
report does not show hits excluded by block selection.

## Implementation

Follow the writing standards in `AGENTS.md`. The confirmed filenames below
apply to BLAST. On main, `hits_json` and `hits_fasta` default to
`all_hits.json` and `all_hits.fasta` in YAML and to `hits.json` and
`hits.fasta` in the Python schema. Neither `all_xml_hits_json` nor
`all_hits_json` exists on main. Add the latter. Keep the channel names
`all_xml_hits` and `ch_all_xml_hits` distinct from this setting.

**Confirmed 15 December 2026.** Run selection inside P1 in the existing
`EXTRACT_HITS` process. Keep each hit associated with its original position
and sequence in memory until selection is complete. Write the complete JSON
first, then the selected JSON, FASTA and single `accessions.txt` list.

### 1. Preserve complete extraction and derive selection

- In `scripts/src/blast/parse_xml.py`, retain the existing complete parser
  output. Implement selection as a separate helper/operation after parsing,
  without truncating the parser's complete lists. Reuse stored identity:
  `round(sum(hsp.identities) / sum(hsp.align_length), 3)`, capped at 1 for
  positive-length alignments. Do not replace it with best-HSP identity.
- In `scripts/p1_parse_blast.py`, write the complete internal JSON, then derive and
  write selected assets and the single selected-only `accessions.txt`. Preserve all HSPs, stable ties and
  original FASTA content/order. Do not extend blocks to include tied records.
  Write empty selected JSON and an empty selected FASTA
  when selection is empty. Preserve existing complete-set zero-hit behavior;
  `modules/extract/hits/main.nf` still ensures the downstream `filtered_hits.fasta`
  exists. Complete extraction with no hits still produces internal JSON
  containing an empty hit list. Do not create a complete-extraction FASTA.
- In `scripts/config/default.yml` and `scripts/src/utils/config/schema.py`,
  set `all_hits_json: all_hits.json`, `hits_json: filtered_hits.json` and
  `hits_fasta: filtered_hits.fasta`. Rename any existing `all_xml_hits_json`
  setting/references to `all_hits_json`. Align YAML and schema defaults.
  In `scripts/p1_parse_blast.py`, write complete extraction using `all_hits_json`
  and selected outputs using `hits_json` / `hits_fasta`. Audit
  `scripts/src/utils/config/config.py` and `scripts/src/utils/config/mappings.py`
  for corresponding filename settings/readers. Retain selected reader keys
  with their new defaults. Update `conf/filenames.config` and hard-coded
  producer/consumer, staging and publishing references consistently. Complete
  and selected JSON must resolve to distinct default paths.
- Log complete and selected counts, minimum selected identity when present,
  effective configuration and termination reason. Changing selection settings
  on the same XML must not change complete-set content.

### 2. Wire retrieval and downstream consumers

- Rename `blast_max_target_seqs_for_report` to `blast_max_target_seqs` in
  `conf/params.config` and `nextflow_schema.json`; default 2000. Use it in
  `modules/blast/blastn/main.nf`. Preserve other BLAST settings and version
  recording. Blocks do not trigger repeated BLAST searches.
- In `modules/extract/hits/main.nf`, pass the cap and effective threshold to P1.
  Emit selected JSON/FASTA for downstream analysis staging. Declare complete
  JSON as a separate required output channel for validation, as specified below.
  Publish only the selected JSON/FASTA, plus the single selected-only
  `accessions.txt`; do not publish `all_hits.json`.
  Update `conf/process.config` file-name bindings where needed. Audit all
  downstream staging and publish rules so complete files cannot enter
  analysis/report bundles or published output through wildcard patterns. Selected files must remain
  published even if later analysis fails. Complete files remain in work
  directories for internal inspection only.
- Update `workflows/taxodactyl.nf` to carry the selected-only per-query bundle by
  query identity and route `accessions.txt` to
  `modules/blast/blastdbcmd/main.nf`. Verify
  `modules/extract/taxonomy/main.nf` receives the resulting taxid list.
- Migrate selected filenames while retaining configured readers in
  `modules/extract/candidates/main.nf` and `scripts/p3_assign_taxonomy.py`:
  stage only `filtered_hits.json`, `filtered_hits.fasta` and `query_title.txt`
  in the hit bundle. Preserve P3 eligibility and sampling. The same filename
  settings are used by `scripts/p1_bold_search.py` and `modules/bold/search/main.nf`.
  Verify BOLD writers, publishing and readers retain their original filenames.
  Avoid a global substitution that changes BOLD or leaks complete BLAST JSON.
- Validate `modules/mafft/align/main.nf`, `modules/fastme/main.nf`,
  `scripts/p4_source_diversity.py` and `scripts/p5_db_coverage.py` with their
  existing downstream inputs. Retaining more context can change candidates,
  summaries, flags and tree membership; it does not mean aligning every hit.

### 2a. Expose complete JSON for validation without publishing it

**Requested 4 November 2026.** Declare the internal
JSON in `modules/extract/hits/main.nf` as a required named process output:

```nextflow
path("query_*/${task.ext.all_hits_json}"), arity: '1..*', emit: all_xml_hits
```

Bind `ext.all_hits_json` in `conf/filenames.config` using the same inline
YamlSlurper read of `scripts/config/default.yml` as `ext.hits_json`.
There is no shared `pyDefaults` variable under the current strict syntax. Do not
hard-code a different filename in the process. Do not mark this output
optional or create a placeholder: missing complete JSON must fail output
collection. The glob requires at least one file. Python CLI integration tests must check
that every XML iteration has its corresponding JSON, including empty hit
lists; a glob alone does not prove per-query completeness.

Keep `all_xml_hits` separate from `hits_files` and `hits_accessions`. On main,
EXTRACT_HITS publishes only FASTA. Add explicit publish patterns for selected
JSON and the selected accession list at their producer. Keep the selected FASTA
pattern. Simply declaring an output must not publish the complete
JSON or put it into P3/P6 input bundles.

In `workflows/taxodactyl.nf`, expose `ch_all_xml_hits` in the workflow `emit:`
block for workflow nf-tests. In BLAST mode derive it from
`EXTRACT_HITS.out.all_xml_hits`, flatten the file list, and map each path to
`tuple(file.parent.name, file)` so assertions can join by query folder rather
than channel arrival order. Initialize it as an empty channel for a branch
that does not run BLAST. Do not mix it into `ch_hits_files`,
`ch_hits_for_report`, taxonomy inputs or any scientific-analysis channel.

Update `spec/nextflow/processes.md`, `spec/contracts/hits.md`,
`spec/contracts/query-folder.md`, `spec/python/p1-parse-blast.md` and
`spec/contracts/outputs.md` to distinguish an emitted internal process output
from a published artifact and an analysis input. Keep complete JSON internal
and unpublished, while making its existence and contents accessible to tests.

### 3. Report only selected hits

- In `scripts/src/report/report.py` and
  `scripts/src/report/templates/components/results/1a-blast-hits-modal.html`,
  use the configured `hits_json` reader (default `filtered_hits.json`) and render only block-selected hits with their calculated
  aggregate identity. Display the selected count, effective threshold, cap
  and block rule. Define table rank as aggregate-identity rank among selected
  hits, not BLAST score rank. Do not add All / Selected / Excluded views or
  read complete extraction to derive excluded rows or counts.
- Distinguish block selection from P3 candidate eligibility. Below-threshold
  hits in the final selected block remain in the BLAST table; selection does
  not itself mean they meet candidate criteria.
- Update `scripts/src/report/templates/macros/db-coverage-target-modal.html`
  to distinguish the retrieval cap, selected context and candidate eligibility.
  Explain that retrieval may exhaust without reaching the stopping threshold;
  do not present the selected count as the total XML hit count.
- In `modules/report/main.nf` and `scripts/p6_report.py`, pass the same effective
  cap and threshold used by selection. Stage only selected hit files through
  `workflows/taxodactyl.nf` to P6. Keep complete hits/counts and termination
  details in extraction/selection work files and logs for internal inspection.
- Publish selected JSON/FASTA. Complete internal JSON must not be published or
  read by the report, even as a fallback for missing selected files.

## Configuration

- Reuse the Python `blast_max_target_seqs` setting, CLI mapping and environment
  mapping. Only the Nextflow parameter still has the `_for_report` suffix.
  Record migration in the close-out docs. Update `scripts/README.md` with
  the output changes during implementation since it is outside close-out paths.
- Validate the cap as an integer >= 1 across CLI/config/Nextflow paths; reject
  zero, negative and fractional values. Preserve three-decimal identity and
  block size 500. Validate thresholds as finite numbers in [0, 1], including
  zero, using the configuration decision below.

## Confirmed decision — hit artifact filenames

**Confirmed 10 November 2026.** These Python defaults supersede the previous
provisional names:

```yaml
all_hits_json: all_hits.json
hits_fasta: filtered_hits.fasta
hits_json: filtered_hits.json
```

Complete `all_hits.json` remains
internal and unpublished. Selected `filtered_hits.json` and
`filtered_hits.fasta` are published and consumed downstream. Update configuration, documentation,
staging, publishing and validation consistently. `accessions.txt` remains
selected-only; there is no complete-extraction FASTA.

## Confirmed decision — independent stopping threshold

**Confirmed 15 December 2026.** The two thresholds share a default only.
Never derive one from the other, including when one is omitted.

Add `blast_context_min_identity` to `conf/params.config`,
`nextflow_schema.json`, `scripts/config/default.yml` and
`scripts/src/utils/config/schema.py`, with default 0.935 and range 0–1.
Add its environment/CLI mapping (`BLAST_CONTEXT_MIN_IDENTITY` /
`--blast-context-min-identity`) in `scripts/src/utils/config/mappings.py`.
Pass `params.blast_context_min_identity` through
`modules/extract/hits/main.nf` and `modules/report/main.nf` to
`scripts/p1_parse_blast.py` and `scripts/p6_report.py` respectively.
Preserve zero and reject non-finite or out-of-range values. Pass the
effective value to the selection helper in `scripts/src/blast/parse_xml.py`
and display it in P6. Leave P3 and its `min_identity` setting unchanged.

## Testing decision

**Confirmed 15 December 2026**, extending the 10 November naming decision.
The agent writes and runs Python checks, exposes the observation channel
and adapts the existing core nf-test, Groovy assertions and assertion schema.
The user runs all non-Python checks including Groovy, Nextflow lint, nf-test,
flag checks, Selenium and live comparisons. The user reviews drift and alone
may edit expected YAML, snapshots, flags, hit selections and reference reports.
No automatic promotion. Implementation is recorded below. Manual validation is pending.

**Bug-detection requirement:** Derive Python expectations independently from
the specified contract and deterministic input fixtures, not from the output
under test. Preserve exact membership, count, identity, ordering, sequence,
accession and complete/selected separation assertions. Change filename/default
expectations only as required by the confirmed naming contract. Do not weaken,
remove or skip assertions, copy failing actual output into expected values, or
mock away the behavior being tested to make checks pass. Investigate failures;
fix implementation defects within authorized scope or report unresolved bugs.
Record commands and results, including failures and unavailable checks.

## Validation

From the repository root run `source scripts/venv/bin/activate` before Python.
Compare before/after findings on touched files with
`git diff --name-only --diff-filter=ACMRT HEAD -- '*.py' | xargs -r python -m flake8 --isolated`
and `git diff --name-only --diff-filter=ACMRT HEAD -- '*.nf' | xargs -r -n1 nextflow lint`.
Use the same paths on the base revision. Include untracked files explicitly,
especially `python -m flake8 --isolated scripts/tests/test_p1_cli_integration.py`
once created. Record existing findings separately and review against `AGENTS.md`.

1. Run existing parser/phylogeny checks:
   `PYTHONPATH=.:scripts python -m unittest scripts.tests.test_blast_parser scripts.tests.test_phylogeny_sampling scripts.tests.test_config`.
2. Exercise the following with default cap 2000 and threshold 0.935. Confirm
   internal complete-set counts, selected-set counts and selected-only report rows.

   | XML hits / identity condition | `all_hits.json` count | `filtered_hits.json` / `filtered_hits.fasta` count |
   |---|---:|---:|
   | No hits | 0 | 0 |
   | 37 hits, any identities | 37 | 37 |
   | 2000 all below threshold | 2000 | 500 |
   | Hit 500 exactly at threshold | 2000 | 500 |
   | Hit 500 above, hit 1000 at/below | 2000 | 1000 |
   | 600 above followed by 600 below | 1200 | 1000 |
   | Only 80 above threshold | 2000 | 500 |
   | First stopping boundary at 1500 | 2000 | 1500 |
   | 2000 all above threshold | 2000 | 2000 |
   | 750, first 500 above threshold | 750 | 750 |
   | Replay 2500, all above threshold | 2500 | 2000 |

3. Check caps 1, 300, 750 and 2500, threshold 0/1 and a non-default 0.95;
   reject invalid/non-finite settings. Include boundary rounding, ties,
   shuffled XML order, a multi-HSP hit and different per-query counts.
   Changing cap/threshold on identical XML must leave `all_hits.json` unchanged,
   while selected outputs and `accessions.txt` follow the new selection.
   Vary `min_identity` alone and verify identical P1 outputs. Then vary
   `blast_context_min_identity` alone across a stopping boundary. Verify P6
   shows the new threshold and selected count while P3 retains its configured
   threshold. Candidate results may change when the selected inputs change.
4. Verify exact JSON/FASTA membership by original hit index, including duplicate
   accessions. The single `accessions.txt` must equal the unique union of
   selected accessions across queries. Confirm no complete-set accession list
   or selection-decision file is emitted, and no complete-extraction FASTA is
   created. Verify selected FASTA content still matches the corresponding
   XML last-HSP subject strings. Compare complete/selected sets
   internally, including block and cap exclusions in oversized replay.
5. Confirm every downstream consumer uses selected hits or their derived
   outputs. Check the P6 hit count/rows against selected JSON, including a
   below-threshold final-block hit and zero-hit behavior. Verify report
   rendering does not require `all_hits.json`: inspect staging and render with
   that file absent. Ensure selected JSON/FASTA is published and remains
   available after downstream failure. Confirm complete files remain only in
   extraction/selection work directories, never in analysis/report staging
   or published output (including wildcard rules). Record existing empty/
   no-candidate report defects if encountered rather than claiming success.
6. Follow `docs/nf-tests.md` and `test/core/README.md` for
   `test/core/taxodactyl.assertions.nf.test` using local values in
   `test/core/nextflow.config`. Use a development bind or rebuilt image so
   checks use edited scripts. Verify file staging, per-query joins, taxonomy
   inputs, generated BLAST command and rendered report for default and
   non-default settings. Compare candidate summaries, flags and phylogeny
   membership; explain any differences against the reviewed YAML.
7. Benchmark 500 versus 2000 live retrieval using the same queries, database
   and BLAST versions. Include dense/sparse queries and a boundary-reaching
   example. Record elapsed time, peak memory where available, XML size,
   complete/selected counts, taxonomy work and changed scientific outputs.
   Replay cannot prove live search membership or performance; record unavailable
   live checks explicitly and do not claim full validation without them.

### Python integration coverage and existing CI suite handoff

Do not create a new nf-test scenario, flag case or Selenium case for task 04.
The agent adapts the current core checks described below. Keep precise
per-query hit counts, order, IDs and sequences in Python. Verify both sets
of outputs from a single P1 invocation per configuration.

Add `scripts/tests/test_p1_cli_integration.py` using `unittest` and a real
subprocess invocation of `scripts/p1_parse_blast.py`. Generate deterministic
XML/FASTA/metadata in a temporary directory from `scripts/tests/test-data/one_output.xml`;
do not mock the parser, configuration or writers. Include 1200 hits (600 at
0.99 followed in identity rank by 600 at 0.90), an empty query and 37 hits,
with reversed XML order, identity ties and repeated accessions carrying
different sequences. Exercise 2000/0.935, 750/0.935, 300/0 and 2000/0.99.
Check exact complete/selected hit IDs and counts, identity values, stable
order, original-order FASTA sequences, accession union/deduplication, empty
outputs, complete JSON invariance and absence of extra FASTA/decision files.

Run from the repository root:
`PYTHONPATH=.:scripts python -m unittest scripts.tests.test_p1_cli_integration`.
The existing `.github/workflows/unit-tests.yml` discovery command
`python -m unittest discover -s scripts/tests -p 'test*.py' -v` will include
this file without a new CI job. This offline P1 test needs project Python
dependencies but no BLAST/taxonomy database, network, Nextflow or browser.
It is separate from the existing network-dependent full Python integration
suite under `scripts/tests/integration/`; do not add live-service dependencies
to this focused test.

## Test impact and manual review

### Core assertions

The old workflow snapshot is retired. A filename-only change will fail the
current core checks even if every record is identical. The agent should:

1. Register `ch_all_xml_hits` in `test/core/taxodactyl.assertions.nf.test`.
   In `test/core/CoreAssertions.groovy` handle its folder/file pairs
   separately from the grouped selected files. Check exactly one complete
   JSON per expected folder, including empty queries. Surface missing,
   duplicate or misplaced files with the affected folder and expected path.
2. Update H (hit bundle) and C (candidate copies) together in
   `test/core/CoreAssertions.groovy`, `test/core/schema.yaml`,
   `test/core/contracts.test.groovy` and `test/core/README.md`. Cover exact
   filenames, allowed files, copy checks, sequence comparisons, diagnostic
   paths and synthetic inputs. Keep the title and all current integrity
   checks. Review the synthetic field in `scripts/tests/test_nf_test_artifacts.py`
   and retain legacy snapshot-reader coverage.
3. Core checks assume unique accessions and key sequence fingerprints by
   accession. Preserve this check on the existing fixture. The Python duplicate
   case must check each occurrence independently. If real duplicates appear,
   report the conflict before changing the fixture contract. Never silently
   collapse multiple records into one. Keep `scripts/tests/test-data/one_hit.json`
   and `scripts/tests/test-data/one_hit.fasta` as parser examples.

### User-run checks and review

- `.github/workflows/nf-test.yml` uses a self-hosted runner with Nextflow
  25.04.6 and Python 3.12. It defaults to live BLAST (`MOCK_BLAST=false`).
  Record the image, revision, effective settings, `test/core/metadata.csv`,
  BLAST subset 2026-07-29, taxdump 2026-05-08, API cache mode, fixture
  version (2026-11-26 when cached) and misses. Separate live data drift from
  replay using `test/core/blast_result.xml`.
- Follow `test/core/README.md` for the local config and `NFT_JAR`.
  Run `java -cp "$NFT_JAR" groovy.ui.GroovyMain test/core/contracts.test.groovy "$PWD"`.
  Then use a fresh directory outside Git and the documented config:

  ```bash
  mkdir -p /absolute/run/nf-test
  export CORE_ASSERTIONS_OUTPUT=/absolute/run/nf-test/nf-test-assertions.json
  nf-test test -c /absolute/run/core.nf-test.config test/core/taxodactyl.assertions.nf.test --ci --junitxml /absolute/run/nf-test/nf-test.xml
  source scripts/venv/bin/activate
  python test/core/testkit.py render --junit /absolute/run/nf-test/nf-test.xml --assertions "$CORE_ASSERTIONS_OUTPUT" --output /absolute/run/nf-test/nf-test-review.html
  ```

- Review `test/core/expected/*.yaml`, especially
  `blast_hits.sequence_fingerprints`, and `test/core/evidence-provenance.json`.
  A rename alone should preserve values. Compare membership, ordering,
  sequence associations, candidate copies, trees and flags across all samples.
  Keep before/after inventories, sizes and semantic diffs for large changes.
  The current core job checks flag structure and allowed values. Legacy
  `test/core/flags/*.flag` comparisons via `bin/collect_flags.sh` and
  `bin/test_flags.py` remain in `.github/workflows/mock-nf-test.yml`.
  Archived output cannot validate this change. Review any legacy flag or
  other scenario snapshot drift manually.
- From `test/selenium/` with its test dependencies and fresh reports, run
  `pytest test_reports.py test_assertions.py test_report_mutations.py -v --dir /absolute/run/reports`
  followed by `./testkit.py render`. Inspect `test/selenium/test-report.json`,
  `test/selenium/review.html` and `test/selenium/review.csv` against
  `test/selenium/expected/*.yaml` and `test/selenium/expected/reports/*.html`.
  `test/selenium/lib/candidate.py`, `test/selenium/lib/complete.py` and
  `test/selenium/lib/additions.py` cover the first row, row count, last row,
  fixed selections from `test/selenium/hit_selection.json` and clicked details.
  Inspect missing selections, rank shifts, taxonomy, alignments, candidate
  statistics, tree and flag values. Check the new explanatory text manually.
  This sampling cannot establish exhaustive order or membership. Keep the
  full Python checks. Coordinate missing-taxonomy behavior with
  `tasks/20_blast_hit_missing_taxonomy.md` without taking on that fix.

## Dependencies and parallel opportunities

Complete extraction and association tracking precede selected outputs;
those contracts precede P3/P6 wiring, which precedes end-to-end validation.
Use the confirmed P1 and independent threshold decisions above. Retrieval
parameter changes and complete extraction work can proceed independently;
report presentation can proceed against the selected JSON contract once
fixed. Minimum deliverable includes complete internal JSON, separate selection,
selected-only downstream routing and reporting together.

## Close-out

After implementation and agreed automated tests, set status to
`awaiting-close-out` and keep the active entry. After reviewers agree in
the PR, the user initiates close-out.

- [ ] `spec/nextflow/processes.md` NF-PR-030/050, `spec/nextflow/workflow.md`
  NF-WF-031–033/040 and `spec/nextflow/params.md` describe the effective cap,
  selection inside P1, independent `blast_context_min_identity` parameter,
  replay and internal channel.
- [ ] `spec/python/p1-parse-blast.md` P1-002/003/007/011–013 distinguish
  complete extraction, block selection, FASTA order and accession membership.
  Align `spec/python/modules/config.md` and `spec/contracts/filenames.md`.
- [ ] Update `spec/architecture.md`, `spec/contracts/hits.md`,
  `spec/contracts/query-folder.md`, `spec/contracts/outputs.md` and
  `spec/contracts/candidates.md` for internal, staged and published files.
  Align `spec/python/p3-assign-taxonomy.md` P3-001/042/074 and
  `spec/python/p6-report.md` P6-040 and the hits table with selected inputs.
  Document assertion coverage in `spec/tests.md`.
- [ ] `README.md`, `docs/output.md`, `docs/params.md` and `docs/detailed_tech.md`
  show the new output layout, parameter migration and how to interpret the
  stopping block and report counts. Use plain language.
- [ ] Remove NF-D-005 from `spec/defects.md` and `spec/nextflow/processes.md`
  only after verifying live retrieval and report settings agree. Retain
  P1-D-001 with the current BLAST filename. Update `spec/decisions.md` D-15
  to reflect the resolved cap and retain the other open settings.
- [ ] `tasks/changelog.md` — Made the BLAST retrieval limit configurable and
  showed the selected hit context in published files and reports (#160).
- [ ] Mark done, move to `tasks/completed/04_expand_blast_hit_context.md`
  and remove only this entry from `tasks/active.md`.

## Completion criteria

- Complete JSON is a required, separately named `EXTRACT_HITS.out.all_xml_hits`
  output, exposed as query-keyed `ch_all_xml_hits` for workflow nf-test access.
  It is neither published nor routed to analysis/report consumers.
- Implementation provides the channels and review handoff. User-owned nf-test,
  flag and Selenium review remains explicitly pending until results are
  supplied; snapshot/fixture/baseline acceptance is not automated. Required
  manual validation must be recorded before overall task completion.

- Every XML hit and calculated identity remains in `all_hits.json`,
  regardless of selection settings. No complete-extraction FASTA is created;
  only selected hits are written to `filtered_hits.fasta`.
- Separate selected assets follow the confirmed 500-hit block rule, including
  the entire stopping block; no individual minimum-identity filter replaces it.
- Complete and selected sets can be compared internally. The report shows
  only selected hits and its counts agree with published selected JSON.
- `filtered_hits.json` and `filtered_hits.fasta` are published; `all_hits.json`
  remains internal and is not copied into the published output.
- Only one `accessions.txt` is produced, containing selected accessions, and
  no selection-decision artifact is produced.
- All downstream consumers use selected hits or their derived outputs: P3
  evaluates selected assets, P6 shows selected hits, and taxonomy uses
  `accessions.txt`. Complete files are not staged to analysis/report processes.
- P1 and P6 use the same validated `blast_context_min_identity` value,
  independent of P3’s `min_identity`. Retrieval, selection and reporting agree
  on the cap. Use the confirmed filenames and `all_hits_json` key consistently.
- Specs and documentation match the new contract, and validation evidence
  explains any remaining limitations and changes in scientific outputs.
- Record lint and diff review, automated results and user acceptance separately.
  Every close-out item must be checked or have a reason.

## Risks and limits

- BLAST retrieval rank is based on significance/scoring, not Taxodactyl
  aggregate identity. Sorting only orders retrieved hits; increasing the cap
  does not guarantee a simple appended set or globally highest-identity hits.
- Keeping complete extraction internally adds work-directory storage, while
  taxonomy and screening use only selected context. Excluded hits can lack resolved taxonomy.
- Keep the existing last-HSP FASTA behavior (P1-D-001) and identity precision;
  neither is fixed by this task. The zero-total-HSP-length calculation divides
  before checking zero; record malformed-fixture failures separately.
- Candidate eligibility and phylogeny sampling remain separate from block
  selection. More context may change results without making every hit eligible.

## Outcomes

### Implementation on 16 December 2026

Started a fresh worktree from `036064f` and fast-forwarded to the main
tracking entry at `12eb478`. Adapted the relevant implementation and tests
from `f6af6df`. The older branch and its close-out changes were left alone.

P1 writes all XML hits before selecting blocks. The workflow exposes a
separate internal channel and publishes the selected JSON, FASTA and
accession list. P3 and P6 explicitly choose the database's hit filenames.
The BLAST readers have no fallback to complete JSON. The report describes
the configured cap and independent stopping threshold. Updated the existing
core checks and their synthetic cases. No baseline, snapshot, flag or
Selenium expectation was promoted.

### Evidence

Used `source ../../scripts/venv/bin/activate` from this worktree and
`PYTHONPATH=.:scripts`. The new tests failed on the initial checkout as
expected. An intermediate P1 syntax error was corrected before the green runs.

- `python -m unittest discover -s scripts/tests -p 'test*.py' -v` ran 311
  tests with 309 passes and two skips (GenBank concurrency and missing
  `hmmsearch`). After final FASTA handle cleanup and test formatting, the
  focused run passed all 52 tests with `PYTHONPATH=.:scripts:scripts/tests`
  and `python -m unittest scripts.tests.test_blast_parser scripts.tests.test_blast_context scripts.tests.test_config scripts.tests.test_p1_cli_integration scripts.tests.test_phylogeny_sampling scripts.tests.test_nf_test_artifacts`.
- Replayed `scripts/tests/test-data/integration/blast/110/blast_result.xml`
  with cap 300 and threshold 0.95. Repeating with environment overrides and
  `MIN_IDENTITY=0.77` preserved both JSON files, FASTA and accession list
  byte for byte. CLI rejected caps 0 and 0.5 and thresholds NaN and 1.2.
- P1, P3 and P6 preview in ignored `results/04/report.html` used 500 XML
  hits and 300 selected rows. Verified the HTML row indices, accessions,
  count and 95% threshold with complete JSON removed from the query folder.
  The initial render lacked flag 4. Used 4B from the Andrew Selenium case,
  matching core 5.x flags, fixture taxonomy, tree and coverage, and placeholder
  maps. Source details were unavailable. This preview covers presentation only.
- `python -m flake8 --isolated` on touched Python files compared 19 existing
  findings before and 17 after, all remaining in
  `scripts/tests/test_nf_test_artifacts.py`. No new findings. Reviewed the
  diff against `AGENTS.md` and ran `git diff --check`. No extension hooks
  or feature checklists applied.

### Pending user validation

The user owns Nextflow lint, Groovy contracts, core nf-test and publication
checks, live 500/2000 comparisons, flags, Selenium and drift acceptance
under the testing decision above. No live performance or end-to-end claims.
The task stays active pending required evidence. Close-out was explicitly
deferred. No spec, user guide, changelog or completed-task edits were made.
