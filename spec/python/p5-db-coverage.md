# Spec: P5 database coverage (`scripts/p5_db_coverage.py`, `src/coverage/`, `src/gbif/`)

**Called by:** Nextflow `EVALUATE_DATABASE_COVERAGE`, once per query
(always; not gated by candidate count at Nextflow level).
**Depends on:** [modules/config.md](modules/config.md), `modules/throttle.md`,
`modules/cache.md`, `modules/errors.md`, [p2-extract-taxonomy.md §3.2](p2-extract-taxonomy.md),
[p4-source-diversity.md §7](p4-source-diversity.md), [p1-bold-search.md §5](p1-bold-search.md).

> **GBIF taxonomy is the Catalogue of Life backbone.** Since PR `#313`
> (`2decc0c`, 2026-10-06) every GBIF species and occurrence query is
> scoped to the COL eXtended Release checklist
> (`COL_CHECKLIST_KEY = 7ddf754f-d193-4cc9-b351-99906754a03b`,
> `src/gbif/api.py`) rather than GBIF's legacy backbone. COL records carry
> two IDs: the v1 integer **usage key** (used by `/v1/species/*` and
> `higherTaxonKey`) and the string **COL taxonID** (used by the
> occurrence API). §4 below says which is used where. A taxon's COL taxonID
> can change between COL releases, and GBIF's species index and occurrence
> index can be built from different releases, so occurrence queries look up
> their ID separately (P5-053).

## 1. Purpose

For each **target taxon** relevant to a query, estimate how well the
reference database covers it and its close relatives at the query's
locus, so the analyst can judge whether a match (or a non-match) could be
an artefact of missing reference data. Produces Flags 5.1–5.3 and one
occurrence map per target.

## 2. Interface

| Arg | Maps to (default) |
|---|---|
| `query_dir` (positional, required) | |
| `--query-fasta`, `--metadata-csv` (both required unless `--coverage-taxa`) | config |
| `--coverage-taxa` (database coverage mode; not with the two above) | `inputs.coverage_taxa_csv` (CFG-037) |
| `--output-dir` | no (default `config.output_dir`) |
| `--temp-root`, `--temp-dir-name` | config |
| `--bold` | use BOLD record counts instead of GenBank |
| `--db-coverage-toi-limit` | `db_coverage_toi_limit` (10) |
| `--db-coverage-max-candidates` | `db_coverage_max_candidates` (3) |
| `--gbif-limit-records` | `gbif_limit_records` (500) |
| `--gbif-max-occurrence-records` | `gbif_max_occurrence_records` (5000) |
| `--gbif-accepted-status` | `gbif_accepted_status` (`ACCEPTED,DOUBTFUL`) |
| `--db-cov-target-min-a` / `-b` | `criteria.db_cov_target_min_a/b` (5 / 1) |
| `--db-cov-related-min-a` / `-b` | `criteria.db_cov_related_min_a/b` (90 / 10) |
| `--db-cov-country-missing-a` | `criteria.db_cov_country_missing_a` (1) — **unused** (P5-D-003) |

**Reads:** `<query_dir>/candidates.json`; metadata (PMI, TOIs, country,
classification, locus) via config.
**Writes** (in `query_dir`): `db_coverage.json` (§6), `5.1.flag`,
`5.2.flag`, `5.3.flag` (§5), `map_<target>.png` per target (§4.6),
`errors/*` (§7).
**External services:** GBIF species + occurrence APIs against the COL
checklist — `/v1/species/suggest` called directly (`src/gbif/api.py`,
because `pygbif.species.name_suggest` drops `datasetKey`) and
`/v2/species/match` (also direct; P5-053), everything else
through `pygbif` — plus NCBI Entrez esearch, BOLD stats API (BOLD mode),
`taxonkit name2taxid`.
**Exit:** 0 even when some targets failed; a summary line is written to
stderr when any lower-rank target has a missing result.

### 2.1 Database coverage mode

