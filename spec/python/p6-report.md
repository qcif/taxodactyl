# Spec: P6 report (`scripts/p6_report.py`, `src/report/`)

**Called by:** Nextflow `REPORT`, once per query that survives the report
join (NF-WF-060/061); in database coverage mode, `REPORT_COVERAGE`, once
per run (NF-WF-084, §1a).
**Depends on:** outputs of P1/P2 (or BOLD), P3, P4 (optional), P5,
MAFFT/FastME tree, `software_versions.yml`, `params_<ts>.json`,
`timestamp.txt`; [modules/config.md](modules/config.md), `modules/errors.md`.

This spec covers the **data contract and decision rules** of the report.
Visual layout is defined by the templates and verified by the Selenium
suite (`test/selenium`); it is not restated here.

## 1. Interface

| Arg | Required | Notes |
|---|---|---|
| `query_dir` (positional) | yes, unless `--coverage-taxa` | |
| `--query-fasta`, `--metadata-csv` | yes, unless `--coverage-taxa` | (Nextflow also exports `INPUT_FASTA_FILEPATH`, `INPUT_METADATA_CSV_FILEPATH`) |
| `--output-dir` | no (default `config.output_dir`) | |
| `--bold` | no | BOLD wording and taxonomy source |
| `--params_json` | no | path; rendered as "Workflow parameters" |
| `--versions_yml` | no | path; rendered as "Software versions" |
| `--report-debug` | no | filename timestamp → `DEBUG` |
| `--database-name`, `--facility-name`, `--analyst-name` | no | header fields (facility also vault-resolved, CFG-036) |
| `--flag-details-csv` | no | override `config/flags.csv` |
| `--coverage-taxa` | no | database coverage mode (§1a); not with `query_dir`, `--query-fasta` or `--metadata-csv` |

**Reads** (in `query_dir` unless stated): `query_title.txt`,
`all_hits.json`, `candidates.json`, `candidates.fasta`,
`candidates_phylogeny.fasta`, `candidates_phylogeny.nwk` (**required**),
`assigned_taxonomy.csv` (required iff Flag 1A), `taxa_of_concern_detected.csv`
(optional), `aggregated_sources.json` (optional), `db_coverage.json`
(optional), `map_*.png` (optional), `candidates_identity_boxplot.png`
(optional), `*.flag`, `errors/*`; `<output_dir>/taxonomy.csv` (BLAST mode),
`<output_dir>/timestamp.txt`.

**Writes:** `<query_dir>/report_[BOLD_]<sample_id>_<timestamp>.html`
(CFG-030); `<output_dir>/report_context.json` (full render context,
debugging aid; not published by Nextflow).

## 1a. Database coverage mode

`p6_report.py --coverage-taxa <coverage.csv>` renders one report for every
taxon of a database coverage run, from `templates/coverage/` instead of
the per-query templates. It reads, for each row `i` of the coverage CSV,
the query folder `query_<i+1>_<coverage sample id>` (CFG-024, CFG-038)
under the output dir: `db_coverage.json`, `*.flag`, `map_*.png` and
`errors/*`. The rules of §4.1–4.3 (taxonomic result, PMI, TOIs) do not
apply; only database coverage is shown.

| ID | Requirement |
|---|---|
| P6-050 | The report MUST have one row per coverage CSV row, in file order. A taxon whose folder has no `db_coverage.json` (its task failed or was killed) MUST still have a row, marked as not completed, showing its error messages or, if none were recorded, a message that the task was probably stopped before finishing and should be re-run. This is the coverage-mode counterpart of CONSTITUTION rule 8: no partial result is shown, but the failure is visible. |
| P6-051 | Each completed taxon MUST get a summary Flag 5 badge (FLG-013, FLG-015) and a database coverage modal like the per-query report's PMI modal. |
| P6-052 | The report MUST be written to `<output_dir>/report_[BOLD_]coverage_<timestamp>.html` (CFG-039), titled "Database Coverage Report" (prefixed `BOLD - ` in BOLD mode), with BOLD wording applied as P6-003. |
| P6-053 | It MUST show workflow parameters, facility, analyst, start/end/wall time and flag definitions as the per-query report does; there are no software versions (no `--versions_yml` is passed, NF-PR-125). |

## 2. Output requirements

