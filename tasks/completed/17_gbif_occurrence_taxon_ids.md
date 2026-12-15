# Task 17 — Match GBIF occurrence records to the current COL taxon ID

**Status:** done
**Priority:** high (the report gives a misleading biosecurity conclusion)
**Issue:** [#388 — Country coverage incorrectly says no Pseudococcus species are recorded in Australia](https://github.com/qcif/taxodactyl/issues/388)
**Close-out:** after-code-review (user, 2026-12-10); applied 2026-12-15 after PR #393 was approved
**Implementation authorization:** given by the user on 2026-12-10 (`/speckit-implement 17`).
**Scope:** Python database-coverage code only: `scripts/src/gbif/api.py`,
`scripts/src/gbif/relatives.py`, `scripts/src/coverage/threads.py`,
`scripts/src/coverage/assess.py` and unit tests in `scripts/tests/`. Fixes
flag 5.3 (in-country related species) and the target occurrence map. No
Nextflow, report template, `scripts/config/flags.csv`, nf-test, Selenium or
flag-baseline changes. Spec and docs updates are listed under
`## Close-out`.
**Scope decision (user, 2026-12-10):** include the occurrence map, which has
the same cause, using one shared ID-matching helper.
**Source material:**
- Issue #388 (sample MG220521_3, PMI and TOI *Pseudococcus*, country
  Australia). Report attachments: before (2026-11-23, 5.3 B) and after
  (2026-11-27, 5.3 C).
- `spec/python/p5-db-coverage.md` §4.5 (P5-051, P5-052), §4.6 (P5-061),
  §5.3, §7, §8, §9.
- Live GBIF API investigation on 2026-12-10 (see "Root cause").
- Built with the spec fallback: there is no Spec Kit feature directory.

## Overview

**The problem.** Taxodactyl looks up a taxon in GBIF's *name* index, gets a
Catalogue of Life (COL) ID, and then uses that ID to search GBIF's
*occurrence* records. The two indexes are built from different COL releases.
For the genus *Pseudococcus* the name index still has the old ID `6ZP5`,
while the occurrence records use the new ID `SCPSQ`. Searching occurrences
with `6ZP5` finds nothing. Taxodactyl reads "nothing found" as "no
*Pseudococcus* species are recorded in Australia", sets flag 5.3 to C, hides
the country chart, and tells the user that another species in the genus is
unlikely. In fact GBIF has 1,120 Australian records covering 27 species.
The occurrence map for a genus target uses the same stale ID, so it says "No
occurrence records" too.

**The fix.**
1. Ask GBIF's v2 match API (`/v2/species/match`), which uses the same COL
   release as the occurrence records, for the current ID of the genus (for
   5.3) and of the target (for the map). Accept the answer only when it is an
   exact match with the same name and rank.
2. If no current ID can be found, or the ID finds no occurrence records
   anywhere in the world, don't treat that as absence. Flag 5.3 becomes `ERR`
   and the report shows an error that starts "Country coverage could not be
   assessed", explaining that GBIF's records could not be matched to the
   genus.

**Still open.** Manual checks 4–5 (user). Task 16 (Selenium assertions) is
recording 5.3 expectations for core samples at the same time; see `## Risks`.

## Root cause (verified 2026-12-10, live GBIF API)

COL checklist `7ddf754f-d193-4cc9-b351-99906754a03b` (`api.COL_CHECKLIST_KEY`):

