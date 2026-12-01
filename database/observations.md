# Phase 1 Observations

## 2026-09-21 - core_nt metadata extraction

- `blastdbcmd -info` reported 122,597,681 BLAST sequences.
- The full metadata extraction using accession, taxid, length and title produced 134,731,779 rows.
- The compressed output passed `gzip -t`.
- All 134,731,779 extracted rows contained exactly four tab-separated fields.
- Investigation found that one BLAST OID can be associated with multiple accessions.
- For example, OID 19 returned both `MW989214.1` and `MZ064816.1`.
- Both records had taxid `2697049` and length `29763`, but different accessions and titles.
- Therefore, the accession-level metadata row count can be higher than the sequence count reported by `blastdbcmd -info`.

## 2026-09-22 - Development sample

- Created `core_nt_sample.tsv.gz` from the full metadata extraction.
- The sample contains 2,000,000 records.
- The compressed sample size is approximately 75 MB.
- Validation confirmed that all 2,000,000 rows contain exactly four tab-separated fields.
- Copied the sample from the QCIF VM to the local Windows development environment for Python/database development.
- The sample is a head sample rather than a random sample, so it is suitable for initial development but may not represent the full diversity of `core_nt`.

## 2026-10-01 - Step 5 loader prototype

- Started working on the Step 5 metadata loader using the 2-million-row development sample.
- The compressed TSV file is now being read sequentially with `gzip`, so the full file is not loaded into memory at once.
- Added checks to confirm that each row contains the expected four fields: accession, taxid, length and title.
- Added conversion of `taxid` and `length` to integers, with invalid numeric values counted as rejected records.
- Added counters for processed, valid and rejected rows, along with progress updates while the file is being read.
- Added a batch buffer and tested the flow using batches of 100 records.
- Connected the loader to DuckDB and inserted valid batches into the `records` table using `executemany()`.
- Tested the loader on 1,000 rows. All 1,000 rows were valid and inserted successfully, with no rejected records.
- Verified the result directly in DuckDB using `SELECT COUNT(*)`; the `records` table contained 1,000 rows, matching the loader's inserted count.

## 2026-10-15 - Step 5 DuckDB loader development test

- Tested the Step 5 DuckDB loader using the 2,000,000-row `core_nt_sample.tsv.gz` development sample.
- I have used a batch size of 50,000 records.
- Processed 2,000,000 rows successfully.
- 2,000,000 rows passed metadata validation.
- 0 rows were rejected.
- 2,000,000 records were inserted into the `records` table.
- DuckDB row count was 2,000,000.
- Distinct accession count was 2,000,000, matching the database row count.
- Distinct taxid count was 142,630.
- Minimum sequence length observed was 6.
- Maximum sequence length observed was 97,909,271.
- Duplicate-accession handling was tested separately using a controlled test file. The failed batch was rolled back and retried row-by-row, with the duplicate written to the reject log.
- The 2-million-row run output was also saved locally to `step5_2m_run.log`.
## Step 6 locus classification

- Loaded the locus registry from `scripts/config/loci.json`.
- The registry contains 31 distinct loci and 82 synonym rows.
- Both ambiguous and non-ambiguous synonyms are matched against record titles for Phase 1.
- Matching is case-insensitive and handles differences in spaces and hyphens.
- Word boundaries are used to avoid false-positive substring matches such as `act` inside `bacterial` or `its` inside `units`.
- Complete-genome titles are treated as `unknown` for all 31 loci because the title alone cannot reliably determine which individual loci are present.
- In the 2,000,000-record development sample, 53,210 records were identified as complete-genome records.
- These records produced 1,649,510 `unknown` rows, which equals 53,210 records × 31 loci.
- The `record_locus` table uses sparse storage. Only `present` and `unknown` rows are stored; a missing `(accession, locus_id)` pair represents `absent`.
- The final 2,000,000-record development run produced 2,066,022 rows in `record_locus`.
- Of these, 416,512 rows were classified as `present` and 1,649,510 rows as `unknown`.
- Final validation found 0 duplicate `(accession, locus_id)` pairs.
- Final validation found 0 orphan accessions in `record_locus`.
- All `record_locus` rows use `title` as the evidence source.
- The final database contained 31 distinct locus IDs and 82 locus synonym rows.
- During development, the initial matching approach was too slow for larger runs.
- The implementation was optimized to process records in 50,000-row batches, use Pandas for title processing, use a combined synonym matcher, and bulk insert sparse results into DuckDB.
- The optimized implementation successfully processed the complete 2,000,000-record development sample.

