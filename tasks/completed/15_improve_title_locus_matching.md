# Task 15 — Improve title-based locus matching

**Status:** done
**Scope:** `scripts/config/loci.json` and files under `database/` only, plus
a rebuild on the `daff-intern` VM using a **copy** of the existing database.

**Scope decision (user, 2026-11-30):** the database is a prototype and isn't
ready to be integrated with the workflow. Outside `database/` and
`loci.json`, the only files that may change are this task's tracking files
under `tasks/`. Don't edit `docs/`, `spec/`, `test/`, `.github/`, Nextflow
code or any other file under `scripts/`. Refreshing the API-cache fixture
and updating workflow baselines are out of scope. The focus is the build
scripts and `loci.json`, so that the database can be rebuilt on the VM. The
databases aren't available locally.

**Spec exclusion (user decision, 2026-11-30):** this work is not in the spec
and must stay out of it. Do not edit `spec/` or `CONSTITUTION.md`. This
overrides the source brief's request to update `spec/contracts/loci.md`, and
is a user-approved exception to the constitution's "spec before code" rule.
Existing contracts still apply: LOC-001 to LOC-005 and CFG-042 are
constraints, not files to update.

**Source material:**
- User-supplied brief "Improve title-based locus detection" (untracked
  `task.md`, 2026-11-30). Everything needed from it is included here.
- `database/README.md`, `database/phase1-offline-locus-counts.md` (Step 6),
  `database/observations.md`, `database/phase1-final-handover.md`
- `spec/contracts/loci.md` (LOC-001 to LOC-005) and
  `spec/python/modules/config.md` (CFG-042), read only
- No Spec Kit feature directory or `.specify/extensions.yml` exists. This
  brief is based on the source brief, the code and the existing documents.
- No existing `tasks/todo.md` item covers this work.

**Implementation authorization:** given by the user on 2026-11-30
(`/speckit-implement 15`). This doesn't approve the `loci.json` changes.

## Overview

**The problem.** The offline GenBank database decides which loci a record
covers by looking for known names in its title. It misses common wording.
For example, "cytochrome c oxidase subunit I" isn't recognised as COI,
because the list lacks that wording ("c" and the Roman numeral). Letter case
isn't the cause: synonyms and titles are already lowercased, and spaces and
hyphens are treated alike.

**The fix.**
1. Add reviewed synonyms to the shared locus list.
2. In the database build, count every ITS1 or ITS2 match as ITS too.
3. Mark more organelle genomes `unknown` when their title names no locus.
4. Check the new matches, then rebuild the database in new files.

**The catch.** The database isn't integrated with the workflow, but
`loci.json` is shared. The live pipeline uses it for GenBank queries, so
**merging** this change can alter report counts and flags. Pushing the task
branch doesn't change `main`. The ITS and organelle rules affect only the
database build.

**How it will run.** The agent edits the code locally, pushes the task
branch, pulls it on `daff-intern`, then runs the checks and rebuild there on
a copy. The existing database is never changed.

**Still open.** The initial `loci.json` changes were approved on
2026-11-30; any later change needs new approval. The
Entrez check must be done, and its results approved, before `loci.json` is
merged; it doesn't hold up the rebuild. Switching to the new database needs
separate approval. See "Open decisions".

### Evidence so far

The source brief reports these results from running the real matcher in
memory on 2.5M titles (250 blocks spread evenly across `records`). They were
not reproduced during planning. The trial included some synonyms that are
now excluded, so final gains will be slightly lower.

| Finding | Reported result |
|---|---|
| COI / CO2 | +3.1% / +52.7% (CO2: 1,758 → 2,684) |
| EF1a / RPB2 / gyrB | +4.2% / +7.9% / +4.3% |
| Alt-a1 | 31 → 77 |
| rbcL, cytb, ITS, ITS1, ITS2 | small gains from synonyms |
| ITS1/ITS2 symbols not counted as ITS | about 6,300 titles, or +12% for ITS |
| Organelle genomes without `unknown` rows | 595 titles; none matched a locus |
| Existing matches lost | none |

During planning (2026-11-30), the 31 proposed synonyms were added to the
locus list in memory and run through the matcher on `main`:
- The list grows from 82 to 113 synonyms. None is shared between loci after
  normalisation, and no addition duplicates an existing synonym. `alt-a1`
  and `alt a1` already normalise to the same text; leave them.
- Example titles matched as intended. COX III and the Co-1, SCO2, TACO1,
  rpoC1 and HBS1 false-positive examples did not match.
- The organelle pattern gave the intended result on seven made-up titles.

These spot checks used made-up titles. They don't replace the validation
below.

### Expected limits

- *Plantago muelleri* matK still counts 0. Its two likely matK records are
  whole chloroplast genomes. Both become `unknown`, which isn't counted.
  Finding matK in them needs Phase 2 feature data.
- The 99 uncounted *D. simulans* records are titled "cytochrome c oxidase
  subunit I gene". They are COI records, not whole genomes. Why the CSV
  count is lower is still unexplained, so a count above the CSV isn't
  automatically an error.

## Preconditions

- Implementation has been explicitly authorized.
- Check the current branch, then create the task branch or worktree from
  up-to-date `main`. The source brief's branch,
  `offline-genbank-phase1-final`, was merged in #378 (`c89d876`), which also
  corrected `β-tub` in `locus_ids.json`. Don't branch from the old one.
- **Git (user decision, 2026-11-30):** use git push/pull to get the code to
  the VM. This covers the commits it needs, and normal pushes of the task
  branch to `origin` (`qcif/taxodactyl`). It doesn't cover force-pushing,
  pushing to `main`, or opening or merging a PR. Make all edits locally; the
  VM only pulls.
- For local Python, run `source scripts/venv/bin/activate` from the
  repository root. Use this for linting support, small synthetic checks and
  the Entrez check. Don't look for the databases locally.

### The VM

Connect with `ssh daff-intern` (user `ubuntu`). The existing database is in
`~/analysis`. These details were checked read-only on 2026-11-30; check them
again before the build:

