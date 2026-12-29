# Spec: Testing

There are four test surfaces. Surface 1 runs on pushes and pull requests
to `main` (TST-003); surfaces 3 and 4 run together in GitHub Actions on a
self-hosted runner, weekly, by hand and on pull requests to `main` when the
`nf-test` label is added (TST-024). Surface 2
is manual. Surface 3's `core` test is the assertion test (§2.3.1, TST-039),
run by `nf-test.yml` (TST-024); it replaced the core snapshot test on
2026-11-30.

| # | Surface | Location | Runs | Automatic | Hermetic |
|---|---|---|---|---|---|
| 1 | Python unit tests | `scripts/tests/test_*.py` | `python -m unittest discover -s scripts/tests -p 'test*.py'` | **CI on push/PR to `main`** (`unit-tests.yml`, Python 3.12) | mostly (some need `hmmsearch`/`taxonkit`/network) |
| 2 | Python integration | `scripts/tests/integration/` | `run_tests.sh [--bold] [--keep] [--continue] [--test_case X]` | no | no — live NCBI/GBIF/BOLD |
| 3 | Nextflow end-to-end (`nf-test`) | `test/{scenario_01..04,core}` | `nf-test test <file>` (scenario chosen in `nf-test.config`) | `core` only, self-hosted runner: `nf-test.yml` (assertion test; on pull requests to `main` via `build-pr.yml` when the `nf-test` label is added, weekly, by hand; TST-024, TST-039) | no — needs BLAST/taxdump; P4/P5 use live APIs unless an API-cache fixture is pinned (TST-024) |
| 4 | Report UI (Selenium) | `test/selenium/` | `pytest test_reports.py test_assertions.py test_report_mutations.py --dir <reports>` | run by the core workflow on the reports it just produced; a failure fails the job (TST-040) | needs generated reports |

## 1. Requirements

| ID | Requirement |
|---|---|
| TST-001 | Every requirement ID in this spec SHOULD be traceable to at least one test. Modules with no unit tests today are listed in §4. |
| TST-002 | A change to any threshold, filename, flag rule or report rule MUST be accompanied by a change to the test that pins it (or by a new test). |
| TST-003 | CI MUST run surface 1 on every push and pull request to `main`. It MUST NOT depend on secrets other than `USER_EMAIL`. |
| TST-004 | Surfaces 2–4 SHOULD be run before every release; the release checklist (`deployment.md` §3) records the versions of the reference data used. |
| TST-005 | Fixtures that embed reference-data-derived values (snapshots, flags, `db_coverage.json`, HTML, core per-sample expectations) MUST record the reference-data versions they were generated with (as `test/core/README.md` does: BLAST DB, taxdump date; core expectation files also record their source run in `provenance:`). |

## 2. Surface details

### 2.1 Unit tests

27 modules: `test_blast_parser`, `test_cache`, `test_cache_azure`,
`test_coalesce`, `test_config`, `test_coverage_assert`,
`test_coverage_failure`, `test_coverage_targets`, `test_flags_coverage`,
`test_gbif`, `test_genbank`, `test_orient`, `test_phylogeny_sampling`,
`test_pmi_flag`, `test_report_conclusion`, `test_report_coverage`,
`test_report_score_badges`, `test_secrets`, `test_taxonkit`, `test_utils`,
`test_validation`, `test_validation_coverage`, and for the core nf-test
tooling `test_nf_test_artifacts`, `test_nf_test_ingest`,
`test_nf_test_promote`, `test_nf_test_review` (shared helpers in
`nf_test_support.py`) and `test_nf_test_workflow` (TST-040). Fixtures in
`scripts/tests/test-data/`. `test_coverage_assert` tests the integration
comparison logic, not production code. `test_orient` needs `hmmsearch`,
which CI does not install (§4).

### 2.2 Integration tests

| ID | Requirement |
|---|---|
| TST-010 | Each case directory under `tests/test-data/integration/{blast,bold}/<case>/` MUST contain `blast_result.xml`, `candidates.nwk`, `metadata.csv`, `query.fasta`, `taxids.csv`, `taxonomy.csv` (BLAST cases). The runner executes P0, P1, P2, P3, P4, P5, P6 in-process per case. |
| TST-011 | Env `USER_EMAIL`, `NCBI_API_KEY`, `TAXONKIT_DATA` MUST be set, else setup fails. |
| TST-012 | Default assertion: no exception. Optional `expected/db_coverage.json` fixtures are compared by `coverage_assert` with tiered rules: exact key sets at the target layer, type-only leaves, non-null propagation (truthy expected ⇒ truthy actual); sub-keys below the target layer tolerated. |
| TST-014 | `test_integration_coverage.py` runs database coverage mode (P0 coverage validation, P5 and the coverage report, each run as a subprocess through its command-line entry point; P5 runs concurrently, one process per taxon) on `tests/test-data/integration/coverage/coverage.csv`, one taxon per major classification. |
| TST-013 | `scripts/tests/integration/testkit.py harvest/promote/seed` manage fixtures (scaffold from a Nextflow run, update after semantic-diff review, first-time write). It is deliberately not part of `run_tests.sh`. |