| ID | Requirement |
|---|---|
| P6-001 | The report MUST be a single self-contained HTML file: every file in `static/css` and `static/js` is inlined (sorted by name), every image in `static/img` and every map/boxplot is embedded as a base64 data URI. No network access is needed to view it. |
| P6-002 | A missing image MUST be replaced by `placeholder.png` (logged). |
| P6-003 | In BOLD mode, every whole word `identity`/`Identity` in the **rendered HTML** (including inlined JS/CSS) MUST be replaced by `similarity`/`Similarity`, and the title prefixed `BOLD - `. |
| P6-004 | The page MUST include a JavaScript "save report" function (`save-report.js`) that lets the analyst record answers to the subjective prompts and save a locked copy. A saved copy MUST keep text, checkbox and radio values and the selected option of every `<select>`; a read-only ("locked") copy MUST also disable the conclusion override form (P6-012). |

## 2a. Page structure

Derived from `templates/index.html`, `components/content-tabs.html` and
the included components. One fixed heading block, then five tabs.

### 2a.1 Heading block (`components/heading.html`, always visible)

`<h1>{{ title }}</h1>` (the BOLD-prefixed report title, P6-003), sample
ID, reference database in use (`BLAST`/`BOLD`), the DAFF logo, and a
byline linking to the `qcif/taxodactyl` GitHub repo and to an
"understanding the analysis" docs page (P6-D-007: that second link is
hard-coded to `qcif/daff-biosecurity-wf2` — this project's former name —
not the current repo).

### 2a.2 Tabs (`components/content-tabs.html`)