| Item | Detail |
|---|---|
| Existing database | `~/analysis/core_nt.duckdb`, a symlink to `/mnt/data/blast/phase1_work/full_build_20261124/core_nt_step7_full_20261126.duckdb` (23,912,787,968 bytes) |
| Contents | 134,731,779 `records`; 82 `loci`; 141,704,990 `record_locus`; 2,197,804 `taxid_locus`; 1 `build_info`. Locus ID 5 is already `β-tub` |
| Resources | 4 CPUs, 7.8 GB RAM, 132 GB free on `/mnt/data`, 17 GB free on `/` |
| Step 6 environment | `~/phase1-venv`: DuckDB 1.3.2, pandas 2.3.1. It can open the existing database read-only |
| Step 7 environment | `~/duckdb-verify-env`: DuckDB 2.0.1 |
| TaxonKit program | `~/.local/bin/taxonkit` (a symlink to `/mnt/data/taxonkit/taxonkit`) |
| Taxdump | `/mnt/data/taxonkit` |
| CSV inputs | `~/analysis/related_species_counts.csv` and `~/analysis/related_species_counts_vs_duckdb.csv` (the earlier 100-species comparison) |

Make a new clone for this task. Leave the existing checkouts alone:
`~/taxodactyl` (another fork), `~/taxodactyl-phase1-build` (has uncommitted
changes) and `~/taxodactyl-step7-release-20261126`. Also leave the existing
`tmux` sessions alone.

## Objective

Recognise the reviewed locus names without losing any existing
`(accession, locus)` match. Count ITS1 and ITS2 as ITS in the database, and
mark the defined organelle genomes `unknown` only when no locus matches.
Then produce a separate rebuilt database on the VM for review, starting from
a copy of the existing one. Show the effect of the new synonyms on GenBank
queries, because `loci.json` is shared. Leave the existing database in use
until the user approves the switch.

## Implementation

### 1. Add synonyms: `scripts/config/loci.json`

**Approval required (user decision, 2026-11-30).** Before editing
`loci.json`, show the user the exact proposed diff, each edited locus's old
and new GenBank query text, and the workflow effects listed under "Test
impact and manual review". **Stop until the user explicitly approves the
changes.** Don't edit, commit or push `loci.json` before then. The table
below is only a proposal: neither permission to implement this task nor
permission to use git push/pull approves it. Any later change to the
approved list, including moving or dropping a synonym, needs new approval
before the file is edited. Record each approved diff and its date in this
brief.

"Non-ambiguous" means `non_ambiguous_synonyms`; "ambiguous" means
`ambiguous_synonyms`. Keep all keys and existing synonyms.

| Locus | Add to non-ambiguous | Add to ambiguous |
|---|---|---|
| `coi` | `cytochrome c oxidase subunit 1`; `cytochrome c oxidase subunit i`; `cytochrome oxidase subunit i`; `cytochrome oxidase i`; `cytochrome oxidase 1` | `coxi` |
| `co2` | `cytochrome c oxidase subunit 2`; `cytochrome c oxidase subunit ii`; `cytochrome oxidase subunit ii`; `cytochrome oxidase ii` | `cox2`; `coxii` |
| `ef1a` | `elongation factor 1a`; `elongation factor 1alpha`; `elongation factor alpha 1` | `ef1 alpha`; `ef 1 alpha`; `ef1alpha`; `tef1 alpha` |
| `rpb2` | `rna polymerase ii second largest subunit` | – |
| `gyrb` | `gyrase subunit b` | – |
| `rbcl` | `ribulose 1,5-bisphosphate carboxylase large subunit`; `ribulose bisphosphate carboxylase large subunit`; `ribulose bisphosphate carboxylase large chain` | – |
| `cytb` | – | `cyt b` |
| `its` | `internal transcribed spacers` | – |
| `its1` | `internal transcribed spacer region 1` | `its 1` |
| `its2` | `internal transcribed spacer region 2` | `its 2` |
| `alt-a1` | – | `alt a 1` |

- New entries must be lowercase, with no surrounding spaces (LOC-002), and
  belong to only one locus, including after `normalize_synonym()` (LOC-003).
  Don't add variants that differ only by hyphens. `atpB`, `trnL` and `AChE`
  already break LOC-002 (P0-D-001); leave them.
- Both lists work the same way in the database build. Live queries search
  ambiguous terms only in `[Title]` and `[GENE]`, and non-ambiguous terms
  **unquoted in all fields** (CFG-042).
- If a synonym fails the title review, propose dropping it. If a
  non-ambiguous phrase fails the Entrez check, propose moving it to
  `ambiguous_synonyms` and test it there, without editing the file. If it
  still fails, propose dropping it. Get approval as described above before
  making any change.
- Moving a synonym doesn't change database matches, but dropping one does.
  If one is dropped, repeat the title review. If the full rebuild has
  already run, rebuild again from a fresh copy. Update the documented totals
  to match the final list.

Don't add these terms, which cause false matches:

| Term | Reason |
|---|---|
| `co 1`, `co-1` | also an Arabidopsis ecotype |
| `cytochrome c oxidase 1`, `cytochrome c oxidase 2` | the `2` form matches SCO2 titles and the `1` form risks the same with SCO1; all four sampled `1` matches were "1-like" environmental records |
| `cytochrome c oxidase i`, `cytochrome c oxidase ii` | the `i` form matches TACO1; `ii` is left out to match (only 4 gains) |
| `rna polymerase beta subunit` | matches rpoC1/rpoC2 titles |
| `ef 1alpha` | matches HBS1 |

Don't change or remove the existing `cox` or `cmda` synonyms. Those
questions, and the other wording that needs a biologist, are in
`tasks/todo.md`.

### 2. Count ITS1/ITS2 as ITS: `database/scripts/2_build_record_locus.py`

1. Add this constant below the imports:

   ```python
   IMPLIED_LOCI = {
       "its1": ("its",),
       "its2": ("its",),
   }
   ```

2. Apply it in `build_one_pass_matcher()` as each `match_to_loci` entry is
   built. When a term matches `its1` or `its2`, add the `its` ID if it isn't
   already there. Look up names in `locus_id_mapping`, and skip the rule if
   either locus is missing.
3. Don't add shared synonyms or change `load_loci_registry()`, which still
   requires exactly 31 loci. The command-line build therefore still rejects
   smaller panels; the missing-locus rule only matters when the matcher is
   called directly.
