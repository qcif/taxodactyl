"""Parse BLAST output into per-query JSON and FASTA files."""

import argparse
import json
import logging
from Bio import SeqIO
from pathlib import Path

from src.blast.parse_xml import parse_blast_xml, select_blast_hits
from src.utils import existing_path
from src.utils.config import Config
from src.utils.config.mappings import CLI_ARGS
from src.blast.settings import positive_hit_cap, context_identity

logger = logging.getLogger(__name__)
config = Config()


def main():
    args = _parse_args()
    config.update_from_args(args)
    filenames = (
        config.all_hits_json, config.hits_json, config.report_hits_json
    )
    if len(set(map(Path, filenames))) != len(filenames):
        raise ValueError(
            "all_hits_json, hits_json and report_hits_json must differ"
        )
    complete_hits, complete_fastas = parse_blast_xml(args.blast_xml_path)
    for i, query in enumerate(complete_hits):
        config.create_query_dir(i, query['query_title'])
    _write_hits(complete_hits, config.all_hits_json)
    hits, fastas = select_blast_hits(
        complete_hits, complete_fastas, config.blast_max_target_seqs,
        config.blast_context_min_identity,
    )
    _write_hits(hits, config.hits_json)
    _write_hits(
        _report_queries(complete_hits, fastas), config.report_hits_json
    )
    _write_fastas(fastas)
    _write_accessions(hits)


def _parse_args():
    parser = argparse.ArgumentParser(
        description="Parse BLAST XML output file."
    )
    parser.add_argument(
        "blast_xml_path",  # Not mapped to config
        type=existing_path,
        help="Path to the BLAST XML file to parse.",
    )
    parser.add_argument(
        f"--{CLI_ARGS['output_dir'].cli_name}",
        type=Path,
        help="Directory to save parsed output files (JSON and FASTA). Defaults"
             f" to env variable 'OUTPUT_DIR' or '{config.output_dir}'.",
        default=config.output_dir,
    )
    parser.add_argument(
        f"--{CLI_ARGS['metadata_csv'].cli_name}",
        type=existing_path,
        help="Path to metadata.csv input file.",
        required=True,
    )
    parser.add_argument(
        f"--{CLI_ARGS['query_fasta'].cli_name}",
        type=existing_path,
        help="Path to queries.fasta input file.",
        required=True,
    )
    parser.add_argument(
        f"--{CLI_ARGS['blast_max_target_seqs'].cli_name}",
        type=positive_hit_cap,
        help="Maximum retrieved/selected BLAST hits per query (default 2000)",
    )
    parser.add_argument(
        f"--{CLI_ARGS['blast_context_min_identity'].cli_name}",
        type=context_identity,
        help="Aggregate identity stopping threshold for 500-hit blocks"
             " (default 0.935)",
    )
    return parser.parse_args()


def _report_queries(complete_hits, selected_fastas):
    """Look up retained hits by position, preserving repeated accessions."""
    for query, records in zip(complete_hits, selected_fastas, strict=True):
        yield {
            **query,
            "hits": [
                query["hits"][record.annotations["identity_rank"]]
                for record in records
            ],
        }


def _write_hits(hits, filename):
    """Write a JSON file of BLAST hits for each query sequence."""
    for i, query_hits in enumerate(hits):
        path = config.get_query_dir(i) / filename
        with path.open("w") as f:
            json.dump(query_hits, f, indent=2)
            logger.info(f"BLAST hits for query [{i}] written to {path}")


def _write_fastas(query_fastas):
    """Write a fasta file of hit subjects for each query sequence."""
    for i, fastas in enumerate(query_fastas):
        path = config.get_query_dir(i) / config.hits_fasta
        with open(path, "w") as f:
            SeqIO.write(fastas, f, "fasta")
            logger.info(
                f"BLAST hit sequences for query [{i}] written to {path}")


def _write_accessions(hits):
    """Write a unique list of BLAST hit accession IDs to a file.

    These will be used for extracting taxonomy data.
    """
    accessions_path = config.output_dir / config.accessions_filename
    selected_accessions = {
        hit["accession"]
        for query in hits
        for hit in query["hits"]
    }
    with open(accessions_path, "w") as f:
        f.write('\n'.join(sorted(selected_accessions)) + '\n')
        logger.info(
            f"BLAST hit accession IDs written to {accessions_path}")


if __name__ == "__main__":
    main()