## 2026-11-30 - Task 15: improved title matching and review rebuild

This is a review build. `core_nt.duckdb` still points to the old database.

### Code and inputs

- The build used commit `ddc8f10`. The old matcher for the sample comparison
  came from `3690958`. Step 6 used DuckDB 1.3.2 and pandas 2.3.1, and Step 7
  used DuckDB 2.0.1 and TaxonKit 0.18.0.
- SHA-256 hashes:
  - `loci.json`:
    `47df042e65f930dbeffefb40efb298d81676547df1f222e70b7756459ac682fa`
  - `locus_ids.json`:
    `523bc9cd15e7d78c0d0b689e51fd9787cf71daddb85b5518ba9bafb604b8175d`
  - `2_build_record_locus.py`:
    `fede3f9fc2c4ac7da7c1e1eb5c106bf8bb4b6a49bfbb3af205ac186ad63f9512`
  - `3_build_taxid_locus.py`:
    `4c315ee66d5e6773f76b0f4dad6e0750be46710f35314d1a609d8869bc274069`
- Work files are on `daff-intern` in
  `/mnt/data/blast/phase1_work/task15_build_20261130/`. The rebuilt database
  is `core_nt_task15.duckdb` in that folder (24,366,559,232 bytes).
  `~/analysis/core_nt_task15.duckdb` links to it.

### Synonyms

There are 106 synonyms, 24 of them new:

- `alt-a1`: `alt a 1`
- `co2`: `coxii`, `cytochrome c oxidase subunit 2`,
  `cytochrome c oxidase subunit ii`, `cytochrome oxidase subunit ii`,
  `cytochrome oxidase ii`
- `coi`: `coxi`, `cytochrome c oxidase subunit 1`,
  `cytochrome c oxidase subunit i`, `cytochrome oxidase subunit i`,
  `cytochrome oxidase i`, `cytochrome oxidase 1`
- `cytb`: `cyt b`
- `ef1a`: `tef1 alpha`, `elongation factor 1a`, `elongation factor alpha 1`
- `gyrb`: `gyrase subunit b`
- `its`: `internal transcribed spacers`
- `its1`: `its 1`, `internal transcribed spacer region 1`
- `its2`: `its 2`, `internal transcribed spacer region 2`
- `rbcl`: `ribulose bisphosphate carboxylase large subunit`
- `rpb2`: `rna polymerase ii second largest subunit`

The first version had 31 new synonyms. Seven were dropped after the title
review: `cox2`, `ef1 alpha`, `ef 1 alpha`, `ef1alpha`,
`elongation factor 1alpha`,
`ribulose 1,5-bisphosphate carboxylase large subunit` and
`ribulose bisphosphate carboxylase large chain`.

### Title review

- The sample was 250 evenly spaced blocks of 10,000 records (2.5M). The real
  old and new Step 6 scripts ran on separate copies. Up to 30 new matches per
  synonym were reviewed (random seed 15).
- With the final list, there were 10,169 new `present` pairs, including 6,396
  from the ITS rule. No `present` or `unknown` rows were lost, and no new
  match was unexplained.
- Synonyms scoring below 95% were dropped, except
  `cytochrome c oxidase subunit i`. It scored 93.3% (28 of 30), but the user
  kept it. It's the main wording this task set out to recognise, and without
  it, 642 of the 2,294 new COI matches with the first list would be lost. Of
  its 727 matches in the sample, 11 are cbb3-type and 6 are "-like". The rest
  weren't all reviewed.
- User decisions: bacterial `coxA` counts as COI, and predicted plant gyrase
  B counts as gyrB. "-like" titles don't count as correct. `gyrase subunit b`
  scores 96.7%, including one accepted plant title that also says "-like". It
  scores 93.3% without that title. The user kept it.
- Weak evidence (fewer than 10 examples): `cytochrome oxidase ii`,
  `cytochrome oxidase 1`, `cyt b`, `internal transcribed spacer region 2` and
  `ribulose bisphosphate carboxylase large subunit`.
- All 30 ITS-rule titles and all 50 organelle titles reviewed were correct.
  15 of the organelle titles were single chromosomes of multi-part
  mitochondrial genomes.
- With the 31-synonym list, classification took 50.8 s, up from 41.7 s
  (+22%).

### Rebuild

- The copy matched the source byte for byte. Step 6 took about 63 minutes and
  Step 7 about 2.5 minutes, including its check. The 200,000-row trial passed
  first. The old database's path, size, modification time and symlink target
  didn't change.