4. Keep the regex, the hot matching loop, `normalize_synonym()` and the
   title normalisation as they are. Don't use `casefold()`, because it
   turns `ß` into `ss`.

This rule is only for the database. Live ITS queries don't apply it.

### 3. Mark organelle genomes `unknown`: `database/scripts/2_build_record_locus.py`

1. Keep `compile_complete_genome_pattern()` as it is, and keep checking it
   first.
2. Add `compile_organelle_sequence_pattern()`, which returns this pattern
   compiled with `re.IGNORECASE`. It's split here only for readability;
   join the lines without adding spaces:

   ```text
   \b(?:mitochondrion|chloroplast|plastid|apicoplast)(?: dna)?,
   \s+(?:(?:nearly |almost )?complete sequence|(?:nearly complete|partial) genome)\s*\.?$
   ```

3. Compile it once in the main block, and pass it to
   `populate_record_locus()` as a new argument.
4. After locus matching, apply it to the original titles of **only** the
   `assessable_df` rows with no locus match. This must also work when a
   batch has no matches at all. A `present` result always takes priority.
5. Move the existing code that creates `unknown` rows into a small helper,
   and use it for both patterns. Each record gets one `unknown` row per
   locus, with `evidence_source = "title"`. **Add** the new rows to
   `batch_unknown_rows` so they're included in the printed totals.
6. Keep batching, `--limit` handling, insertion and indexes as they are.

Don't match `complete sequence` alone, or chromosomes, plasmids or
kinetoplasts. "Chromosome … complete sequence" is often a BAC clone. The
required comma after the organelle name (or its optional `DNA` suffix)
excludes D-loop titles. "Partial genome" is included because it doesn't
list the genes either.

Expect roughly 32,000 more genome records × 31 loci, or about 1M more
`unknown` rows. The trial also included kinetoplasts, so the real number
should be slightly lower. This rule doesn't change any `locus_N` count.

### 4. Leave Step 7 unchanged

Don't edit `database/scripts/3_build_taxid_locus.py` or
`database/scripts/config/locus_ids.json`. Step 7 only adds up `present`
rows, and locus IDs don't change. Rerun it after the Step 6 rebuild to
update `taxid_locus` and `build_info`.

## Documentation and configuration

- `database/README.md`: say that the build uses both synonym lists, and
  describe the ITS rule, the organelle rule and the priority order:
  existing complete-genome pattern, locus match, organelle pattern, absent.
- `database/phase1-offline-locus-counts.md`, Step 6: replace "do not invent
  or edit them" in 6a with a rule that synonym changes need review, and
  explain that they also affect live queries once merged. Update 6b and
  6c with the ITS and organelle rules and the same priority order. Keep
  the rule that locus IDs are permanent.
- `database/observations.md`: add a dated section once there are results.
  Include the final synonym list and count, code hashes, sample and review
  results, rebuild totals, and anything that failed or wasn't run. Leave
  the old results and `database/phase1-final-handover.md` as they are;
  they're historical records.
- `tasks/changelog.md`: when the task is complete, add one line in the
  task's PR, as that file requires. This is task tracking, not a workflow
  change. Mention the effect of `loci.json` on live queries.

Don't update `docs/`. Include the pages that will go out of date in the
`loci.json` approval request (see "Test impact and manual review").

## Testing decision

**Decided by the user on 2026-11-30.** The user's choice was "I own all
testing", with the database tests kept out of CI. They later narrowed this
task's scope, which leaves workflow tests and baselines out of it.

| Responsibility | Owner |
|---|---|
| Writing, changing and running automated tests | user |
| Reviewing workflow output drift; updating snapshots, flags, Selenium fixtures and the API-cache fixture | user, outside this task |
| Adding the database tests to CI | out of scope |
| Title review, Entrez check, VM rebuild, and database and CSV comparisons | agent, with the approvals below |

The agent must not create or change tests, run the test suites, or update
expected results. It still runs flake8. The VM work is a data build and its
checks, not automated testing. These decisions don't authorize
implementation.

## Validation

### 1. Code checks (implementer)

- Run flake8 on the edited Python file:

  ```bash
  /home/cameron/.local/envs/claude/bin/flake8 \
    database/scripts/2_build_record_locus.py
  ```

  Report existing problems separately from new ones. Don't fix unrelated
  problems.
- Review the diff: only `database/`, `scripts/config/loci.json` and this
  task's tracking files have changed, and no existing synonym or locus
  ID has been removed.

### 2. Unit tests (user)

The suggested new file is
`database/scripts/tests/test_build_record_locus.py`. Use `unittest`, and
load the script with `importlib` because its filename starts with a digit.
Suggested cases:
- Each new synonym in lowercase, uppercase and mixed case, with different
  spaces and hyphens.
- COI and CO2 kept separate for `I`, `II` and `III`, and titles naming both.
- The Co-1 ecotype, SCO2, TACO1, rpoC and HBS1 false matches.
- ITS1 and ITS2 also counting as ITS, with no duplicate rows, and a direct
  matcher call with one of these loci missing.
- Organelle titles, including both *P. muelleri* genomes; D-loop, BAC,
  plasmid and kinetoplast titles; a batch with no locus matches; `present`
  taking priority over the new pattern; and correct `unknown` totals.
- New synonyms lowercase, and no synonym shared between loci after
  normalisation. Limit the lowercase check to new entries because of
  P0-D-001.

Take expected results from the rules in this brief, not from the matcher's
output. Don't weaken checks, skip failing cases or mock the matcher to get
a pass. Only change an existing expectation if the agreed behaviour changed
or evidence shows the test was wrong, and record why. Investigate failures
and report any that remain.

From the repository root:

```bash
source scripts/venv/bin/activate
python -m unittest discover -s database/scripts/tests
```

The user decides whether to run the existing unit tests that involve
`loci.json` or `Locus`: `scripts/tests/test_config.py`,
`scripts/tests/test_validation.py` and `scripts/tests/test_genbank.py`
(which calls live Entrez). Use the settings in `.vscode/launch.json`. Record
each result reported by the user, and list the rest as not run.

### 3. Title review on the VM (agent, before the full build)

Follow "Put the code on the VM" in section 5 first. Open the existing
database **read-only**. Save scripts, logs and results in the dated work
folder. Keep reusable scripts under `database/scripts/`, and edit them
locally.

