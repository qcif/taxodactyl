# Task 22 — Let the analyst update the report's headline conclusion

**Status:** done
**Priority:** medium (requested by DAFF; clients are confused when a report
says "Inconclusive" after the analyst has made a confident identification)
**Issue:** [#347 — Workflow report conclusion should update outcome outline](https://github.com/qcif/taxodactyl/issues/347)
**Close-out:** with-code
**Implementation authorization:** granted 2026-12-21 (`/speckit-implement`)
**Scope:** Add a control at the end of the report's "5. Conclusions" tab
that lets the analyst replace the automated headline on the "2. Overview"
tab with a conclusive species or genus picked from the candidate species.
The Flag 1 badge (e.g. "Flag 1C") and its flags.csv Outcome/Reasoning stay
as they are; a note is added below them. The choice is kept when the report
is saved. Browser-side only: no change to flags, `candidates.json` or any
other machine-readable output.
Out of scope: the "Preliminary ID" row on the Overview tab (it still reads
"Inconclusive taxonomic identity (Flag 1X)"; added to `tasks/todo.md`);
the database coverage mode report (`render_coverage`); Flag 1A and 1E
reports (see Objective); decision D-18 (whether `confirmed` needs Flag 4A).
**Source material:**
- Issue #347 (labels: enhancement, report, DAFF, agent-ready; no comments).
- User decisions, 2026-12-21: keep the Flag 1 text and add an analyst
  note (the issue's example wording "1-3 candidate species…" does not match
  1C, which means >3 candidates); Preliminary ID row out of scope; testing
  "agent tests" (see Testing decision); close-out with the code.
- `spec/python/p6-report.md` P6-004, P6-006, §2a.2 tab table rows 2 and 5,
  §4.1 P6-010/P6-011.
- Templates: `scripts/src/report/templates/components/results-summary.html`
  (headline alert), `components/conclusions.html` (Conclusions tab),
  `components/conclusion-checklist.html`, `components/content-tabs.html`
  (`TAXONOMY`, `showCandidateTaxonomy`), `templates/index.html` (JS
  globals), `macros/flag-badge.html`, `macros/alert-level-icon.html`;
  `scripts/src/report/static/js/save-report.js`;
  `scripts/src/report/report.py` (`_get_taxonomic_result`, `_get_candidates`).
- No Spec Kit feature directory is used; this brief is based on `spec/` and
  the source files directly. No `tasks/todo.md` item covered this.

## Overview

When BLAST finds several possible species (Flag 1B, 1C or 1D), the report's
big headline on the Overview tab says **Inconclusive** in yellow or red. The
report asks the analyst to look at the evidence and decide for themselves.
But if the analyst does decide ("this is clearly *Boa constrictor*"), the
headline still says Inconclusive. Clients who receive the saved report are
confused.

The fix adds a small form at the bottom of the Conclusions tab:

- **Keep the automated conclusion** (default — the report looks exactly as
  it does today).
- **Conclusive species** — pick one candidate species from a dropdown. The
  headline becomes that species name in green (success).
- **Conclusive genus** — pick one genus (taken from the candidates) from a
  dropdown. The headline becomes that genus name in yellow (warning).

The Flag 1 badge does not change (it still says e.g. "Flag 1C"), and nor
does its Outcome/Reasoning text. A note is added under it saying the
analyst updated the conclusion. When the analyst saves the report, the
choice and the updated headline are kept.

All of this is JavaScript and HTML in the report template. Python output
files and flags are not touched.

Decided: wording (keep Flag 1 text, add a note); Preliminary ID row is out
of scope. Assumed (see Open decisions): the form only appears for Flag 1B,
1C and 1D.

## Preconditions

- Check the current branch first (`git branch --show-current`); don't
  assume `main`. Work on a task branch/worktree as speckit-implement sets
  up.
- `source scripts/venv/bin/activate` before running Python.
- Selenium tests need their own venv: `cd test/selenium`, then
  `python -m venv venv && source venv/bin/activate && pip install -r
  requirements.txt` (see `test/selenium/README.md`), and Chrome/
  chromedriver as `test/selenium/conftest.py` `make_driver` expects.
- Implementation authorized by the user on 2026-12-21.

## Objective

In a per-query workflow report (BLAST and BOLD mode):

1. **When the form appears.** The "Update the conclusion" form is rendered
   at the end of the Conclusions tab only if Flag 1 is `B`, `C` or `D`
   **and** `candidates.species` is non-empty. For Flag 1A (already a
   confirmed species) and 1E (no candidates) it is not rendered at all.
2. **Choices.** Three radio options, in this order, with "Keep the automated
   conclusion" checked by default:
   - "Keep the automated conclusion"
   - "Conclusive species" + a `<select>` of every species in
     `candidates.species`, in that list's order (the same species, in the
     same order, as the Candidates tab).
   - "Conclusive genus" + a `<select>` of the distinct genera of those
     candidates, in order of first appearance. A candidate's genus is
     `hits_taxonomy[candidate.accession].genus` when present, otherwise
     the first word of `candidate.species`. Build this list in Jinja (or in
     `report.py` as a new context value), not from free text the analyst
     types.
   A `<select>` is only enabled while its radio option is checked.