| | Old | New |
|---|---:|---:|
| `records` | 134,731,779 | 134,731,779 |
| `loci` rows | 82 | 106 |
| `present` rows | 28,003,624 | 28,561,226 |
| `unknown` rows | 113,701,366 | 114,651,020 |
| `taxid_locus` rows | 2,197,804 | 2,197,804 |

`present` rows for the loci that changed:

| Locus | Old | New | Change | Sample |
|---|---:|---:|---:|---:|
| alt-a1 | 1,887 | 5,117 | +171.17% | +233.33% |
| co2 | 97,405 | 147,628 | +51.56% | +52.01% |
| coi | 4,719,904 | 4,850,346 | +2.76% | +2.60% |
| cytb | 805,049 | 805,817 | +0.10% | +0.06% |
| ef1a | 325,553 | 331,849 | +1.93% | +1.82% |
| gyrb | 59,825 | 63,068 | +5.42% | +4.86% |
| its | 2,831,514 | 3,180,381 | +12.32% | +12.27% |
| its1 | 2,625,924 | 2,628,767 | +0.11% | +0.13% |
| its2 | 2,457,628 | 2,459,596 | +0.08% | +0.09% |
| rbcl | 370,882 | 370,937 | +0.01% | +0.03% |
| rpb2 | 115,499 | 125,166 | +8.37% | +7.86% |

The other 20 loci didn't change. The sample estimate was less reliable for
Alt-a1, because the sample started with only 24 matches.

### Database checks

All checks in `database/scripts/compare_databases.py` passed:

- The `records` totals match, and so does `SUM(n_records)`. In `taxid_locus`,
  only locus counts changed, and none went down.
- No `present` or `unknown` rows were lost or duplicated. Every ITS1 or ITS2
  `present` row has a matching ITS row.
- The 949,654 new `unknown` rows are 30,634 records × 31 loci. All their
  titles match the organelle pattern, and none match the complete-genome
  pattern.
- *P. muelleri* genomes `NC_088475.1` and `OR911487.1` are `unknown` for
  matK, which still counts 0. `FJ024677.1` adds 1 to COI.

### Comparison with workflow report counts

The benchmark is `related_species_counts.csv`, which has live GenBank counts
from workflow reports. They used the old synonyms. Live GenBank and `core_nt`
hold different records, so equal totals aren't expected. The earlier
renamed-genus rules weren't written down. Looking up names and synonyms in
NCBI's `names.dmp`, then including the current species' TaxIDs, reproduced
all 100 earlier `duckdb` counts.

**100 species:** 20 counts changed, all upwards. Four are now above the live
count (live / old / new): *Liriomyza bryoniae* (16 / 14 / 18),
*Drosophila simulans* (144 / 137 / 248), *Liriomyza brassicae*
(357 / 357 / 365) and *Spodoptera exigua* (619 / 602 / 689).

**All COI and matK species:**

| Locus | Live count | Species | Live total | Old total | New total | New = live | New below | New above |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| COI | 0 | 3,308 | 0 | 0 | 7 | 3,302 | 0 | 6 |
| COI | 1–19 | 897 | 3,741 | 3,215 | 3,558 | 643 | 219 | 35 |
| COI | 20+ | 213 | 50,886 | 44,300 | 45,237 | 78 | 124 | 11 |
| matK | 0 | 231 | 0 | 75 | 75 | 226 | 0 | 5 |
| matK | 1–19 | 123 | 338 | 191 | 191 | 59 | 64 | 0 |
| matK | 20+ | 4 | 133 | 100 | 100 | 0 | 4 | 0 |

- Low COI counts are mostly similar. For live counts of 1–19, 816 of 897
  species (91%) are within 2 of the live count, down from 826 before. Where
  the live count is 0, 3,121 of the 3,308 species names aren't in
  `names.dmp`. Those zeros don't test the matcher.
- 57 species are above the live count. Seven already were. Their older names
  are now synonyms of other species, so the total includes the current
  species' records (e.g. *Plantago japonica* and *P. major*).
- All 646 new matches for the other 50 species were checked by title. 639
  name COI. The other 7 are five predicted "-like" genes and two
  *D. pallidosa* records "similar to" COI.
- *D. simulans* rose by 111, from 137 to 248. In the Entrez tests, its live
  count also rose by 111, from 144 with the old synonyms to 255 with the
  phrases moved. This suggests that missing synonyms explain why the
  benchmark count was low. The individual records weren't compared.