| Query | Result |
|---|---|
| `/v1/species/search?q=Pseudococcus&rank=GENUS&datasetKey=<COL>` | one accepted genus, key `304123662`, `taxonID` `6ZP5`; `/v1/species/304123662` was last crawled on 2026-09-10 |
| `/v1/occurrence/search?genusKey=6ZP5&checklistKey=<COL>` | 0 records worldwide, 0 in AU |
| `/v1/occurrence/search?genusKey=SCPSQ&checklistKey=<COL>&country=AU&facet=speciesKey` | 1,120 records, 27 species facets |
| `/v1/occurrence/search?taxonKey=6ZP5` / `taxonKey=SCPSQ` (map query) | 0 / 7,669 |
| ChecklistBank latest COL XR (`3LXR`) taxon `6ZP5` / `SCPSQ` | not found / accepted genus *Pseudococcus* |
| `/v2/species/match?checklistKey=<COL>&scientificName=Pseudococcus&taxonRank=GENUS&kingdom=Animalia&family=Pseudococcidae` | `usage.key` `SCPSQ`, `matchType` `EXACT` |

All 27 Australian species facet IDs (e.g. `78DG8`, *P. longispinus*) are
present among the 191 accepted relatives' v1 `taxonID`s, so only the genus
ID has drifted in this case. Species IDs may drift in future releases too.

Homonym genera need hints: v2 match for `Drosophila` or `Planococcus` without
hints returns no usage. With `kingdom` and `family` it returns the right
genus (`BXWZ6`, `RXZ9G`). `Planococcus` with `kingdom=Bacteria` returns
`HIGHERRANK` (the domain), which must be rejected. v2 `usage` carries
`key`, `canonicalName`, `rank` and `authorship`; v1 suggest records carry
`kingdom`, `phylum`, `class`, `order`, `family` and `genus` names.

Current code path (`main`, 2026-12-10):
`RelatedTaxaGBIF.genus_taxon_id` (`scripts/src/gbif/relatives.py:414-422`)
→ `api.get_col_taxon_id(self.genus_key)` (v1 `taxonID`) → `for_country`
(`relatives.py:424-476`) queries `genusKey=<that ID>`. An empty facet list
returns `[]` → `get_related_country_coverage`
(`scripts/src/coverage/fetch.py:77-95`) returns `{}` → 5.3 `C`
(`scripts/src/coverage/assess.py:505-535`). The map calls
`draw_occurrence_map(gbif_target.record.taxon_id, path)`
(`scripts/src/coverage/assess.py:357`).

## Preconditions

- Check the current branch first (AGENTS.md). Work on a task branch
  (`task-17-gbif-occurrence-taxon-ids`) in a worktree, as
  `speckit-implement` does. Don't work on `main`.
- `source scripts/venv/bin/activate` before running Python.
- Implementation authorization recorded in this brief (given 2026-12-10).
- Read `scripts/tests/test_gbif.py` and `scripts/tests/test_coverage_targets.py`
  to see how GBIF calls are mocked (`src.utils.cache.get` patched to `None`,
  mocks given a `__name__` for `Throttle`).

## Objective

Flag 5.3 and the target occurrence map must use the occurrence index's
current COL taxon ID. When that ID cannot be found reliably, 5.3 must be
`ERR` with a "Country coverage could not be assessed" explanation. It must
never be `C` because of a lookup problem. For MG220521_3 against live GBIF,
5.3 returns to `B` for the PMI and the TOI (as in
`test/core/flags/query_016_MG220521_3_5.3.flag`), the country chart is shown,
and the *Pseudococcus* map has occurrence points.

## Implementation

### Phase 1 — Shared helper (blocks phases 2 and 3)

`scripts/src/gbif/api.py`:

1. Add constant `GBIF_MATCH_V2_URL = 'https://api.gbif.org/v2/species/match'`
   below `GBIF_SUGGEST_URL`.
2. Add `match_occurrence_taxon_id(name, rank, kingdom=None, phylum=None,
   family=None) -> str | None`. It calls `gbif_GET(GBIF_MATCH_V2_URL, args)`
   through `Throttle(ENDPOINTS.GBIF_FAST).with_retry(..., with_cache=True,
   task_description=f"GBIF v2 match: {name} ({rank})")` with
   `args = {'checklistKey': COL_CHECKLIST_KEY, 'scientificName': name,
   'taxonRank': rank.upper(), ...}`, adding `kingdom`, `phylum` and `family`
   only when they are not `None`. Return `usage['key']` only when all of these
   hold:
   - `diagnostics.matchType == 'EXACT'`
   - `usage.rank.upper() == rank.upper()`
   - `usage.canonicalName.lower() == name.lower()`

   Otherwise return `None` and log at INFO what was returned (matchType, key,
   name, rank). A request that still fails after retries raises, as other
   `with_retry` calls do.
