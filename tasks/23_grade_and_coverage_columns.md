# Task 23 — Grade and coverage columns in the candidates table

**Status:** awaiting-close-out
**Priority:** Unassigned; DAFF enhancement.
**Issue:** [#346 — Show top qcov in report candidates table](https://github.com/qcif/taxodactyl/issues/346)
**Close-out:** after-code-review
**Implementation authorization:** granted by the user via `/speckit-implement 23` on 2026-12-21
**Scope:** In BLAST mode, calculate three new values for every hit in P1
(longest HSP length, subject coverage and a 0–100 "Grade") and store them in
the hits JSON. In the report, replace the "Top E-value" column of the
candidates table with Grade and Query cover columns, and add
a Grade column to the overview candidates table.
Out of scope: BOLD mode (its tables keep their current columns); ordering
hits or ranking candidates by Grade (follow-up, see `tasks/todo.md`);
changing the strong/moderate identity thresholds; changing the alignment
length filter (P3-001); the `candidates.csv` header (P3-041); the BLAST hits
modal columns.
**Source material:**
- Issue #346 and its comments; related issue #160 (task
  `04_expand_blast_hit_context`).
- Design discussion with the user on 2026-12-21 (decisions recorded under
  "Objective" and "Design decisions" below).
- `spec/python/p1-parse-blast.md`, `spec/contracts/hits.md`,
  `spec/contracts/candidates.md`, `spec/python/p3-assign-taxonomy.md`,
  `spec/python/p6-report.md`, `spec/python/blast-vs-bold.md`,
  `spec/tests.md`.
- No Spec Kit feature directory is used; this brief is based on `spec/` and
  the source files directly. `tasks/todo.md` had no item for this work.

## Overview

The candidates table in the report shows identity and E-value for each
candidate species. Identity alone can mislead. A hit can score 99% identity
because it matches a few short, conserved stretches of an unrelated
sequence. Analysts have no quick way to see that in the table, and E-value
does not help.

The case that prompted this: the sample was a species missing from the
reference database. The best available hit was a related species at lower
identity over about 450 nt in one piece. It was crowded out by many hits
with higher identity that were made of several separate ~50 nt alignments
(HSPs) to long, unrelated records.

This task adds a **Grade** for every BLAST hit. Grade is the hit's identity,
marked down by up to 20% when the alignment covers only part of both the
query and the reference, and by up to 10% when its longest single
alignment (HSP) is shorter than 300 nt (revision 3, client feedback). The
task also shows query and subject coverage as coloured
badges, so the analyst can see how much of each sequence took part in the
match.

Grade is only calculated and displayed in this task. Hits are still ordered
by identity, and candidates are still chosen by identity.

