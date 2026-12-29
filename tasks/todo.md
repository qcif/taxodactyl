# To-do items

Out-of-scope spin-offs found while planning or implementing a task, recorded
so a relevant or dedicated task can pick them up later. This is not a list of
planned tasks: planned briefs are tracked by their own `tasks/<NN>_*.md`
files. Remove an item once a task brief takes it on or it's done. The aim is
an empty list.

One bullet per item: what needs doing and why, its origin
(`task NN_short_name`, issue) and the date.

- Remove the now-unreachable `KINGDOM_TAXA` query rewrite in
  `RelatedTaxaGBIF._get_taxon_record` (`scripts/src/gbif/relatives.py`),
  and its description in P5-010: root names are stopped before any lookup
  (P5-015), so the rewrite no longer affects any target. `KINGDOM_TAXA`'s
  keys are still used by `is_root_taxon`; its `rank`/`canonical_name`
  values would become unused. Origin: task 07_kingdom_targets_not_assessed,
  #354, 2026-11-18.
- Pass rank `species` (not the target's rank) when counting each related
  species in BOLD mode (`get_related_coverage` →
  `_fetch_bold_records_for_species`, P5-043). For a genus-rank target, or a
  not-in-COL target using the NCBI genus fallback whose NCBI rank is genus or
  none, the per-species counts are looked up at the wrong rank (0) or
  rejected (`None`), so 5.2/5.3 are understated. Origin: task
  09_targets_missing_from_col, #353, 2026-11-18.
- Directory parameters with spaces break containerised processes:
  `containerOptions` binds `${file(params.outdir)}` (9 modules, e.g.
  `modules/validate/input/main.nf:7`), `${file(params.taxdb)}` and
  `${file(params.allowed_loci_file).parent}` unquoted, so singularity sees
  a truncated path (`FATAL: could not open image .../dir/out_cov`, seen in
  task 10's smoke run with `--outdir "<scratch>/smoke dir/out_cov"`).
  `docs/params.md:64` says "no spaces" only for `allowed_loci_file`, and
  none of these has a schema pattern. Either quote the binds or add
  patterns so they fail at parameter validation. Origin: task
  10_input_filenames_with_spaces, #358, 2026-11-19.
- Resolve the genus of COL species targets by name too, using the same-name
  genus with the most descendants (P5-011), instead of the record's own
  genusKey. COL has stray duplicate genera (e.g. *Vitivirus* 338017727 holds
  only "Grapevine virus A"), so a target in one gets 1 related species.
  Left out of scope by user decision. Origin: task
  11_inexact_col_match_genus, 2026-11-19.
- Coverage maps for two targets whose names differ only in case (e.g. PMI
  `Bulimulus Sporadicus` and TOI `Bulimulus sporadicus` in 512503_1_Andrew) are
  written as `map_Bulimulus_Sporadicus.png` and `map_Bulimulus_sporadicus.png`.
  They collide on case-insensitive filesystems and in some copy/archive routes; a
  retained copy lost one. Consider case-normalising targets or map filenames in
  `config.get_map_filename_for_target`. Origin: task 12_core_nf_test_assertions,
  2026-11-23.
- Handle partial species-ID drift in country coverage (5.3): when some, but
  not all, GBIF occurrence species facets fail to match a relative's v1 COL
  `taxonID` (`RelatedTaxaGBIF.for_country`), those in-country species are
  dropped. Task 17 only logs a warning for this (it raises only when none
  match). Consider re-matching unmatched facet IDs by name via
  `/v2/species/match`, or reporting the shortfall in the report. Origin: task
  17_gbif_occurrence_taxon_ids, #388, 2026-12-10.
- Use the accepted name's ID when GBIF's v2 match returns a synonym
  (`api.match_occurrence_taxon_id`): if a name is accepted in GBIF's species
  index but a synonym in the newer COL release used by occurrence records, the
  synonym's own key is returned and the occurrence map shows too few points
  (checked live: *Felis leo* 115 records, accepted *Panthera leo* 21,146).
  Flag 5.3 is ERR rather than wrong, because a synonym genus key finds no
  records. `acceptedUsage.key` in the response has the accepted ID. Origin:
  task 17_gbif_occurrence_taxon_ids, #388, 2026-12-15.
- Guard `showCandidateTaxonomy` in
  `scripts/src/report/templates/components/content-tabs.html` against a
  null `TAXONOMY[accession]` (it reads `TAXONOMY[accession][rank]`
  unguarded, as `showBlastHit` did before #386). Unreachable today, since
  hits without taxonomy cannot become candidates (P3-D-002), but it would
  throw and not open the modal if P2-D-001/P3-D-002 are fixed. Left out of
  scope by user decision. Origin: task 20_blast_hit_missing_taxonomy,
  #386, 2026-12-16.
- Update the task path in `test/selenium/hit_selection.md` to
  `tasks/completed/16_complete_selenium_report_assertions.md` so readers
  can find the selection rationale. Align the mutation prerequisites in
  `test/selenium/README.md` with Scenario_01 and Scenario_02. These files
  are outside close-out scope (task 16_complete_selenium_report_assertions,
  #380, 2026-12-15).
- Regenerate or retire the scenario_02 and scenario_04 nf-test snapshots
  (`test/scenario_0{2,4}/taxodactyl.workflow.nf.test.snap`). They still list
  `preliminary_id_match.csv:md5,…`, which the workflow no longer writes, so
  they will fail if run. They are not run in CI; the user decides. Origin:
  task 19_remove_pmi_match_csv, #377, 2026-12-16.
- Correct `test/selenium/README.md` ("Run the comparison tests and browser
  mutation checks"): it shows `pytest test_assertions.py --dir …`, but that
  suite only tests the framework's failure semantics and never opens the
  reports, so it passes whatever `--dir` holds. Report comparisons run in
  `test_reports.py`. Origin: task 20_blast_hit_missing_taxonomy, #386,
  2026-12-16.
- Re-render `docs/allowed-loci.html` (`scripts/dev/render_docs.py`): it is
  stale against the allowed-loci config (`ß-tub` should be `β-tub`; `AChE`
  and `Acetylcholinesterase` are missing). Left out of task 21's close-out
  as unrelated. Origin: task 21_flag5_error_warning, #376, 2026-12-21.
- Order BLAST hits and pick each candidate species' representative hit by
  `grade` instead of identity alone, so hits made of short fragments stop
  crowding out longer, lower-identity matches. Keep the strong/moderate
  thresholds on identity: Grade can be up to 30% below identity, so
  thresholds on Grade would drop genuine candidates. Coordinate
  with task 04's hit selection (#160). Origin: task
  23_grade_and_coverage_columns, #346, 2026-12-21.
- Review the alignment length filter (P3-001). A hit passes when its
  merged alignment length reaches `alignment_min_nt`, even if that length
  is made of many short HSPs. Consider filtering on the longest HSP.
  Origin: task 23_grade_and_coverage_columns, #346, 2026-12-21.
- Update the Overview tab's "Preliminary ID" row
  (`scripts/src/report/templates/components/conclusions/pmi-table.html`,
  `report._get_pmi_result`, P6-020) when the analyst overrides the headline
  (P6-012). It still reads "Inconclusive taxonomic identity (Flag 1X)" next
  to a green species headline. Out of scope by user decision. Origin: task
  22_analyst_conclusion_override, #347, 2026-12-21.
- BLAST integration tests (`scripts/tests/integration/test_integration.py`)
  fail the `db_coverage.json` fixture check for cases 161, 44, 75, 80, c06,
  c09 and c10: taxa the fixtures expect to have null taxonomy (for example
  "Pteromalidae sp.") now resolve. Fails the same way on `main`. Review and
  promote with `testkit.py promote --case <N>` if this is accepted drift.
  The suite also crashes in P5 on a desktop session unless
  `MPLBACKEND=Agg` is set (Tk backend used from a worker thread). Origin:
  task 23_grade_and_coverage_columns, #346, 2026-12-21.
- The BOLD integration test (`test_integration_bold.py`, case 112) fails at
  P1: `scripts/p1_bold_search.py` reads `args.query_fasta`, which the
  harness does not pass. Origin: task 23_grade_and_coverage_columns, #346,
  2026-12-21.
- `test/selenium/expected/test/*.yaml` still assert `top_e_value` and are
  not discovered by any test. Update or delete them. Origin: task
  23_grade_and_coverage_columns, #346, 2026-12-21.
- Correct the module docstring in `test/selenium/lib/table_layout.py`: it
  says the candidate table has 10 columns in BLAST reports, but it has 9.
  The code is right, because it indexes from the end. Origin: task
  23_grade_and_coverage_columns, #346, 2026-12-30.
