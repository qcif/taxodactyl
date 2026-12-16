# TAXODACTYL - High-confidence, evidence-based taxonomic assignment of DNA sequences
<table>
  <tr>
    <td style="vertical-align:top; width:50%;">
      <img src="docs/images/taxodactyl_logo.png" alt="taxodactyl-logo" width="100%"/>
    </td>
    <td style="vertical-align:top; width:50%;">
      <strong>qcif/taxodactyl</strong> is a modular, reproducible Nextflow workflow for the conservative taxonomy assignment to DNA sequences, designed for high-confidence, auditable results in biosecurity and biodiversity contexts. The workflow integrates multiple bioinformatics tools and databases, automates best-practice analysis steps, and produces detailed reports with supporting evidence for each taxonomic assignment.
    </td>
  </tr>
</table>

<p align="center" style="max-width: 400px; margin: auto;">
    <img src="docs/images/taxodactyl_diagram.png" alt="taxodactyl_diagram" width="350"/>
</p>

> [!CAUTION]
> The BOLD database search functionality is currently not operational. Please use the BLAST Core Nucleotide Database option instead.

### Quick links

- [Example workflow report](https://qcif.github.io/taxodactyl/example_report.html)
- [Documentation of the analysis](https://qcif.github.io/taxodactyl/understanding-the-analysis.html)
- [Running tests with nf-test](docs/nf-tests.md)
- [Python scripts](./scripts) (for developers)
- [Run Taxodactyl on Azure Batch](./docs/azure/)


### Workflow Overview

The pipeline orchestrates a series of analytical steps, each encapsulated in a dedicated module or subworkflow. The main stages are:

1. **Environment Configuration** Sets up environment variables and paths required for downstream processes, ensuring reproducibility and portability.

2. **Input Validation** Checks the integrity and compatibility of input files (FASTA sequences, metadata, databases), preventing downstream errors.

3. **Sequence Search**
   - **[BLAST Core Nucleotide Database](https://ncbiinsights.ncbi.nlm.nih.gov/2024/07/18/new-blast-core-nucleotide-database/) ([BLASTN](https://blast.ncbi.nlm.nih.gov/Blast.cgi)):** Queries input sequences against the NCBI nucleotide database using BLASTN.
   - **[BOLD v4](https://v4.boldsystems.org/) ([API](https://v4.boldsystems.org/index.php/api_home)):** Queries input sequences against the Barcode of Life Data Systems. Taxonomic lineage included in the results.

4. **Hit Extraction** Parses BLAST results to extract relevant hits for each query.

5. **Taxonomic ID Extraction** Retrieve taxids for BLAST hit records.

6. **Build Taxonomic Lineage** Maps taxonomic IDs to full lineages, enabling downstream filtering and reporting.

7. **Candidate Evaluation** Identifies candidate species for each query, applying configurable thresholds for identity and coverage.

8. **Supporting Evidence Evaluation**
   - **Supporting Publications:** Assesses the diversity of publications supporting each candidate species' reference sequences.
   - **Database Coverage:** Evaluates the representation of candidate species, taxa of interest and preliminary taxonomic ID in global databases ([GBIF](https://www.gbif.org/), [GenBank](https://www.ncbi.nlm.nih.gov/genbank/), [BOLD](https://v4.boldsystems.org/)).

9. **Multiple Sequence Alignment ([MAFFT](https://mafft.cbrc.jp/alignment/server/index.html))** Aligns candidate and query sequences to prepare for phylogenetic analysis.

10. **Phylogenetic Tree Construction ([FastMe](http://www.atgc-montpellier.fr/fastme/))** Builds a phylogenetic tree to visualise relatedness of candidate and query sequences.

11. **Workflow report** Generates detailed HTML and text reports, including sequence alignments, phylogenetic trees, database coverage, and supporting evidence for each assignment.

## Infrastructure

The pipeline relies on three pluggable backends — for caching API responses, coordinating concurrent API throttling, and storing user secrets (optional). By default, the workflow will run with SQLite3 backends and no vault. The best configuration depends on whether your tasks share a filesystem. The table below suggests minimum requirements for your execution environment. For Azure deployments please consult the [Azure docs](docs/azure/README.md).

| Execution environment                                                                                | Cache backend  | Concurrency backend | Vault backend (optional)   |
|------------------------------------------------------------------------------------------------------|----------------|---------------------|-----------------|
| **Local** — Nextflow and tasks run on the same machine                                               | SQLite         | SQLite**              | Local           |
| **HPC** — tasks run on different nodes in the same network, with a shared filesystem                 | SQLite *       | SQLite**            | Local           |
| **Azure** — tasks run on ephemeral nodes in Azure Batch                                              | Azure Blob     | [Redis](#redis-for-concurrency)               | [Azure Key Vault](docs/azure/07-key-vault.md) |

\* On HPC, the local SQLite backends work OK across nodes **provided `--temp_root_dir` points to a shared volume** (e.g. an NFS or Lustre mount). All nodes need to be able to read/write the same SQLite files for the cache and the throttle coordination to work correctly. If you can't guarantee a shared filesystem, you can use the Azure Blob (cache) and Redis (concurrency) backends instead.

\*\* Regardless of your execution environment, Redis is the most reliable concurrency backend. We highly [recommend running a Redis server](#redis-for-concurrency) for Taxodactyl to use if you care about performance and reliability.

For Azure deployments, see [deployment/azure/](deployment/azure/) for setup instructions covering Batch pools, Blob storage, the Redis VM, and Key Vault.

## Usage

### Software

To run the **qcif/taxodactyl** pipeline, you will need the following software installed:

- **[Nextflow](https://www.nextflow.io/)**
  *Tested versions: 24.10.3, 24.10.6*

- **[Java](https://www.java.com/en/)**
  Required by Nextflow.
  *Tested version: 17.0.13*

- **[Singularity](https://docs.sylabs.io/guides/3.7/admin-guide/)**
  Used for containerised execution of all bioinformatics tools, ensuring reproducibility.
  *Tested version: 3.7.0*

- **[Redis](https://redis.io/)**
  Optional, but we highly recommend for better concurrecy management with lots of samples - see [Redis for concurrency](#redis-for-concurrency)

> [!NOTE]
> - Instructions on how to set up Nextflow and a compatible version of Java can be found on [this page](https://www.nextflow.io/docs/latest/install.html#installation).
> - To install singularity follow instructions from [this website](https://docs.sylabs.io/guides/3.7/admin-guide/installation.html#before-you-begin).
> - We provide different [profiles](conf/profiles.config) as per the default nf-core configuration however this pipeline was only tested with singularity.
> - The pipeline was tested only on a Linux-based operating system - specifically, [Ubuntu 24.04.1 LTS](https://fridge.ubuntu.com/2024/08/30/ubuntu-24-04-1-lts-released/).
> - If you have never downloaded or run a Nextflow pipeline, we have some additional tips and bash commands in the [step-by-step guide](docs/step_by_step.md).


### NCBI API Key

API Key is used to authenticate with the NCBI Entrez API for an increased rate limit. You can generate it following the instructions from [this article](https://support.nlm.nih.gov/kbArticle/?pn=KA-05317).

### Vault

The workflow includes an optional secrets vault that persists user-provided values for `--ncbi_api_key` and `--facility_name` between runs. Once stored, these values are retrieved automatically so you do not need to pass them on the command line each time.

The vault has two backends. Set the appropriate environment variable before running the workflow to enable one:

| Backend | Environment variable | Description |
|---|---|---|
| Local (encrypted file) | `SECRET_KEY=<passphrase>` | Stores an AES-encrypted file in the user secrets directory (params.app_data_dir). Any non-empty string can be used as the passphrase. |
| Azure Key Vault | `AZURE_KEY_VAULT_URL=https://<vault-name>.vault.azure.net/` | Stores secrets in an Azure Key Vault. Requires an active Azure credential (e.g. via `az login` or a managed identity). The Azure backend is selected automatically when running with `conf/azure.config`. |

> [!NOTE]
> - The vault is keyed per user by the `--ncbi_user_email` parameter, so different users sharing the same execution environment maintain separate secrets.
> - If neither environment variable is set, the vault is disabled and secrets are not persisted.
> - To update a stored value, simply pass it on the command line again and the stored value will be updated with the new value.
> - If running local vault, secrets are stored in the `params.app_data_dir` directory and mounted to `/var/lib/taxodactyl` inside containers. By default this is `~/.local/share/taxodactyl` (i.e. `$HOME/.local/share/taxodactyl`). Set `--app_data_dir` explicitly if you need a different persistent/shared location.


### Redis for concurrency

We send a lot of API requests to public servers, and Redis is much better at coordinating this than the default SQLite3 backend. Especially with hundreds of parallel samples, your workflow will run faster and with less API errors. It's very easy to [run a local or remote Redis server with Docker](https://redis.io/docs/latest/operate/oss_and_stack/install/install-stack/). See [.env.sample](./.env.sample) for env vars required to connect your Redis server.


### TaxonKit

[Download the NCBI taxonomy data files](https://ftp.ncbi.nih.gov/pub/taxonomy/taxdump.tar.gz) and extract them to `~/.taxonkit`. Similarly, [download the taxonkit tool](https://github.com/shenwei356/taxonkit/releases) and move into the same folder. 
> [!NOTE]
> - The current version of TAXODACTYL is not compatible with `taxonkit/taxdump` files downloaded before `April 2025`; this affects viruses, and evaluating database coverage for viruses will likely return an error.

### BLAST Core Nucleotide Database

To search sequences against the BLAST Core Nucleotide Database, you must download it first. We recommend running the `update_blastdb.pl` program. Follow instructions from [this book](https://www.ncbi.nlm.nih.gov/books/NBK569850/). [Perl installation](https://www.perl.org/get.html) is required.
The command should look like this:
`perl ~/ncbi-blast-2.16.0+/bin/update_blastdb.pl --decompress core_nt`

If the above script is not working for you, we have written a [Python version](./scripts/blast_db_download.py) that seems more reliable (recommended). Note that this will download the entire database when running for the first time, as updates depend on a local `checksums` directory.

### Sequences file (`sequences.fasta`)

You can provide query sequences in either of two ways:

- Provide a FASTA file using `--sequences`.
- Add a `sequence` column to `metadata.csv` and omit `--sequences`.

If using a FASTA file, it should contain the query sequences (up to 100), e.g.
```
>VE24-1075_COI
TGGATCATCTCTTAGAATTTTAATTCGATTAGAATTAAGACAAATTAATTCTATTATTWATAATAATCAATTATATAATGTAATTGTTCACAATTCATGCTTTTATTATAATTTTTTTTATAACTATACCAATTGTAATTGGTGGATTTGGAAATTGATTAATTCCTATAATAATAGGATGTCCTGATATATCATTTCCACSTTTAAATAATATTAGATTTTGATTATTACCTCCATCATTAATAATAATAATTTGTAGATTTTTAATTAATAATGGAACAGGAACAGGATGAACAATTTAYCCHCCTTTATCAAACAATATTGCACATAATAACATTTCAGTTGATTTAACTATTTTTTCTTTACATTTAGCAGGWATCTCATCAATTTTAGGAGCAATTAACTTTATTTGTACAATTCTTAATATAATAYCAAAYAATATAAAACTAAATCAAATTCCTCTTTTTCCTTGATCAATTTTAATTACAGCTATTTTATTAATTTTATMTTTACCAGTTTTAGCTGGTGCCATTACAATATTATTAACTGATCGTAATTTAAATACATCATTTTTGATCCAGCAGGAGGAGGAGATCC
>VE24-1079_COI
AACTTTATATTTCATTTTTGGAATATGGGCAGGTATATTAGGAACTTCACTAAGATGAATTATTCGAATTGAACTTGGACAACCAGGATCATTTATTGGAGATGATCAAATTTATAATGTAGTAGTTACCGCACACGCATTTATTATAATTTTCTTTATAGTTATACCAATTATAATTGGAGGATTTGGAAATTGATTAGTACCTCTAATAATTGGAGCACCAGATATAGCATTCCCACGGATAAATAATATAAGATTTTGATTATTACCACCCTCAATTACACTTCTTATTATAAGATCTATAGTAGAAAGAGGAGCAGGAACTGGATGAACAGTATATCCCCCACTATCATCAAATATTGCACATAGTGGAGCATCAGTAGACCTAGCAATTTTTTCACTACATTTAGCAGGTGTATCTTCAATTTTAGGAGCAATTAATTTCATCTCAACAATTATTAATATACGACCTGAAGGCATATCTCCAGAACGAATTCCATTATTTGTATGATCAGTAGGTATTACAGCATTACTATTATTATTATCATTACCAGTTCTAGCTGGAGCTATTACAATATTATTAACAGATCGAAACTTTAATACCTCATTCTTTGACCCAGTAGGAGGAGGAGATCCTATCTTATATCAACATTTATTTTGATTTTTT
```
> [!NOTE]
> - Example can be downloaded from [`test/query.fasta`](test/query.fasta).
> - Supported FASTA file extensions are `.fa`, `.fas`, `.fna`, and `.fasta`.


### Metadata file (`metadata.csv`)

The metadata file provides essential information about each sequence and must follow the structure below. Each row corresponds to a sample and should include required and, optionally, additional columns.

#### Required Columns
1. **sample_id** - Unique identifier for the sample. Must match the sequence ID in the `sequences.fasta` file. Cannot contain spaces.
2. **preliminary_id** - Preliminary morphology ID of the sample.
3. **locus** - Name of the genetic locus for the sample, which must be in the [list of permitted loci](https://qcif.github.io/taxodactyl/allowed-loci.html). If deliberately providing no locus, the value `NA` is also accepted.
> [!NOTE]
> - By default, `COX1_SPECIES_PUBLIC`  (all published COI records from BOLD and GenBank with a minimum sequence length of 500bp) is used for BOLD search, so the locus from metadata will be ignored when `db_type = bold`.
> - You can modify the BOLD database by changing the `bold_database_name` parameter (see [docs/params.md](docs/params.md)). However, we have not tested other BOLD databases besides `COX1_SPECIES_PUBLIC`.
> - Loci synonyms will be checked as well (see [`scripts/config/loci.json`](scripts/config/loci.json)).
> - If you need to modify which loci and synonyms are permitted, see the [technical documentation](docs/detailed_tech.md).

#### Optional Columns
1. **taxa_of_interest** - Taxa of interest for the sample. If multiple, separate them with a `|` character.
2. **country** - Country of origin for the sample. If unknown, leave this field empty (do not use `NA`, which is the country code for Namibia).
3. **classification** - Leave this blank or enter one of `animalia`, `animal`, `animals`, `plantae`, `plant`, `plants`, `fungi`, `chromista`, `bacteria`, `archaea`, `viruses`, or `virus`. Capitalisation and spaces at either end do not matter.
4. **sequence** - Nucleotide sequence for the sample (required if `--sequences` is not provided).

In addition to the above, you can include arbitrary columns (e.g., `host`, `sequencing_platform`, `sequencing_read_coverage`) which will be displayed in the workflow report's "Sample metadata" section.

#### Example

<table>
    <thead>
        <tr>
            <th>sample_id</th>
            <th>locus</th>
            <th>preliminary_id</th>
            <th>taxa_of_interest</th>
            <th>country</th>
            <th>classification</th>
            <th>host</th>
            <th>sequencing_platform</th>
            <th>sequencing_read_coverage</th>
        </tr>
    </thead>
    <tbody>
        <tr>
            <td>VE24-1075_COI</td>
            <td>COI</td>
            <td>Aphididae</td>
            <td>Myzus persicae|Aphididae</td>
            <td>Ecuador</td>
            <td>animalia</td>
            <td>Cut flower Rosa</td>
            <td>Nanopore</td>
            <td>30x</td>
        </tr>
        <tr>
            <td>VE24-1079_COI</td>
            <td>COI</td>
            <td>Miridae</td>
            <td>Lygus pratensis</td>
            <td>Netherlands</td>
            <td>animalia</td>
            <td>Cut flower Paenonia</td>
            <td>Nanopore</td>
            <td>30x</td>
        </tr>
    </tbody>
</table>

> [!NOTE]
> - All required columns must be present for every sample.
> - Optional columns can be left blank or completely omitted if not applicable.
> - Arbitrary columns (such as `host`, `sequencing_platform`, `sequencing_read_coverage`) will be displayed in the workflow report "Sample metadata" section.
> - See [how Taxodactyl checks your metadata](docs/detailed_tech.md#metadata-validation).
> - Example can be downloaded from [`test/metadata.csv`](test/metadata.csv).

To run the pipeline against local BLAST Core Nt Database:
```bash
nextflow run /path/to/pipeline/taxodactyl/main.nf \
    --metadata /path/to/metadata.csv \
    --sequences /path/to/sequences.fasta \
    --blastdb /path/to/blastdbs/core_nt \
    --outdir /path/to/output \
    -profile singularity \
    --taxdb /path/to/.taxonkit/ \
    --ncbi_api_key API_KEY \
    --ncbi_user_email EMAIL \
    --analyst_name "Magdalena Antczak" \
    --facility_name "QCIF" \
    -resume
```

  To run the pipeline using sequences stored in `metadata.csv`:
  ```bash
  nextflow run /path/to/pipeline/taxodactyl/main.nf \
    --metadata /path/to/metadata.csv \
    --blastdb /path/to/blastdbs/core_nt \
    --outdir /path/to/output \
    -profile singularity \
    --taxdb /path/to/.taxonkit/ \
    --ncbi_api_key API_KEY \
    --ncbi_user_email EMAIL \
    --analyst_name "Magdalena Antczak" \
    --facility_name "QCIF" \
    -resume
  ```

> [!NOTE]
> - For a detailed explanation of all pipeline parameters, see [parameter documentation](docs/params.md).
> - We recommend avoiding spaces in file and folder names to prevent issues in command-line operations.
> - The error strategy for the workflow is set to `ignore`. This means that if a process encounters an error, Nextflow continues executing subsequent processes rather than terminating the workflow. This avoids interrupting the entire run when only one query fails, but it also means less detail is shown directly in standard output. To make debugging easier, `main.nf` automatically collects logs of failed/aborted tasks into `<outdir>/errors/<PROCESS>/`.
> - You can find detailed instructions and practical examples for customising the pipeline configuration in the [docs/customise.md](docs/customise.md) file. This guide covers how to set parameters, adjust resources, change error strategies, and modify the Singularity cache directory for your Nextflow runs.


## Database coverage mode

Database coverage mode evaluates how well the reference database represents a list of target taxa, **without any input sequences**. Use it to find out in advance whether a taxon can be identified at a given locus. For each taxon it runs the same analysis as the "database coverage" section of a normal run (flags 5.1, 5.2 and 5.3), and writes a single one-page report.

Provide a CSV of target taxa with `--coverage_taxa` in place of `--metadata` and `--sequences`:

```csv
taxon,locus,country,classification
Drosophila melanogaster,COI,Australia,animalia
Bactrocera,COI,Australia,animalia
Aphididae,COI,,
```

- `taxon` (required): one taxon name per row, at any rank.
- `locus` (required): as for `metadata.csv`. Enter `NA` to count whole-genome records with no locus.
- `country` and `classification` (optional): use the same rules as the [optional columns](#optional-columns) in `metadata.csv`. If you leave the country empty, flag 5.3 is not assessed.
- Rows that repeat the same taxon, locus, country and classification are duplicates: the first is kept and the rest are dropped with a warning. The same taxon may appear more than once with a different locus, country or classification.
- A maximum of 100 taxa is allowed (counted after removing duplicates).

```bash
nextflow run /path/to/pipeline/taxodactyl/main.nf \
    --coverage_taxa coverage.csv \
    --taxdb /path/to/.taxonkit/ \
    --outdir output \
    -profile singularity
```

> [!NOTE]
> - `metadata`, `sequences` and `blastdb` are not used in this mode, and `metadata` and `sequences` cannot be set together with `coverage_taxa`.
> - Each taxon is analysed in parallel and queries the GBIF and NCBI APIs for every related species, so long lists of taxa can take a long time to run.
> - The error strategy for the workflow is `ignore`: a taxon whose analysis fails is shown in the report as "Analysis did not complete". If every taxon fails, no report is produced.
> - An example can be downloaded from [`test/coverage_example.csv`](test/coverage_example.csv). It deliberately contains a misspelled taxon (`Aphididiae`) and a duplicate row.

The report is written to `<outdir>/report_coverage_<timestamp>.html` (see the [output documentation](docs/output.md)).


## Pipeline output
After running the pipeline, the output directory will contain a separate folder for each query sequence and a folder with information about the run. Here, we show the results folder structure when using the two databases. For more information, see the [output documentation](docs/output.md). See [this document](https://qcif.github.io/taxodactyl/understanding-the-analysis.html) for a detailed description of the analysis and interpretation of the workflow report.

**BLAST Core Nucleotide Database**

```
.
├── blast_result.xml
├── pipeline_info
│   ├── execution_report_2025-06-22_22-53-15.html
│   ├── execution_timeline_2025-06-22_22-53-15.html
│   ├── execution_trace_2025-06-22_22-53-15.txt
│   ├── params_2025-06-22_22-53-29.json
│   └── pipeline_dag_2025-06-22_22-53-15.html
├── query_001_VE24-1075_COI
│   ├── all_hits.fasta
│   ├── candidates.csv
│   ├── candidates.fasta
│   ├── candidates_identity_boxplot.png
│   ├── candidates_phylogeny.fasta
│   ├── candidates_phylogeny.msa
│   ├── candidates_phylogeny.nwk
│   └── report_VE24-1075_COI_20250622_225319.html
└── query_002_VE24-1079_COI
    ├── all_hits.fasta
    ├── candidates.csv
    ├── candidates.fasta
    ├── candidates_phylogeny.fasta
    ├── candidates_phylogeny.msa
    ├── candidates_phylogeny.nwk
    └── report_VE24-1079_COI_20250622_225319.html
```

## Credits
<p align="center">
    <img src="docs/images/DAFF-inline-black.png" alt="Department of Agriculture, Fisheries and Forestry" height="60"/>
    &nbsp;&nbsp;&nbsp;&nbsp;
    <img src="docs/images/qcif.svg" alt="QCIF" height="60"/>
    &nbsp;&nbsp;&nbsp;&nbsp;
    <img src="docs/images/Australian-Biocommons-Logo-Horizontal-RGB.png" alt="Australian BioCommons" height="60"/>
</p>

qcif/taxodactyl was originally written by [Magdalena Antczak](https://github.com/mantczakaus/), [Cameron Hyde](https://github.com/neoformit), [Daisy Li](https://github.com/daisyli-qcif) from [QCIF Ltd](https://www.qcif.edu.au/). The project was funded by the [Department of Agriculture, Fisheries and Forestry](https://www.agriculture.gov.au/) and the [Australian BioCommons](https://www.biocommons.org.au/).

The workflow was designed by:
- Cameron Hyde
- Magdalena Antczak
- Lanxi (Daisy) Li
- Valentine Murigneux
- Sarah Williams
- Michael Thang
- Bradley Pease
- Shaun Bochow
- Grace Sun

## Citations

If you use **qcif/taxodactyl** for your analysis, please cite it using the following
> Antczak, M., Hyde, C., Li, Lanxi (Daisy), Murigneux, V., Williams, S., Thang, M., Pease, B., Bochow, S., & Sun, G. (2025). TAXODACTYL - High-confidence, evidence-based taxonomic assignment of DNA sequences. WorkflowHub. https://doi.org/10.48546/WORKFLOWHUB.WORKFLOW.1782.3


An extensive list of references for the tools used by the pipeline can be found in the [CITATIONS.md](CITATIONS.md) file.

**qcif/taxodactyl** uses code and infrastructure developed and maintained by the [nf-core](https://nf-co.re) community, reused here under the [MIT license](https://github.com/nf-core/tools/blob/main/LICENSE).

> **The nf-core framework for community-curated bioinformatics pipelines.**
>
> Philip Ewels, Alexander Peltzer, Sven Fillinger, Harshil Patel, Johannes Alneberg, Andreas Wilm, Maxime Ulysse Garcia, Paolo Di Tommaso & Sven Nahnsen.
>
> _Nat Biotechnol._ 2020 Feb 13. doi: [10.1038/s41587-020-0439-x](https://dx.doi.org/10.1038/s41587-020-0439-x).