| ID | Requirement |
|---|---|
| P5-080 | Exactly one of `--coverage-taxa`, or both `--metadata-csv` and `--query-fasta`, MUST be given; any other combination is an argparse error. |
| P5-081 | In database coverage mode the only target is the PMI, which is the row's taxon (CFG-037): there are no candidates (no `candidates.json` is read) and no TOIs. Locus, country and classification come from the same row. |
| P5-082 | In database coverage mode an exception escaping `assess_coverage` MUST NOT fail the task: `failed_coverage` writes a `DB_COVERAGE` error naming the taxon and the exception (`context.target` = taxon), sets 5.1–5.3 to `ERR` for the PMI and writes a `db_coverage.json` whose PMI entry has `target`, `related` and `country` all `null`; the stderr summary line is written. In sequence mode such an exception still fails the task. |
| P5-083 | `ncbi_urls.<target>.blast` MUST be `null` in database coverage mode: there is no query sequence to build a BLAST link from. |

## 3. Targets

| ID | Requirement |
|---|---|
| P5-001 | Candidates = `candidates.json.species[*].species`; if more than `db_coverage_max_candidates`, **no** candidate is assessed. |
| P5-002 | PMI = metadata `preliminary_id`; always a target. |
| P5-003 | TOIs = metadata `taxa_of_interest`; only the first `db_coverage_toi_limit` are assessed, and a `DB_COVERAGE` error message is written (P5-D-008: it lists no excluded names). |
| P5-004 | A taxon appearing in more than one role (e.g. PMI equals a candidate) is assessed once and reported under each role. |

## 4. Algorithm

### 4.1 GBIF record per target (`RelatedTaxaGBIF`)