1. Run the old matcher (from the `main` commit the branch started from) and
   the new one on the same 2.5M titles: 250 blocks of 10,000 row IDs, spread
   evenly across `records`. Save the row ranges so the sample can be
   repeated. These may not be the exact trial titles, so expect similar
   rather than identical gains. Read one block at a time to limit memory
   use. Include the ITS and organelle rules.
2. Compare `(accession, locus)` pairs. No existing match may be lost.
3. For each synonym, review up to 30 randomly chosen new matches, or all of
   them if there are fewer. Save the random seed, titles, decisions and
   reasons. Count new matches from the ITS rule separately.
4. Drop any synonym below 95% correct. Flag those with fewer than 10
   examples as weak evidence, including those with none. Ask the user about
   titles that can't be judged; don't count them as correct.
5. Review 50 organelle titles by hand, and report any wrong matches to the
   user. Compare the new matcher's speed with the current one.
6. If a synonym should be moved or dropped, get approval as described in
   Implementation section 1 before editing `loci.json`. Then run the
   comparison again.

### 4. Entrez check (agent, before merging `loci.json`)

The database build doesn't use Entrez, so this check doesn't hold up the
rebuild. It's required before merging because the live pipeline uses
`loci.json`. Run it locally in `scripts/venv`, which has Biopython. If it
leads to a dropped synonym, another rebuild will be needed (about 1 hour).

1. For every edited locus, compare old and new query counts for about 10
   taxa. Include *D. simulans*, *S. exigua*, *A. aegypti* and suitable
   fungi, plants and bacteria. Record each name, taxid and query date.
2. Use the real old and new `Locus.genbank_query_str` values. Make calls
   through the project's shared throttle (constitution rule 14). Don't let
   cached results stand in for current counts.
3. Test each new phrase separately. Record its count and Entrez's
   `QueryTranslation`, and review a sample of the records it adds. Use the
   rule in Implementation section 1 for phrases that match too broadly, then
   repeat the affected checks.
4. Send only taxids and locus terms. Before any call, check whether the
   helper or environment would add an email address or API key. If it
   would, or if NCBI needs a contact email, ask the user first.
5. Give the user a before/after table for each locus and taxon, plus the
   findings for each phrase. **Don't merge `loci.json` until the user
   approves these results.**

### 5. Rebuild on the VM, using a copy (agent, after the title review)

**Never open the existing database for writing, and never pass its path or
the `~/analysis/core_nt.duckdb` symlink to Step 6 or Step 7.** Step 6 drops
`record_locus` and replaces the rows in `loci`. Step 7 replaces
`taxid_locus` and `build_info`.

Start the rebuild only when the user has approved the `loci.json` changes
and the title review is complete.

**Put the code on the VM (needed before the title review).** Commit and push
the task branch from the local checkout. On the VM, replace `<task-branch>`
with its name. The clone folder must not already exist:

```bash
git clone \
  --branch <task-branch> \
  https://github.com/qcif/taxodactyl.git \
  "$HOME/taxodactyl-task-15"
```

After each later push, update it with:

```bash
git -C "$HOME/taxodactyl-task-15" pull --ff-only
```

Before each run, check that the clone has no uncommitted changes and is on
the pushed commit. Record that commit, and SHA-256 hashes of `loci.json`,
`locus_ids.json` and both build scripts. Don't change the code during a
build.

1. **Set up.** Create a dated folder that doesn't already exist, such as
   `/mnt/data/blast/phase1_work/task15_build_<YYYYMMDD>/`. Save all
   databases, logs and results there. The root disk (`/`, which includes
   `~/analysis`) has only 17 GB free, so never copy a
   database to it. Check that no other process is using the databases, and that at least 60 GB is free: 24 GB
   for the copy, plus room for it to grow, the trial database and temporary
   files. The first Step 6 run on 2026-11-24/25 failed because
   `locus_ids.json` had `ß-tub` instead of `β-tub` (see `step6_full.log`
   in `full_build_20261124/`). #378 fixed this. Before copying, check
   that the clone has `β-tub` with ID 5. `step6_retry.log` has the old
   totals: 28,003,624 `present` and 113,701,366 `unknown` rows.
2. **Trial run.** Create a small separate database in the dated folder.
   Attach the existing database with `READ_ONLY`, and copy 200,000 rows of
   `records` into the new one. Run Step 6 on it with `--limit 200000`, then
   run Step 7 with `--check-only`. Review the counts and logs.
3. **Copy the existing database.** Record the source's real path, size and
   modification time. Check that the new file doesn't exist, then copy the
   **real file**, not the symlink:

   ```bash
   SOURCE="$(readlink -f "$HOME/analysis/core_nt.duckdb")"
   WORK="/mnt/data/blast/phase1_work/task15_build_<YYYYMMDD>"
   COPY="$WORK/core_nt_task15.duckdb"
   test ! -e "$COPY" \
     && cp --no-clobber "$SOURCE" "$COPY" \
     && cmp "$SOURCE" "$COPY"
   ```

   Stop if any command fails. Also check that `$COPY` is a regular file and
   that its real path differs from the source's. There must be no
   `$SOURCE.wal` file; if there is, stop and ask the user.
4. **Run Step 6 on the copy**, in a new `tmux` session named
   `task15_build`, with a log and the exit status saved. Set `COPY` again
   inside `tmux`. Don't use `--limit`:

   ```bash
   CODE="$HOME/taxodactyl-task-15"
   "$HOME/phase1-venv/bin/python" -u \
     "$CODE/database/scripts/2_build_record_locus.py" \
     --db "$COPY" \
     --loci-config "$CODE/scripts/config/loci.json"
   ```

   Last time, this took about 1 hour. Until Step 7 finishes, the copy still
   has the old `taxid_locus` and `build_info`, so don't use it for results.
5. **Run Step 7 on the copy.** Run this command with `--check-only` added
   first. If that passes, run it as shown, again saving the log and exit
   status. The provenance values come from `run_step7_full_20261126.sh` and
   match the existing `build_info`; `records` doesn't change:

   ```bash
   "$HOME/duckdb-verify-env/bin/python" -u \
     "$CODE/database/scripts/3_build_taxid_locus.py" \
     --db "$COPY" \
     --taxonkit "$HOME/.local/bin/taxonkit" \
     --taxdb "/mnt/data/taxonkit" \
     --extraction-date "2026-09-21" \
     --core-nt-version "core_nt DB dated 2026-03-11, 122597681 sequences, BLASTDB format 5"
   ```

   Last time, this took about 2.5 minutes. Don't run the old shell script:
   its paths point to the old code and existing database.