3. **Headline on the Overview tab** (`results-summary.html` alert):
   | Choice | Alert/box class | Icon | Headline text |
   |---|---|---|---|
   | Keep (default) | unchanged (Flag 1 `bs_class`) | unchanged | **Inconclusive** (unchanged) |
   | Species *X* | `success` | level 1 (check-circle) | *X* in `<em>` |
   | Genus *G* | `warning` | level 2 (exclamation-circle) | *G* in `<em>` |
4. **Flag 1 row.** The badge (e.g. "Flag 1C", colour of Flag 1) and the
   flags.csv Outcome/Reasoning lines are unchanged. When species or genus is
   chosen, one extra line is shown below the flag row inside the alert:
   `Analyst conclusion: Conclusion updated by the analyst: <em>X</em>
   (species), based on the reported evidence.` (or `(genus)`). It is
   removed when "Keep" is chosen again.
5. **Changing back.** Choosing "Keep" restores the automated headline,
   class, icon and removes the note, exactly as rendered by the server.
   Changing species/genus again replaces the previous choice.
6. **Saving** (`save-report.js`, P6-004):
   - The saved copy keeps the checked radio and the selected `<option>`
     (set the `selected` attribute; today only `input`/`textarea` values
     are written into the clone).
   - Opening a saved, editable copy shows the same headline and note, and
     the analyst can still change or reset the choice. Reset must restore
     the automated headline even in a saved copy, so the automated markup
     must come from a server-rendered `<template>` that the script never
     modifies, not from the live (possibly already overridden) DOM.
   - In a read-only save, the form's radios and selects are `disabled`.
7. **No change by default.** With "Keep" selected, the Overview tab's text
   content is identical to today's (no hidden note or icon in the alert's
   DOM). Use `<template>` elements, whose content is not part of
   `textContent`, for the note and the two icons. This keeps the Selenium
   overview extraction (`test/selenium/lib/overview.py`,
   `test/selenium/lib/complete.py` `alerts()`) unchanged.

## Implementation

Follow "Writing standards" in `AGENTS.md` (header comments for new
templates' scripts only where logic is not obvious, docstrings for any new
Python function, no history comments) and the Python style in the user's
global instructions (79-character lines, constants for magic values, no
trailing whitespace).

### Phase 1 — Headline markup that can be updated (Overview tab)

1. **`scripts/src/report/templates/components/results-summary.html`**:
   - Give the headline alert `id="conclusionAlert"`, the headline paragraph
     `id="conclusionHeadline"`, and keep everything rendered today exactly
     as it is (same classes, icon, text, `render_flag(...)` call).
   - After the alert, add `<template id="automatedConclusionTemplate">`
     holding a copy of the server-rendered headline paragraph's inner HTML
     and its `bs_class` (e.g. as `data-bs-class` on the template).
   - Add `<template id="conclusionIconLevel1">` and
     `<template id="conclusionIconLevel2">` with
     `render_level_icon(1, width=24)` and `render_level_icon(2, width=24)`
     from `macros/alert-level-icon.html`.
   - Add an empty placeholder `<div id="analystConclusionNote"></div>`
     inside the alert after the flag row. It must hold no text by default.