For this task the agent also owns the Selenium fixture updates: it runs
the CI tests on the pull request, checks the differences, and updates the
expected results that changed because of this feature (see "Testing
decision").

## Preconditions

- Check the current branch first (`git branch --show-current`); don't assume
  `main`. This brief was written against `main` at `93f26a6` on 2026-12-21.
- `source scripts/venv/bin/activate` before running Python.
- Task `04_expand_blast_hit_context` is active on its own branch and also
  edits `scripts/src/blast/parse_xml.py`, `scripts/p1_parse_blast.py` and
  `spec/python/p1-parse-blast.md`. Check whether it has merged before
  starting. If not, expect merge conflicts in those files and agree the
  merge order with the user.
- The hits file is named by `config.hits_json`. Use that field, not a
  literal filename.
- Implementation was authorized by the user on 2026-12-21.

## Objective

### New hit fields (P1, BLAST mode)

Every hit in the hits JSON gains four fields:

| Field | Type | Definition |
|---|---|---|
| `longest_hsp_length` | int | The largest `align_length` among the hit's HSPs (gaps included, the same measure as the HSP `alignment_length` field). |
| `subject_alignment_length` | int | Number of subject positions covered by the union of the HSP subject intervals. Overlaps are merged, both strands are normalised to start ≤ end, and ends are inclusive. This mirrors `alignment_length` (P1-008), which does the same on the query. |
| `subject_coverage` | float 0–1, 3 dp | `min(round(subject_alignment_length / subject_length, 3), 1)`; 0 if `subject_length` is 0. This mirrors `query_coverage` (P1-009). |
| `grade` | float 0–100, 1 dp | See the formula below. |

### Grade formula

Revision 3 (client feedback, user, 2026-12-24) replaced the original
length-only formula (log from 30 to 500 nt with a 0.5 floor) with:

```
coverage     = max(query_coverage, subject_coverage)
length_score = ln(longest_hsp_length / 30) / ln(300 / 30)   clamped to 0..1
grade        = identity × 100
               × (1 − 0.2 × (1 − coverage) − 0.1 × (1 − length_score))
               rounded to 1 dp
```

`identity` is the hit identity as a fraction (P1-007); the coverages are
the stored 3 dp fractions. A `longest_hsp_length` of 30 or less gives a
length score of 0 (this also guards against the log of zero). Grade is at
least 70% of identity. The numbers are module constants:

| Constant | Value | Meaning |
|---|---|---|
| `GRADE_MIN_LENGTH_NT` | 30 | Longest HSP at or below this gets the full length penalty. |
| `GRADE_FULL_LENGTH_NT` | 300 | Longest HSP at or above this gets no length penalty. |
| `GRADE_COVERAGE_WEIGHT` | 0.2 | Most that coverage can take off. |
| `GRADE_LENGTH_WEIGHT` | 0.1 | Most that length can take off. |

Expected values, worked out by hand from the formula:

| Identity | Query cov | Subject cov | Longest HSP (nt) | Grade |
|---|---|---|---|---|
| 0.99 | 1.0 | 0.2 | 300 | 99.0 |
| 0.99 | 1.0 | 0.2 | 1000 | 99.0 |
| 1.0 | 1.0 | 0.1 | 30 | 90.0 |
| 1.0 | 1.0 | 0.1 | 20 | 90.0 |
| 1.0 | 0.5 | 0.1 | 300 | 90.0 |
| 1.0 | 0.43 | 1.0 | 650 | 100.0 |
| 1.0 | 0.0 | 0.0 | 30 | 70.0 |
| 1.0 | 1.0 | 0.1 | 60 | 93.0 |
| 0.99 | 1.0 | 0.1 | 150 | 96.0 |
| 0.95 | 0.8 | 0.3 | 150 | 88.3 |
| 0.0 | 1.0 | 1.0 | 500 | 0.0 |

### Report (P6, BLAST mode only)

1. **Candidates tab, "Candidate species" table.** The "Top E-value" column
   is removed. Two columns are added between "No. hits" and "Top
   identity", in this order: Grade, Query cover. The column order becomes:
   Species, No. hits, Grade, Query cover, Top identity, Median identity,
   Min identity, Coverage, Publications (9 columns; BOLD keeps its 8).
2. **Query cover badge.** A badge reading `<aligned nt>/<query nt>`, for
   example `123/143`, with the percentage (one decimal place, for example
   `86.0%`) as a tooltip on hover. Colour: success at ≥ 90%, warning at
   ≥ 75%, danger below 75%. The two thresholds are constants.
3. **Grade cell.** A Bootstrap badge showing the grade to one decimal
   place with a `%` sign (revision 3), with no tooltip of its own: the Grade header's info badge
   explains the number. Colour: a continuous green-to-red scale from 100
   to 75 (revision 2), logarithmic in the distance below 100 so that
   small differences near the top stay visible. The scale ends and its
   curve are constants.
4. **Overview tab, candidates table.** A Grade column is added before "Max
   Identity", formatted the same way.
5. All values in a candidate row come from that species' representative
   hit, which stays the top-identity hit (CAN-001).
6. New columns sort numerically, like the existing identity columns.
7. In BOLD mode both tables are unchanged.

### Design decisions (user, 2026-12-21)

- Original design (superseded by revision 3): a length-only penalty on
  the longest single HSP, log from 30 to 500 nt, with a 0.5 floor; no
  coverage term.
- Revision 3 (client feedback, user, 2026-12-24): coverage penalty on the
  higher of query and subject coverage, so neither a barcode against a
  mitogenome nor a long query against a barcode reference is marked down;
  coverage weighted at 20% and length (longest HSP, log from 30 to 300 nt)
  at 10%. Short queries are no longer penalised for being short. Accepted
  trade-off: fragments that together cover most of the query lose at most
  10% for length, so they can grade close to a contiguous related-species
  hit.
- Bitscore does not feed the Grade.
- Grade is calculated in P1 so any later step can use it.
- The representative hit of a species stays the top-identity hit for now.
- The coverage badge thresholds are ≥ 90% success, ≥ 75% warning, otherwise
  danger.
- Grade is shown as a Bootstrap badge. First built with thresholds of 90
  and 75; revision 2 (user, 2026-12-22) replaced them with a log colour
  scale, see Outcomes.
- Revision after review of the first rendered reports (user, 2026-12-21):
  no Subject cover column, and no tooltip on the Grade badge (the header
  info badge is enough). Subject coverage is still calculated and stored on
  every hit in P1.

## Implementation

Follow "Writing standards" in `AGENTS.md` (docstrings for new functions, no
history comments, comments only where the logic is not obvious) and the
Python style in the user's global instructions (79-character lines,
constants for magic values, no trailing whitespace).

1. **`scripts/src/blast/parse_xml.py`**
   - Add the three `GRADE_*` constants below the imports.
   - `calculate_alignment_length` already merges overlapping query
     intervals. Reuse that merging for the subject: extract the interval
     merge into a shared helper and call it with query coordinates
     (`hsp.query_start`, `hsp.query_end`) and with subject coordinates
     (`hsp.sbjct_start`, `hsp.sbjct_end`). Keep the existing behaviour and
     signature of `calculate_alignment_length`, which the unit tests import.
   - Add functions for the longest HSP length, subject coverage and grade.
     Each takes plain values where possible (for example
     `calculate_hit_grade(identity, longest_hsp_length)`) so it can be
     tested without BLAST objects.
   - In `parse_blast_xml`, add the four new fields to `hit_record`.
   - Do not change the sort: hits stay ordered by `identity` descending
     (P1-011).
2. **`scripts/p3_assign_taxonomy.py`** — no change expected. Candidate
   species records are the hit dictionaries themselves, so the new fields
   reach `candidates.json` without code changes. Confirm this by reading
   `_assign_species_id` and `_write_candidates_json`. Leave
   `CANDIDATE_CSV_HEADER` unchanged.
3. **`scripts/src/report/report.py`**
   - Add constants for the coverage badge thresholds (0.9 and 0.75) and
     the Grade badge thresholds (90 and 75), and a small helper that
     returns `success`, `warning` or `danger` for a value and its two
     thresholds. Expose it to the templates the same way the existing
     `css_hash` filter is exposed.
   - Pass the query length to the template context. It is the top-level
     `query_length` of the file read by `config.read_hits_json(query_ix)`
     (around line 129, where only `['hits']` is kept today).