- Some large shortfalls are still unexplained, e.g. *D. paulistorum*
  (live 425, database 13) and *Spodoptera litura* (1,981 and 702). The
  largest relative drops are covered in the next section.
  Differences between GenBank and `core_nt`, redundant records and broad live
  queries could all contribute, but none was tested here.
- The 290 species with no locus were compared with `n_records`, which the
  rebuild didn't change. The first run (`5fae883`) was wrong for 205 of them.
  It missed species whose own TaxID had no records, even if their lower-level
  TaxIDs did. `fddfce0` fixed this and still reproduced all 100 earlier
  counts. No COI or matK row changed. The corrected results are in
  `compare_fixed/`. The faulty files in `compare/` are kept for reference. In
  the corrected results, 105 of 128 species with live counts of 1–19 have the
  same count as live (live total 723, database 673). For 20+, 32 of 145 do
  (1,130,968 and 72,350). What these live counts include wasn't confirmed, so
  they don't test title matching.

### Live counts above 10 that are below 5 in the new database

The user asked for these to be checked first. There are 16 species. All have
the same count in the old and new databases, so the rebuild didn't cause the
gaps. "Unknown" means whole-genome records whose titles don't list genes.

| Species | Locus | Live | Database | All records | Unknown |
|---|---|---:|---:|---:|---:|
| *Aedes flavifrons* | COI | 17 | 4 | 4 | 0 |
| *Aedes hansfordi* | COI | 19 | 0 | 0 | 0 |
| *Aedes milsoni* | COI | 14 | 0 | 0 | 0 |
| *Aedes multiplex* | COI | 18 | 4 | 4 | 0 |
| *Aedes nigrithorax* | COI | 27 | 4 | 6 | 2 |
| *Aedes nivalis* | COI | 26 | 0 | 0 | 0 |
| *Aedes normanensis* | COI | 14 | 3 | 3 | 0 |
| *Aedes rupestris* | COI | 19 | 1 | 1 | 0 |
| *Aedes silvestris* | COI | 12 | 0 | 0 | 0 |
| *Aedes subbasalis* | COI | 17 | 0 | 0 | 0 |
| *Drosophila prosaltans* | COI | 14 | 4 | 43 | 3 |
| *Drosophila santomea* | COI | 21 | 3 | 28,674 | 18 |
| *Nicotiana paniculata* | matK | 14 | 1 | 82 | 1 |
| *Xanthomonas cissicola* | none | 1,261 | 3 | 3 | – |
| *Xanthomonas floridensis* | none | 262 | 4 | 4 | – |
| *Xanthomonas hawaiiensis* | none | 51 | 3 | 3 | – |

The live records for these species were looked up on 2026-11-30 using the
original queries. This took 35 Entrez requests, with no retries. All 16 live
counts still matched the benchmark. All 232 live COI and matK records were
then looked up in the new database by accession, ignoring the version number.
Results are in `drops/` in the work folder:

| Result | Records |
|---|---:|
| Missing, created after the `core_nt` date (2026-03-11) | 153 |
| Missing and older, all `UNVERIFIED` | 31 |
| In the database, `present` | 24 |
| In the database, `unknown` (whole genomes) | 24 |

- **This accounts for every live record for the 13 COI and matK species.**
  None were in the database as `absent`, so the title matcher didn't miss
  any of them. The `present` records include the two wrong *D. santomea*
  matches described below.
- **Newer records:** nine of the 10 *Aedes* species are missing only records
  created on 2026-08-21 (146 in total). *D. prosaltans* is missing 7 created
  on 2026-06-12.
- **`UNVERIFIED` records:** these are all 19 *A. hansfordi* records (2018)
  and 12 *N. paniculata* records (2023). No title in the database's
  134,731,779 records contains `UNVERIFIED`, so these records are missing for
  all species. This looks like a `core_nt` exclusion, but its documentation
  wasn't checked.
- **Whole genomes:** 18 for *D. santomea*, 3 for *D. prosaltans*, 2 for
  *A. nigrithorax* and 1 for *N. paniculata*. Phase 2 feature data is needed
  to tell whether they contain the locus.
- ***D. santomea*:** its 3 `present` and 18 `unknown` records are the same 21
  records found live. Two are COX assembly genes, wrongly matched as COI by
  the existing `cox` synonym. The live query finds them too. Only one of the
  `present` records clearly names COI.
- ***Xanthomonas*:** nearly all of the gap is whole genome shotgun (WGS)
  records. Without them, the live counts are 3, 4 and 4, and the database has
  3, 4 and 3. Of the 20 records sampled for each species, 20, 20 and 19 had
  WGS titles. The one-record difference for *X. hawaiiensis* wasn't
  investigated.