6. **Symlink the new database.** Once Step 7 succeeds, add a new symlink in
   `~/analysis` that points to the copy under `/mnt/data/blast/`. Only the
   symlink goes on the root disk. Set `COPY` to the same path as before:

   ```bash
   LINK="$HOME/analysis/core_nt_task15.duckdb"
   ln -sT "$COPY" "$LINK"
   readlink -f "$LINK"
   ```

   `ln` fails if the link name is already taken. If that happens, stop and
   ask the user; don't use `-f`. Check that the link's real path is the copy
   under `/mnt/data/blast/`. Don't change `core_nt.duckdb`. Open the new
   link read-only. Until the comparisons have been reviewed, the new
   database is only for review.
7. **Check the source.** Confirm that the existing database's path, size
   and modification time, and the symlink's target, haven't changed. Save
   the commands, logs, versions, hashes and output paths.

Don't run other database scans during the build, because the VM has limited
RAM. If a step fails, stop, keep the evidence and report it. Don't reuse a
partly built copy; start again with a fresh copy under a new name. Don't
delete any databases without the user's approval.

### 6. Compare the databases (read-only)

- `records` totals are unchanged, and `SUM(n_records)` matches them.
- No old `present` pairs are missing, and no `(accession, locus_id)` pair is
  duplicated. Old `unknown` rows are unchanged.
- No `locus_N` count goes down for any taxid. Every ITS1 or ITS2 `present`
  row has a matching ITS `present` row.
- New `unknown` rows come only from the organelle rule, with 31 per record.
- Both *P. muelleri* genomes are `unknown` for matK, which still counts 0.
  FJ024677.1 adds 1 to COI.
- Report old and new totals for each locus, and explain any clear
  differences from the sample estimates.

### 7. Repeat the CSV comparison

Use the 100 species in `~/analysis/related_species_counts_vs_duckdb.csv`,
the original counts in `~/analysis/related_species_counts.csv`, and the same
renamed-genus rules. Check that these rules reproduce the earlier `duckdb`
column on the old database. If they can't be recovered, ask the user instead
of inventing new ones.

**Full comparison (added 2026-11-30):** the user said that
`related_species_counts.csv` holds species and locus counts taken directly
from workflow reports, and was the benchmark for the source brief. Its
SHA-256 is
`95630d5a07b4ed8829c9fe144e78d58094a5dd350a81b7901437b7e543510bca`. The
user's local copy and the VM copy are identical. It has 5,066 species: 4,418
for COI, 358 for matK and 290 with no locus. As well as the required
100-species comparison, compare the old and new databases with all its COI
and matK rows. Report the rows with no locus separately. Before comparing
those with `n_records`, check what their counts mean. The counts come from
live GenBank queries with the old synonyms, and the database covers only
`core_nt`, so the totals aren't expected to match exactly.

**Reading the differences (user guidance, 2026-11-30):** live GenBank counts
are probably too high, because `core_nt` is smaller and live queries can
match too broadly. The user expects low counts to be similar, and counts of
20 or more to be inflated by redundant GenBank records. Group the results by
live count (0, 1–19 and 20+) and test this expectation. Look closely at large
differences in the first two groups, and at species where the database count
is higher than the live count. Don't use this expectation alone to explain
away missing records in the 20+ group. The user also suggested that live
queries ignore word boundaries (e.g. `coi` matching `coides`). This hasn't
been confirmed: Entrez normally matches whole indexed words unless a
wildcard is used. Confirmed so far: Entrez splits unquoted phrases into
separate words and ignores `i`.

Save the results to a **new** CSV in the dated work folder. List every
species now above its original CSV count, including whether *D. simulans* is
one of them, as expected. Explain the differences where the evidence allows,
and say which remain unexplained. Leave the files in `~/analysis` as they
are.

### 8. Switch over (separate approval)

Leave the old database and the `~/analysis/core_nt.duckdb` symlink as they
are. The new `~/analysis/core_nt_task15.duckdb` symlink is only for review;
creating it isn't the switch. Record the current target of
`core_nt.duckdb`. Give the user the comparison results and the exact switch
and undo commands. Only repoint `core_nt.duckdb` after the user has reviewed
the results and approved the switch. To undo it, point that symlink back.

## Test impact and manual review

**Database scripts.** They have no automated tests yet. If the user wants
some, the cases are in Validation section 2. There are no database
baselines to update.

**Workflow tests are out of scope.** This task doesn't run nf-test or
Selenium, or update any baselines, reports or the API-cache fixture. Even
so, merging `loci.json` has the effects below. Include them when asking the
user to approve the changes:

- **Expected:** GenBank query text changes for the edited loci. Cache keys
  include the query text, so cached nf-test runs will miss the pinned
  API-cache fixture for those queries and use live results. P0 will also
  accept the new names.
- **Possible:** P4 and P5 counts, returned IDs, flags and reports may
  change. This could affect `test/core/taxodactyl.workflow.nf.test.snap`,
  `test/core/flags/*_5.[123].flag`, the snapshots and flags in
  `test/scenario_{01,02,03,04}/`, `test/selenium/expected/` and the
  integration tests. In core, 11 samples use COI/CO1: 1–5, 13–17 and 20.
- **User docs out of date:** the COI example in
  `docs/src/understanding-the-analysis.md`, and the generated
  `docs/understanding-the-analysis.html` and `docs/allowed-loci.html`.

The user considers these effects when approving the `loci.json` changes, and
owns any later **manual review**. That review doesn't block the rebuild or
completion of this task. By user decision, there is no separate
`tasks/todo.md` item for it.
Don't treat those effects as database bugs, or update baselines to hide
them.

**When making the PR (user decision, 2026-11-30):** the user accepts that
GenBank queries change for the 11 edited loci. The test fixtures will need to
be updated to match when the PR is made. This includes the pinned API-cache
fixture, which lacks the new queries, and any affected snapshots, flags and
Selenium fixtures listed above. Review the drift before updating them. Say in
the PR description that these updates are needed. This doesn't change the
file scope or test ownership set out in this brief.

