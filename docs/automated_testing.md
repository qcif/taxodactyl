# `nf-test` Automated Continuous Integration Testing

The `nf-test.yml` continuous integration testing workflow is designed to identify discrepancies between current test runs and reviewed expectations. It uses `test/core`, a small, diverse set of samples. 

Actions can only return either success or failure. This workflow is designed to return a failure if any of the tests error or return discrepancies. 

## Workflow action

- The `nf-test.yml` workflow currently runs only on the self-hosted runner (4C/8G, 25GB+ disk free). It can also run on a GitHub-hosted runner (`ubuntu-24.04`) by adding that label to the `runner` matrix; with both, `fail-fast: false` lets one continue if the other fails.

- It is currently set to run:
	- scheduled weekly (Sunday 00:00 UTC), against `main`;
	- on pull requests to `main`, when the `nf-test` label is added to the PR (see below); or
	- on manual trigger from the Actions tab, with optional `image` and `use_cache` inputs.

- **Running nf-test on a pull request:** add the `nf-test` label to the PR. Pushing to a PR doesn't run nf-test. The `build-pr` workflow builds the PR's image if needed, runs nf-test, and removes the label when the run passes or fails, so adding the label again starts a new run. Removing and re-adding the label while a run is going cancels it and starts a new one. Pushes and other labels don't cancel a running nf-test, and nor does closing or merging the PR. Only people with triage or write access can add labels. The result shows in the PR's checks.

- A push trigger for selected branches is present but commented out.

- The workflow sets `TAXODACTYL_IMAGE` to the image under test (see [customise.md](customise.md)), and clears the runner's Singularity cache first so the image is pulled fresh.

- GBIF and NCBI API responses come from a pinned, versioned API-cache fixture, so results don't drift with live data. Untick `use_cache` on a manual run to query the live APIs instead. After the run, a warning reports any cache misses (requests fetched live). See [nf-tests.md](nf-tests.md#api-response-cache) and `test/core/README.md`.

- All runs are intended to be ephemeral, but output and work files for runs on the self-hosted runner are archived to `/var/runner/<run_id>-<run_attempt>/` to allow for easy error investigation. `run_info.txt` there records the branch, commits, image and run URL, and `reports.zip` holds the HTML reports (`scp ubuntu@daff-runner:/var/runner/<run_id>-<run_attempt>/reports.zip .`).

- All test steps are set to run, even if `nf-test` returns a failure. 

## 1. nf-test

The workflow sets up all dependencies and runs `nf-test` on the `core` test scenario, `test/core/taxodactyl.assertions.nf.test`. 

- **How it works:** `nf-test` runs the complete Nextflow pipeline, then named assertion checks (`test/core/CoreAssertions.groovy`, declared in `test/core/schema.yaml`) check every output file. *Rule checks* must always hold (files present, well formed and agreeing with each other). *Stored values* (hit sequence fingerprints and coverage map filenames) are compared with reviewed per-sample expectations. Values the HTML report shows are left to Selenium (section 3). This replaced the channel snapshot test on 2026-11-30.

- **Baseline expectations**: One reviewed YAML file per sample in `test/core/expected/`, accepted with `test/core/testkit.py ingest` / `promote`. The run uses frozen refdata, which are downloaded to run the workflow. 
	- For more information on the current version of the `core` test scenario, how to download the frozen test refdata and how to accept changes, see `test/core/README.md`.

- **Conditions for failure**: If the Nextflow run fails, or if any check fails, this step fails and a "Run failed" notification will be sent from GitHub. Later steps still run.

- **Artifacts:** 
	- Nextflow run failures prompt `trace.csv` to be printed to the console.
	- `test/core/testkit.py render` writes a review page from the JUnit XML and the structured evidence (`nf-test-assertions.json`). A short summary is shown on the Actions run page; the `nf-test-review-<runner>` artifact holds the full page with copies of the files behind each failure, and the `nf-test-review.html` artifact holds the page alone, unzipped.
	- Both `trace.csv` and `nf-test-assertions.json` are parsed using `collect_artifacts.py`, and all work directories for failed/aborted Nextflow steps or for the tasks behind failed checks are collected in a folder called `collected_errors`: linked on the SH runner, where it is archived with the test run, or copied on a GH runner. It is not uploaded to GH as an artifact. 

## 2. Flags

There is no separate flag-baseline step any more. The core checks confirm that every flag value is valid; the flag values themselves are compared by Selenium (section 3). `bin/collect_flags.sh`, `bin/test_flags.py` and `test/core/flags/` are still used by `mock-nf-test.yml` and `bin/nf-test.sh`.

## 3. Check HTML reports with Selenium

Open the Selenium summary on the GitHub Actions run page to see which
samples need attention. The counts are tests, not individual differences.
Three groups of tests run together.

- Report tests open each sample in Chrome and compare it with the reviewed
  values in `test/selenium/expected/`.
- Assertion tests check the tools that compare, save and display results.
- Browser mutation tests deliberately change reports in memory or in
  temporary copies to check that mistakes are detected.

Start with the failed sample table. It shows up to three reasons per sample.
Check the additional errors section for problems such as a browser that
could not start. If results are incomplete, check the step log before
drawing conclusions. A failed test still fails the job if the review cannot
be built. Missing reports also fail the job.

Download `review.html` for a readable list of changes, `review.csv` for a
spreadsheet or `test-report.json` for the underlying results. The HTML and
CSV identify the affected sample and field, with names and column headings
where available. A CSV with only a header has no recorded differences.
The self-hosted runner keeps both reviews and `selenium-summary.md` beside
`reports.zip` in the archived run folder.

### Run the checks locally

From the repository root, with Chrome and the Selenium dependencies installed,
replace `/path/to/reports` with the folder containing the 20 HTML reports.
Include Scenario_01 and Scenario_02 for the browser checks.

```bash
source scripts/venv/bin/activate
cd test/selenium
pytest test_reports.py test_assertions.py test_report_mutations.py --dir /path/to/reports
test_status=$?
python testkit.py render --summary-out selenium-summary.md --pytest-status "$test_status"
```

The review files appear in `test/selenium/`. To inspect a change, compare
the named field with the report and the sample's YAML file. For example,
a database record count of 100 accepts 90 through 110. The limits round
outwards, so 5 accepts 4 through 6. Zero must stay zero. This allowance
applies to selected chart counts, coverage counts and the **DB records**
column for preliminary IDs and taxa of interest. Percentages and plotted
row totals must match exactly.

### What the checks cover

The tests count every BLAST hit and check the first and last rows and a
fixed selection of 20 hits, or all hits when fewer are available. For each
selected hit they check the alignment and all eight taxonomy ranks,
including the first hit. Missing taxonomy should read `No data`. Changes
to other rows can go unnoticed if the total and checked rows stay the same.

The tests also check which accessions belong to each publication, messages
when no publications are available, tree leaves and labels, and the icons
that distinguish negative matches, warnings and unavailable results.

For each target, the first related-species chart lists all expected species.
Later related charts for that target store the number of rows instead.
Every country chart checks all species names. Order can change. Each chart
tracks counts for up to three named species chosen from the first, middle
and last rows. The earlier middle row is used for an even number of rows.
Changes to other counts can go unnoticed, as can a change of an unselected
name in a repeated chart with the same number of rows.

See [how to review and accept chart changes](nf-tests.md#review-selenium-chart-changes).