| ID | Requirement |
|---|---|
| P5-010 | Query `/v1/species/suggest` (`q=<target>`, limit 20, `datasetKey=<COL>`). Kingdom-level target names never reach this call: P5-015 stops them first. Within `RelatedTaxaGBIF` itself, if the lower-cased name is in `KINGDOM_TAXA` (e.g. `animals`, `metazoa`, `fungus`, `viral`), replace `q` with the canonical root name and add `rank` — `Kingdom` for animals/plants/fungi/protists/chromista, `Domain` for bacteria/archaea, `Unranked` for viruses (COL's ranks for those roots). If the query has a classification, also pass `higherTaxonKey` = the usage key resolved at runtime from `HIGHER_CLASSIFICATIONS[c].gbif_col`, a COL taxonID (`api.get_usage_key`, cached). Classification filtering is therefore done by GBIF, server-side. |
| P5-011 | Take the **first** suggestion that has status in `gbif_accepted_status`, is not extinct (`extinct`, falling back to `isExtinct`), and has a rank in {species, genus, family, order, class, phylum, kingdom, domain, unranked}. A `SYNONYM` suggestion is replaced by its accepted record (`name_usage` on `acceptedKey` if present, else the first of `speciesKey…kingdomKey`) and `from_synonym` is set. **Same-name tie-break:** if other accepted, non-synonym suggestions in the same response share the first accepted record's canonical name (case-insensitive) and rank, and have a **different key** from the first accepted record and from each other, each tied record is enriched from a cached `name_usage` lookup (`authorship`, `publishedIn`, `numDescendants`, `taxonID`; suggest returns none of these) and one is chosen, in order of preference: most descendants (`numDescendants`, missing = 0; e.g. COL's stray *Vitivirus* 338017727 with 1 descendant loses to 338017750 with 22, task 11_inexact_col_match_genus); no "nominotypical" marker in `scientificName`/`authorship`; authorship ending in a 4-digit year (authorship falls back to `scientificName` minus the canonical name); non-empty `publishedIn`; suggest order. `from_synonym` reflects the chosen record, the choice is stored in `tie_break` and reported per P5-013 (task 08_col_duplicate_name_tiebreak, #351). A later suggestion with a key already seen is not a tie: e.g. a leading synonym *Bruchophagus (Bruchophagus) abnormis* 296496792 resolves to 296496790, and the accepted suggestion 296496790 that follows it is skipped (task 18_tie_break_duplicate_key, #389). Synonyms after the first accepted record are not resolved, so a response without ties makes the same requests as before. Suggest results carry no COL taxonID, so an accepted record without one gets an extra cached `name_usage` lookup to fill it (`api.get_col_taxon_id`). |
| P5-012 | No qualifying suggestion ⇒ `GBIFRecordNotFound` ("*<target>* is not in the Catalogue of Life (COL) taxonomy used by GBIF. This is common for unclassified viruses and virus common names."). The target is not dropped: `fetch_target_taxa` resolves it through NCBI taxonomy (P5-016, P5-017) and lists it in `TargetGbifRecords.col_missing_taxa` (an `NcbiOnlyTarget`, keyed by original name). Exactly one `DB_COVERAGE_NO_GBIF_RECORD` error is written per such target: the exception message plus the outcome — 5.1 counted by NCBI taxid, with or without the GBIF-based checks — or, if no taxid is found, "No NCBI taxid was found for it either, so its database coverage could not be evaluated." Root names (P5-015) are stopped before this lookup (task 09_targets_missing_from_col, #353). |
| P5-016 | **Not-in-COL target, NCBI path.** Its taxid comes from `taxonkit name2taxid` filtered by the query's classification, and its rank and genus from `taxonkit lineage` (`extract.lineages`): rank = `RANK.from_string(<lowest NCBI rank>)`, else `NONE` (e.g. "no rank", "strain"); genus = the lineage's `genus` name. The resolved taxid, NCBI name, rank and genus are logged at INFO. With a taxid: flag 5.1 is graded from `get_target_coverage(taxid, …)` with the normal thresholds, and `ncbi_urls` gets BLAST and taxonomy links from the taxid and the original name. NCBI rank family or higher ⇒ handled like a higher target (P5-014): count only, all three flags `NA`. BOLD mode with an NCBI rank that `fetch_bold_records_count` cannot count (`COUNT_RANKS`: species, genus, family, order) ⇒ no BOLD request, `target = null` (5.1 `ERR`) and a `DB_COVERAGE` error saying why. Without a taxid: no Entrez, BOLD or lineage request is made, `{target, related, country} = null`, all three flags `ERR`, and a `DB_COVERAGE_TAXONKIT_ERROR` error is written. |
| P5-017 | **Genus fallback.** A not-in-COL target with a taxid, at genus rank or lower or unranked, looks up a genus in COL (`RelatedTaxaGBIF(<genus>, classification=…)`): its NCBI genus or, if NCBI gives none, the genus of its closest COL match (P5-018). Same-name COL genera are resolved by P5-011, so the one with the most descendants is used. The COL record is accepted only if its rank is genus **and** its canonical name equals the looked-up genus (case-insensitive), so a prefix match on another taxon (P5-D-010) is rejected. Accepted ⇒ 5.2 from that genus record's relatives (§4.4) and 5.3 from its `for_country` (§4.5), exactly as for a lower target; results are keyed by the original target name; `genus` in `db_coverage.json` is the COL genus name; one informational `DB_COVERAGE` error: "*<target>* is not in COL; related-species checks use its NCBI genus *<genus>* (COL key *<key>*)." or, for a closest-match genus, "*<target>* is not in COL and NCBI gives it no genus; related-species checks use the genus *<genus>* (COL key *<key>*) of its closest COL match, *<name>*." A tie-break on the genus record is reported as in P5-013. Not accepted (no genus from either source, genus not in COL, or a COL record that is not the same genus) ⇒ `related` and `country` stay `null` (5.2/5.3 `ERR`, without the P5-041 "No related species found" error) and one `DB_COVERAGE` error starting "Related-species checks (flags 5.2 and 5.3) could not be run for *<target>*: " gives the reason. |
| P5-013 | Informational errors (location `DB_COVERAGE`) MUST be written when the target is a synonym, or when the accepted canonical name differs from the input (case-insensitive) and NCBI has no exact name for the input (see P5-018) — the analysis then proceeds on the GBIF name. One is also written when the same-name tie-break (P5-011) chose between records, naming the chosen and rejected keys and names, with descendant counts when known, e.g. "GBIF returned 2 accepted records named 'Drosophila' (genus). Using key 298353264 'Drosophila Fallén, 1823' (2427 descendants); ignoring 314480147 'Drosophila Fallen-Nominotypical' (0 descendants)." The chosen key never appears among the ignored keys. Root targets (P5-015) write no tie-break error. |
| P5-018 | **Near-miss COL match.** If the accepted record is not a synonym and its canonical name differs from the input (case-insensitive), and the record is not at a root rank, `taxonkit name2taxid` is run on the input name (with the query's classification). If NCBI has it, the target is treated as not in COL (P5-012, P5-016) with that taxid, and the closest COL name and its genus are kept (`NcbiOnlyTarget.closest_col_name`/`closest_col_genus`). Its `DB_COVERAGE_NO_GBIF_RECORD` message starts "*<target>* is not in the Catalogue of Life (COL) taxonomy used by GBIF; its closest COL name, *<name>*, is a different taxon. NCBI has this exact name, so it is used instead." No P5-013 name-mismatch error is written for it. Example: 'Grapevine virus' is suggested as 'Grapevine virus A' but is NCBI taxid 2934366 (task 11_inexact_col_match_genus). |
| P5-014 | Rank species or genus ⇒ **lower** target (all three analyses). Family to phylum ⇒ **higher** target: only the record count is fetched and all three flags are `NA`. |
| P5-015 | A **root** target is one whose stripped, lower-cased name is in `KINGDOM_TAXA` (`is_root_taxon`), or whose GBIF record has rank kingdom, domain or unranked (`ROOT_RANKS`). It is too broad to assess: it makes no further GBIF, taxonkit, Entrez/BOLD or occurrence requests (a name in `KINGDOM_TAXA` makes none at all), writes no error and no map, gets all three flags `NA`, and its `db_coverage.json` entry is `{target, related, country} = null` plus a `not_assessed` message: "Database coverage is not assessed for taxa at kingdom or domain rank (*<target>*), because they are too broad for this analysis to be meaningful." The report's coverage modal shows that message instead of the generic "no information" text. `fetch_target_taxa` lists these targets in `TargetGbifRecords.root_taxa`, by original name. Notes: `KINGDOM_TAXA` maps "chlorophyta" (a phylum) to Plantae, so a Chlorophyta target is root, not higher; and treating `UNRANKED` as root assumes COL's only accepted unranked taxa are roots such as Viruses (the resolved key and name are logged at INFO). |

### 4.2 Taxids

| ID | Requirement |
|---|---|
| P5-020 | Resolve canonical names of all targets with `taxonkit name2taxid`, filtered by the query's classification and ranked by score (P2-021..026). |
| P5-021 | A name returned without taxid MUST produce error `DB_COVERAGE_TAXONKIT_ERROR` ("coverage … assumed to be zero"). The target is still processed with `taxid = None` (P5-D-002). |

### 4.3 Target record count (Flag 5.1 input)

| ID | Requirement |
|---|---|
| P5-030 | GenBank mode: `esearch nuccore` term `txid<taxid>[Organism])` + ` AND (<locus query>)` when the locus is not `NA`; value = `Count`. Locus query per CFG-042. |
| P5-031 | BOLD mode: `fetch_bold_records_count(canonical_name, rank)` (P1B-030..032). |
| P5-032 | Locus `NA` ⇒ no locus restriction: the count is **all** nucleotide records for the taxon. The summary flag compensates (§5.4). |

### 4.4 Related-species coverage (Flag 5.2 input), lower targets only

| ID | Requirement |
|---|---|
| P5-040 | Relatives = GBIF `species/search` (`name_lookup`, `rank=species`, `higherTaxonKey=<genus usage key>`, `datasetKey=<COL>`), paged by `gbif_limit_records` until `endOfRecords`, keeping records that pass P5-011's acceptance rules and have a name. Early exit if, after 6 pages, a page starts with the same name as the previous page. |
| P5-041 | Species set = distinct canonical names of relatives. Empty ⇒ `{}` (Flag 5.2 `ERR`, error "No related species found"). |
| P5-042 | GenBank mode: taxids via `taxonkit name2taxid` **without** classification filter; one esearch count per taxid (5 threads); species without taxid ⇒ 0; a species whose count request fails ⇒ error `DB_COVERAGE_RELATED` and count **0** (P5-D-005). Result: `{species: count}`. |
| P5-043 | BOLD mode: `fetch_bold_records_count(species, rank=<target rank>)` per species; failures ⇒ `None`. |

### 4.5 In-country related coverage (Flag 5.3 input)

| ID | Requirement |
|---|---|
| P5-050 | If the query has no `country`, the value is the string `"NA"`. |
| P5-051 | Otherwise query GBIF occurrences (`genusKey=<genus occurrence ID>` from P5-053, `checklistKey=<COL>`, `country=<alpha-2>`, `facet=speciesKey`, `facetLimit=gbif_limit_records`, `limit=1`), paging until the facet list is shorter than `gbif_limit_records` (P5-D-004). In-country species = relatives whose COL `taxonID` is among the facet names (compared as strings). |
| P5-052 | Value = `{species: count from §4.4 (0 if absent)}` for in-country species; `{}` if the genus has occurrence records somewhere in the world but none with a species in this country (P5-054). No extra database requests. |
| P5-053 | **Occurrence ID.** The COL taxonID used in an occurrence query MUST come from GBIF's `/v2/species/match` (`api.match_occurrence_taxon_id`, cached), which uses the same COL release as the occurrence index: `checklistKey=<COL>`, `scientificName`, `taxonRank`, plus the record's `kingdom`, `phylum` and `family` when present, to tell homonyms apart. `usage.key` is accepted only if `diagnostics.matchType` is `EXACT` and `usage` has the same rank and canonical name (both case-insensitive). Otherwise the v1 `taxonID` is used and a warning is logged. Used for the genus (P5-051, `occurrence_genus_id`) and the mapped target (P5-061, `occurrence_taxon_id`). Example: genus *Pseudococcus* is `6ZP5` in the species index but `SCPSQ` in the occurrence index; a search with `6ZP5` finds nothing (task 17_gbif_occurrence_taxon_ids, #388). |
| P5-054 | **Unmatched occurrence records are not absence.** `for_country` MUST raise `OccurrenceTaxonNotFound` when (a) the country query returns no species facets and one more cached request (`genusKey`, `checklistKey`, `limit=0`, no country) counts 0 records worldwide, or (b) it returns species facets but none matches a relative's COL `taxonID`. The value is then `null` (5.3 `ERR`), and exactly one `DB_COVERAGE_RELATED_COUNTRY` error is written with the exception message: "Country coverage could not be assessed for genus '*<genus>*': *<reason>* (COL ID '*<id>*'). This is a problem with the GBIF lookup, not evidence that no species of this genus occur in *<country>*." When only some facets match, the matched relatives are used and the unmatched IDs are logged as a warning. |

### 4.6 Occurrence maps

| ID | Requirement |
|---|---|
| P5-060 | For every target with a GBIF record, except root targets (P5-015), and every not-in-COL target with an NCBI taxid (P5-016), write `map_<path_safe(original target)>.png`. |
| P5-061 | Lower targets: fetch GBIF occurrences (`taxonKey=<target occurrence ID>` from P5-053, `checklistKey=<COL>`) page by page until `endOfRecords` or `gbif_max_occurrence_records`; plot a log-scaled hexbin of coordinates on a Natural Earth 110m base map (bundled zip), 16×12 in at 300 dpi, with `n=<count> occurrences`, or a "No occurrence records" message. |
| P5-062 | Higher or unknown-rank targets: placeholder map with "Occurrence maps are only generated for taxa at rank genus or species". Not-in-COL targets (P5-016) have no COL taxon ID to map: placeholder map with "Occurrence maps are unavailable for taxa not in the Catalogue of Life." |
| P5-063 | Map errors MUST be written as `DB_COVERAGE` errors and not stop the analysis. |

### 4.7 Concurrency

Target/related tasks run in a 5-thread pool; every outbound call uses the
shared throttle and cache (`with_cache=True`). A task exception is written
as a `DB_COVERAGE` error and its result becomes `null`; an exception of
type `urllib.error.URLError` instead raises `APIError`, **failing P5 for
the query** (and removing its report — deliberate per `CONSTITUTION.md`
rule 8, but see `OUT-D-002` on discoverability).

## 5. Flags

Written per `(target, target_type)` with `target_type ∈ {candidate, toi, pmi}`
and the **original** (user-supplied) target name.

### 5.1 Flag 5.1 — target coverage

| Condition | Value |
|---|---|
| higher or root target (including a not-in-COL target with NCBI rank family or higher, P5-016) | `NA` |
| count `null` | `ERR` |
| count > `db_cov_target_min_a` (5) | `A` |
| count > `db_cov_target_min_b` (1) | `B` |
| otherwise | `C` |

`flags.csv`: A ">5 entries", B "≤5 entries", **C "not present (0 entries)"**.
With the defaults a count of exactly 1 is graded `C` (P5-D-001).

### 5.2 Flag 5.2 — related species

| Condition | Value |
|---|---|
| higher or root target | `NA` |
| `null` | `ERR` |
| `{}` (no relatives) | `ERR` + error |
| % of relatives with count > 0: > `db_cov_related_min_a` (90) | `A` |
| > `db_cov_related_min_b` (10) | `B` |
| otherwise | `C` |

### 5.3 Flag 5.3 — related species in country

| Condition | Value |
|---|---|
| higher or root target, or no country (`"NA"`) | `NA` |
| `null` (including occurrence records that could not be matched to the genus, P5-054) | `ERR` |
| `{}` (the genus has occurrence records, but none in this country) | `C` (level 0 in `flags.csv`: "unlikely to be another species in this genus") |
| every in-country species has count > 0 | `A` |
| otherwise | `B` |

| ID | Requirement |
|---|---|
| P5-070 | Any exception while setting flags MUST raise `RuntimeError` (P5 fails for this query). |

### 5.4 Summary Flag 5 (computed at read time, `Flag.read`)

Not written by P5. For each target, when a report reads the flags: take the
5.1/5.2/5.3 flag with the **highest** level, or the **lowest** if any has
level 0; if that level is < 2 and the query has no locus, replace it with
`5B` ("locus was not provided"). The replacement is skipped when that flag
is `ERR`, or when all three of 5.1/5.2/5.3 are `NA` (the target was not
assessed by design: higher or root targets, P5-014/P5-015), so the summary
stays `NA`. Targets with no flags fall back to `5NA`.

## 6. `db_coverage.json`

```json
{
  "coverage": {
    "candidate": { "<original name>": {"target": <int|null>,
                                       "related": {"<species>": <int|null>} | {} | null,
                                       "country": {"<species>": <int>} | {} | "NA" | null,
                                       "genus": "<GBIF genus>",
                                       "not_assessed": "<message>"} },
    "toi": { … },
    "pmi": { "<pmi>": { … } }
  },
  "ncbi_urls": { "<original name>": {"blast": "<url>|null", "taxonomy": "<url>|null"} }
}
```

`genus` is present only for lower targets with a GBIF record, and for
not-in-COL targets whose NCBI genus was found in COL (P5-017), where it is
that COL genus. A not-in-COL target with a taxid (P5-016) has an integer
`target`, and `related`/`country` either from the genus fallback or `null`. `not_assessed` is
present only for root targets (P5-015), whose other fields are all `null`. The integration
test kit compares this file semantically across runs
(`tests/integration/kit/coverage_assert.py`).

## 7. Errors written (location codes)

`DB_COVERAGE` (general, maps, TOI truncation, name substitutions, task
failures), `DB_COVERAGE_NO_GBIF_RECORD`, `DB_COVERAGE_TAXONKIT_ERROR`,
`DB_COVERAGE_RELATED`, `DB_COVERAGE_RELATED_COUNTRY`. All carry
`context.target`. See `modules/errors.md`.

## 8. Defects

| ID | Severity | Defect |
|---|---|---|
| P5-D-001 | High | Flag 5.1 uses `count > db_cov_target_min_b`; with the default `min_b = 1` a taxon with **one** reference record is graded `C` — "not present in reference database (0 entries)". The parameter is documented as the minimum *to receive* B. Same off-by-one for A (needs 6, documented as 5). |
| P5-D-002 | High (*to confirm*) | A target with no NCBI taxid is still queried as `txidNone[Organism]) AND (...)`. If Entrez drops the unknown term, the count becomes **all records at that locus** and the target is graded `5.1A`. All such targets also share one result slot (`results[None]`). |
| P5-D-003 | Medium | `db_cov_country_missing_a` is accepted everywhere (Nextflow, CLI, config) but never used: 5.3 becomes `B` as soon as one in-country species is unrepresented. |
| P5-D-004 | Medium | In-country paging advances the *occurrence* `offset` instead of the facet offset, so the facet list never shrinks; for a genus with ≥ `gbif_limit_records` (500) species in one country (e.g. *Eucalyptus* in AU) the loop never ends until the task times out. |
| P5-D-005 | Medium | A failed per-species count in 5.2 is recorded as 0 (unrepresented), lowering the 5.2/5.3 grade instead of yielding `ERR`. |
| P5-D-008 | Low | TOI truncation message computes excluded TOIs after truncating, so it always lists none. |
| P5-D-009 | Low | Ranks such as subspecies, subgenus, tribe, subfamily are rejected (`RANK` has no entry), so such targets always hit P5-012; COL adds more such ranks, still mapped to `NONE`. |
| P5-D-014 | Low (*to confirm*) | Classification filtering now relies on `higherTaxonKey` on the suggest call (P5-010), but a `SYNONYM` suggestion is then replaced by its accepted record through a `name_usage` lookup that has no classification restriction. If the accepted name sits outside the classification, it is used anyway. The refactor's own task note (`scripts/tasks/01-gbif-api-refactor.md`, task B.3) flags this as possible "in theory" and leaves it open. |
| P5-D-010 | Low | `name_suggest` is a prefix/fuzzy suggest; the first accepted suggestion may be a different taxon. When NCBI has the exact input name, the target uses it instead (P5-018). Otherwise this is reported as an informational error (P5-013) but the analysis proceeds. |
| P5-D-011 | Low | Occurrence maps are 300 dpi 16×12 in PNGs (~4800×3600 px), embedded in the HTML report, which inflates its size. |
| P5-D-012 | Low | `assess_coverage` returns `None` when there are no targets, which `main()` cannot unpack (unreachable because the PMI is always a target). |
| P5-D-013 | Low | The "no country supplied" sentinel for `country` in `db_coverage.json` (P5-050) is the literal string `"NA"` — the same string `P0-024` resolves a user-supplied value to Namibia at the *input* layer. Checked against `P5-052`: this field's real values are always `{species: count}`/`{}`/`null`, never a bare country code or name, so there's no actual ambiguity within this file — only a cross-file vocabulary inconsistency (and a mismatch with this JSON's own `null`-for-unknown convention, `COV-004`). The version of this with real practical consequence is upstream, at input validation: `P0-D-011`. |

## 9. Test mapping

- `tests/test_gbif.py`: relatives lookup, country request, classification filter as a request-shape test (`higherTaxonKey` passed — P5-010), extinct records excluded and synonym via `acceptedKey` (P5-011), same-name/same-rank tie-break independent of suggest order, no tie-break or extra lookups without a tie or across ranks, no tie-break when a synonym and its accepted record share a key in either order, a repeated key listed once in a real tie, and each `_break_tie` signal (P5-011), country facets matched to COL taxonID as strings (P5-051), the direct suggest request (P5-010).
- `tests/integration/test_integration.py::GBIFClassificationsTest`: every `HIGHER_CLASSIFICATIONS` COL taxonID still resolves through `get_usage_key()` to the expected root (live; catches a COL release retiring an ID).
- `tests/test_gbif.py::TestIsRootTaxon`: root-name matching (P5-015).
- `tests/test_coverage_targets.py`: root targets make no lookups, write no errors or maps, get `NA` flags and the `not_assessed` message, also when GBIF resolves a name to a root rank; family targets are still higher targets; a failed lower target in the same call is still `ERR` (P5-015, P5-014, §5); a tie-break writes exactly one `DB_COVERAGE` error with the target context (P5-013).
- `tests/test_coverage_targets.py::ColMissingTargetTestCase`: a not-in-COL target is resolved by NCBI taxid, rank and genus and is absent from the COL fields; one reworded `DB_COVERAGE_NO_GBIF_RECORD` error (P5-012); without genus fallback 5.1 is graded from the count, 5.2/5.3 are `ERR` without the "No related species found" error, the NCBI taxonomy link and placeholder map are written; no taxid ⇒ no Entrez or lineage request, all `ERR`, one taxonkit error; BOLD skips an unsupported NCBI rank (P5-016); the genus fallback fills `related`, `country` and `genus` under the original name with one informational error, and a COL record that is not the same genus is rejected (P5-017).
- `tests/test_coverage_targets.py::NearMissColMatchTestCase`: a near-miss COL match with an exact NCBI name goes to `col_missing_taxa` with the taxid and closest COL name/genus, without the P5-013 warning; without an NCBI name the COL name is analysed with the warning; the closest match's genus fills `related` and `genus` with one informational error (P5-018, P5-017).
- `tests/test_gbif.py::TestBreakTie` / `TestDuplicateNameTieBreak`: most descendants wins a same-name tie ahead of the other signals; enrichment copies `numDescendants`; the tie-break message gives descendant counts (P5-011, P5-013).
- `tests/test_gbif.py::TestMatchOccurrenceTaxonId`: the v2 match request sends only the hints given; only an exact match with the same name and rank is accepted (P5-053).
- `tests/test_gbif.py::TestOccurrenceTaxonId`: the country search and the map use the v2 ID and fall back to the v1 `taxonID` (P5-053); no records worldwide, or no facet matching a relative, raises `OccurrenceTaxonNotFound`; none in the country but some elsewhere gives an empty result; a partial match keeps the matched relatives (P5-054).
- `tests/test_coverage_targets.py::OccurrenceMapTestCase`: the map is drawn with the occurrence ID (P5-061).
- `tests/test_coverage_targets.py::ColMissingTargetTestCase::test_unmatched_occurrences_make_country_err`: unmatched occurrence records give `country = null`, 5.3 `ERR` and one `DB_COVERAGE_RELATED_COUNTRY` error (P5-054).
- `tests/test_gbif.py::test_not_found_message_mentions_col`: the `GBIFRecordNotFound` wording (P5-012).
- `tests/test_flags_coverage.py`: summary Flag 5 roll-up, including all-`NA` targets staying `NA` without a locus (§5.4).
- `tests/test_coverage_failure.py`: an unexpected failure is logged with ERR outputs and shown in the report, and a task killed before any output still gets a report row (P5-082, P6-050).
- `tests/integration/test_integration_coverage.py`: database coverage mode end to end from a coverage CSV (live, manual).
- `tests/test_report_coverage.py::ReportRootTaxonTestCase`: the coverage-mode report shows the `not_assessed` message and an NA badge, without the generic error text (P5-015).
- `tests/test_genbank.py`: `fetch_gb_records` count/ids (P5-030).
- `tests/integration/` + `testkit.py`: live end-to-end comparison of `db_coverage.json` against reviewed fixtures (manual).
- **Not covered:** flag thresholds §5 (including P5-D-001), taxid-less targets, higher-rank targets, TOI limit, country paging, map drawing.

## 10. Open questions

1. Is 5.1B meant to start at 1 record (fix the comparison) or at 2 (fix
   `flags.csv` text and the parameter description)?
2. Should taxid-less targets be graded `5.1C` explicitly instead of
   querying Entrez?
3. Should `db_cov_country_missing_a` be implemented or removed?

---

## Provenance

**Initially derived from:** `p5_db_coverage.py` (153), `src/coverage/assess.py` (429), `targets.py` (215), `threads.py` (186), `fetch.py` (169), `src/gbif/relatives.py` (378), `src/gbif/maps.py` (139), `src/entrez/genbank.py` (`fetch_gb_records`), `src/bold/stats.py`, `src/taxonomy/extract.py` (`taxids`), `src/utils/flags.py`. Brought forward to `2e024f6` from the diffs of `2decc0c` (`src/gbif/api.py` new; `relatives.py`, `maps.py`, `taxonomy.py`, `coverage/assess.py`, `config.py`; `tests/test_gbif.py`; `scripts/tasks/01-gbif-api-refactor.md`) and `cd6e10d`. §2.1 added from `ef96c8f` (#323, database coverage mode). See [README.md Version](../README.md#version) for the exact commit.

This spec describes the intended behaviour. If the agent identifies a
suspected error, ambiguity, or inconsistency in the spec, including a conflict
with existing code, it must explain the concern to the user and agree on a
resolution before changing the affected code or spec.