4. **`scripts/src/report/templates/components/results/1-candidate-species.html`**
   - Inside the existing `{% if bold %} … {% else %} … {% endif %}` blocks,
     remove the "Top E-value" header and cell from the BLAST branch.
   - Add the Grade, Query cover and Subject cover headers and cells before
     "Top identity", wrapped in `{% if not bold %}`.
   - Give each header an `info_badge` in plain language, for example:
     - Grade: "The identity of the best-matching hit for this species,
       reduced when its longest continuous alignment is shorter than
       500 nt. A high identity with a low grade means the match is made of
       short fragments."
     - Query cover: "How much of the sample sequence is matched by the
       best-matching hit for this species."
     - Subject cover: "How much of the reference sequence is matched. This
       is expected to be low when the reference is a long record such as a
       mitochondrial genome."
   - Follow the existing badge markup (`badge alert-<class> font-normal`,
     as used for median identity) and tooltip attributes
     (`data-bs-toggle="tooltip"`, `title`) for the Grade badge and both
     coverage badges.
   - Build the Grade tooltip from the two wordings in "Objective". The
     500 nt figure in the tooltip must come from `GRADE_FULL_LENGTH_NT`,
     not a second literal.
   - Set `data-sort` on each new cell and `data-sort-method="number"` on
     each new header.
   - The "No candidate species identified" row uses `colspan="8"`. The
     BLAST table now has 10 columns and the BOLD table 8; set the colspan
     to match.
5. **`scripts/src/report/templates/components/conclusions/candidates-table.html`**
   - Add a "Grade" header and cell before "Max Identity", wrapped in
     `{% if not bold %}`, with the same badge and tooltip as the candidates
     tab. Check that `bold` is available in this template's context; if
     not, pass it in.
   - Update the title row `colspan="7"` and the two `colspan="6"` rows so
     they span the table in both modes.
6. **Selenium collector** (`test/selenium/lib/candidate.py`,
   `test/selenium/lib/schema.py`)
   - In `CandidateTableCollector`, read the candidates table columns in
     their new positions, stop collecting `top_e_value`, and collect a new
     `grade` list (the badge text as a number, one per candidate row).
   - Prefer finding columns by header text over fixed cell positions, so
     BOLD reports (8 columns, no Grade) and BLAST reports (10 columns) are
     both read correctly. Keep the existing guard that skips non-data rows,
     adjusted to the new column counts.
   - In `schema.py`, replace `top_e_value` with `grade` in
     `candidate_tab_table`, with type `list` like the identity columns.
   - Check `test/selenium/lib/overview.py`: if it reads the overview
     candidates table by cell position, adjust it for the new Grade column.
   - Query cover and Subject cover are not asserted (user decision: assert
     the new grade values).
7. **Unit tests and fixtures** — as set out in "Testing decision".

## Configuration

No new workflow parameters. The Grade formula constants live in
`scripts/src/blast/parse_xml.py`. The coverage badge thresholds (0.9 and
0.75) and the Grade colour scale constants (100 to 75, curve 5) live in
`scripts/src/report/filters/score_badges.py`. Each can be tuned in one
place.

## Testing decision