**Agent's handoff to the user:**
- a reminder that the test fixtures need updating when the PR is made (see
  above)
- each approved `loci.json` diff and approval date, old and new query
  text, pushed branch and commit, and code hashes
- title review decisions, Entrez table and phrase findings
- VM commands, logs, versions, source, copy and symlink paths, and the
  results of the checks that the existing database didn't change
- database and CSV comparisons, with intended changes, reference-data
  differences and possible bugs kept separate. `records` and the taxdump
  should match the old build, so investigate any difference in them

**Implementation status:** done; see Outcomes.
**`loci.json` approval:** approved by the user on 2026-11-30; see
Outcomes.
**Database unit tests:** not written or run; user-owned.
**Title review, VM rebuild and comparisons:** done; see Outcomes.
**Entrez check:** done, and its results were accepted on 2026-12-01. See
Outcomes.
**User review of results:** accepted on 2026-12-01.
**Workflow drift review:** not run; user-owned and outside this task.

## Completion criteria

- The user explicitly approved the exact `loci.json` diff, and any later
  changes to it, before each edit. Approvals and dates are recorded.
- The final synonyms have passed the title review, and any that were moved
  or dropped are recorded with reasons.
- The Entrez check is complete and its results are approved. If not, it's
  listed as pending, and `loci.json` hasn't been merged. It doesn't have to
  be done before the rebuild or task completion.
- The ITS and organelle rules work as described, and no existing match is
  lost.
- flake8 reports no new problems.
- The listed `database/` docs match the final behaviour. Only `database/`,
  `scripts/config/loci.json` and this task's tracking files have changed.
- The VM used the recorded commit, pulled with git.
- The rebuild used a copy, and its database and CSV comparisons are
  complete, with results in `database/observations.md`.
- The new database is stored under `/mnt/data/blast/`, and
  `~/analysis/core_nt_task15.duckdb` links to it. There's no database copy
  on the root disk.
- The user has reviewed the results. Any unit tests the user hasn't run are
  still listed as not run. Don't mark a check as passed without evidence.
- The current database and its `core_nt.duckdb` symlink are unchanged unless the user separately
  approved the switch. The switch isn't required to complete this task.

## Open decisions

1. **Implementation:** authorized by the user on 2026-11-30.
2. **`loci.json` changes:** the initial diff was approved on 2026-11-30.
   Any later change needs the user's explicit approval before the edit.
3. **Merging `loci.json`:** the user accepted the Entrez results on
   2026-12-01 and decides when to merge. If it looks unsafe to
   merge, this work can stay on the branch until the workflow fully
   switches from live to curated queries (user decision, 2026-11-30). The VM can use the task
   branch, so the rebuild doesn't need a merge.
4. **Switching databases:** needs separate approval after the comparisons.

Decided on 2026-11-30: the agent runs the checks and rebuild on
`daff-intern`, using a copy of the existing database; the Entrez check runs
locally. Code gets to the VM by git push/pull. The copy is stored under
`/mnt/data/blast/`, with a new symlink to it in `~/analysis`. The Entrez
check is required before merging `loci.json`, not before the rebuild.

## Risks

- Steps 6 and 7 write to the database they're given, so a wrong `--db`
  path could damage the existing one. Check the path before each run.
- Unquoted phrases may match more in Entrez than in titles. Test each one
  separately, even if its title matches look correct.
- Live GenBank changes can look like synonym effects. Run old and new
  queries close together, and record the dates.
- The existing `cox` synonym still causes false COI matches, including for
  `cox-2`. Adding `cox2` doesn't fix that.
- Live query defects P4-D-004 (a stray `)`) and P0-D-001 / D-20 (P0 rejects
  `atpB`, `trnL` and `AChE`) remain. Neither affects the database build.

## Outcomes

Done (2026-12-01). The title review is done and the revised `loci.json`
diff is approved and committed. The rebuild and all comparisons are done.
The 13 phrases have been moved, as approved. The user accepted
the rebuild, comparison and Entrez results. The investigation covered
live counts above 10 that are below 5 in the new database (this
replaced their earlier 50% rule).

**Done (2026-11-30):**
- Added the ITS and organelle rules to
  `database/scripts/2_build_record_locus.py`.
- Updated `database/README.md` and Step 6 of
  `database/phase1-offline-locus-counts.md`.
- flake8: no new problems. W292 (no newline at end of file) was already
  there. E303 was too, but the edit removed it.
- Synthetic check (made-up titles; not a test suite, and no test files
  added): ran Step 6 with DuckDB 1.3.2 on throwaway databases, with the
  current synonyms and with the proposed ones. There were no mismatches in
  26 titles per list, or in a 17-title batch with no locus matches. Printed
  `unknown` totals matched the database. The matcher also builds without
  `its` or `its1`.
- Generated the proposed `loci.json` outside the repository: 82 to 113
  synonyms, none shared between loci after normalisation, no duplicates of
  existing synonyms, and all additions lowercase.

**Not done:** user-owned unit tests haven't been written or run. The
workflow drift review and fixture updates are outside this task. The
database switch wasn't approved, and isn't needed to complete it.

**Approved `loci.json` diffs:**
- 2026-11-30: the user reviewed the uncommitted diff and approved it. It adds
  the 31 synonyms in Implementation section 1 (82 to 113) and removes none.
  SHA-256 of the approved file:
  `94446074bcf7bc3f98a1007feabbcbf48dcf4b88d998d8c14d65557b703a1819`.
  Any later change needs new approval. Merging still needs the user's
  approval of the Entrez results.
- 2026-11-30: after the title review, the user approved dropping 7 of
  those synonyms (113 to 106): `cox2`, `ef1 alpha`, `ef 1 alpha`,
  `ef1alpha`, `elongation factor 1alpha`,
  `ribulose 1,5-bisphosphate carboxylase large subunit` and
  `ribulose bisphosphate carboxylase large chain`. 24 new synonyms
  remain. The table in Implementation section 1 is the original
  proposal. SHA-256 of the revised file:
  `47df042e65f930dbeffefb40efb298d81676547df1f222e70b7756459ac682fa`.
