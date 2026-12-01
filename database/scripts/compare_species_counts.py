"""Compare workflow species counts with the old and new databases.

Each species name, including synonyms, is looked up in NCBI's names.dmp.
Counts are then summed over the matching TaxIDs and their current species,
including species whose records all belong to lower-level TaxIDs.
With --expected-old, the old database must reproduce that file's `duckdb`
column before any results are written.
"""

import argparse
import csv
from collections import defaultdict
from pathlib import Path

import duckdb

MEMORY_LIMIT = "3GB"
HIGH_COUNT = 20
COUNT_GROUPS = ("0", "1-19", "20+")
SCIENTIFIC_NAME = "scientific name"
FIELDS = [
    "species", "locus", "count", "old_duckdb", "new_duckdb", "matched",
    "count_group", "new_above_count",
]


def parse_arguments():
    """Read command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--counts", type=Path, required=True)
    parser.add_argument("--expected-old", type=Path)
    parser.add_argument("--old-db", type=Path, required=True)
    parser.add_argument("--new-db", type=Path, required=True)
    parser.add_argument("--names", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def read_csv(path: Path) -> list[dict]:
    """Read every row of a CSV file."""
    with path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def load_taxids(
    path: Path,
    species: set[str],
) -> dict[str, dict[int, str]]:
    """Map each species name to its TaxIDs and their scientific names."""
    taxids = defaultdict(set)
    scientific_names = {}

    with path.open(encoding="utf-8") as file:
        for line in file:
            taxid, name, _, name_class = (
                part.strip() for part in line.split("|")[:4]
            )

            if name in species:
                taxids[name].add(int(taxid))

            if name_class == SCIENTIFIC_NAME:
                scientific_names[int(taxid)] = name

    return {
        name: {taxid: scientific_names[taxid] for taxid in values}
        for name, values in taxids.items()
    }


def sum_counts(
    path: Path,
    rows: list[dict],
    taxids: dict[str, dict[int, str]],
) -> list[int]:
    """Sum each row's locus count, or all records if it has no locus."""
    connection = duckdb.connect(
        str(path.resolve(strict=True)), read_only=True)
    connection.execute(f"SET memory_limit = '{MEMORY_LIMIT}'")

    try:
        ids = {
            name.lower(): locus_id
            for name, locus_id in connection.execute(
                "SELECT DISTINCT name, locus_id FROM loci").fetchall()
        }
        connection.execute(
            """
            CREATE TEMP TABLE wanted (
                species TEXT, taxid BIGINT, scientific_name TEXT
            )
            """
        )
        connection.executemany(
            "INSERT INTO wanted VALUES (?, ?, ?)",
            [
                (species, taxid, scientific_name)
                for species, values in taxids.items()
                for taxid, scientific_name in values.items()
            ],
        )
        connection.execute(
            """
            CREATE TEMP TABLE species_taxids AS
            WITH direct AS (
                SELECT w.species, t.taxid, t.rank_species
                FROM wanted AS w
                JOIN taxid_locus AS t ON t.resolved_taxid = w.taxid
            )
            SELECT species, taxid FROM direct
            UNION
            SELECT d.species, t.taxid
            FROM direct AS d
            JOIN taxid_locus AS t ON t.rank_species = d.rank_species
            WHERE d.rank_species <> ''
            UNION
            SELECT w.species, t.taxid
            FROM wanted AS w
            JOIN taxid_locus AS t ON t.rank_species = w.scientific_name
            """
        )
        columns = {
            row["locus"]: (
                f"locus_{ids[row['locus'].lower()]}"
                if row["locus"] else "n_records"
            )
            for row in rows
        }
        totals = {
            locus: dict(connection.execute(
                f"""
                SELECT s.species, SUM(t.{column})
                FROM species_taxids AS s
                JOIN taxid_locus AS t USING (taxid)
                GROUP BY s.species
                """
            ).fetchall())
            for locus, column in columns.items()
        }
    finally:
        connection.close()

    return [
        int(totals[row["locus"]].get(row["species"], 0)) for row in rows
    ]


def count_group(count: int) -> str:
    """Return the live count group used in the task brief."""
    if count == 0:
        return COUNT_GROUPS[0]

    return COUNT_GROUPS[1] if count < HIGH_COUNT else COUNT_GROUPS[2]


def summarise(results: list[dict]):
    """Print totals for each locus and live count group."""
    groups = defaultdict(list)

    for row in results:
        groups[(row["locus"], row["count_group"])].append(row)

    print("locus | live count | species | matched | live sum | old sum | "
          "new sum | old equal | new equal | new below | new above")

    for locus in sorted({row["locus"] for row in results}):
        for group in COUNT_GROUPS:
            rows = groups[(locus, group)]
            values = [
                len(rows),
                sum(row["matched"] for row in rows),
                sum(row["count"] for row in rows),
                sum(row["old_duckdb"] for row in rows),
                sum(row["new_duckdb"] for row in rows),
                sum(row["old_duckdb"] == row["count"] for row in rows),
                sum(row["new_duckdb"] == row["count"] for row in rows),
                sum(row["new_duckdb"] < row["count"] for row in rows),
                sum(row["new_above_count"] for row in rows),
            ]
            print(" | ".join([locus or "(none)", group, *map(str, values)]))


def main():
    """Compare the counts and save the results."""
    args = parse_arguments()
    rows = read_csv(args.counts)
    expected = read_csv(args.expected_old) if args.expected_old else []
    taxids = load_taxids(
        args.names, {row["species"] for row in rows + expected})

    if expected:
        actual = sum_counts(args.old_db, expected, taxids)
        mismatches = [
            (row["species"], row["duckdb"], value)
            for row, value in zip(expected, actual)
            if int(row["duckdb"]) != value
        ]

        if mismatches:
            raise ValueError(f"Old counts not reproduced: {mismatches}")

        print(f"Reproduced all {len(expected)} earlier counts")

    old = sum_counts(args.old_db, rows, taxids)
    new = sum_counts(args.new_db, rows, taxids)
    results = []

    for row, old_count, new_count in zip(rows, old, new):
        count = int(row["count"])
        results.append({
            "species": row["species"],
            "locus": row["locus"],
            "count": count,
            "old_duckdb": old_count,
            "new_duckdb": new_count,
            "matched": row["species"] in taxids,
            "count_group": count_group(count),
            "new_above_count": new_count > count,
        })

    with args.output.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(results)

    summarise(results)


if __name__ == "__main__":
    main()