- This covers only these 16 species. It doesn't explain the other gaps, such
  as those for *D. paulistorum* and *S. litura*.

### Estimated effect of whole genomes

Title matching can't tell which loci a whole genome contains. This estimate
shows how much that could matter if only `present` records are counted. It
uses the review database and **assumes every candidate genome contains the
locus**, so it isn't a measured miss rate. It only covers whole genomes. The
script and full output are in `genome_share/` in the work folder.

There are 3,698,420 `unknown` whole-genome records (2.75% of all records).
Most (3,380,894) are in the "other" group and have no domain in
`taxid_locus`. They are probably mostly viruses, but this wasn't checked. The
table compares each locus only with the `unknown` genomes likely to contain
it: mitochondrial for animals (Metazoa), plastid for green plants
(Viridiplantae), and genomes not labelled as organelles or plasmids for
bacteria. Genomes were grouped by title wording and taxonomy.

| Locus | Group | Title matches | Candidate genomes | Records potentially missed | Species with a genome but no title match |
|---|---|---:|---:|---:|---:|
| COI | Animals | 4,718,759 | 166,051 | 3.4% | 9,329 (1.1%) |
| cytb | Animals | 757,479 | 166,051 | 18.0% | 18,068 (22.0%) |
| CO2 | Animals | 128,109 | 166,051 | 56.4% | 25,374 (46.2%) |
| trnL | Green plants | 361,009 | 64,019 | 15.1% | 8,979 (7.9%) |
| rbcL | Green plants | 297,586 | 64,019 | 17.7% | 8,821 (9.4%) |
| matK | Green plants | 231,246 | 64,019 | 21.7% | 9,100 (10.1%) |
| atpB | Green plants | 55,327 | 64,019 | 53.6% | 17,106 (40.6%) |
| gyrB | Bacteria | 62,304 | 62,246 | 50.0% | 11,211 (50.2%) |
| rpoB | Bacteria | 58,188 | 62,246 | 51.7% | 11,069 (45.8%) |
| recA | Bacteria | 49,444 | 62,246 | 55.7% | 11,810 (46.8%) |
| rpoD | Bacteria | 20,382 | 62,246 | 75.3% | 12,537 (76.8%) |

- **Percentages:** records are candidate genomes / (title matches + candidate
  genomes). Species are those with a candidate genome but no title match,
  divided by that number plus the species with a title match. Both use only
  the group shown, and species counts need a `rank_species` value.
- **The species figures matter most.** These species have a candidate genome,
  but their `present` count for the locus is zero.
- **The effect depends on the locus.** Animal COI is affected least. Whole
  genomes are at least half of the potential evidence for CO2, atpB and the
  four bacterial loci checked. The other loci weren't estimated.
- **Possible overestimates:** some genomes don't contain the locus, are
  partial or mislabelled, or may be in the wrong group. Species counts can
  include unnamed species.
- **Possible underestimates:** genomes whose titles don't match the patterns
  are left out. For example, "chromosome, complete sequence" titles are
  deliberately not marked `unknown`.
- **Not covered:** ordinary records whose titles don't name a locus that's in
  their `gene` annotations. Of the 232 live records checked above, 48 are in
  the database: 24 `present` and 24 `unknown`, with none `absent`. They come
  from 13 species chosen for large drops, so they can't give an overall rate.
- **Next step:** Phase 2 could measure the true rate by checking annotations
  for a random sample of `absent` and `unknown` records, covering each locus
  and major taxonomic group. Missing annotations don't prove that a locus is
  absent. Phase 2's organelle genome rule could help with the animal and
  plant loci, but not with bacterial chromosomes.

### Entrez check and work still to do

- In live queries, 13 of the new non-ambiguous phrases match too much.
  Entrez searches for their words separately in all fields and ignores `i`.
  In a test, moving them to `ambiguous_synonyms` kept the phrases together
  and greatly reduced the extra matches. The user approved this move, and
  it was made after the rebuild. `loci.json` shouldn't be merged until
  the user approves the Entrez results. SHA-256 after the move:
  `c5f48b73d3a8797e5277445fc6647b9ca53330e853cae4cb45bb0250c25a13f7`.
- The move doesn't change any matches or counts. This review build still
  lists these phrases as `non_ambiguous` in its `loci` table, because it
  used the earlier file. The next full rebuild will update them.
- The first full run of each step succeeded. No database unit tests were
  written or run; they are user-owned. Workflow tests weren't run either.
  The user's review of these results and any switch to the new database are
  still pending.