| # | Tab label | Component | Content |
|---|---|---|---|
| 1 | "1. Inputs" | `overview.html` | Wall-time panel (`walltime.html`); a plain-language paragraph explaining what the report is; `inputs.html` — sample metadata table, plus "Workflow parameters" and "Software versions" modals (the P6-D-001 unfiltered-params surface). |
| 2 | "2. Overview" | `results-summary.html` | Headline result alert (species/"Inconclusive", or the analyst's species/genus when overridden on tab 5, P6-012; `bs_class` colour, Flag 1 badge — with the "pending verification of reference data" caveat text when `sources_verified` is false, P6-010); a "Matching species: Strong / Moderate / Weak" badge row (`candidates.hit_counts`); three sub-tables (`conclusions/candidates-table.html`, with a Grade column in BLAST mode, P6-008; `pmi-table.html`, `toi-table.html`); subjective textarea #1. |
| 3 | "3. Candidates" | `results/1-candidate-species.html` | Flag 1 banner; the candidate-screening criteria table rendered from P6's own `config.criteria.*` (`alignment_min_nt`, `alignment_min_q_coverage`, `alignment_min_identity`, `alignment_min_identity_strict`). These are **not** guaranteed to be the thresholds P3 applied: `REPORT` forwards none of the overrides, so P6 shows defaults (P6-D-010); the candidate species table (BLAST: Species, No. hits, Grade, Query cover, Top identity, Median identity, Min identity, Coverage, Publications, P6-008; BOLD has a BOLD Record column after Min identity instead of Grade and Query cover); modals for BLAST hits (`1a-blast-hits-modal.html` — selecting a hit shows the alignment of **every** HSP, each headed `HSP i/n` with its length, identity, e-value and bitscore, highlights the row and sets its taxonomy, P6-007), BOLD hits (`1b-bold-hits-modal.html`), the distance tree (`1c-distance-tree-modal.html`), and source diversity (`3-source-diversity-modal.html`). |
| 4 | "4. Taxa of Interest" | `results/2-taxa-of-interest.html` | Per-TOI detection table (Flag 2). |
| 5 | "5. Conclusions" | `conclusions.html` | `conclusion-checklist.html` — a fixed analyst checklist of yes/no prompts (e.g. "Species ID is sufficiently genetically distinct from other candidate species", "Database coverage is sufficient to rule out other species in genus"), shown conditionally based on earlier answers; a free-text "Concluding remarks" textarea; an "Analyst notes" section that aggregates every subjective textarea from every tab into a read-only summary on tab click (`save-report.js`-adjacent inline script); `conclusion-override.html` — the "Update the conclusion" form, only when Flag 1 is B, C or D, shown after "Yes" to the positive identification check (P6-012); `taxonomy-check.html`. |

Shared, not inside any tab: `candidateTaxonomyModal` (full lineage for a
clicked candidate accession, `content-tabs.html`), `save-modal.html`,
`flags-modal.html`, `error-modal.html`, `results/toi-modals.html`.

| ID | Requirement |
|---|---|
| P6-005 | Tab 3's screening-criteria table MUST show the thresholds P3 actually applied: an operator who overrides `--min_nt`, `--min_q_coverage`, `--min_identity` or `--min_identity_strict` sees the override reflected in every report. **Currently violated (P6-D-010):** the template reads `config.criteria.*` at render time, but `REPORT` (`modules/report/main.nf`) does not forward these params and `p6_report.py` does not accept them, so P6 renders its own defaults. For example, `--min_nt 500` filters at 500 bp in P3 while the report displays 300 bp. |
| P6-006 | The analyst checklist (`conclusion-checklist.html`) is **not** read back into any flag or stored output — it only toggles which follow-up questions are shown and feeds the "Analyst notes" summary via `save-report.js`; it has no effect on `candidates.json`, flags, or any other machine-readable file. The same holds for the conclusion override (P6-012): it changes only the page in the browser and saved copies of it. |
| P6-007 | Selecting a row in the BLAST hits modal MUST show that hit's alignment, highlight the row and set all eight taxonomy ranks. A rank with no value, or a hit whose `hits_taxonomy` entry is `None`, shows `No data`. Taxonomy from a previously selected hit MUST NOT remain on screen. |
| P6-008 | In BLAST mode only, the candidate species table MUST show Grade and Query cover, and the Overview candidates table MUST show Grade, all taken from the species' representative hit (CAN-001). **Grade** is `grade` (P1-018) to 1 dp with `%`, on a badge coloured from green (100) to red (75 and below) on a scale logarithmic in the distance below 100: `t = 1 − ln(1 + d/5) / ln(1 + 25/5)`, `d = 100 − grade` clamped to 0..25, background `hsl(120·t, 75%, 80%)`. **Query cover** reads `<alignment_length>/<query_length>` with the percentage (1 dp) as a tooltip; its badge is `success` at ≥ 90%, `warning` at ≥ 75%, else `danger`. The constants are in `src/report/filters/score_badges.py`. The Grade column's info badge MUST take its weights and length from the P1-018 constants. |

## 3. Render context (data contract)

| Key | Source / rule |
|---|---|
| `title`, `html_title` | `report.title` (`BOLD - ` prefix in BOLD mode) |
| `facility`, `analyst_name` | `inputs.facility_name`, `inputs.analyst_name` (default `Not provided`) |
| `start_time` | `timestamp.txt` as `YYYY-MM-DD HH:MM:SS`, or `Unknown` |
| `end_time`, `wall_time` | time of rendering; wall time = now − start (per query, so it differs between reports of one run) |
| `metadata` | `sample_id` + every metadata column except `sequence` (CFG-026) |
| `locus_provided` | CFG-027 (`NA` ⇒ false; BOLD ⇒ true) |
| `input_fasta` | the query record as FASTA |
| `hits` | all hits from `all_hits.json` (up to 500 with printable alignments) |
| `query_length` | `query_length` from `all_hits.json` (nt) |
| `grade_full_length_nt`, `grade_coverage_weight_pct`, `grade_length_weight_pct` | the P1-018 constants, weights as whole percentages, for the Grade info badge |
| `hits_taxonomy` | BLAST: `taxonomy.csv` row per hit accession (or `None`); BOLD: hit `taxonomy` fields |
| `candidates` | `candidates.json` + `fasta` (`{id: FASTA}` from `candidates.fasta`) + `strict` (= Flag 1 not `D`/`E`) |
| `candidates_boxplot_src` | data URI or `None` |
| `toi_rows`, `tois_detected` | rows of the TOI CSV; `{toi: detected?}` |
| `aggregated_sources` | P4 JSON or `{}` |
| `db_coverage` | `{full, summary, ncbi_urls}`: P5 JSON with `map_exists`/`map_src_base64` added per target; `summary` = per target `{target count, related fraction, country fraction}` where fraction = share of species with count > 0, 2 dp, `None` if not a dict, `0.0` if empty |
| `tree_nwk_str` | contents of `candidates_phylogeny.nwk` (**read unconditionally**) |
| `tree_accessions` | ids in `candidates_phylogeny.fasta`, ordered as in `hits`, mapped to species (`Unknown` if no taxonomy) |
| `flag_definitions` | `flags.csv` (CFG-032) |
| `conclusions` | §4 |
| `error_log` | all error files in `<query_dir>/errors` (`ErrorLog`) |
| `workflow_params` | the params JSON **unfiltered** (P6-D-001) |
| `workflow_versions` | versions YAML flattened to `{tool: version}` (duplicate tool names: last wins) |
| `config` | the whole `Config` object (templates read `config.criteria.*`, `config.database_name`, `config.blast_max_target_seqs`, `config.gbif_max_occurrence_records`) |

## 4. Conclusion rules

Flags are read with `Flag.read` (merging all `*.flag` files; summary Flag 5
per target computed as in [p5-db-coverage.md §5.4](p5-db-coverage.md);
Flag 4 set to `None` if no `4.flag` exists).

### 4.1 Taxonomic result

| ID | Requirement |
|---|---|
| P6-010 | Flag 1 = `A`: result `confirmed = true`, `species` = first row of `assigned_taxonomy.csv`; `sources_verified` = every Flag 4 entry has level 1 (`4A`); colour `success`/level 1 if verified, else `warning`/level 2. **A single-species match with weak publication support is therefore never shown as a clean positive.** |
| P6-011 | Flag 1 ≠ `A`: `confirmed = false`, colour and level of Flag 1. This is the server-rendered default; P6-012 lets the analyst replace the headline in the browser. |
| P6-012 | When Flag 1 is `B`, `C` or `D` and `candidates.species` is non-empty, the Conclusions tab MUST offer an analyst override of the Overview headline (`conclusion-override.html`, placed before `taxonomy-check.html`). The form is hidden until the analyst answers "Yes" to the checklist item "A positive species identification has been made" (`conclusion_chk_1`); answering "No" hides it and resets it to keep. Choices: keep the automated conclusion (default), a conclusive species from `candidates.species` (headline shows the species in `<em>`, `success`, level 1) or a conclusive genus from those candidates' genera (`candidate_genera`: the hit's taxonomic genus, else the first word of the species name; distinct, in first-appearance order; headline shows the genus, `warning`, level 2). Each choice's `<select>` is shown below the radio buttons only while that choice is selected. Flag 1's badge, Outcome and Reasoning are unchanged; a note "Analyst conclusion: Conclusion updated by the analyst: <name> (species\|genus), based on the reported evidence." is added below them. Choosing keep restores the server-rendered headline from `#automatedConclusionTemplate`, also in a saved copy. With keep selected, the Overview tab's text is identical to a report without the form. The override is browser-only and is kept by `save-report.js` (P6-004). Not rendered for Flag 1A or 1E, or in the database coverage report. |