### Phase 2 — The form (Conclusions tab)

2. **New `scripts/src/report/templates/components/conclusion-override.html`**,
   included at the end of `components/conclusions.html` (after
   `{% include "components/taxonomy-check.html" %}`), wrapped in
   `{% if conclusions.flags['1'].value in ['B', 'C', 'D'] and
   candidates.species %}`:
   - Heading "Update the conclusion" and one sentence: "If the evidence
     supports a confident identification, choose it here. The headline on
     the Overview tab will change; Flag 1 stays as calculated."
   - Radios `name="conclusionOverride"` with values `keep`, `species`,
     `genus` (ids `conclusionOverride_keep` etc.), `keep` checked.
   - `<select id="conclusionOverrideSpecies">` and
     `<select id="conclusionOverrideGenus">` populated as in Objective 2,
     disabled unless their radio is checked.
   - Use Bootstrap form classes already used in the report
     (`form-check`, `form-select`).
   - If the genus list needs Python, add it in `scripts/src/report/report.py`
     next to `_get_candidates` (e.g. a `candidate_genera` key, with a
     docstring), not inside the template.
3. **Script** (inline in `conclusion-override.html`, or a new
   `scripts/src/report/static/js/conclusion-override.js`; static JS files
   are inlined automatically, sorted by name, P6-001 — if a static file is
   used it must do nothing when `#conclusionAlert` or the form is absent,
   e.g. in Flag 1A reports and the coverage report):
   - `applyConclusionOverride()` reads the checked radio and select value
     and updates `#conclusionAlert` (`alert-<class>`),
     `#conclusionHeadline` (`box-<class>`, icon clone, `<em>` name set via
     `textContent`, never `innerHTML` with the name) and
     `#analystConclusionNote`, per Objective 3–5. `keep` restores from
     `#automatedConclusionTemplate` and empties the note.
   - Bind it to `change` on the radios and selects, and call it once on
     `DOMContentLoaded` so a saved copy is consistent.
   - Remove only the classes this script sets (`alert-success`,
     `alert-warning`, `alert-danger`, `alert-secondary` and the `box-*`
     equivalents), leaving `my-3`, `text-center`, `font-xxl`, `mb-3`.

### Phase 3 — Saving

4. **`scripts/src/report/static/js/save-report.js`**, `saveReport`:
   - Add `<select>` to the elements copied into the clone: for each select
     in the live document, set `selected` on the chosen `<option>` in the
     clone and remove it from the others. Match live and cloned elements by
     index of `querySelectorAll('select')` (the clone is made from the same
     document, as the existing input loop assumes).
   - When `readonly`, set `disabled` on every `[name="conclusionOverride"]`
     radio and on both override selects in the clone.
   - Keep all other behaviour unchanged.

### Phase 4 — Tests (agent-owned, see Testing decision)