21 BLAST case directories, 1 BOLD case directory and 1 coverage case
directory exist; the BOLD case cannot pass (P1B-D-001..003).

### 2.3 `nf-test`

| ID | Requirement |
|---|---|
| TST-020 | `nf-test.config` selects one scenario (`testsDir`, `configFile`, `profile singularity`, `workDir`); scenarios 01/03 use FASTA+CSV, 02/04 sequences in CSV (02 = viral, locus `NA`, classification `viruses`); scenarios 01–04 set `mock_blast=true` with a stored `blast_result.xml`; `core` runs real BLAST against a subset DB (`mock_blast=false`); `coverage` runs database coverage mode (TST-034). |
| TST-021 | Assertions (scenario_01): snapshot of `ch_hits_for_report`, `ch_candidates_for_report`, `ch_source_diversity_for_report`, `ch_homology_trees`; 6 HTML reports; 1 versions file; 1 params JSON; 1 timestamp; 6 db-coverage map groups (11 map files); 6 coverage JSON; 6 flag groups each with 3 files (18). |
| TST-022 | Database-coverage flag regression check (post-run): `bin/collect_flags.sh` gathers only the P5 flags `5.1.flag`, `5.2.flag` and `5.3.flag` from the run; `bin/test_flags.py` compares them with `test/<scenario>/flags` (which holds only those three per query) using normalised JSON (sorted keys; lists sorted by `(flag_id, target, target_type)`) and prints per-path differences. Not part of the nf-test assertions themselves; `bin/nf-test.sh` and `mock-nf-test.yml` run it after nf-test, and the latter fails the job on any difference. The core CI workflow (TST-024) no longer runs it (since 2026-11-30): core checks flag validity and leaves flag values to Selenium (TST-036). The P3 flags (`1.flag`, `2.flag`, `7.flag`) and P4's `4.flag` are **not** in this check: they are covered only as file hashes inside the channel snapshots of TST-021 (`test/<scenario>/taxodactyl.workflow.nf.test.snap`). |
| TST-023 | Placeholders `CUSTOMISE` in each scenario's `nextflow.config` (`blastdb`, `taxdb`, `temp_root_dir`; the core scenario also `env.HOME`) and in `nf-test.config` (`workDir`) MUST be edited by the tester; the tests do not run out of the box. (The CI workflow fills them in with `sed`.) |
| TST-024 | `.github/workflows/nf-test.yml` runs the `core` scenario on the self-hosted runner (`daff-runner`; matrix `runner: [self-hosted]`). It runs weekly (`schedule`, Sundays 00:00 UTC), on pull requests to `main` when the `nf-test` label is added, and by hand (`workflow_dispatch`, inputs `image` and `use_cache`). It is called by `build-pr.yml` (`workflow_call`, secrets inherited) only for a `labeled` event whose label is `nf-test`; opening, pushing to, reopening or closing a PR does not run it. For that event `build-pr.yml` first builds and pushes a `neoformit/taxodactyl:<branch>` image if the PR changes files that go into the image (`scripts/`, except `tests/` and `dev/`; [deployment.md](deployment.md) DEP-025), and otherwise tests `:main`. When nf-test passes or fails (not when cancelled), a `remove-label` job removes the `nf-test` label (`pull-requests: write`; a 404 is ignored), so adding the label again starts a new run. Removing the label does not trigger `build-pr.yml`. The image under test is passed to Nextflow as `TAXODACTYL_IMAGE`. Concurrency: `build-pr.yml` puts a PR's `nf-test` label runs in their own group, so re-adding the label cancels the run in progress, while pushes, other labels, close and merge do not (they share a separate `build` group, in which a newer run cancels the older; any other label gets a unique group and runs nothing). Before the run it removes stale Singularity and Chrome dirs from `/tmp`, and clears the persistent Singularity cache (`singularity cache clean`) so the image under test is pulled fresh. The run's own Singularity caches are under `$RUNNER_TEMP`, which is emptied for every job. It pins Nextflow 25.04.6, nf-test 0.9.5 and Singularity 3.8.7. It downloads frozen reference data (taxdump `2026-05-08`, subset BLAST DB `2026-07-29`) from DAFF's public `daffstandard/test-data` blob container, takes `NCBI_API_KEY`/`USER_EMAIL` from repository secrets, and runs real BLAST (`MOCK_BLAST=false`). It runs the core assertion test and its review steps (TST-039), collects the work directories of failed tasks and of the tasks behind failed checks into `collected_errors/` (`bin/collect_artifacts.py --assertions`: symlinks on the self-hosted runner, copies elsewhere), runs Selenium (TST-030, TST-040) on the produced reports, and uploads `review.html`, `review.csv` and `test-report.json` as artifacts and appends the Selenium summary to the Actions run. The HTML reports are uploaded as an artifact only on GitHub-hosted runners. On the self-hosted runner it saves the run files (`$RUNNER_TEMP/nf-test`: `run_info.txt`, nf-test logs, JUnit XML, assertion evidence and review, `collected_errors/`, `api_cache/`, `review.html`, `review.csv`, `selenium-summary.md`, `tests/`), `reports.zip` and `nf-test-run.tar.gz` to `/var/runner/<run_id>-<attempt>/`. For a PR run, `<run_id>` is the calling `build-pr` run. `run_info.txt` records the event, branch, checked-out and PR head SHAs, run URL and image. `mock-nf-test.yml` (manual only) re-runs only the post-processing steps on a downloaded, frozen work directory. **API-cache fixture (#369):** the workflow pins an API-cache fixture version and the SHA-256 of its database (`API_CACHE_VERSION`/`API_CACHE_SHA256`, recorded as `api-cache:` in `test/core/README.md`). Before nf-test it downloads `api-cache/<version>.zip` from `daffstandard/test-data`, checks the hash and that the database holds only the `cache` table (the job fails otherwise), and copies `cache_db.sqlite`, and nothing else, into the job temp root (`$RUNNER_TEMP/taxodactyl/biosecurity/`). `test/core/nextflow.config` sets `CACHE_TIMEOUT_HOURS=876000` so entries never expire. The run uses the live APIs when no version is pinned (with a warning) or when the `workflow_dispatch` input `use_cache` (default true) is false; `run_info.txt` records `api_cache: cached|live` and the version. After nf-test, a non-failing step warns with the number of rows the run added (cache misses fetched live), and another saves a compacted, WAL-free copy of the final cache, table-checked, to `api_cache/cache_db.sqlite` in the saved run files on the self-hosted runner. That copy is never uploaded as an artifact. |
| TST-025 | Updating the `core` API-cache fixture (TST-024) is a deliberate, reviewed change, following `test/core/README.md` ("Refreshing the API-cache fixture"). A new fixture MUST be built from the cache saved by a live run (`use_cache=false`) of the current code, MUST be inspected without unpickling (CCH-D-002) and shown to hold only the `cache` table, and MUST contain neither the NCBI API key nor the user email used in CI before upload, because the container is public. Each fixture is a new dated version (`api-cache/<YYYY-MM-DD>.zip` containing `<YYYY-MM-DD>/cache_db.sqlite`). A published version MUST NOT be changed or deleted, because older commits pin it. `API_CACHE_VERSION`, `API_CACHE_SHA256` (of the database, not the zip) and the `api-cache:` line in `test/core/README.md` MUST change together (TST-005). Before the core expectations (`test/core/expected/`, with `testkit.py promote`) and Selenium expected reports are regenerated against the new version, in the same PR, two cached runs MUST report 0 cache misses and give identical results (`nf-test-assertions.json` apart from run ID and revision, and `review.html`, ignoring timestamps and durations). Baselines MUST NOT be regenerated from a live run. |

