# Report-value coverage inventory

Task 16 / issue #380. All rows use the historical report source recorded in
the fixture provenance. Existing assertions remain unchanged.

| Sample | Hit rows | Source groups | Coverage targets | Tree leaves |
|---|---:|---:|---:|---:|
| 512503_1_Andrew | 500 | 1 | 3 | 22 |
| barcode_57_1916-01_Grapevine_virus_E_cluster_0_RC2300 | 170 | 13 | 4 | 6 |
| barcode_59_1906-01_AB_Apple_hammerhead_viroid_cluster_0_RC3653 | 173 | 6 | 3 | 8 |
| barcode_71_RID8937-1_MOL-016_cluster_14_RC424 | 2 | 0 | 2 | 0 |
| barcode_73_rid8934-1-1_MOL-025_cluster_7_RC62 | 500 | 0 | 2 | 0 |
| barcode_83_P59_Potyviridae_cluster_0_RC205 | 500 | 11 | 3 | 12 |
| barcode84_contig1_PE250203-B_REP1_KAPA | 500 | 14 | 4 | 22 |
| barcode_86_BMP24-003_QA240001575_X_citri_cluster_0_RC199 | 244 | 14 | 5 | 20 |
| barcode_90_Bljuzgavac_Grapevine_vitivirus_cluster_4_RC263 | 101 | 4 | 3 | 5 |
| FungusB_Btub | 500 | 0 | 1 | 51 |
| MG220521_3 | 500 | 0 | 2 | 22 |
| MP23-0432_matK | 500 | 0 | 2 | 50 |
| Scenario_01 | 500 | 48 | 4 | 6 |
| Scenario_02 | 500 | 1 | 3 | 24 |
| Scenario_03 | 500 | 0 | 2 | 29 |
| Scenario_04 | 500 | 1 | 5 | 21 |
| Scenario_05 | 500 | 0 | 2 | 49 |
| SME25-218 | 500 | 41 | 4 | 27 |
| SME25-221 | 500 | 0 | 2 | 0 |
| VE24-1351_COI | 500 | 15 | 5 | 22 |

Every sample keeps its original assertions and adds missing checks in the
same sections. [consolidation.json](consolidation.json) records source hashes,
legacy preservation, independently audited values, selected counts, every
available missing-rank pattern and preserved legacy differences. The fixed
selection is in [hit_selection.json](hit_selection.json). All 20 sources were
matched by sample ID. The independent audit compared E-values numerically
where decimal and scientific notation differed; browser expectations retain
the literal displayed notation.

| Earlier aggregate | Destination and retained checks | Overlap removed |
|---|---|---|
| Input sequence/metadata | `input_sequence_modal.metadata` | Existing sample ID and sequence preview remain authoritative; no second full-sequence assertion |
| Overview | `overview_tab.summary_rows`, `target_rows`, `explanations` | Flag codes, conclusion label and the first TOI match icon; species membership/order is retained |
| Candidates | `candidate_tab.analysis_settings`, `explanations`, `plot`; `candidate_tab_table.row_order` | Legacy table cell values, threshold/count cells, and flag code |
| TOIs | `toi_table.row_order` | Existing outcome/reasoning, flag, and table cell values |
| Hits/details | `blast_modal.accessions`, `later_rows`, `selected_details` | First-row cell values and first-hit taxonomy remain in legacy fields; alignment detail is new |
| Publications | `publication_modal.subjects` and `candidates[].details`, keyed by candidate name | Existing modal title/source count; flag 4 occurs once, outside explanatory text |
| Coverage | `database_coverage.targets` and each role's `details`, keyed by target | Titles, target/related totals, flags 5.1/5.2, the maximum related-chart count and legacy country message |
| Tree | `tree_modal.tree` | Legacy title/minimum node checks remain; exact leaf mapping and explicit absence are new |

The related section retains its displayed percentage. Its chart retains full species order and all counts except the maximum
count already checked by the legacy field. Country series retain complete
species/count pairs. Section messages omit separately checked flag codes.
Membership checks retain duplicates and order; they do not replace legacy
partial cell assertions. Every preserved conflicting value is listed in
`consolidation.json`, including blanks and count differences. Existing
assertions in separate original UI sections remain separate.

Targets without modal buttons are checked in `database_coverage.targets`.
Publication modals without legacy rows get new named rows, including empty
source lists. A missing tree has an explicit `present: false` expectation.
The supplied reports do not render a separate reason for an absent tree or
boxplot, so none is invented. No no-hit sample exists in this source run.

Core retains raw-file integrity, hit fingerprints, map filenames and the
workflow rules. Browser checks do not compare file hashes or hidden values.

The historical multi-HSP hit renderer displays only the final HSP. Additional
segments are not visible in these source reports and are not assigned a
historical browser expectation. Current code renders all HSPs; that difference
will require review when a fresh run is compared.

Editable analyst fields, workflow timestamps, software-version listings, and
workflow parameter dumps are not scientific-result baselines. Parameter dumps
are also excluded because existing reports can contain secrets (P6-D-001).
No raw-file hashes, image bytes or hidden intermediate results are compared
by these Selenium fields. Source API-cache version is unknown; taxdump and
BLAST versions are recorded from the historical run’s parameter metadata.

Null taxonomy is an explicit regression contract, not an observed-value
promotion: require `No data` for unavailable ranks. The user requested keeping
this check failing on 2026-12-04. The source audit found stale displayed ranks
in `512503_1_Andrew`, `MP23-0432_matK`, `Scenario_04` and
`barcode84_contig1_PE250203-B_REP1_KAPA`. The separate rendering defect is
recorded in `tasks/todo.md`.

When a coverage section or publication modal is absent, the checks pin the
visible NA/no-data message or table cell instead of inventing a raw flag code.
For example, flag 5.3 is not displayed when no country is provided. Identical
visible messages cannot distinguish hidden internal states; the core rules
continue to validate those structures. Coverage checks read every related and
country chart, preserving each species/count pair and display order.