5. **`test/selenium/test_report_mutations.py`** (already run in CI by
   `.github/workflows/nf-test.yml`, line ~478): add browser tests using the
   existing `driver` and `reports_dir` fixtures. Add a small helper that
   returns the first report in `sorted(reports_dir.glob("*.html"))` whose
   Overview Flag 1 badge is `Flag 1B`, `1C` or `1D` and fail (not skip) if
   none is found, so a missing fixture cannot hide the test. Tests:
   - `test_conclusion_override_default`: the form exists, `keep` is
     checked, both selects are disabled, and
     `pane_values(driver, "results-summary-tab", "results-summary")`
     `messages[0]` is the same before and after loading the form script
     (no hidden note text); the headline says "Inconclusive".
   - `test_conclusion_override_species`: pick the **second** species in
     the dropdown (a non-first value, so an "always first" bug fails);
     expect `#conclusionAlert` to have `alert-success`, the headline `<em>`
     text to equal that option's text, a `bi-check-circle-fill` icon, the
     Flag 1 badge text unchanged, the Outcome/Reasoning text unchanged,
     and the note to contain "Conclusion updated by the analyst" and
     "(species)".
   - `test_conclusion_override_genus`: pick a genus; expect
     `alert-warning`, `bi-exclamation-circle-fill`, genus text, "(genus)".
   - `test_conclusion_override_reset`: species → keep restores the
     original alert class, headline text and icon, and empties the note.
   - `test_conclusion_override_saved_copy`: choose a species, then build
     the saved HTML the way `saveReport` does without the file picker (e.g.
     stub `window.showSaveFilePicker` to capture the written string), load
     that HTML in the driver, and check the radio, selected option,
     headline and note persist; then choose `keep` and check the automated
     headline returns. Repeat with `readonly=true` and check the radios and
     selects are disabled.
   - `test_conclusion_override_absent`: for a Flag 1A report (and a 1E
     report if one is in `reports_dir`), `#conclusionOverride_keep` does
     not exist and the headline is unchanged.
   Expected values come from the Objective table and the option text read
   from the page, never from calling the production script's logic.
   Don't change existing tests, expected YAMLs or reference reports.
6. **Unit tests:** only if a `candidate_genera` (or similar) helper is
   added to `scripts/src/report/report.py`: add cases to a new
   `scripts/tests/test_report_conclusion.py` covering genus from taxonomy,
   fallback to the first word of the species name, de-duplication and
   first-appearance order, with hand-written inputs.

## Testing decision