#### 2.3.1 Core assertion test (replacing the core snapshot)

`test/core/taxodactyl.assertions.nf.test` checks the same single core run with
named contracts instead of channel-snapshot hashes. See task 12_core_nf_test_assertions; details and commands:
[core README](../test/core/README.md). After a comparison period in which both
ran, the core snapshot test (`taxodactyl.workflow.nf.test` and its `.snap`) was
deleted on 2026-11-30, and with it TST-021/TST-022 for `core` in CI. TST-035–TST-039 were numbered
TST-025–TST-029 on the task branch until #369 took TST-025.

| ID | Requirement |
|---|---|
| TST-035 | One workflow run supplies all contract checks; checks MUST NOT launch separate sample workflows. Core owns workflow success, channel routing and multiplicity, raw-file integrity and cross-file relationships. Checks are declared in `test/core/schema.yaml`; `test/core/CoreAssertions.groovy` refuses an undeclared check or value and contains no sample IDs. |
| TST-036 | Split by kind (user decision 2026-11-26): values the HTML report shows are left to Selenium, for every sample; core neither stores nor compares them, and Selenium fixtures do not change what core checks (no ownership index). Core keeps every rule check, including on data the report shows: valid 1/2/7, 4 and 5.x flag values in every sample, the 5.x record structure (one record per taxon in `db_coverage.json`, none missing, extra or repeated) and the `db_coverage.json` structure. Core stores and compares only values the report does not show: per-sample hit sequence fingerprints (accession → first 16 hex characters of SHA-256 of the sequence) and coverage map filenames. Selenium checks displayed values for all 20 samples under TST-030 and TST-041–043, subject to TST-G-011. |
| TST-037 | Expected values are one YAML file per sample, `test/core/expected/<N>_<sample_id>.yaml` (matched by `sample_id`; `<N>` reuses the Selenium fixture number), kept separate from rule code. A new sample needs only a `test/core/metadata.csv` row and a reviewed ingest. Missing expectations fail as "needs baseline" while observations are still collected; orphan or duplicate files and undeclared values fail `expected.files`; stored values no longer produced fail as stale. Only explicit, reviewed `test/core/testkit.py ingest` (adds missing values) and `promote` (changes or removes existing values) may write these files; both refuse incomplete, errored or stale evidence (evidence records SHA-256 digests of `CoreAssertions.groovy`, `schema.yaml` and each sample file; any change to them, comments included, needs a new evaluation) and any value whose component has a failed rule check in that sample (a run-level rule failure blocks every value); values in other components are still offered (user decision 2026-11-27: a rule failure in the candidates component must not block map filenames). They preserve unrelated files, write atomically and keep the last 3 backups per file in ignored `expected/.backups/`. They never touch Selenium fixtures, flag baselines, production code or rule code. |
| TST-038 | Native JUnit is the test-status authority. Because the pinned nf-test collapses `assertAll` failures, the checks also flush structured JSON evidence (`nf-test-assertions.json`); Python renders it and does not re-implement any check. Every failure reads `<file>: <rule>` / `Expected:` / `Actual:` (plus `Difference:` for lists), printing values as they are. `testkit.py render` writes the review page (verdict, run health, needs-attention table, failure-analysis table grouping problems across samples by kind and area, sample × check matrix, cards for problem samples only, static reference list). A failed rule check is labelled "rule failed" and a changed stored value "possible drift"; the label comes only from the kind of check and the page and CI summary state that it is a suggestion, not a diagnosis of the cause. Missing, unexecuted or malformed evidence never renders as a pass; rendering is repeatable offline and cannot change a test result. |
| TST-039 | `.github/workflows/nf-test.yml` (TST-024) runs the assertion test (`test/core/taxodactyl.assertions.nf.test --ci --junitxml`, with `CORE_REPO_ROOT` and `CORE_ASSERTIONS_OUTPUT` set) against the pinned API-cache fixture. Until 2026-11-30 it ran in its own workflow, `nf-test-core-assertions.yml`, beside the snapshot test; that workflow was deleted and its steps moved into `nf-test.yml`. After the test it writes a summary to the Actions run page, uploads a self-contained `nf-test-review-<runner>` artifact (page plus copies of the files behind each failure, no symlinks) and the page alone, unzipped, as `nf-test-review.html` (browsers may block the zip), routes failed checks to their producing tasks (`bin/collect_artifacts.py --assertions`), runs Selenium (TST-030, TST-040), and on the self-hosted runner also keeps `nf-test-run.tar.gz` in the run's `/var/runner/<run_id>-<attempt>/` (tar keeps symlinks and case-only filename differences; runs of the old workflow are in `/var/runner/assertions-<run_id>-<attempt>/`). It has no flag-baseline step (TST-022) and no snapshot-error CSV. A render failure fails its own step and cannot clear an nf-test failure. |