Recorded 2026-12-21 by the user for the scope of task 23 (issue #346):
**agent-owned, including Selenium fixtures for this task.**

- **Affected suites:** unit tests `scripts/tests/test_blast_parser.py`;
  Selenium report checks (`test/selenium/lib/candidate.py`,
  `test/selenium/lib/schema.py`, the 20 fixtures in
  `test/selenium/expected/*.yaml` and the reference reports in
  `test/selenium/expected/reports/`); nf-test scenario snapshots that hash
  the hits JSON.
- **New assertions:** the agent writes the unit tests below and updates the
  Selenium collector so it collects and asserts the new grade values.
- **Who runs checks:** the agent runs unit tests and lint locally. Once the
  PR is open, the agent adds the `nf-test` label, waits for the run to
  finish (about 60 minutes) and reads the results.
- **Who reviews drift:** the agent checks the test differences and
  downloads the reports (the workflow output prints the `scp` command).
- **Who may update expected results:** the agent, for Selenium fixtures
  only and only for differences caused by this feature. It promotes those
  fixtures, commits and pushes. Anything that looks like a real bug is
  flagged to the user and not promoted.
- **nf-test failures:** the agent reviews these too and works out the
  cause of each (the `investigate-runner` skill covers reading the run
  files on `daff-runner`). If nf-test expectations need updating (snapshots
  in `test/scenario_*/*.snap`, `test/core/expected`, flag baselines), the
  agent stops and asks the user for guidance before promoting anything.
  Updating them may need data fetched from the Actions runner or a command
  run there directly.

Unit tests (`scripts/tests/test_blast_parser.py`):

- Take expected values from the tables in "Objective", not by calling the
  production functions.
- Grade: every row of the expected-values table.
- Longest HSP length: three mock HSPs with `align_length` 50, 120 and 80
  give 120.
- Subject alignment length: non-overlapping intervals (1–100 and 201–250
  give 150); overlapping intervals (1–100 and 51–150 give 150); a
  minus-strand HSP with start > end (300–201 gives 100).
- Subject coverage: 150 / 600 gives 0.25; a subject length of 0 gives 0; a
  ratio above 1 is capped at 1.
- `test_parse_blast_xml`: assert the four new fields for the first hit of
  `scripts/tests/test-data/one_output.xml`, with expected values worked out
  by hand from the XML, and add them to
  `scripts/tests/test-data/one_hit.json`.
- Badge class helper: a value exactly on each threshold and just below it,
  for both the coverage and the Grade thresholds.
- Keep all existing tests and assertions. Do not weaken or skip any to get
  a passing run.

Selenium fixtures (after the CI run, see "Test impact and manual review"
for the steps):

- Promoting copies observed values into the fixtures, so it cannot prove
  the grades are right. Before promoting, check the grade by hand for at
  least three samples, including one with several candidates and one with a
  reduced grade if any exists: take the candidate's identity and longest
  HSP length from the report's BLAST hits modal, apply the formula, and
  compare with the badge.
- Promote a fixture only when every difference in it is explained by this
  feature (the removed `top_e_value`, the new `grade`, moved columns) or is
  the kind of live-data drift the `selenium-report` skill describes. List
  each promoted fixture and the reason in the PR.
- Do not promote, and flag to the user, any difference in identity values,
  candidate membership or order, flags, or anything else this task should
  not change.

## Validation

Record each check actually run and its outcome, including failures and
checks that were skipped or unavailable.

1. **Unit tests** (`.vscode/launch.json` "Unit tests"), on `main` first for
   a baseline, then on the branch:
   ```bash
   source scripts/venv/bin/activate
   GENBANK_CONCURRENCY_TEST=0 PYTHONPATH=scripts \
     python -m unittest discover -s scripts/tests -p 'test*.py' -b
   ```
   No new failures compared with the baseline.
2. **Lint:** flake8 with default rules on the changed Python files, before
   and after, to separate existing findings from new ones:
   ```bash
   /home/cameron/.local/envs/claude/bin/flake8 --isolated \
     scripts/src/blast/parse_xml.py \
     scripts/src/report/report.py \
     scripts/tests/test_blast_parser.py
   ```
   No new findings. No Nextflow files change, so `nextflow lint` is not
   needed.
3. **Local report check:** run P1, P3 and P6 on a local BLAST query folder
   (for example the output of the "Integration tests" launch configuration,
   which keeps outputs) and open the report. Confirm:
   - the candidates table has the ten columns in the agreed order and no
     E-value column;
   - coverage badges read `aligned/total`, show the percentage on hover and
     have the right colour either side of 90% and 75%;
   - the Grade tooltip shows the longest continuous alignment;
   - the new columns sort numerically;
   - the overview table shows Grade;
   - a report with no candidates still renders the empty row across the
     full table width.
   If no local query folder is available, say so and leave this for the
   user.
4. **BOLD check:** render a BOLD-mode report ("BOLD Integration tests"
   launch configuration) and confirm both tables are unchanged.
5. **CI run:** on the open PR, add the `nf-test` label and wait for the
   run to finish (about 60 minutes). Record the core nf-test and Selenium
   outcomes, review every failure in both, then follow the fixture steps in
   "Test impact and manual review". After promoting and pushing, add the label again and confirm
   the Selenium suite passes, or list what still fails and why.
6. **Diff review:** the final diff touches only the files named in
   "Implementation", the agreed test files and fixtures, and the close-out
   files. Check
   it against `AGENTS.md` writing standards, with no unrelated cleanup.

## Test impact and manual review

- **Expected change (unit tests):** `scripts/tests/test_blast_parser.py`
  gains tests; `scripts/tests/test-data/one_hit.json` gains four fields on
  its hit. Existing assertions are unaffected.
- **Expected breakage (Selenium, needs code and fixture changes):**
  - `test/selenium/lib/candidate.py`, `CandidateTableCollector`: reads the
    candidates table by cell position (`cells[2]`–`cells[5]`), collects
    `top_e_value`, and skips rows with fewer than 8 cells. The identity
    columns move three places to the right and the E-value column is gone.
  - `test/selenium/lib/schema.py`: `candidate_tab_table` declares
    `top_e_value`.
  - `test/selenium/expected/*.yaml` (20 fixtures): each has a
    `top_e_value` entry that will no longer match. New entries for grade
    and coverage would be needed if these columns are to be checked.
  - `test/selenium/expected/reports/*.html` would differ if regenerated.
- **Possible change, needing evidence:**
  - `test/selenium/lib/overview.py`: check whether it reads the overview
    candidates table by cell position; if so the new Grade column shifts
    it.
  - `test/scenario_0{1,2,3,4}/taxodactyl.workflow.nf.test.snap` hash the
    hits JSON, so the hashes change. Whether these scenarios are run is for
    the user to say (`tasks/todo.md` notes 02 and 04 are not run in CI).
  - `test/core/` assertions check that every hit has its required fields
    and that candidates are copied unchanged from the hits. Added fields
    should not break these; confirm in CI.
  - `scripts/tests/integration/` may compare hit or candidate JSON; check
    before running.
- **Not affected:** flag baselines (`test/*/flags`); `candidates.csv` and
  `assigned_taxonomy.csv` (header unchanged); BOLD outputs.
- **Fixture update steps (agent-owned for this task):**
  1. Add the `nf-test` label to the PR. This runs
     `.github/workflows/nf-test.yml` with the branch image. Wait for it to
     finish (about 60 minutes).
  2. Read the Selenium summary in the run's Actions summary and the
     `review.html` / `test-report.json` artifacts. The `selenium-report`
     skill describes how to classify each difference.
  3. Download the reports with the `scp` command printed near the end of
     the workflow output (`scp ubuntu@daff-runner:/var/runner/<run>/reports.zip .`)
     and unzip them outside the repository.
  4. Do the hand checks listed under "Testing decision".
  5. From `test/selenium/`, promote the fixtures whose differences come
     from this feature, as `test/selenium/README.md` describes
     (`./testkit.py promote <N> -d <reports dir>`).
  6. Commit and push the fixture changes, then re-run as in "Validation"
     step 5.
- **Handoff to the user:**
  - Any difference flagged as a possible bug, with the sample, field,
    expected and observed values.
  - Each nf-test failure, with its cause and whether it comes from this
    feature. If nf-test expectations need updating, ask the user how to
    promote them before changing anything.
  - A list of promoted fixtures and the reason for each.

## Close-out

- [ ] `spec/python/p1-parse-blast.md` §3: add `longest_hsp_length`,
  `subject_alignment_length`, `subject_coverage` and `grade` to the hit
  schema. §4: add four requirements with the next unused P1 IDs (P1-015 to
  P1-018 if still free), one per field, giving the definitions and the
  three Grade constants from "Objective". §7: add the new unit tests to the
  test mapping.
- [ ] `spec/contracts/hits.md` HIT-002: add the four fields to the list of
  guaranteed hit fields.
- [ ] `spec/contracts/candidates.md` CAN-001: note that species records
  carry the four new fields of their representative hit.
- [ ] `spec/python/blast-vs-bold.md`: add the four fields to the BLAST
  "Per-hit fields" row; note BOLD has none of them.
- [ ] `spec/python/p6-report.md` §3 table: update row 3 ("3. Candidates")
  to describe the Grade and Query cover columns, the badge
  thresholds and the removal of E-value; update row 2 ("2. Overview") to
  mention the Grade column. Add a requirement with the next unused P6 ID
  for the query cover and Grade badge thresholds and
  BLAST-only display. Add the query length to
  the template context table.
- [ ] `spec/tests.md`: update the Selenium section: the candidate table
  fixtures check `grade` and no longer check `top_e_value`.
- [ ] `docs/src/understanding-the-analysis.md` "Candidate species": add
  plain-language guidance on Grade and Query cover (what they are and
  what a low value means). Re-render the page the same way task 21's
  close-out did.
- [ ] `README.md`: None — it does not describe report columns (confirm
  during close-out).
- [ ] `spec/defects.md`: None — no listed defect is fixed by this task.
- [ ] `tasks/changelog.md`: "The report's candidates table now shows a
  Grade and query cover for each candidate instead of the
  E-value, so matches made of short fragments are easy to spot. Grade is
  also shown in the overview (task 23_grade_and_coverage_columns, #346)"
- [ ] Task status: done, brief moved to `tasks/completed/`, removed from
  `tasks/active.md`.

## Completion criteria

- Every hit in the hits JSON has the four new fields, with values matching
  the definitions and expected-values table in "Objective".
- Hit ordering, candidate selection, `candidates.csv` and BOLD mode are
  unchanged.
- The candidates and overview tables match "Report (P6, BLAST mode only)".
- All checks in "Validation" are run and their outcomes recorded.
- The testing decision is followed: the CI run is done, nf-test and
  Selenium failures are reviewed, feature-caused Selenium differences are
  promoted and pushed, guidance is sought before any nf-test expectation
  is updated, and anything that looks like a bug is reported to the user.
- Every `## Close-out` item is ticked or has a reason.

## Open decision

- **Test fixture for the prompting case** — the user could not find the
  sample that showed many short-HSP hits crowding out the related-species
  hit, and will try to get it from the client (2026-12-21). This does not
  block the task. If it arrives, add its BLAST XML (or a trimmed copy) as a
  unit-test fixture and assert that the related-species hit has the higher
  Grade.

## Risks

- **The constants are a first estimate.** The 30 nt and 300 nt anchors and
  the 20% / 10% weights were chosen by reasoning and client feedback, not
  from data. Expect to tune
  them against real samples; keep them as named constants.
- **Merge conflicts with task 04**, which edits the same P1 files.
- **Selenium CI will fail on the first run**, because the fixtures still
  expect `top_e_value` and have no `grade`. This is expected and is fixed
  by the promote step.
- **Short queries show a warning or danger Grade badge** even for their
  best possible hit (a 200 nt query cannot grade above about 84). This
  follows from the agreed design; the Grade info badge explains the
  reduction.

## Outcomes

Implementation on branch `task-23-grade-and-coverage-columns`
(worktree `.worktrees/task-23-grade-and-coverage-columns`), 2026-12-21.

### Completed work

- `scripts/src/blast/parse_xml.py`: added `GRADE_MIN_LENGTH_NT`,
  `GRADE_FULL_LENGTH_NT` and `GRADE_LENGTH_FLOOR`; pulled the interval merge
  out into `_merged_interval_length` (used for query and subject) and the
  coverage ratio into `_coverage_fraction`; added
  `calculate_subject_alignment_length`, `calculate_hit_subject_coverage`,
  `calculate_longest_hsp_length` and `calculate_hit_grade`. Every hit now has
  `subject_alignment_length`, `subject_coverage`, `longest_hsp_length` and
  `grade`. `calculate_alignment_length` keeps its signature and behaviour,
  and the hit sort is unchanged.
- `scripts/p3_assign_taxonomy.py`: no change. Species records are the hit
  dictionaries, so the new fields reach `candidates.json` unchanged;
  `CANDIDATE_CSV_HEADER` is untouched.
- `scripts/src/report/filters/score_badges.py` (new): badge thresholds
  (coverage 0.9 / 0.75, Grade 90 / 75), `threshold_bs_class`,
  `coverage_bs_class`, `grade_bs_class` and `grade_tooltip`, registered as
  Jinja filters in `scripts/src/report/report.py`. The context gains
  `query_length` and `grade_full_length_nt`.
- `scripts/src/report/templates/macros/score-badges.html` (new):
  `grade_badge` and `coverage_badge` macros, used by both tables.
- `scripts/src/report/templates/components/results/1-candidate-species.html`:
  removed Top E-value; added Grade, Query cover and Subject cover (BLAST
  only) before Top identity, with numeric sorting; empty-row colspan is now
  10 (BLAST) or 8 (BOLD).
- `scripts/src/report/templates/components/conclusions/candidates-table.html`:
  Grade column before Max Identity (BLAST only); every colspan now follows
  the column count (7 for BOLD, 8 for BLAST). The two "more species" / "no
  candidates" rows used `colspan="6"` in a 7-column table before this
  change.
- `test/selenium/lib/candidate.py`: `CandidateTableCollector` now finds
  columns by header text (accepting "similarity" for BOLD), reads only
  direct-child rows and cells (nested coverage-modal cells no longer count),
  collects `grade` and no longer collects `top_e_value`.
  `test/selenium/lib/schema.py`: `top_e_value` replaced by `grade` (list).
  `test/selenium/lib/overview.py` needed no change (it reads only the first
  cell of each row).
- Tests: `scripts/tests/test_blast_parser.py` gains subject alignment
  length (non-overlapping, overlapping, minus strand), longest HSP, subject
  coverage (normal, zero length, capped), the full Grade table and the four
  new fields in `test_parse_blast_xml`; `scripts/tests/test-data/one_hit.json`
  gains the four fields, worked out by hand from `one_output.xml` (one HSP,
  subject 311–912 of 1575, so 602 / 0.382 / 602 / 100.0).
  `scripts/tests/test_report_score_badges.py` (new) covers each badge
  threshold exactly on and just below it, and both tooltip wordings.

### Deviations from the brief

- The badge thresholds and helpers live in a filter module
  (`scripts/src/report/filters/score_badges.py`, next to `css_hash`) rather
  than in `report.py`, so they can be unit tested without importing
  `report.py`, which builds a `Config` at import.
- The Selenium `grade` values are collected as badge text (for example
  `'97.1'`), matching how the identity columns are collected, rather than
  as numbers.

### Validation

1. **Unit tests** (`GENBANK_CONCURRENCY_TEST=0 PYTHONPATH=scripts python -m
   unittest discover -s scripts/tests -p 'test*.py' -b`): baseline on the
   new branch before edits 309 tests OK (1 skipped); after, 322 tests OK
   (1 skipped). The 13 new tests' expected values come from the brief's
   hand-worked table, not from the production functions.
2. **Lint** (`/home/cameron/.local/envs/claude/bin/flake8 --isolated` on
   `scripts/src/blast/parse_xml.py`, `scripts/src/report/report.py`,
   `scripts/src/report/filters/score_badges.py`,
   `scripts/tests/test_blast_parser.py`,
   `scripts/tests/test_report_score_badges.py`,
   `test/selenium/lib/candidate.py`, `test/selenium/lib/schema.py`): clean
   before and after. `git diff --check`: clean.
3. **Integration tests** ("Integration tests" launch config, with
   `MPLBACKEND=Agg`): 14 of 21 cases pass P0–P6. The other 7 (161, 44, 75,
   80, c06, c09, c10) fail only the `db_coverage.json` fixture check: taxa
   the fixtures expect to have null taxonomy (for example "Pteromalidae
   sp.") now resolve. P5 is not touched by this task, and case 44 fails the
   same way on `main` at `5b3d818`, so this is existing drift and these
   fixtures were not promoted. Without `MPLBACKEND=Agg` the run crashes in
   P5 (Tk backend used from a worker thread); this is a local environment
   issue.
4. **Local report check:** reports rendered for cases A, c03 and 93 and
   inspected through their HTML. The candidates table has the ten agreed
   columns and no E-value; coverage badges read `aligned/total` with a
   percentage tooltip (for example `602/1575`, "38.2%", danger); the Grade
   tooltip gives the longest continuous alignment (c03: "Identity 97.7%,
   reduced because the longest continuous alignment is 476 nt (no
   reduction at 500 nt or more)", grade 96.8, checked by hand); new cells
   carry numeric `data-sort` values; the overview table shows Grade. Sorting
   and hover were not clicked through in a browser.
5. **BOLD check:** the "BOLD Integration tests" case 112 fails at P1 before
   any report, with an existing harness error (`'Namespace' object has no
   attribute 'query_fasta'` in `scripts/p1_bold_search.py`, not touched
   here). Instead both edited templates were rendered directly with stub
   data: BOLD keeps its 8 candidate columns and 7 overview columns, and
   the empty-row colspans are 8 / 7 (BLAST: 10 / 8).
6. **CI run 1** (PR #405, run 50745508239, image built from the branch):
   - Core nf-test (`test/core/taxodactyl.assertions.nf.test`): **passed**.
     No nf-test expectations needed changing, so no nf-test promotion was
     needed.
   - Selenium: 17 of 20 report fixtures drifted; all 204 other Selenium
     tests (assertion and mutation tests) passed. The drift was of two
     kinds:
     - `overview_tab.summary_rows` (206 cells): the new overview Grade
       column. A script compared every drifted row with its fixture: each
       is the old row with a Grade value inserted before Max Identity, and
       nothing else changed.
     - `database_coverage.targets[*].state` (71 cells): a **collector
       bug** caused by this change, not report drift.
       `test/selenium/lib/table_layout.py` placed the candidate Coverage
       column at index 6, which in the 10-column BLAST table is now an
       identity cell. Fixed by indexing Coverage from the end (`-2`, true
       in both the 10-column BLAST and 8-column BOLD tables), and by making
       `test/selenium/lib/database_coverage.py` read the candidate table's
       direct-child rows and cells, so cells of the coverage modals nested
       in each row are not counted.
   - No candidate table drift was reported, because the comparison skips
     fixture fields the collector no longer observes (`top_e_value`) and
     does not assert fields absent from the fixture (`grade`). Promote
     rewrites fixtures from the schema, so the `grade` entries came from
     two promote passes (the first adds `grade: null` and drops
     `top_e_value`; the second fills `grade` in).
7. **Grade hand check:** a scratch script (outside Git) read each CI
   report's embedded `HITS` data and recomputed every candidate's grade
   from identity and the longest HSP with its own implementation of the
   formula. All 74 candidate rows in the 20 reports match the badge,
   including 16 reduced grades: for example *Neofusicoccum luteum*
   (FungusB_Btub) at 99.7% identity and longest HSP 397 nt grades 95.6;
   Pelamoviroid malleusmali (barcode_59) at 95.1% over 185 nt grades 78.3.
8. **Fixture promotion** (`./testkit.py promote --all --yes -d <CI
   reports>`, run twice, from `test/selenium/`, with the fixed collectors):
   all 17 drifted fixtures promoted, plus `grade: []` in place of
   `top_e_value` for the 3 fixtures with no candidates (4, 5, 19). Every
   promoted fixture's differences are the overview Grade column, the
   `top_e_value` → `grade` swap, the report date, `row_count` moving to
   schema order, and in `6_barcode_83_P59_Potyviridae_cluster_0_RC205` a
   GenBank record count of 36951 → 36945 (live data, within its 10% flex).
   The 71 promoted grade values equal the hand-checked values. The 17
   reference reports in `test/selenium/expected/reports/` were replaced by
   the CI reports (123.4 MB → 124.1 MB in total; the growth is the new hit
   fields plus the task 22 conclusion-override markup already on main).
   `test/selenium/expected/test/*.yaml` still mention `top_e_value`; no
   test discovers that folder, so it was left unchanged.
   Local rerun against the CI reports: `pytest test_reports.py
   test_assertions.py` 183 passed.
9. **CI run 2** (run 50759598372): core nf-test passed; Selenium 221
   passed, 0 failed.
10. **Diff review:** the diff touches the files named in "Implementation",
    the new filter module and badge macro, the agreed tests and fixtures,
    and two Selenium collector files outside the brief's list
    (`test/selenium/lib/table_layout.py`, `test/selenium/lib/database_coverage.py`),
    needed because the new columns moved the candidate Coverage column. No
    unrelated cleanup.

### Revision 1 (user review, 2026-12-21)

- Removed the Subject cover column from the candidates table (BLAST table
  now 9 columns; empty-row colspan 9). `subject_alignment_length` and
  `subject_coverage` are still stored on every hit in P1.
- Removed the Grade badge tooltip, the `grade_tooltip` filter and its three
  tests; the Grade header's info badge explains the number. 323 unit tests
  pass (1 skipped); flake8 clean on the changed files.
- Selenium: neither change touches an asserted field (Subject cover was
  never asserted and the Grade value is unchanged), and the candidate
  Coverage column is found from the end of the row, so no fixture changes
  were expected. CI run 50779395794 confirmed this: core nf-test passed and
  all 221 Selenium tests passed with no fixture changes.

### Revision 2 (user review, 2026-12-22)

- The Grade badge colour is now a continuous scale rather than three
  Bootstrap classes. `grade_colour_scale` places a grade between 0 (red)
  and 1 (green): `1 - ln(1 + d/k) / ln(1 + 25/k)`, where `d` is the
  distance below 100 (clamped to 0..25) and `k = 5`. `grade_colour` turns
  that into `hsl(hue, 75%, 80%)` with hue 0-120, set as an inline
  background on the badge (`text-dark`). Constants: `GRADE_COLOUR_MAX`,
  `GRADE_COLOUR_MIN`, `GRADE_COLOUR_CURVE`, `GRADE_HUE_*`,
  `GRADE_SATURATION`, `GRADE_LIGHTNESS`.
- Removed `GRADE_SUCCESS_MIN`, `GRADE_WARNING_MIN` and `grade_bs_class`.
  The coverage badge keeps its 90%/75% classes.
- Tests: the scale at 100, 99, 90, 80 and 75 against values worked by hand
  from the formula, clamping below 75 and above 100, and the CSS string.
  325 unit tests pass (1 skipped); flake8 clean on the changed files.
- Rendered integration case c03 (grades 90.3-96.8) and a swatch page of
  grades 54-100 for the user to check; the user approved the look.
  Selenium does not assert badge colour. CI run 50996824053 confirmed no
  fixture changes: core nf-test passed and all 221 Selenium tests
  passed.

### Revision 3 (client feedback, 2026-12-24)

- `calculate_hit_grade` now takes query coverage, subject coverage and the
  longest HSP: `identity × (1 − 0.2 × (1 − max(qcov, scov)) − 0.1 × (1 −
  length_score))`, with the length score split out into
  `calculate_grade_length_score` (log, 30 to 300 nt). `GRADE_LENGTH_FLOOR`
  is replaced by `GRADE_COVERAGE_WEIGHT` and `GRADE_LENGTH_WEIGHT`;
  `GRADE_FULL_LENGTH_NT` is now 300.
- The Grade badge shows a `%` sign. The Grade header info badge now
  describes both weights and the 300 nt length, from the constants passed
  in the template context.
- The Selenium collector strips the `%` from the Grade column, like the
  identity columns, so fixture values keep their format; only the numbers
  change.
- Tests: `EXPECTED_GRADES` rewritten with 11 cases worked by hand (full,
  partial and zero coverage, subject coverage winning, lengths at, below
  and between the anchors). `one_hit.json` is unchanged (grade 100.0).
  325 unit tests pass (1 skipped); flake8 clean on the changed files.
- Rendered integration case c03. Its top-identity candidate,
  *Pseudococcus longispinus* (97.7%, query and subject coverage about
  0.70), now grades 91.8%, below *P. nr. longispinus* (95.2%, full
  coverage).
- CI run 52595211314: core nf-test passed; 17 Selenium report fixtures
  drifted, only in Grade cells (the overview cells now include the `%`).
  All 71 candidate grades match values recomputed from the HSPs in the
  reference reports. Promoted those 17 fixtures and their reference
  reports; a field-by-field comparison shows only Grade values and dates
  changed. All 221 Selenium tests then pass locally against the same CI
  reports. Run 51536381620 gave the same result, but the runner had
  already deleted its reports (folders older than two days are removed).

### Grade examples from the core test samples

These use the original length-only formula; revision 3 changes the values.

Taken from the reports of nf-test run 50745508239. "Longest HSP" is the longest single continuous alignment, which sets the reduction. "Aligned" is the query length covered by all of a hit's HSPs together (`alignment_length`). Grade is the identity, reduced when the longest HSP is under 500 nt.

**Top candidate per sample** (all are single-HSP hits):

| Sample | Top candidate | Identity | Longest HSP (nt) | Aligned (nt) | Grade |
|---|---|---|---|---|---|
| Scenario_01 | *Spodoptera frugiperda* | 99.8% | 659 | 659 | 99.8 |
| MP23-0432_matK | *Xanthosoma sagittifolium* | 100.0% | 738 | 738 | 100.0 |
| 512503_1_Andrew | *Bulimulus* aff. *sporadicus* | 98.6% | 653 | 653 | 98.6 |
| FungusB_Btub | *Neofusicoccum australe* | 100.0% | 489 | 489 | 99.6 |
| MG220521_3 | *Pseudococcus longispinus* | 97.7% | 476 | 476 | 96.8 |
| VE24-1351_COI | *Lycoriella mali* (3rd candidate) | 100.0% | 406 | 406 | 96.3 |
| barcode_83 (Potyviridae) | *Potyvirus batataplumei* | 100.0% | 327 | 327 | 92.5 |
| barcode_57 (Grapevine virus E) | *Vitivirus epsilonvitis* | 100.0% | 195 | 195 | 83.3 |
| barcode_59 (hammerhead viroid) | *Pelamoviroid malleusmali* | 95.1% | 185 | 182 | 78.3 |

Full-length barcodes keep their identity as their grade. A barcode a little under 500 nt loses a point or two. The short virus and viroid queries (about 180–330 nt) can't reach 90 even at 100% identity, which is the expected short-query penalty.

**Hits where the grade and identity disagree most** (not candidates):

| Sample | Hit | Identity | HSPs | Longest HSP (nt) | Aligned (nt) | Grade |
|---|---|---|---|---|---|---|
| barcode_57 | KF588016, Grapevine virus E coat protein clone | 100.0% | 1 | 38 | 38 | 54.2 |
| barcode_86 (*X. citri*) | CP114795, *X. citri* chromosome | 98.7% | 2 | 296 | 489 | 89.5 |
| barcode_86 (*X. citri*) | top candidate, *X. citri* | 100.0% | 1 | 491 | 491 | 99.7 |
| barcode_73 | CP061714, *Luteimonas* sp. genome | 87.9% | 3 | 301 | 396 | 80.0 |
| barcode_83 | MT270381, Sweet potato virus G genome | 94.6% | 4 | 486 | 839 | 94.1 |

- KF588016 is the clearest case: 100% identity over just 38 nt gives a grade of 54.2.
- The two *X. citri* rows show the fragment penalty. The chromosome hit covers nearly the same 489 nt of the query as the top candidate, but in two pieces, so it grades 89.5 against 99.7.
- None of the core samples reproduces the failure in #346, where fragmented high-identity hits outranked a contiguous related-species hit. The sample that showed it is still pending from the client.

### Unresolved and follow-up

- Close-out (spec, docs, changelog) is left for after code review, as
  agreed.
- Sorting and hover on the new columns were not clicked through in a
  browser; the markup (`data-sort`, `data-sort-method`, tooltips) was
  checked in the HTML.
- Existing issues found but not fixed here (outside scope):
  `scripts/tests/integration` `db_coverage.json` fixtures drift for 7
  cases on `main`; the BOLD integration harness fails at P1
  (`args.query_fasta`); the integration suite needs `MPLBACKEND=Agg` on a
  desktop session; `test/selenium/expected/test/*.yaml` still mention
  `top_e_value` but have no consumer.
- **Grade weighting: notes for a later calibration** (discussion with the
  user, 2026-12-24; kept here, not in `tasks/todo.md`, at the user's
  request). The revision 3 weights stay for this task.
  - E-value is not a useful basis. It tests whether two sequences are
    related at all, not whether they are the same species. It reaches 0.0
    for good hits longer than about 150–200 nt, and it changes with
    database size.
  - The length penalty can be justified statistically. A short alignment
    gives an uncertain identity, and a 95% lower confidence bound on
    identity (Wilson score bound, from identity and aligned positions)
    measures that without guessed anchors. It penalises short alignments
    about as much as the 10% log term does: 200 nt at 100% gives 98.1, and
    rev3 gives 98.2. A 600 nt match at 98.2% has a bound of 96.8, so a
    fully covered 200 nt match at 100% is slightly stronger evidence than
    rev3's equal grades suggest. Downside: a perfect full-length barcode
    would no longer grade at its identity (650 nt at 99% gives 97.9).
  - The coverage penalty has no statistical model to lean on. When only
    conserved regions align, identity is biased upwards, not just
    uncertain. Fragments that add up to many positions look statistically
    solid: fragments covering 85% of a 450 nt query at 99% have a bound of
    97.4.
  - `max(qcov, scov)` is the lenient part. A long query against a short
    reference gets no coverage penalty, but the unaligned query is unknown
    rather than matched, which is where #346-style bias can return. Middle
    ground: penalise the query coverage, but only up to the reference's
    length.
  - Proposed method: calibrate the weights, and choose between these
    options, on labelled samples where the true species is known. Score
    each by how often it ranks the true species first. Starting set: the
    nf-test core samples plus the client's #346 sample. Best done with the
    "rank candidates by grade" spin-off in `tasks/todo.md`, since the
    weights only matter once grade drives the ranking.