- 2026-11-30: after the Entrez test, the user approved moving 13 phrases
  from `non_ambiguous_synonyms` to `ambiguous_synonyms` (5 COI, 4 CO2,
  2 EF1a, 1 ITS and 1 rbcL). The total stays at 106. SHA-256 of the
  file after the move: `c5f48b73d3a8797e5277445fc6647b9ca53330e853cae4cb45bb0250c25a13f7`.

**Title review (2026-11-30, commit `239344c`, 31 new synonyms):**
- Files are on the VM in
  `/mnt/data/blast/phase1_work/task15_build_20261130/review/`, including row
  ranges, logs, the summary, `review_titles_decided.csv`,
  `review_organelle_titles_decided.csv` and the scripts. File hashes are in
  `provenance_review.txt`, one folder up. The random seed is 15. The old
  baseline is `3690958`.
- The sample was 250 blocks of 10,000 records. The real old and new Step 6
  scripts ran on separate copies of it. No `present` or `unknown` rows were
  lost. There were 10,353 new `present` pairs, all explained by a new synonym
  or the ITS rule, including 6,396 from the ITS rule. 547 more records
  became `unknown`.
- Classification took 50.8 s, up from 41.7 s (+22%).
- All 50 organelle titles were correct. 15 were single chromosomes of
  multi-part mitochondrial genomes. All 30 ITS-rule titles were correct.
- With unclear titles not counted as correct, 21 synonyms scored at least
  95% and 10 scored less.
- Weak evidence (fewer than 10 titles): `cytochrome oxidase ii`,
  `cytochrome oxidase 1`, `cyt b`, `ef1alpha`,
  `internal transcribed spacer region 2` and the three rbcL synonyms.

**User decisions on unclear titles (2026-11-30):**
- Bacterial `coxA` counts as correct for COI. cbb3-type doesn't.
- "-like" titles don't count as correct.
- Predicted plant gyrase B titles count as correct for gyrB.
- Drop `ribulose 1,5-bisphosphate carboxylase large subunit` and
  `ribulose bisphosphate carboxylase large chain`.

**Results of those decisions:**
- Below 95%, so proposed for dropping: `cox2` (93.3%), `ef 1 alpha` (91.7%),
  `ef1 alpha` (86.7%), `ef1alpha` (85.7%) and `elongation factor 1alpha`
  (93.3%). COI `cytochrome c oxidase subunit i` also falls below 95% (93.3%).
  The user kept it as an exception (2026-11-30). It's the main wording
  this task set out to recognise, and it's the only synonym that finds
  642 of the 2,294 new COI matches in the sample. 17 of its 727 matches are
  cbb3-type or "-like" (11 and 6); the rest weren't all reviewed.
- The user kept `gyrase subunit b` (2026-11-30) after this correction:
  the agent's question wrongly said `gyrase subunit b`
  would score 96.7% without "-like" titles. One of the five accepted plant
  titles also says "-like". The score is 96.7% if that title counts, or
  93.3% if it doesn't.
- The user approved the revised diff (see above).

**Repeat comparison and trial (2026-11-30, commit `ddc8f10`, 24 new
synonyms):**
- Results are on the VM in `review2/` and `trial/`, in the same work folder.
  File hashes are in `provenance_build.txt`.
- On the same sample, no `present` or `unknown` rows were lost and no new
  match was unexplained. There were 10,169 new `present` pairs. That's 184
  fewer than before, matching the 75 CO2, 97 EF1a and 12 rbcL pairs measured
  for the dropped synonyms. Each remaining synonym had the same number of
  new matches as before, so the title decisions still apply.
- The 200,000-row trial ran Step 6 and then Step 7 with `--check-only`. Both
  passed, with 42,747 `present` and 168,578 `unknown` rows.

**Entrez check:** first run done, and its results don't support merging
`loci.json` as it is. It used `database/scripts/check_entrez_synonyms.py`
(`ddf7183`). The user agreed on
2026-11-30 to send the contact address in `NCBI_USER_EMAIL` (`.env.azure`),
after learning that NCBI requires one. This replaces the earlier plan below
to send no address. No API key is sent. The address isn't saved in the
results. The test request showed that Entrez ignores `i` in unquoted
phrases: `cytochrome oxidase i` becomes `cytochrome oxidase`.

Earlier plan: the local environment sets both `USER_EMAIL`
and `NCBI_API_KEY`. The user agreed on 2026-11-30 to run the check with both turned off. If
NCBI needs contact details, stop and ask the user.

**Entrez results (2026-11-30, 06:52–06:58 UTC for the taxon counts):**
- Results are on the VM in
  `/mnt/data/blast/phase1_work/task15_build_20261130/entrez/`:
  `taxon_counts.csv` (11 loci and 11 taxa, with query times),
  `synonym_checks.csv` (counts and `QueryTranslation`) and
  `added_titles.csv`. There were no retries.
- Entrez splits unquoted phrases into separate words or shorter phrases, and
  searches for them anywhere in all fields. It also ignores `i`. For example,
  `cytochrome c oxidase subunit 2` becomes `cytochrome c oxidase` AND
  `subunit` AND `2`.
- **Too broad, from the sampled titles:**
  - All 5 new non-ambiguous COI phrases. Sampled additions include COX3,
    other oxidase subunits and assembly proteins.
  - All 4 new non-ambiguous CO2 phrases. The two `cytochrome c oxidase`
    phrases add COI records, other subunits or whole chromosomes. The two
    `cytochrome oxidase` phrases add real CO2 records, but also bacterial
    scaffolds.
  - EF1a `elongation factor 1a` and `elongation factor alpha 1` add some
    real EF1a records, but also whole chromosomes. EF1a rose from 0 to 168
    for *P. syringae*, 31 for *X. fastidiosa* and 24 for *L. pneumophila*.
  - rbcL `ribulose bisphosphate carboxylase large subunit`: whole nuclear
    chromosomes.
  - ITS `internal transcribed spacers`: adds COI and rRNA records without
    ITS in their titles (1,061 across GenBank, none in the 11 taxa).
- **COI and CO2 counts rose for all 11 taxa.** For example, *D. simulans*
  COI rose from 144 to 477, and *A. aegypti* CO2 from 257 to 500. These
  increases include both wanted and unwanted records.