**Historical baseline evaluation (2026-11-24).** The user validated the 2026-11-23 core run; its
core-owned values are the baseline in `test/core/expected/`. Re-evaluating that
retained run gave three rule failures. Two were `preliminary_id_match.csv` for
Scenario_04 and barcode_83_P59_Potyviridae_cluster_0_RC205, a malformed file
that nothing read. They were resolved by no longer writing the file and removing
its `C.pmi` check (task 19_remove_pmi_match_csv, #377), not by fixing the writer.
The third is a coverage map lost when the run was copied,
not by the workflow. This evaluation predates the final assertion workflow and does not establish
a passing run of it. Data acceptance is recorded separately from those failures and does not
make them pass. Other scenario snapshots and all Selenium code and fixtures are
unchanged.

### 2.4 Selenium

| ID | Requirement |
|---|---|
| TST-030 | Match the 20 `test/selenium/expected/*.yaml` fixtures by sample ID. Keep the three `expected/test/` examples separate. Existing components check metadata, overview and target tables, candidate settings and plot, candidate and taxon-of-interest order, flags and explanations, publications, BLAST, trees and coverage. Required exact fields fail on missing expectations or observations. Empty collections, false values, duplicates and list order are significant unless a field has an explicit membership policy. Preserve legacy assertion semantics. |
| TST-031 | From `test/selenium/`, `python testkit.py render` reads `test-report.json` and writes `review.html` and UTF-8 `review.csv`. The CSV follows the HTML stem unless overridden with `--csv-out`. Both expose the same differences. CSV columns are `Sample, Field, Type, Expected, Observed`, one row per difference, structured values encoded as JSON, errors on separate rows and header only on a clean run. Include taxon, accession, chart, table and column labels where available, retaining field paths. Grouped rows use coverage subjects or publication candidate names. Promotion backs up YAML in `expected/.backups/` (last three) and updates the reference HTML when saving. See TST-043. |
| TST-032 | `--dir` is required so a run states whether it validates new output or the checked-in reference reports (`expected/reports`). |
| TST-033 | Apply ±10% to database coverage `record_count`, `species_count`, `species_total`, fixed chart counts (TST-042) and numeric DB records cells in preliminary-ID and taxa-of-interest overview target rows. For expected n, use inclusive floor(n − abs(n) × 0.1) through ceil(n + abs(n) × 0.1). Zero accepts only zero. Chart row totals, hit totals, percentages, names and other target cells remain exact. Code defines flex. Strict promotion offers within-tolerance differences too. |
| TST-034 | `test/coverage` runs `TAXODACTYL_COVERAGE` on a five-row `coverage.csv` (a species, a genus, a family, an unresolvable name, and a duplicate of the genus row that P0 drops) and asserts success, 1 report, 4 coverage JSONs, 4 flag groups of 3 files each and at least 3 map groups. Outputs are not snapshotted, because they come from live APIs. It is not run by CI. (Numbered TST-025 on the `sync-skills-spec-docs` branch before #369 took that ID.) |
| TST-040 | The core CI step runs the report, assertion-tool and browser mutation suites together even after a core failure. Clear stale evidence first. Append `selenium-summary.md` to the Actions summary and retain it on the runner (TST-024). Explain suites and count tests by suite, list failed or errored samples with up to three short reasons and a remainder count, and retain additional errors or incomplete evidence without duplicating sample failures. Link readers to detailed artifacts. Missing reports fail with status 1. Missing or incomplete evidence must be explicit. Attempt rendering after test failure. A nonzero pytest status takes precedence, otherwise return the render status. Failures propagate to the job and calling PR check. `scripts/tests/test_nf_test_workflow.py` exercises the shell step. |
| TST-041 | Compare the exact unfiltered BLAST row count, first and last rows and selected rows. Use fixed accessions and ranks from `test/selenium/hit_selection.json` (20 per sample or all if fewer). Report a missing sample selection with the file and repair instructions. Check selected alignments and all eight taxonomy ranks exactly, including hit one. Missing taxonomy must show `No data`. Compare ordered publication subjects, complete grouped source rows and accessions, flag 4 and explanations, including named no-data modals without buttons. Compare parsed tree leaves by sorted ID and label, retaining multiplicity, exactly one QUERY, canvas and explicit absence. |
| TST-042 | Check role and target, distinct negative, warning, danger, unavailable and positive icons, section presence, country flag 5.3, messages, percentages and map outcomes. Compare unordered species membership for every country chart and the first related chart per target (collapse whitespace and ignore case for target identity, traverse preliminary ID, taxa of interest, candidates). Later related charts require exact plotted row totals. Reject duplicate species. Each chart independently checks counts by fixed species name, initially first, earlier middle and last displayed rows or all if fewer than three. Reordering never retargets counts. Report missing and unexpected species together and identify changed counts and bounds. |
| TST-043 | Review chart membership and count selections as a pair. Count-only acceptance retains selected names. A new chart or disappeared selection requires explicit confirmation of new selections even with `--yes`. Declining required reselection leaves both fields intact. Distinguish valid empty charts from missing data. Do not promote invalid counts, duplicate names or incomplete pairs. Preserve unrelated values. Resolve source HTML and SHA-256 per accepted field through `provenance.database_coverage.chart_sources`, falling back to the component source. Keep selections in `chart_counts` and history in Git, without a `chart_promotions` log. |

## 3. Which requirements are exercised

| Area | Unit | Integration | nf-test | Selenium |
|---|---|---|---|---|
| Nextflow wiring, joins, gating | – | – | yes (assertion test: per-sample routing and multiplicity) | – |
| P0 validation | yes | – | – | – |
| P1 parsing | yes (stats) | yes | yes | – |
| P2 taxonomy | yes | yes | yes | – |
| P3 flags/candidates | phylogeny sampling only | yes (no asserts) | yes (snapshot: hashes of `1/2/7.flag` and candidate files; assertion test: candidate file contracts, valid flag values) | yes (overview, selected hits and tree leaves) |
| P4 | partial (`fetch_sources`) | yes (no asserts) | yes (snapshot: hash of `4.flag`; assertion test: source routing and structure, valid flag 4 values) | yes (sources and flag 4) |
| P5 | GBIF only | yes + `db_coverage.json` fixture | yes (assertion test: structure, 5.x record structure and valid values, map filenames) | yes (targets, flags, states, charts and maps) |
| P6 | coverage report only | yes (no asserts) | report count | yes (per-query report only) |
| Database coverage mode (P0 coverage, P5, coverage report) | yes (`test_validation_coverage`, `test_coverage_failure`, `test_report_coverage`, `test_config`) | yes (TST-014) | counts only (TST-034, not in CI) | – |
| Shared throttle/cache/secrets/config | yes (cache, coalesce, secrets, config) | – | – | – |

## 4. Gaps (tests the spec implies but that do not exist)

| ID | Gap |
|---|---|
| TST-G-001 | No test of a small, non-empty phylogeny set (one or two hits plus the query), the case `P3-D-001` hypothesises could fail FastME and suppress the report (`OUT-D-002`). This includes a `1E` query whose high-identity hits lack species taxonomy. A `1E` query with an *empty* phylogeny FASTA is already covered by the core fixtures (`SME25-221` and two others: empty FASTA/Newick snapshots, Selenium `Flag 1E`, 20 reports expected). |
| TST-G-002 | No test of Flag 5.1 thresholds (P5-D-001) or of taxid-less targets (P5-D-002). |
| TST-G-003 | P3 filtering, Flags 1/2/7 and output files have no unit tests. |
| TST-G-004 | P6 decision rules (§4 of `p6-report.md`) have no unit tests; only Selenium against generated HTML. |
| TST-G-005 | Nextflow: no `stub:` blocks, so no fast wiring test; `nf-test` needs real reference data and live APIs. The core CI workflow (TST-024) works around the data by downloading a frozen subset. When an API-cache fixture is pinned, the `core` run also reads frozen GBIF/NCBI responses, and only cache misses, live-mode runs or a fixture bump query the live APIs. |
| TST-G-006 | CI does not install `hmmsearch` or `taxonkit`, so `test_orient` / taxonkit-dependent tests behave differently in CI and locally (*to confirm which are skipped or mocked*). |
| TST-G-007 | No test that `default.yml` filenames match `conf/filenames.config` usage, or that `default.yml` equals what `dev/generate_default_config.py` would emit (CFG-D-001). |
| TST-G-008 | No test for the input-validation web service (`services/`). |
| TST-G-009 | The scenario_01–04 snapshots contain hashes of live-API-derived files, so upstream data changes and regressions both appear as hash differences. Selenium count tolerance does not resolve those snapshot differences. Core uses named rule checks and reviewed sequence fingerprints and map filenames instead (TST-035–TST-039); its drift/failure labels describe the kind of check, not the cause. |
| TST-G-010 | `bin/test_flags.py` lives in `bin/` and is therefore auto-added to every Nextflow task's `PATH`. The same applies to the other CI-only helpers kept there: `collect_artifacts.py` (new with TST-024), `diff_json_snapshot_to_csv.py`, `collect_flags.sh`. |
| TST-G-011 | Selenium checks hit totals, boundaries and selected rows. Replacing or reordering unselected interior hits can escape detection when checked rows and totals stay fixed. Core checks sequence fingerprints independently. Unselected chart counts and same-length substitutions of unselected names on repeated related charts are outside the sampled checks (TST-042). |

## 4a. Defects

| ID | Severity | Defect |
|---|---|---|
| TST-D-001 | Medium (security, *to confirm*) | `mock-nf-test.yml` (manual) downloads a frozen work directory, `mock_test_20260804.tar.gz`, from the public `daffstandard/test-data` blob container and uploads the work directories of failed or drifting tasks from it as the `error_workdirs` artifact (`bin/collect_artifacts.py`, copy mode, `shutil.copytree`, hidden files included). The tarball was made from a real run. If that run's `NCBI_API_KEY` is in it — Nextflow writes the task environment (the `env` scope) into each task's `.command.run`, and a `REPORT` dir also holds `report_context.json` (`P6-D-003`) — the key is public in the blob container and in the artifact, which anyone signed in to GitHub can download while it is retained. `nf-test.yml` no longer uploads work directories (since `39777ff` it keeps them on the self-hosted runner, TST-024). *To confirm* by inspecting the tarball for the key. |
| TST-D-002 | Medium (security, *to confirm*) | **Pull-request code runs on the self-hosted runner.** `build-pr.yml` runs on `pull_request` and, when the `nf-test` label is added, calls `nf-test.yml` with `secrets: inherit`; its only runner is `self-hosted`. The repository is public, so a labelled pull request from a fork runs its own version of those workflows and of the pipeline on that VM, which keeps every run's files under `/var/runner/` and runs `sudo` in its steps. GitHub withholds secrets from fork PRs, but not the runner, and advises against self-hosted runners on public repositories. Partly mitigated since the label trigger: only users with triage or write access can add a label, so the runner only runs a PR's code that such a user chose to test, as of the head commit when they added the label (later pushes don't run it). Whether a fork PR actually reaches the runner depends on repository settings outside the code (approval for outside contributors, the `testing` environment's protection rules) — *to confirm*. |

## 5. Test data provenance

### 5.1 nf-test scenarios

| Scenario | Samples | Character |
|---|---|---|
| `scenario_01` | 6 | FASTA + metadata; `Scenario_01`–`Scenario_06`-style animal COI samples with `preliminary_id`/`taxa_of_interest` populated. |
| `scenario_02` | 77 | Metadata-only (`sequence` column, no separate FASTA); `locus=NA`, `classification=viruses` — the viral/bacterial barcode case family (sample ids like `barcode_57_1916-01_Grapevine_virus_E_cluster_0_RC2300`). |
| `scenario_03` | 14 | FASTA + metadata; mixed animal/insect COI samples (e.g. `SME25-218`, `SME25-221` lineage). |
| `scenario_04` | 48 | Metadata-only, mixed virus/bacteria/animal; `classification` sometimes blank. |
| `core` | 20 | Real BLAST (`mock_blast=false`) against a **subset** Core Nt DB; the authoritative, most diverse fixture — spans animal COI, a fungal β-tubulin sample (`FungusB_Btub`), a plant `matK` sample (`MP23-0432_matK`), and the same viral/bacterial barcode family as `scenario_02`/`04`. Reference-data versions are recorded in `test/core/README.md` (BLAST DB build date, taxonkit/taxdump date, API-cache fixture version) per TST-005. In CI, P4/P5 read GBIF/NCBI responses from the pinned API-cache fixture (TST-024, TST-025), not the live APIs. |

### 5.2 Selenium fixtures

20 fixtures in `test/selenium/expected/*.yaml`, numbered `1`–`20`,
covering the same sample families as the `core` scenario (animal COI,
`FungusB_Btub`, `MP23-0432_matK`, `MG220521_3`, `VE24-1351_COI`,
`512503_1_Andrew`, and 9 virus/bacteria barcode samples) plus
`Scenario_01`–`05`, `SME25-218`, `SME25-221`. Matched to observed reports
by `sample_id`, not by file order (TST-030). A further 3 fixtures in
`expected/test/` (`SME25-218`, `SME25-221`, `VE24-1351_COI`) are a small
subset with their own reference reports. GenBank-count fields carry
`flex: 0.1` (TST-033).

### 5.3 Fixtures are correctness tests, not benchmarks

**Do not tune a threshold against these fixtures.** They pin *current*
behaviour, including current bugs — `test/<scenario>/flags` baselines
were captured under today's defaults, which include the Flag 5.1
off-by-one (`P5-D-001`) and the other threshold defects in
[defects.md](defects.md). Fixing one of those defects is expected to
**change** the flag baseline for every sample it touches; that is the
correct outcome, not a regression, and the baseline must be regenerated
deliberately — by re-running `bin/collect_flags.sh` over a reviewed run
into `test/<scenario>/flags/` — rather than treated as ground truth to
preserve. That baseline holds only the P5 flags (5.1–5.3, TST-022).
A fix that changes P3 or P4 flags (1, 2, 4, 7) shows up instead as a
changed hash in the channel snapshot (TST-021, TST-G-009), which is
regenerated with nf-test's `--update-snapshot` after review; re-running
`collect_flags.sh` does not touch it. For the `core` scenario, both are
regenerated from a cached run against the pinned API-cache fixture, never a
live run, and a new fixture version always needs both regenerated in the
same PR (TST-025). (There is no `promote` command for flag baselines.
`testkit.py promote` covers only the integration `db_coverage.json`
fixtures, TST-013; the Selenium `testkit.py promote` covers only report
YAMLs, TST-031; `test/core/testkit.py promote` covers only the core
assertion test's per-sample values, TST-037.) Conversely, a change that leaves these
baselines untouched is not proof a threshold fix was unnecessary — the
20–100-sample fixtures were not constructed to exercise every flag value
at every boundary.

In other words: `bin/test_flags.py` only answers "did this change
anything" — it diffs a fresh run against a saved snapshot of whatever the
code did last time, not against an independently-known correct answer.
A failing diff after a bug fix is not evidence the fix was wrong, and a
clean diff after one is not evidence the fix was unnecessary; a human
still has to look at *what* changed (or didn't) and judge whether that
is correct, the same way they would review any other diff. The fixture
itself cannot make that call in either direction — reviewing and, when
warranted, regenerating the baseline is a deliberate step for exactly
this reason, not a rubber stamp. The same holds for the integration
fixtures, Selenium YAMLs and core per-sample expectations, whose `promote`
commands show the diff before accepting it.

---

## Provenance

**Task 12 additions (2026-11-24):** §2.3.1 (then TST-025–TST-029) and the related
rows were brought in from branch `task-12-core-nf-test-assertions`
(`test/core/{CoreAssertions.groovy,schema.yaml,testkit.py,expected/}`,
`.github/workflows/nf-test-core-assertions.yml`). TST-024 was corrected to
describe the current `nf-test.yml` triggers and runner.

**Task 12 update (2026-11-25):** TST-036 no longer compares related-species
names for any `db_coverage.json` role; TST-038 records that "rule failed" and
"possible drift" labels are suggestions based on the kind of check. TST-039
names the self-hosted retention directory after the run number and attempt.

**Task 12 update (2026-11-26):** TST-036 rewritten: values the report shows are
left to Selenium and deleted from core, which keeps rule checks and stores only
hit fingerprints and map filenames; `test/core/coverage-ownership.tsv` is
deleted. TST-038 no longer mentions Selenium-owned values. TST-G-011 added.

**Task 12 update (2026-11-27):** TST-039 names the self-hosted retention
directory after the run ID (unique across workflows) instead of the run number.

**Task 12 rebase onto main (2026-11-27):** merged with #369 (API-cache
fixture) and #374. Task 12's TST-025–TST-029 renumbered TST-035–TST-039, since
#369 took TST-025. TST-024, the surface table, TST-G-005/009 and TST-D-002 note
that `build-pr.yml` calls the assertion workflow on pull requests during the
comparison period, and TST-039 that it has no API-cache fixture yet.

**Task 12 review (2026-11-30):** TST-040 added: a Selenium failure fails the
core CI job, checked by `test_nf_test_workflow`. The unit-test list now names
the task 12 modules.

**Task 12 review (2026-11-30, point 3):** `nf-test.yml` now runs the
assertion test (TST-039 rewritten) and `nf-test-core-assertions.yml` is
deleted; the core snapshot test and `.snap` are deleted. TST-024, TST-022,
TST-025, §2.3.1 intro, the surface table, the coverage matrix, TST-G-005,
TST-G-009 and TST-D-002 updated to match.

**nf-test label trigger (2026-12-01):** `build-pr.yml` calls `nf-test.yml`
only when the `nf-test` label is added to a PR, and removes the label when the
run passes or fails. TST-024 (trigger, label removal, concurrency), the
surface intro and table, TST-040 and TST-D-002 (label as partial mitigation)
updated to match.

**Initially derived from:** `.github/workflows/*.yml`, `scripts/tests/**`, `test/**`, `nf-test.config`, `bin/test_flags.py`, `bin/collect_flags.sh`, `scripts/tests/integration/testkit.py` (the root `testkit.py` symlink to it was removed in `fa8ad21`). Brought forward to `2e024f6` from `a24581f` (`nf-test.yml`, `mock-nf-test.yml`, `bin/collect_artifacts.py`) and `b0be80b` (`test/selenium/lib/*`, fixtures). TST-024, TST-D-001/002 updated from the `nf-test.yml`/`build-pr.yml` changes in `39777ff`..`f778535` (self-hosted runner, PR trigger, image input, run files); TST-014, TST-025 and the unit-test list from `ef96c8f` (#323) and the task 07–11 PRs. See [README.md Version](README.md#version) for the exact commit.

This spec describes the intended behaviour. If the agent identifies a
suspected error, ambiguity, or inconsistency in the spec, including a conflict
with existing code, it must explain the concern to the user and agree on a
resolution before changing the affected code or spec.