### 4.2 Preliminary ID

| ID | Requirement |
|---|---|
| P6-020 | Flag 1 ≠ `A` ⇒ "Inconclusive taxonomic identity (Flag 1<X>)", grey, not confirmed. |
| P6-021 | Flag 1 = `A` ⇒ `7A` confirmed (green) or not confirmed (red), with the `flags.csv` explanation. |

### 4.3 Taxa of interest

| ID | Requirement |
|---|---|
| P6-030 | No TOI CSV ⇒ no TOI result. Otherwise `detected` = rows with a non-empty `Match rank`; `ruled_out` = Flag 2 is `B`; colour green if any detected, else red. |

### 4.4 Other

| ID | Requirement |
|---|---|
| P6-040 | `conclusions.hits.lowest_identity` = minimum hit identity, or `None` without hits. |
| P6-041 | Flag texts shown for a query without a locus MUST have locus phrases (" given locus for this", " at the given locus", " for this locus") removed. |
| P6-042 | Error files MUST be rendered at their report location, filtered by location code and `context.target` (see `modules/errors.md`). |

## 5. Failure behaviour

Uncaught exceptions fail `REPORT` for the query (no HTML). Known causes:
missing tree file, missing `assigned_taxonomy.csv` with Flag 1A, missing
`1.flag`/`7.flag`, malformed JSON inputs.

## 6. Defects