- **No problems in the sampled titles:** `alt a 1`, `coxi`, `coxii`,
  `cyt b`, `tef1 alpha` and RPB2
  `rna polymerase ii second largest subunit`. `its 1` and `its 2` add about
  110 records each. These include some large-subunit rRNA clones named
  `ITS_1` or `ITS_2`. `alt a 1` raises *A. alternata* Alt-a1 from 956 to
  2,604.
- **Added no records:** `gyrase subunit b` and the two
  `internal transcribed spacer region` phrases.
- The user approved up to 120 more requests to test the 13 phrases that
  are too broad in `ambiguous_synonyms` form, without editing
  `loci.json`. Title
  matches, and so the `record_locus` and `taxid_locus` counts, don't change
  if a phrase is moved. They do change if it's dropped. A move does change
  its `ambiguity_class` in the database's `loci` table.

**Entrez test of the moved phrases (2026-11-30):**
- A test copy of `loci.json` moved the 13 phrases to `ambiguous_synonyms`.
  The test used `check_entrez_synonyms.py` (`f4b06f8`) with a limit of 120
  requests. There were no retries. Results and the test copy are on the VM in
  `entrez_moved/`, in the same work folder. Only new taxon counts were
  requested; the old ones are from the first run, earlier that day.
- With `[Title]` and `[GENE]`, Entrez kept each phrase together and didn't
  ignore `i`. Six phrases weren't found in `[GENE]`, so Entrez searched only
  `[Title]` for those. This doesn't affect the `[Title]` search.
- The phrases added far fewer records across GenBank. For example,
  `cytochrome c oxidase subunit 2` went from 304,467 to 11,963,
  `cytochrome c oxidase subunit i` from 258,924 to 48,280, and
  `elongation factor alpha 1` from 94,906 to 1,266.
- EF1a went back to 0 for all three bacteria. COI and CO2 went back to their
  old counts for those bacteria. rbcL went back to its old counts for all 11
  taxa. *D. simulans* was 144 (old), 477 (current) and 255 (moved) for COI,
  and 19, 261 and 106 for CO2. *A. aegypti* CO2 was 257, 500 and 296.
- Up to 20 added titles were sampled for each search. Most name the right
  locus. Wrong or unclear ones include an *S. pombe* gene for a COI
  translational activator, cDNA records described as "similar to" the locus
  (most of the `cytochrome oxidase 1` sample and about half of the
  `internal transcribed spacers` sample), and bacterial COI and rbcL. These
  samples are small and don't give an error rate.
- The old query's `cytochrome oxidase subunit 1` phrase is still searched as
  separate words in all fields. This task doesn't change it.
- The user approved moving all 13 phrases, and `loci.json` has been
  updated. They haven't approved merging it or accepted the Entrez
  results.

**Rebuild and comparisons (2026-11-30):**
- The full rebuild used `ddc8f10` and succeeded. All checks in
  `compare_databases.py` (`10cedd0`) passed. Full results, including the
  hashes and totals, are in `database/observations.md`.
- The rebuilt database is
  `/mnt/data/blast/phase1_work/task15_build_20261130/core_nt_task15.duckdb`.
  `~/analysis/core_nt_task15.duckdb` links to it. The old database's size and
  modification time haven't changed. `core_nt.duckdb` still points to it at
  `/mnt/data/blast/phase1_work/full_build_20261124/core_nt_step7_full_20261126.duckdb`.
- Build logs are in the work folder. Comparison logs and CSVs, including
  `species_100_comparison.csv` and `species_full_comparison.csv`, are in its
  `compare/` folder.
- The renamed-genus rules weren't written down. The `names.dmp` lookup in
  `compare_species_counts.py` (`5fae883`) reproduced all 100 earlier counts.
- 50 species are newly above the live count. 639 of their 646 new matches
  name COI; the other 7 are "-like" or "similar to" titles. Some large
  shortfalls are still unexplained.
- The user chose not to switch databases for now (2026-11-30). If they
  approve it later, these commands switch
  `core_nt.duckdb` to the new database, and back again. Before switching,
  check that `core_nt.duckdb` still points to the old database:

  ```bash
  W=/mnt/data/blast/phase1_work
  OLD="$W/full_build_20261124/core_nt_step7_full_20261126.duckdb"
  NEW="$W/task15_build_20261130/core_nt_task15.duckdb"
  # Switch
  ln -sfnT "$NEW" "$HOME/analysis/core_nt.duckdb"
  # Undo
  ln -sfnT "$OLD" "$HOME/analysis/core_nt.duckdb"
  ```

**Large drops (2026-11-30):**
- 16 species have live counts above 10 and fewer than 5 in the new database:
  12 for COI, 1 for matK and 3 with no locus. Their counts are the same in
  the old database. Details are in `database/observations.md`.
- The first list also had 107 no-locus species by mistake, because of a
  lookup bug in `compare_species_counts.py`. It's fixed in `fddfce0`. All 100
  earlier counts still match, and no COI or matK result changed. Earlier
  no-locus results were wrong for 205 of the 290 species and have been
  replaced.
- The user approved up to 35 more Entrez requests to find the cause. All
  35 were used, with no retries. All 16 live counts still matched the
  benchmark. Results are on the VM in `drops/`, in the work folder.
- All 232 live COI and matK records are accounted for: 153 are newer
  than `core_nt`, 31 are `UNVERIFIED` (the database has no such
  records), 24 are `present` and 24 are `unknown` genomes. None are
  `absent`, so the matcher didn't miss any.
- WGS records account for almost all of the *Xanthomonas* gap.
  *X. hawaiiensis* still differs by one record.

**Completion (2026-12-01):**
- The user accepted the rebuild and comparison results, and the Entrez
  results. They chose to keep this work on the branch until the workflow
  switches to curated queries, and asked for a draft PR with a deployment
  plan. Nothing has been merged, and `core_nt.duckdb` hasn't been switched.
- Follow-ups added to `tasks/todo.md`: the switch to curated queries, the
  remaining gaps between live and database counts, and a review of the `cox`
  and `cmda` synonyms. This brief said the `cox` and `cmda` questions were
  already there, but they weren't.
- The test fixtures still need updating before merging. See the deployment
  plan in the PR.
