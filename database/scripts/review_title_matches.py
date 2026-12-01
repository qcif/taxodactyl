"""Sample record titles and compare two Step 6 builds of that sample.

1. `sample` copies evenly spaced blocks of `records` from a source
   database, opened read-only, into a new sample database.
2. Copy the sample database, and run one version of Step 6 on each copy.
3. `compare` compares the two results and writes titles for manual review.
"""

import argparse
import csv
import json
import random
import re
from pathlib import Path

import duckdb

DEFAULT_BLOCKS = 250
DEFAULT_BLOCK_SIZE = 10000
DEFAULT_SEED = 15
MAX_SYNONYM_TITLES = 30
MAX_ORGANELLE_TITLES = 50
ITS_RULE_LABEL = "(ITS rule)"
UNEXPLAINED_LABEL = "(unexplained)"
ITS_LOCUS = "its"
SAMPLE_RANGES_FILE = "sample_row_ranges.csv"
SUMMARY_FILE = "comparison_summary.json"
REVIEW_FILE = "review_titles.csv"
ORGANELLE_FILE = "review_organelle_titles.csv"
REVIEW_FIELDS = [
    "label", "locus", "accession", "title", "decision", "reason",
]


def parse_arguments():
    """Read command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    sample = commands.add_parser("sample")
    sample.add_argument("--source-db", type=Path, required=True)
    sample.add_argument("--sample-db", type=Path, required=True)
    sample.add_argument("--out-dir", type=Path, required=True)
    sample.add_argument("--blocks", type=int, default=DEFAULT_BLOCKS)
    sample.add_argument(
        "--block-size", type=int, default=DEFAULT_BLOCK_SIZE)

    compare = commands.add_parser("compare")
    compare.add_argument("--old-db", type=Path, required=True)
    compare.add_argument("--new-db", type=Path, required=True)
    compare.add_argument("--out-dir", type=Path, required=True)
    compare.add_argument("--seed", type=int, default=DEFAULT_SEED)

    return parser.parse_args()


def normalize(text: str) -> str:
    """Normalize case and separators in the same way as Step 6."""
    return re.sub(r"[\s-]+", " ", text.strip().lower())


def write_csv(path: Path, fields: list[str], rows: list[dict]):
    """Write rows to a new CSV file."""
    with path.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def block_starts(
    first: int,
    last: int,
    blocks: int,
    block_size: int,
) -> list[int]:
    """Return evenly spaced, non-overlapping block start row IDs."""
    span = last - first + 1

    if blocks < 2 or block_size < 1 or blocks * block_size > span:
        raise ValueError("The blocks do not fit in the records table.")

    return [
        first + index * (span - block_size) // (blocks - 1)
        for index in range(blocks)
    ]


def build_sample(args):
    """Copy evenly spaced blocks of records, one block at a time."""
    if args.sample_db.exists():
        raise FileExistsError(args.sample_db)

    source_path = str(args.source_db.resolve(strict=True))
    connection = duckdb.connect(str(args.sample_db))

    try:
        escaped_path = source_path.replace("'", "''")
        connection.execute(
            f"ATTACH '{escaped_path}' AS source (READ_ONLY)"
        )
        connection.execute(
            "CREATE TABLE records AS SELECT * FROM source.records LIMIT 0"
        )
        first, last = connection.execute(
            "SELECT MIN(rowid), MAX(rowid) FROM source.records"
        ).fetchone()

        ranges = []

        for start in block_starts(
            first, last, args.blocks, args.block_size
        ):
            end = start + args.block_size
            connection.execute(
                """
                INSERT INTO records
                SELECT * FROM source.records
                WHERE rowid >= ? AND rowid < ?
                """,
                [start, end],
            )
            ranges.append({"start_rowid": start, "end_rowid": end - 1})

        total = connection.execute(
            "SELECT COUNT(*) FROM records"
        ).fetchone()[0]
    finally:
        connection.close()

    write_csv(
        args.out_dir / SAMPLE_RANGES_FILE,
        ["start_rowid", "end_rowid"],
        ranges,
    )
    print(f"Sampled {total:,} records in {len(ranges)} blocks")


def load_synonyms(connection, database: str) -> dict[str, set[str]]:
    """Return the normalized synonyms of each locus."""
    synonyms = {}

    for name, synonym in connection.execute(
        f"SELECT name, synonym FROM {database}.loci"
    ).fetchall():
        synonyms.setdefault(name, set()).add(normalize(synonym))

    return synonyms


def find_difference(
    connection,
    left: str,
    right: str,
    status: str,
) -> list[tuple[str, str, str]]:
    """Return (accession, locus, title) for pairs only in `left`."""
    return connection.execute(
        f"""
        WITH names AS (SELECT DISTINCT locus_id, name FROM {left}.loci),
        pairs AS (
            SELECT accession, locus_id FROM {left}.record_locus
            WHERE status = $status
            EXCEPT
            SELECT accession, locus_id FROM {right}.record_locus
            WHERE status = $status
        )
        SELECT pairs.accession, names.name, records.title
        FROM pairs
        JOIN names USING (locus_id)
        JOIN {left}.records AS records USING (accession)
        ORDER BY pairs.accession, names.name
        """,
        {"status": status},
    ).fetchall()


def label_gains(
    gains: list[tuple[str, str, str]],
    added: dict[str, set[str]],
) -> dict[tuple[str, str], list[dict]]:
    """Group new matches by the added synonym or rule that explains them."""
    patterns = {
        locus: {
            synonym: re.compile(
                r"(?<!\w)" + re.escape(synonym) + r"(?!\w)")
            for synonym in synonyms
        }
        for locus, synonyms in added.items()
    }
    groups = {
        (locus, synonym): []
        for locus, synonyms in added.items()
        for synonym in synonyms
    }

    for accession, locus, title in gains:
        normalized_title = normalize(title or "")
        labels = [
            synonym
            for synonym, pattern in patterns.get(locus, {}).items()
            if pattern.search(normalized_title)
        ]

        if not labels:
            labels = [
                ITS_RULE_LABEL if locus == ITS_LOCUS
                else UNEXPLAINED_LABEL
            ]

        for label in labels:
            groups.setdefault((locus, label), []).append({
                "label": label,
                "locus": locus,
                "accession": accession,
                "title": title,
            })

    return groups


def count_by_locus(connection, database: str) -> dict[str, int]:
    """Return the number of present rows for each locus."""
    return dict(connection.execute(
        f"""
        SELECT names.name, COUNT(*)
        FROM {database}.record_locus AS pairs
        JOIN (
            SELECT DISTINCT locus_id, name FROM {database}.loci
        ) AS names USING (locus_id)
        WHERE pairs.status = 'present'
        GROUP BY names.name
        ORDER BY names.name
        """
    ).fetchall())


def compare_builds(args):
    """Compare two Step 6 builds and write titles for review."""
    rng = random.Random(args.seed)
    connection = duckdb.connect()

    try:
        for name, path in (("old", args.old_db), ("new", args.new_db)):
            escaped_path = str(path.resolve(strict=True)).replace("'", "''")
            connection.execute(
                f"ATTACH '{escaped_path}' AS {name}_db (READ_ONLY)"
            )

        old_synonyms = load_synonyms(connection, "old_db")
        new_synonyms = load_synonyms(connection, "new_db")
        lost = find_difference(connection, "old_db", "new_db", "present")
        gains = find_difference(connection, "new_db", "old_db", "present")
        lost_unknown = find_difference(
            connection, "old_db", "new_db", "unknown")
        new_unknown = find_difference(
            connection, "new_db", "old_db", "unknown")
        old_counts = count_by_locus(connection, "old_db")
        new_counts = count_by_locus(connection, "new_db")
    finally:
        connection.close()

    added = {
        locus: synonyms - old_synonyms.get(locus, set())
        for locus, synonyms in new_synonyms.items()
    }
    groups = label_gains(gains, added)
    review_rows = []

    for key in sorted(groups):
        rows = groups[key]
        review_rows.extend(
            rng.sample(rows, min(len(rows), MAX_SYNONYM_TITLES))
        )

    organelle_titles = dict(
        (accession, title) for accession, _, title in new_unknown
    )
    organelle_sample = rng.sample(
        sorted(organelle_titles.items()),
        min(len(organelle_titles), MAX_ORGANELLE_TITLES),
    )

    summary = {
        "seed": args.seed,
        "lost_present_pairs": len(lost),
        "lost_present_examples": lost[:20],
        "lost_unknown_pairs": len(lost_unknown),
        "new_present_pairs": len(gains),
        "new_unknown_pairs": len(new_unknown),
        "new_unknown_records": len(organelle_titles),
        "new_matches": {
            f"{locus}: {label}": len(rows)
            for (locus, label), rows in sorted(groups.items())
        },
        "present_rows_by_locus": {
            locus: {
                "old": old_counts.get(locus, 0),
                "new": new_counts.get(locus, 0),
            }
            for locus in sorted(new_synonyms)
        },
    }

    with (args.out_dir / SUMMARY_FILE).open("x", encoding="utf-8") as file:
        json.dump(summary, file, indent=2, ensure_ascii=False)
        file.write("\n")

    write_csv(args.out_dir / REVIEW_FILE, REVIEW_FIELDS, review_rows)
    write_csv(
        args.out_dir / ORGANELLE_FILE,
        ["accession", "title", "decision", "reason"],
        [
            {"accession": accession, "title": title}
            for accession, title in organelle_sample
        ],
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    arguments = parse_arguments()

    if arguments.command == "sample":
        build_sample(arguments)
    else:
        compare_builds(arguments)