Recorded 2026-12-21 by the user for the scope of task 22 (issue #347):
**agent writes and runs tests; expected results change only with user
approval.** (Option chosen: "Agent tests, no CI" — described as "Same as
Mixed, but the agent also reviews the CI Selenium output. Expected results
still change only with your approval." If the user meant that CI should not
be run at all, they should say so; the agent then skips step 4 of
Validation.)

- **Affected suites:** Selenium `test/selenium/test_report_mutations.py`
  (new tests); `test/selenium/test_reports.py` (overview extraction, no
  change expected); unit tests `scripts/tests/` (only if a Python helper is
  added).
- **New assertions:** the agent writes the browser tests above (and unit
  tests if a helper is added).
- **Who runs checks:** the agent runs unit tests, flake8, and the Selenium
  tests locally against freshly rendered reports. If a CI run happens (the
  user adds the `nf-test` label), the agent reviews the Selenium output.
- **Who reviews drift:** the agent reviews CI Selenium drift and reports
  it; the user accepts or rejects it.
- **Who may update expected results:** the user, or the agent only with the
  user's explicit approval for that change. The agent must not edit
  `test/selenium/expected/**`, run `testkit.py promote`/`ingest`, or change
  `test/*/flags` baselines or nf-test snapshots without that approval.

## Validation

Record each check actually run and its outcome, including failures and
checks skipped or unavailable.

1. **Render fresh reports locally** (the checked-in
   `test/selenium/expected/reports/*.html` were made by the old template,
   so they don't contain the form). Use the gitignored outputs in
   `scripts/output/` if present: `query_002_ON075825.1` is Flag 1B,
   `query_001_LC438549.1` is Flag 1A. If missing, recreate them with the
   "Integration tests" launch config (`KEEP_OUTPUTS=1`). Render into a
   scratch directory, as the "P6 Workflow report" launch config does:
   ```bash
   source scripts/venv/bin/activate
   cd scripts
   for q in output/query_001_LC438549.1 output/query_002_ON075825.1; do
     python p6_report.py "$q" \
       --metadata-csv tests/test-data/metadata.csv \
       --query-fasta tests/test-data/queries.fasta \
       --versions_yml tests/test-data/versions.yml \
       --params_json tests/test-data/params.json \
       --output-dir "$SCRATCH/reports"
   done
   ```
   (Check `python p6_report.py --help` for the exact output option.) Do the
   same on `main` into `$SCRATCH/reports-main` for the before/after
   comparison in step 3. Also render one BOLD report if
   `scripts/output/bold/query_001_LC438549` is present (Flag 1B), with the
   "P6 BOLD Workflow report" launch config's arguments.
2. **Selenium tests** (Selenium venv active, in `test/selenium/`):
   ```bash
   pytest test_report_mutations.py -v -k conclusion_override \
     --dir "$SCRATCH/reports"
   ```
   Before the template change the new tests must fail (shows they detect
   the missing feature). After it, all must pass. Then run the whole file
   and `test_assertions.py` against `expected/reports/` to show existing
   tests are unaffected:
   ```bash
   pytest test_assertions.py test_report_mutations.py -v \
     --dir expected/reports/
   ```
   The new tests will fail on `expected/reports/` (old template); that is
   expected — report it, don't change the reference reports.
3. **No default drift:** for each report pair in `$SCRATCH/reports-main`
   and `$SCRATCH/reports`, `pane_values(driver, "results-summary-tab",
   "results-summary")` must be identical (a throwaway script in the
   scratchpad, not committed). Any difference is a bug in this task.
4. **CI (if the user adds the `nf-test` label):** the agent reads the
   Selenium summary / `review.html` artifact. Expect no drift caused by
   this task in `overview_tab` assertions and the new tests passing on
   Scenario_01 (1B) / Scenario_03 (1C) / Scenario_05 (1D) reports. Classify
   any other drift as live-data drift or a suspected regression, and report
   it to the user.
5. **Manual browser check (agent, optional):** open the rendered 1B report,
   choose a species, save it (editable and read-only) with Chrome's file
   picker, reopen both, and confirm Objective 6.
6. **Unit tests** (`.vscode/launch.json` "Unit tests"), on `main` for a
   baseline and on the branch:
   ```bash
   source scripts/venv/bin/activate
   GENBANK_CONCURRENCY_TEST=0 PYTHONPATH=scripts \
     python -m unittest discover -s scripts/tests -p 'test*.py' -b
   ```
   No new failures; includes `scripts/tests/test_report_coverage.py`, which
   renders the coverage report and so checks that any new static JS file is
   harmless there.
7. **Lint:** flake8 default rules, before and after, on changed Python
   files only:
   ```bash
   /home/cameron/.local/envs/claude/bin/flake8 --isolated \
     test/selenium/test_report_mutations.py \
     scripts/src/report/report.py  # only if changed
   ```
   No new findings. No Nextflow files change, so `nextflow lint` is not
   needed. There is no JS/HTML linter in this repo; check the JS by eye for
   unused variables and trailing whitespace.
8. **Diff review:** the diff touches only
   `scripts/src/report/templates/components/results-summary.html`,
   `scripts/src/report/templates/components/conclusions.html`,
   `scripts/src/report/templates/components/conclusion-override.html`
   (new), `scripts/src/report/static/js/save-report.js`, optionally
   `scripts/src/report/static/js/conclusion-override.js` (new),
   `scripts/src/report/report.py` and `scripts/tests/test_report_conclusion.py`
   (only if a helper is added), `test/selenium/test_report_mutations.py`,
   and the close-out files. Check against `AGENTS.md` writing standards;
   no unrelated cleanup.

## Test impact and manual review

- **Expected no change:** `test/selenium/test_reports.py` with every
  `test/selenium/expected/*.yaml`. `overview_tab` (`conclusion_text`
  "contains", `conclusion_flag` "contains" e.g. `Flag 1C`, `explanations`)
  reads the Overview tab in its default state, which this task leaves
  unchanged (Objective 7). The Conclusions tab is not read by any
  Selenium extractor (`pane_values` is only called for the summary,
  candidates and TOI tabs). Flag baselines `test/*/flags`, nf-test
  snapshots and core assertions are unaffected (no output file changes).
- **New tests need fresh reports:** the new tests fail against
  `test/selenium/expected/reports/` until the user regenerates those
  reference reports with the new template. In CI they run on fresh
  reports. Regenerating reference reports is the user's decision.
- **Possible change, needing evidence:** if a CI run shows any
  `overview_tab` drift, check Objective 7 first (hidden note/icon text in
  the alert) before treating it as live-data drift.
- **Handoff (pending until done):**
  1. Agent: report local Selenium and unit test results (step 1–3, 6–7).
  2. User: add the `nf-test` label to the PR if a CI run is wanted.
  3. Agent: review the CI Selenium summary and report drift (step 4).
  4. User: decide whether to regenerate `test/selenium/expected/reports/`
     so the new tests also pass locally against reference reports.

## Close-out

- [x] `spec/python/p6-report.md` new **P6-012** in §4.1: "When Flag 1 is
  `B`, `C` or `D` and there are candidate species, the Conclusions tab MUST
  offer an analyst override of the headline: keep (default), a conclusive
  species from `candidates.species` (headline shows the species, `success`,
  level 1) or a conclusive genus from those candidates' genera (headline
  shows the genus, `warning`, level 2). Flag 1's badge, Outcome and
  Reasoning are unchanged; a note 'Conclusion updated by the analyst: … ,
  based on the reported evidence.' is added. The override is browser-only
  and is kept by save-report.js." Note that P6-011 still describes the
  server-rendered default.
- [x] `spec/python/p6-report.md` P6-004: add that saving keeps selected
  `<select>` options, and that a read-only save disables the override form.
- [x] `spec/python/p6-report.md` P6-006: add that the conclusion override
  (P6-012), like the checklist, is not written to any flag or
  machine-readable output.
- [x] `spec/python/p6-report.md` §2a.2 tab table: row 2 (headline can be
  replaced by the analyst override, P6-012) and row 5 (adds
  `conclusion-override.html`).
- [x] `docs/src/understanding-the-analysis.md` (also re-rendered
  `docs/understanding-the-analysis.html`) "Candidate species" (around
  line 59, the step about multiple candidates; edit `docs/src/`, not the
  rendered HTML, see `docs/README.md`): add plain-language steps, e.g. "If
  you are confident of the species or genus, go to the Conclusions tab and
  choose it under 'Update the conclusion'. The headline on the Overview tab
  changes to your choice. Flag 1 stays as the workflow calculated it, with
  a note that you updated the conclusion. Save the report to keep your
  choice."
- [x] `docs/output.md` / `README.md`: None — they don't describe the
  report's headline or tabs. `docs/example_report.html`: None — a
  generated example; regenerating it is optional and not needed for this
  change.
- [x] `spec/defects.md`: None — no listed defect covers this.
- [x] `spec/tests.md`: add the new `test_report_mutations.py` conclusion
  override tests to the Selenium suite description, if that section lists
  the mutation tests. Done: no change needed. `spec/tests.md`
  describes the Selenium suites by file (row 4, TST-040) and doesn't list
  individual mutation tests.
- [x] `tasks/changelog.md`: "In the report, the analyst can now update the
  headline conclusion to a confident species (green) or genus (yellow) from
  the Conclusions tab when Flag 1 is B, C or D. Flag 1 is unchanged and a
  note records the analyst's choice, which is kept when the report is saved
  (task 22_analyst_conclusion_override, #347)".
- [x] Task status: done, brief moved to `tasks/completed/`, removed from
  `tasks/active.md`.

## Completion criteria

- Objective 1–7 hold in a freshly rendered BLAST report (and BOLD, if a
  BOLD output was available to render; otherwise say it was not checked).
- New Selenium tests in `test/selenium/test_report_mutations.py` pass on
  fresh reports and failed before the change; existing Selenium and unit
  tests show no new failures; flake8 shows no new findings.
- Default Overview tab text is identical before and after (Validation 3).
- No change to flags, `candidates.json` or any other output file.
- Diff limited to the files in Validation step 8.
- Every `## Close-out` item is ticked or has a reason.
- Implementation status and manual/CI review status are reported
  separately. CI drift review stays **pending** until a CI run exists;
  no expected YAML or reference report is changed without the user's
  explicit approval.

## Open decisions

- **Which Flag 1 values show the form.** Planned: B, C, D only. 1A is
  already a confirmed species (an analyst "downgrade to genus" is not in
  the issue); 1E has no candidates to choose from. Confirm with the user
  before implementing if in doubt.
- **Preliminary ID row** stays "Inconclusive taxonomic identity (Flag 1X)"
  after an override, which may look inconsistent next to a green headline.
  Out of scope by user decision; tracked in `tasks/todo.md`.

## Risks

- A saved report now shows a species the workflow did not confirm. The
  unchanged Flag 1 badge and the analyst note keep this visible; make sure
  the note is never hidden in a saved copy.
- Candidate species names come from reference data. Insert them with
  `textContent` in JS and the explicit `| e` filter in Jinja (the report
  has no autoescaping, P6-D-002), so a crafted name cannot inject HTML.
- If static JS is used, it is inlined into the coverage report too; it must
  be a no-op there.

## Outcomes

Implementation completed 2026-12-21 on branch
`task-22-analyst-conclusion-override`.

### Completed work

- `scripts/src/report/templates/components/results-summary.html`: the
  headline alert now has `id="conclusionAlert"`, and its paragraph has
  `id="conclusionHeadline"`. An empty `#analystConclusionNote` sits after
  the flag row. The automated headline is captured once with
  `{% set automated_headline %}` and rendered twice: in the alert and in
  `<template id="automatedConclusionTemplate" data-bs-class="…">`. The
  `conclusionIconLevel1` and `conclusionIconLevel2` templates hold the
  check-circle and exclamation-circle icons.
- New `scripts/src/report/templates/components/conclusion-override.html`
  holds the "Update the conclusion" form: the keep, species and genus
  radios and two `<select>`s, with names inserted using `| e`. It also
  holds the analyst note `<template>` and an inline script.
  `applyConclusionOverride()` sets the alert and box classes, the icon, the
  `<em>` name (set with `textContent`) and the note. Choosing keep restores
  the headline from the template. The script is inline rather than a static
  JS file, so it exists only in reports that show the form, and the coverage
  report and Flag 1A/1E reports don't get it.
- `scripts/src/report/templates/components/conclusions.html` includes the
  form at the end, only when Flag 1 is B, C or D and there are candidate
  species.
- `scripts/src/report/report.py`: new `_get_candidate_genera()` and context
  key `candidate_genera`. The genus comes from the hit's taxonomy, falling
  back to the first word of the species name; genera are distinct and kept
  in first-appearance order. `_get_candidates()` is now called once before
  the context dict, so the genus list can use its result.
- `scripts/src/report/static/js/save-report.js`: saved copies now set
  `selected` on the chosen option of **every** `<select>` in the report, not
  only the override selects. Matching is by index against the live
  document. A read-only save also disables the override radios and selects.
  If an override radio is disabled, `applyConclusionOverride()` leaves
  both selects disabled.
- Tests: 7 Selenium cases in `test/selenium/test_report_mutations.py`
  (`-k conclusion_override`) and 4 unit tests in the new
  `scripts/tests/test_report_conclusion.py`.

### Validation (run 2026-12-21)

1. **Reports rendered** from copies of `scripts/output/query_001_LC438549.1`
   (1A) and `query_002_ON075825.1` (1B) in the scratchpad. Database coverage
   (P5) had to be re-run on the copies first, because the local outputs were
   older than the report code; this needed `TAXONKIT_DATA=$HOME/.taxonkit`
   and `MPLBACKEND=Agg`, and used live GBIF/NCBI data. Both reports were
   rendered on `main` (before) and on the branch (after).
   **BOLD: not checked.** The local BOLD outputs come from an older pipeline
   version (`hits.json` rather than `all_hits.json`, and empty flag files),
   and making new ones would need live BOLD searches.
2. **Selenium, new tests:**
   - On the `main` reports: 6 failed and `test_conclusion_override_absent`
     passed. That test passes trivially there, because there is no form.
   - On the branch reports: 7 passed.
   - Against `expected/reports/` (`test_assertions.py` and
     `test_report_mutations.py`): 194 passed, and the 6 new tests failed as
     expected, because the reference reports predate the template. The
     reference reports were not changed. CI runs this file against freshly
     rendered reports (`.github/workflows/nf-test.yml`, line 478).
3. **No default drift:** `pane_values(... "results-summary")` is identical
   between `main` and branch for both reports (scratch script, not
   committed).
4. **CI:** pending. No CI run yet; the user adds the `nf-test` label to run
   it.
5. **Manual browser save:** not done by hand. The automated
   `test_conclusion_override_saved_copy[editable|readonly]` covers it by
   stubbing `window.showSaveFilePicker` and reloading the captured HTML.
6. **Unit tests:** 313 passed and 1 skipped on the branch. On `main`, 309
   passed and 1 skipped (the difference is the 4 new tests).
   `test_report_coverage.py` passes.
7. **Lint:** `flake8 --isolated` on `scripts/src/report/report.py`,
   `scripts/tests/test_report_conclusion.py` and
   `test/selenium/test_report_mutations.py` gave 0 findings both before and
   after. There is no JS or HTML linter; I checked the JS by eye. Unused
   variables: none. Trailing whitespace: none.
8. **Diff review:** only the files listed in Validation step 8 changed.
   `git diff --check` is clean. There are no history comments, and the new
   Python function has a docstring.

### Deviations and notes

- The note's wording matches Objective 4. The note is a `<p>` inside
  `#analystConclusionNote`, built from a template in
  `conclusion-override.html`.
- The default-state test checks for the note's exact wording, not for the
  word "analyst", because Flag 1B's own Outcome text contains "analyst".
- The test click helper scrolls with `behavior: 'instant'`. Bootstrap
  sets `scroll-behavior: smooth`, which made clicks land before the page
  had scrolled.
- The Preliminary ID spin-off this brief mentions was missing from
  `tasks/todo.md` on `main` at implementation time. Close-out re-added it,
  because no brief covers it.

### Revision 1 (user request, 2026-12-21)

The user asked for three changes after reviewing the first version. All
three are implemented in commit `3e326cf`, which supersedes the matching
parts of Objective 1–2 and Phase 2 above:

1. "Update the conclusion" now comes **before** "Taxonomy Check" in
   `components/conclusions.html`, not at the end of the tab.
2. The section is `hidden` until the analyst answers "Yes" to "A positive
   species identification has been made" (`conclusion_chk_1_yes`, from
   `conclusion-checklist.html`). Answering "No" hides it again and resets
   it to "keep", so the automated headline returns. In a read-only saved
   copy the Yes/No buttons don't change the section (its saved visibility
   and choice stay as saved).
