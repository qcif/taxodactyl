"""Use the BOLD API to search for similar sequences to query."""

import argparse
import json
import logging
from pathlib import Path

from Bio import SeqIO

from src.bold.id_engine import BoldSearch
from src.utils import existing_path
from src.utils.config import Config
from src.utils.config.mappings import CLI_ARGS

logger = logging.getLogger(__name__)
config = Config()


def main():
    args = _parse_args()
    config.update_from_args(args)
    logger.info(f"Searching BOLD with query {args.query_fasta}...")
    result = BoldSearch(args.query_fasta, config.bold_database)
    _write_hits_json(result)
    _write_hits_fasta(result)
    # _write_taxa_metadata(result)  # Not actually used downstream
    logger.info("BOLD search completed.")


def _parse_args():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        f"--{CLI_ARGS['query_fasta'].cli_name}",
        type=existing_path,
        help="Path to queries.fasta input file.",
        required=True,
    )
    parser.add_argument(
        f"--{CLI_ARGS['metadata_csv'].cli_name}",
        type=existing_path,
        help="Path to metadata.csv input file.",
        required=True,
    )
    parser.add_argument(
        f"--{CLI_ARGS['output_dir'].cli_name}",
        type=Path,
        help="Directory to save parsed output files (JSON and FASTA). Defaults"
             f" to '{config.output_dir}'.",
        default=config.output_dir,
    )
    parser.add_argument(
        f"--{CLI_ARGS['bold_database'].cli_name}",
        type=str,
        help="BOLD database to search",
    )
    return parser.parse_args()


def _write_hits_json(result: BoldSearch):
    """Write the search results to a JSON file."""
    for query_title, hits in result.hits.items():
        query_ix = hits['query_index']
        query_dir = config.create_query_dir(query_ix, query_title)
        path = query_dir / config.bold_hits_json
        with path.open("w") as f:
            json.dump(hits, f, indent=2)
            logger.info(f"BOLD hits for query [{query_ix}] written to {path}")


def _write_hits_fasta(result: BoldSearch):
    """Write the search results to a FASTA file."""
    for query_title, hits in result.hits.items():
        query_ix = hits['query_index']
        query_dir = config.get_query_dir(query_ix)
        path = query_dir / config.bold_hits_fasta
        with path.open("w") as f:
            SeqIO.write(result.hit_sequences[query_title], f, "fasta")
            logger.info(f"BOLD hits for query [{query_ix}] written to {path}")


def _write_taxa_metadata(result: BoldSearch):
    """Write BOLD taxon record metadata to JSON files."""
    path = config.output_dir / config.bold_taxon_count_json
    with path.open("w") as f:
        json.dump(result.taxon_count, f, indent=2)
        logger.info(f"BOLD taxon count written to {path}")

    path = config.output_dir / config.bold_taxon_collectors_json
    with path.open("w") as f:
        json.dump(result.taxon_collectors, f, indent=2)
        logger.info(f"BOLD taxon collectors written to {path}")

    path = config.output_dir / config.bold_taxonomy_json
    with path.open("w") as f:
        json.dump(result.taxon_taxonomy, f, indent=2)
        logger.info(f"BOLD taxonomies written to {path}")


if __name__ == '__main__':
    main()