3. Update the module docstring: the v2 match endpoint is used because
   GBIF's occurrence index can use a newer COL release than the v1 species
   index (issue #388).

`scripts/src/gbif/relatives.py`:

4. Add `class OccurrenceTaxonNotFound(Exception)` next to
   `GBIFRecordNotFound`.
5. Add module function `_match_occurrence_id(name, rank, record) -> str | None`
   that calls `api.match_occurrence_taxon_id(name, rank,
   kingdom=record.get('kingdom'), phylum=record.get('phylum'),
   family=record.get('family'))`. `record` is the target's `GBIFRecord`; for a
   genus lookup its `kingdom`/`phylum`/`family` are the genus's too.

### Phase 2 — Flag 5.3 (P1; the issue)

`scripts/src/gbif/relatives.py`, class `RelatedTaxaGBIF`:

6. Replace `genus_taxon_id` with `occurrence_genus_id` (a `cached_property`):
   - `matched = _match_occurrence_id(self.genus, 'GENUS', self.record)`. If
     `self.genus` is falsy, skip the match.
   - If `matched`: return it. If it differs from the v1 ID
     (`api.get_col_taxon_id(self.genus_key)`), log at INFO:
     `"Genus '<genus>': occurrence records use COL ID <matched>; the GBIF
     species index has <v1 id>."`
   - Else fall back to the v1 ID from `api.get_col_taxon_id(self.genus_key)`
     and log a WARNING that the v2 match failed.
   Update the docstring and remove `genus_taxon_id`. Check that nothing else
   uses it: `grep -rn genus_taxon_id scripts/` should only find tests.
7. `for_country(country_code)`: use `self.occurrence_genus_id` in the request
   and the task description. After paging:
   - **No species facets:** make one more cached request,
     `pygbif.occurrences.search(genusKey=<id>, checklistKey=<COL>, limit=0)`,
     through `Throttle(ENDPOINTS.GBIF_FAST).with_retry(with_cache=True)`.
     - If its `count` is 0, raise `OccurrenceTaxonNotFound` with the message
       in step 8: the genus has relatives, so zero occurrences worldwide
       means the records could not be matched.
     - If its `count` is > 0, return `[]` as now (a real "none in this
       country").
   - **Facets present but none matches a relative's `taxon_id`:** raise
     `OccurrenceTaxonNotFound` (species IDs have drifted).
   - **Some facets unmatched:** log a WARNING listing the unmatched facet IDs
     and keep the current result (follow-up in `tasks/todo.md`).
8. Exception message (one string, used verbatim in the report):
   `"Country coverage could not be assessed for genus '<genus>': GBIF's
   occurrence records could not be matched to this genus (COL ID '<id>').
   This is a problem with the GBIF lookup, not evidence that no species of
   this genus occur in <country_code>."` For the case where no facet
   matches, replace the reason with "none of the <n> species GBIF reports in
   <country_code> match the species list for this genus".

**Guard decision (user, 2026-12-10).** An empty country result still means
"not recorded in this country" (`{}`, 5.3 `C`) whenever the genus has
occurrence records somewhere in the world. Only the two cases in step 7 raise
`OccurrenceTaxonNotFound`: zero records worldwide, or country facets with no
matching relative. Keep both checks. They are the safety net if the v2 match
fails or falls back to a stale v1 ID.

`scripts/src/coverage/targets.py`: `NcbiOnlyTarget.for_country` delegates to
`genus_record.for_country`, so the genus fallback (P5-017) gets the fix with
no change. Confirm this; edit only if needed.

`scripts/src/coverage/threads.py` (around lines 92-112):

9. Before the generic `except Exception`, catch `OccurrenceTaxonNotFound`
   (imported from `src.gbif.relatives`). Log at WARNING and call
   `errors.write(errors.LOCATIONS.DB_COVERAGE_RELATED_COUNTRY, str(exc),
   query_dir=query_dir, context={'target': target})`, without the
   `"Exception: <type>:"` prefix and without `exc=` (this is an explained
   outcome, not a crash). Leave `country_results[gbif_taxon]` unset, so
   `country` is `null`, 5.3 is `ERR` (existing `set_country_coverage_flag`
   path, `assess.py:513-518`) and the summary flag 5 is `ERR`. Don't change
   the flag code or `scripts/config/flags.csv`. The modal already renders
   location-5.3 errors under the 5.3 banner
   (`scripts/src/report/templates/macros/db-coverage-target-modal.html:388-391`),
   and with `country` null it shows neither the chart nor the "returned no
   species" text.

### Phase 3 — Occurrence map (P2; same cause)

`scripts/src/gbif/relatives.py`, class `RelatedTaxaGBIF`:

10. Add `cached_property occurrence_taxon_id`:
    `_match_occurrence_id(self.canonical_name, self.record.rank, self.record)`.
    If that returns `None`, use `self.record.taxon_id` and log a WARNING.

`scripts/src/coverage/assess.py:357`:

11. Call `draw_occurrence_map(gbif_target.occurrence_taxon_id, path)`. The
    log line above it (`taxon key: {gbif_target.key}`) should also print the
    ID used. `draw_occurrence_map` (`scripts/src/gbif/maps.py`) is unchanged.
    `NcbiOnlyTarget` never reaches this branch (P5-062 placeholder), and
    neither do root targets.

### Phase 4 — Polish

12. Run `/home/cameron/.local/envs/claude/bin/flake8` on every changed
    Python file (or the venv's flake8). No trailing whitespace; constants at
    the top of the module.

Parallel work: once phase 1 is done, phases 2 and 3 touch different methods
and call sites and can be done in either order.

## Close-out

Applied by the `close-out` skill (spec/docs/tasks only), at the time
`speckit-implement` records:

- [x] `spec/python/p5-db-coverage.md` P5-051: genus ID for the occurrence
      query = `/v2/species/match` result (EXACT, same name and rank, hints
      `kingdom`/`phylum`/`family`), falling back to the v1 `taxonID`. Add the
      zero-worldwide and no-facet-match guards ⇒ `OccurrenceTaxonNotFound` ⇒
      `DB_COVERAGE_RELATED_COUNTRY` error, `country` `null`, 5.3 `ERR`.
      (Written as new requirements P5-053, the ID lookup, and P5-054, the
      guards; P5-051 and P5-052 refer to them.)
- [x] P5-061: map `taxonKey` = v2 match for the target, falling back to the
      record's `taxonID`.
- [x] §5.3 table: `null` from an unmatched occurrence ID ⇒ `ERR`; `{}` only
      when the genus has occurrences somewhere but none in the country.
- [ ] **Not done, by rule:** §8: add P5-D-015 for the release mismatch (GBIF v1 species index vs
      occurrence index COL releases, issue #388) marked fixed by this task,
      and add it to `spec/defects.md`. (The register lists open defects
      only, and fixed ones are deleted, not marked. P5-053 and P5-054
      describe the current behaviour instead.)
- [x] §9 test mapping: list the new tests.
- [x] `docs/src/understanding-the-analysis.md` ("Obtaining related species"):
      one sentence saying the genus is re-matched against GBIF's occurrence
      records before the country search. Re-render with
      `scripts/dev/render_docs.py` ("Render docs" in `.vscode/launch.json`).
- [x] `tasks/changelog.md`: one line, e.g. "Country coverage (flag 5.3) and
      occurrence maps no longer report a genus as absent when GBIF's name
      and occurrence indexes use different Catalogue of Life IDs; if the
      records can't be matched, the report says country coverage could not
      be assessed (task 17_gbif_occurrence_taxon_ids, #388)".
- [x] Also updated, not in the original list: `spec/reference-data.md` §2.2
      (the v2 endpoint and the release mismatch).

## Testing decision

Decided by the user on 2026-12-10 for this task's scope ("Mixed"):

| Suite | Who implements assertions | Who runs it | Who reviews drift / may change expected results |
|---|---|---|---|
| Python unit tests (`scripts/tests/test_gbif.py`, `scripts/tests/test_coverage_targets.py`, new tests listed below) | agent | agent | agent may update `test_request_country`'s request-shape expectation (contract change, see below); no other existing expectation changes without user agreement |
| flake8 | — | agent | — |
| Core nf-test (`test/core/taxodactyl.assertions.nf.test`, `test/core/expected/`) | no change | user | user only |
| API-cache fixture (`API_CACHE_VERSION` 2026-11-26, `.github/workflows/nf-test.yml:52`) | — | — | user only (refresh/pin) |
| Flag baselines (`test/core/flags/`, `test/scenario_04/flags/`) | no change | user | user only |
| Selenium (`test/selenium/expected/11_MG220521_3.yaml`, reports) | no change | user | user only |
| Python integration tests (`scripts/tests/integration/`, live APIs) | no change | user (optional) | user only |

The testing decision is separate from implementation authorization (given
2026-12-10).

## Validation

Automated (agent):

1. Unit tests, as in `.vscode/launch.json` "Unit tests":
   `source scripts/venv/bin/activate` then
   `PYTHONPATH=scripts GENBANK_CONCURRENCY_TEST=0 python -m unittest discover -s scripts/tests -p 'test*.py' -b`.
   All pass. Report any failure with its output; don't skip or weaken
   tests to get a pass.
2. flake8 clean on changed files.
3. New or changed unit tests (mock GBIF; no live calls). Expected values come
   from the agreed behaviour and the fixtures, not from running the new code:
   - `api.match_occurrence_taxon_id`: sends `checklistKey`, `scientificName`,
     `taxonRank` and only the hints that are not `None`. Returns the key for
     an `EXACT` same-name, same-rank usage (use the Pseudococcus response
     above: `SCPSQ`). Returns `None` for `HIGHERRANK`, `NONE`, a different
     rank, or a different canonical name.
   - `for_country`: the occurrence request uses the v2-matched genus ID even
     when `name_usage` returns a different `taxonID` (`6ZP5` vs `SCPSQ`).
     When v2 returns `None`, the request falls back to the v1 `taxonID`.
   - `for_country` raises `OccurrenceTaxonNotFound` when the country facets
     are empty and the worldwide count is 0. It returns `[]` when the
     facets are empty and the worldwide count is > 0. It raises when facets
     exist but none matches a relative. With a partial match it returns only
     the matched relatives (existing
     `test_for_country_matches_string_facets_to_taxon_id` keeps its
     assertion of 1 match).
   - `threads`: `OccurrenceTaxonNotFound` from `get_related_country_coverage`
     ⇒ exactly one `DB_COVERAGE_RELATED_COUNTRY` error whose message starts
     "Country coverage could not be assessed", with `context.target`, and
     the target's `country` result is `None` (5.3 `ERR` via
     `_set_flags`).
   - Map: `occurrence_taxon_id` returns the v2 key, or `record.taxon_id`
     when v2 returns `None`. `assess.py` passes it to `draw_occurrence_map`
     (patch `draw_occurrence_map` and assert the argument).
   - `test_request_country` (`scripts/tests/test_gbif.py:46-81`) currently
     asserts `genusKey == GENUS_TAXON_ID` from the `name_usage` mock. The
     contract has changed: the ID now comes from v2 match. Mock
     `api.match_occurrence_taxon_id` to return `'MT4JJ'` (live v2 result for
     *Cheiloxena*, verified 2026-12-10) and keep the assertions on
     `checklistKey`, `genusKey` being that string, and 5 species.

Manual (user), recorded as pending until the user provides evidence:

4. Live check of the issue's case (see handoff). 5.3 is `B` for the PMI and
   TOI *Pseudococcus*, with 27 in-country species (±live drift), the chart is
   shown, and the map has points.
5. Core nf-test run and Selenium review (see handoff).

## Test impact and manual review

- **Unit tests (agent).** `scripts/tests/test_gbif.py`: `test_request_country`
  changes as above. `test_for_country_matches_string_facets_to_taxon_id`
  needs a mock for the v2 match (or `occurrence_genus_id` set in
  `__dict__`). Keep its assertions. `scripts/tests/test_coverage_targets.py`
  mocks `for_country` on records (`:265`) and should be unaffected; add the
  threads/error test there or in a new `TestCase` in the same file. Any
  test that patches `api.get_col_taxon_id` (`test_gbif.py:133, 434, 454`)
  must still pass. These cover synonym/tie-break enrichment, not the
  occurrence ID.
- **Flag baselines (user review).** `test/core/flags/query_016_MG220521_3_5.3.flag`
  and `test/scenario_04/flags/query_003_MG220521_3_5.3.flag` are `B`/`B`
  (PMI and TOI). They were recorded before the regression, so the fix should
  match them again. No baseline change is expected. Other samples' 5.3 may
  change only if their genus ID has drifted too. That needs evidence: diff
  `5.3.flag` across all core samples.
- **Core nf-test (user).** Checks only that 5.x values are allowed, so it
  should pass. The new `/v2/species/match` requests and the worldwide-count
  request are not in the 2026-11-26 API-cache fixture. "Report API cache"
  will warn about cache misses (live calls), and the cached
  `genusKey=6ZP5` responses are no longer used. Refreshing and pinning a new
  fixture (`API_CACHE_VERSION`/`API_CACHE_SHA256`) is the user's call.
- **Selenium (user review).** `test/selenium/expected/11_MG220521_3.yaml`
  asserts 5.1A/5.2B and `country_message: ''` for the PMI/TOI, and no 5.3
  value. Expect `country_message` to stay `''` with the chart shown. Don't
  change Selenium expectations in this task.
- **Preparation for review.** No new channels are needed: `5.3.flag`,
  `db_coverage.json` (`country` per target) and `errors.json` (location 5.3)
  are already published per query under `<outdir>/query_*/`.

**Handoff to the user:**

1. Live single-sample check (P5 only), run in the task worktree:
   `source scripts/venv/bin/activate`, then the "P5 DB coverage" config in
   `.vscode/launch.json` with a query directory for MG220521_3 (metadata row
   in `test/core/metadata.csv:17`, country Australia, locus COI). Inspect:
   - `5.3.flag`: B for PMI and TOI.
   - `db_coverage.json`: `country` with 27 species (±live drift).
   - `map_Pseudococcus.png`: has points.
   - the log line `occurrence records use COL ID SCPSQ`.
2. Core nf-test (`test/core`, refdata taxdump 2026-05-08, blastdb 2026-07-29,
   API cache 2026-11-26), via the `nf-test` PR label or Actions → nf-test →
   Run workflow on the task branch. Inspect `nf-test-review.html` and the
   Selenium `review.html`. Sort any 5.3/map differences into:
   - **intended:** a genus whose ID had drifted, now B/A instead of C, or a
     map that now has points;
   - **reference-data drift:** live GBIF counts;
   - **suspected regression:** a 5.3 that turned `ERR` where it had a value,
     or a map that lost its points.
   Each `ERR` should come with the "could not be assessed" error text.
3. Optionally, run "Integration test DB-cov" and "Integration tests" from
   `.vscode/launch.json` (live APIs).

## Completion criteria

- Phases 1–4 implemented on the task branch. Unit tests and flake8 pass, with
  the commands and results recorded in this brief under `## Outcomes`.
- No 5.3 is set to `C` when the genus's occurrence ID has no occurrences
  worldwide or no facet matches. Such cases produce `ERR` plus one
  "Country coverage could not be assessed" error.
- Manual checks 4–5 recorded as passed by the user with evidence, or left
  explicitly pending. Implementation status and manual validation status
  are recorded separately.
- Close-out applied according to the `**Close-out:**` field.

## Risks

- **v2 match availability/semantics.** `/v2/species/match` is newer than v1.
  If it changes or is down, the code falls back to the v1 ID, and the
  zero-worldwide guard turns a stale ID into `ERR`, not a false `C`.
- **Homonyms.** Matching depends on `kingdom`/`phylum`/`family` hints from
  the v1 record, plus the exact name and rank check. A wrong-taxon match
  would need the same name, rank and family, which is unlikely.
- **Genuinely zero occurrences worldwide.** A genus with COL relatives but
  no GBIF occurrences anywhere now gets 5.3 `ERR` ("could not be assessed")
  instead of `C`. The user accepted this on 2026-12-10 (see "Guard
  decision" under `## Implementation`).
- **Task 16 interaction.** Active task 16 (Selenium assertions) records 5.3
  and country-chart expectations for core samples from reports dated
  2026-11-23. If any of its baselines were taken from runs after the
  regression (5.3 `C` for a drifted genus), this task will cause Selenium
  drift there. Review it under handoff step 2; don't edit task 16's
  fixtures here.
- **Extra requests.** One cached v2 match per genus and per mapped target,
  plus one cached count request when a country has no facets. These are
  small and go through `GBIF_FAST` throttling.

## Outcomes

**Implementation status:** complete (phases 1–4), 2026-12-10, branch
`task-17-gbif-occurrence-taxon-ids`.
**Manual validation status:** pending (checks 4–5, user).

### Completed work

- `scripts/src/gbif/api.py`: `GBIF_MATCH_V2_URL`, `EXACT_MATCH_TYPE` and
  `match_occurrence_taxon_id()` (cached `/v2/species/match` through
  `GBIF_FAST`; accepts only `EXACT` with the same canonical name and rank;
  logs rejected matches at INFO). Module docstring explains why (#388).
- `scripts/src/gbif/relatives.py`: `OccurrenceTaxonNotFound`;
  `_match_occurrence_id()`; `occurrence_genus_id` replaces
  `genus_taxon_id` (no other users); `occurrence_taxon_id` for the map;
  `for_country()` raises `OccurrenceTaxonNotFound` for zero records
  worldwide (one extra cached `limit=0` count request, made only when the
  country has no species facets) or when no facet matches a relative, and
  logs a WARNING listing unmatched facet IDs on a partial match.
- `scripts/src/coverage/threads.py`: catches `OccurrenceTaxonNotFound`
  before the generic handler and writes its message verbatim to location
  5.3 (`DB_COVERAGE_RELATED_COUNTRY`), without `exc=`; `country` stays
  unset, so 5.3 is `ERR` through the existing flag code.
- `scripts/src/coverage/assess.py`: the map uses
  `gbif_target.occurrence_taxon_id`, and the log line prints it.
- `scripts/src/coverage/targets.py`: confirmed `NcbiOnlyTarget.for_country`
  delegates to `genus_record.for_country`, so the genus fallback gets the
  fix with no change (and the new threads test goes through that path).

### Tests added or changed

- `scripts/tests/test_gbif.py`:
  - `test_request_country`: mocks `api.match_occurrence_taxon_id` to
    return `MT4JJ`; assertions unchanged.
  - New `TestOccurrenceTaxonId` (Pseudococcus, v1 `6ZP5` vs v2 `SCPSQ`):
    v2 ID used for the country search, with the right hints; fallback to
    the v1 ID; zero-worldwide raises (exact message and count request
    checked); empty country with records elsewhere returns `[]`; no facet
    match raises; partial match returns only the matched relative; map ID
    from v2 and fallback to `record.taxon_id`.
  - New `TestMatchOccurrenceTaxonId`: request sends only the given hints;
    `EXACT` returns `SCPSQ`; `HIGHERRANK`, `NONE`, a different rank and a
    different name return `None`.
- `scripts/tests/test_coverage_targets.py`:
  - New `OccurrenceMapTestCase.test_map_uses_occurrence_taxon_id`
    (`draw_occurrence_map` patched, argument asserted).
  - New `ColMissingTargetTestCase.test_unmatched_occurrences_make_country_err`:
    one location-5.3 error with the verbatim message, no `exception`,
    `context.target`; `country` is `None`; 5.3 is `ERR`. Disabled in
    `NearMissColMatchTestCase` like the other phase-B tests it inherits.
- `test_for_country_matches_string_facets_to_taxon_id` is unchanged: its
  suggest record has no `genus`, so no v2 match is made and the v1 ID is
  used. Its assertion (1 match) still holds.

### Validation

- Environment: no `scripts/venv` existed, so one was created in the task
  worktree with Python 3.12 (as in `scripts/Dockerfile`) via
  `uv venv -p 3.12 scripts/venv` and `uv pip install -r
  scripts/requirements.txt`. Python 3.14 could not build the pinned
  `lxml`.
- Unit tests: `source scripts/venv/bin/activate` then
  `PYTHONPATH=scripts GENBANK_CONCURRENCY_TEST=0 python -m unittest discover -s scripts/tests -p 'test*.py' -b`
  → `Ran 298 tests ... OK (skipped=1)` (baseline before changes: 285, OK,
  skipped=1). Some existing tests make live GBIF suggest calls, as before.
- flake8 (venv, 7.3.0) on the six changed Python files: clean. No trailing
  whitespace in the diff. `grep -rn genus_taxon_id scripts/src
  scripts/tests`: no matches.
- Live spot check (agent, 2026-12-10, public GBIF API):
  `api.match_occurrence_taxon_id` returned `SCPSQ` for Pseudococcus
  (Animalia, Pseudococcidae), `None` for Planococcus with
  `kingdom=Bacteria` (`HIGHERRANK`, `CRRY6`), and `MT4JJ` for Cheiloxena.
  `RelatedTaxaGBIF('Pseudococcus')`: `occurrence_genus_id` and
  `occurrence_taxon_id` both `SCPSQ`, the log line "occurrence records use
  COL ID SCPSQ; the GBIF species index has 6ZP5", and
  `for_country('AU')` returned 27 species with no unmatched facets. This is
  not a substitute for handoff check 1 (full P5 run, flag files, map).
- No workflow report rendered: the expected change (5.3 back to B with the
  country chart) depends on live GBIF data and is covered by handoff
  checks 1–2.

### Deviations

- In `assess.py` the map ID lookup sits inside the existing `try`, so a v2
  request that fails after retries is reported as the usual map error
  rather than stopping P5.
- `for_country()` keeps its existing paging loop unchanged; species facets
  are still read from the last page only. Not in scope; see follow-ups.

### Follow-ups

- Partial species-ID drift (unmatched facets dropped with a warning):
  already in `tasks/todo.md` (origin task 17).
- The `for_country()` paging loop advances the occurrence `offset`, not a
  facet offset, so it never ends for a genus with at least
  `gbif_limit_records` species in one country. This is the existing defect
  P5-D-004, so it needs no new to-do item.
- Synonyms in the newer COL release: the v2 match returns the synonym's own
  key, so the map can show too few points. Flag 5.3 becomes `ERR`, not a
  false `C`: three synonym genera checked live on 2026-12-15 (Lycopersicon,
  Quadraspidiotus, Phenacaspis) each found 0 records with `genusKey`. Added
  to `tasks/todo.md`.