3. The two `<select>`s now sit below all three radio buttons and are
   `hidden` until their radio is chosen; only the chosen one is shown.
   They are no longer disabled when unchosen; a read-only save still
   disables them.

The section's divider (`<hr>`) is inside the section, so nothing extra
shows while it is hidden.

Tests for the revision (`test/selenium/test_report_mutations.py`): the
default test now checks the form is hidden before "Yes", appears after it,
and comes before "Taxonomy Check". The species and genus tests check that
only the chosen list is visible and that it sits below the radio buttons.
A new `test_conclusion_override_positive_id_no` checks that "No" hides the
form and restores the automated headline. Saved-copy tests check the
section and chosen list stay visible.

Validation after the revision (2026-12-21): reports re-rendered from the
branch. The 8 override tests pass on them. On the `main` reports, 7 fail
and 1 passes (the "absent" test, trivially). Default Overview text is still
identical to `main` for the 1A and 1B reports. `test_report_coverage.py` and
`test_report_conclusion.py` pass. flake8 shows no findings on the test file.
`git diff --check` is clean. Close-out edits (P6-012 and tab row 5 in the
spec, the docs steps, the changelog line) were updated to match.

### Pending

- CI drift review (Validation 4), after the user adds the `nf-test` label.
- User decision: whether to regenerate `test/selenium/expected/reports/` so
  the new tests also pass locally against the reference reports.