| ID | Severity | Defect |
|---|---|---|
| P6-D-001 | High (security) | **The NCBI API key is written into every report.** The "Workflow parameters" modal renders the whole params JSON unfiltered, and the README instructs users to pass `--ncbi_api_key` (and `--ncbi_user_email`) on the command line. The same data is in `pipeline_info/params_*.json`. |
| P6-D-002 | Medium (security) | Jinja2 `Environment` is created without autoescaping and templates do not escape values: metadata cells (arbitrary user columns), GenBank titles and error messages (`\| safe`) are injected as raw HTML/JS into a file meant to be shared. |
| P6-D-003 | Medium (security) | `report_context.json` serialises the full `Config`, including `ncbi_api_key`, `redis_password` and `cache_azure_connection_string`, into the task work directory (on Azure: blob storage). |
| P6-D-004 | Medium | BOLD mode rewrites `identity` → `similarity` across all inlined JS/CSS, which can rename identifiers in vendored libraries (e.g. Plotly). |
| P6-D-005 | Low | Wall time is computed per query at render time; reports from the same run show different end/wall times. |
| P6-D-006 | Low | `print()` used alongside logging for the context path. |
| P6-D-007 | Low | The heading's "documented here" link is hard-coded to `qcif/daff-biosecurity-wf2` — the project's former name — not the current `qcif/taxodactyl` repo. |
| P6-D-008 | Low | Tab labels and component filenames disagree: tab "1. Inputs" renders `overview.html`; tab "2. Overview" renders `results-summary.html`. Cosmetic (a future editor renaming one without the other risks confusion, not breakage). |
| P6-D-009 | Medium **(vs Design Proposal)** | The Design Proposal's "Conclusion A – Positive taxonomic identification" (§3.8) requires **both** Flag 1a (single species, ≥98.5% identity) **and** Flag 4a (≥5 independent sources) before a positive ID is reported. P6-010 sets `confirmed = true` from Flag 1 = `A` alone; `sources_verified` (whether Flag 4 is `A` for every entry) only changes the result's colour/level (`success` vs `warning`), it never flips `confirmed`. A single-species match backed by only 1–5 sources is therefore still rendered as a confirmed identification — just with a warning colour rather than a `confirmed = false` "inconclusive" state. [decisions.md `D-18`](../decisions.md) is open on whether `confirmed` should require source verification. |
| P6-D-010 | Medium | Screening thresholds shown in Tab 3 can differ from those applied. `EXTRACT_CANDIDATES` passes `--min_nt`, `--min_q_coverage`, `--min_identity` and `--min_identity_strict` to P3, but `REPORT` does not forward them (`p6_report.py` has no such arguments and the `MIN_*` env vars are not exported), so the report displays defaults while P3 filtered with the overrides (P6-005). |

## 7. Test mapping

Per-query report: no Python unit tests for `src/report`.
`test/selenium/test_reports.py` checks rendered reports in a browser (see
`../tests.md`). nf-test asserts the number of HTML files produced.

Database coverage report: `tests/test_report_coverage.py` (one row per
taxon in order, badges, incomplete-taxon row, per-row locus and country,
modals; P6-050..053) and `tests/test_coverage_failure.py` (P6-050).
`test/coverage` asserts that exactly one report is produced. No Selenium
fixture covers it.

## 8. Open questions

1. Which params may appear in the report? (Proposal: an allow-list, never
   anything matching `*key*`, `*password*`, `*secret*`, `*email*`.)
2. Settled, not open: no report for a query whose analysis didn't
   complete is deliberate ([CONSTITUTION.md](../../CONSTITUTION.md) rule
   8), not something to replace with an "analysis incomplete" state. What
   remains open is discoverability — [decisions.md `D-02`](../decisions.md)
   — not whether a partial report should exist.

---

## Provenance

**Initially derived from:** `p6_report.py` (93), `src/report/report.py` (476), `src/report/outcomes.py`, `src/report/filters/css_hash.py`, `src/utils/flags.py` (`Flag.read`), `src/report/templates/**` (1,552 lines of Jinja2), `src/report/static/**`. §1a added from `ef96c8f` (#323, `render_coverage`, `templates/coverage/`). See [README.md Version](../README.md#version) for the exact commit.

This spec describes the intended behaviour. If the agent identifies a
suspected error, ambiguity, or inconsistency in the spec, including a conflict
with existing code, it must explain the concern to the user and agree on a
resolution before changing the affected code or spec.
