"""Check a rebuilt database against the previous one (both read-only)."""

import argparse
import importlib.util
import json
from pathlib import Path

import duckdb

STEP6_SCRIPT = Path(__file__).resolve().parent / "2_build_record_locus.py"
MEMORY_LIMIT = "4GB"
N_LOCI = 31
ITS_LOCI = ("its1", "its2")
NAMED_ACCESSION = "FJ024677.1"
NAMED_SPECIES = "Plantago muelleri"
NAMED_GENOMES = 2
TITLE_EXAMPLES = 10


def parse_arguments():
    """Read command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old-db", type=Path, required=True)
    parser.add_argument("--new-db", type=Path, required=True)
    parser.add_argument("--temp-dir", type=Path, required=True)
    parser.add_argument(
        "--sample-summary",
        type=Path,
        required=True,
        help="comparison_summary.json from review_title_matches.py.",
    )
    parser.add_argument("--output", type=Path, required=True)
    return parser.parse_args()


def load_step6():
    """Load the Step 6 script, whose file name starts with a digit."""
    spec = importlib.util.spec_from_file_location("step6", STEP6_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def connect(args):
    """Attach both databases read-only with limited memory."""
    connection = duckdb.connect()
    temp_dir = str(args.temp_dir).replace("'", "''")
    connection.execute(f"SET memory_limit = '{MEMORY_LIMIT}'")
    connection.execute(f"SET temp_directory = '{temp_dir}'")
    connection.execute("SET preserve_insertion_order = false")

    for name, path in (("old_db", args.old_db), ("new_db", args.new_db)):
        real_path = str(path.resolve(strict=True)).replace("'", "''")
        connection.execute(f"ATTACH '{real_path}' AS {name} (READ_ONLY)")

    return connection


def scalar(connection, query: str, parameters=None):
    """Return the first value of a query result."""
    return connection.execute(query, parameters or []).fetchone()[0]


def check_totals(connection) -> dict:
    """Compare record totals and per-TaxID record counts."""
    result = {}

    for name in ("old_db", "new_db"):
        result[name] = {
            "records": scalar(
                connection, f"SELECT COUNT(*) FROM {name}.records"),
            "sum_n_records": int(scalar(
                connection,
                f"SELECT SUM(n_records) FROM {name}.taxid_locus")),
        }

    assert result["old_db"] == result["new_db"]
    assert len(set(result["new_db"].values())) == 1
    return result


def check_taxids(connection, locus_ids: list[int]) -> dict:
    """Check that only locus counts changed, and that none went down."""
    locus_columns = {f"locus_{locus_id}" for locus_id in locus_ids}
    columns = [row[0] for row in connection.execute(
        "DESCRIBE new_db.taxid_locus").fetchall()]
    other = ", ".join(c for c in columns if c not in locus_columns)
    changed = scalar(
        connection,
        f"""
        SELECT COUNT(*) FROM (
            (SELECT {other} FROM old_db.taxid_locus
             EXCEPT SELECT {other} FROM new_db.taxid_locus)
            UNION ALL
            (SELECT {other} FROM new_db.taxid_locus
             EXCEPT SELECT {other} FROM old_db.taxid_locus)
        )
        """,
    )
    lower = {
        column: scalar(
            connection,
            f"""
            SELECT COUNT(*)
            FROM old_db.taxid_locus AS o
            JOIN new_db.taxid_locus AS n USING (taxid)
            WHERE n.{column} < o.{column}
            """,
        )
        for column in sorted(locus_columns)
    }
    assert changed == 0
    assert not any(lower.values())
    return {"changed_other_rows": changed, "taxids_with_lower_counts": 0}


def check_locus(connection, locus_id: int) -> dict:
    """Check one locus for lost or duplicate rows, and count its rows."""
    result = {}

    for status in ("present", "unknown"):
        lost = scalar(
            connection,
            """
            SELECT COUNT(*)
            FROM (
                SELECT accession FROM old_db.record_locus
                WHERE locus_id = ? AND status = ?
            ) AS o
            ANTI JOIN (
                SELECT accession FROM new_db.record_locus
                WHERE locus_id = ? AND status = ?
            ) AS n USING (accession)
            """,
            [locus_id, status, locus_id, status],
        )
        assert lost == 0, (locus_id, status, lost)

        for name in ("old_db", "new_db"):
            result[f"{name}_{status}"] = scalar(
                connection,
                f"""
                SELECT COUNT(*) FROM {name}.record_locus
                WHERE locus_id = ? AND status = ?
                """,
                [locus_id, status],
            )

    duplicates = scalar(
        connection,
        """
        SELECT COUNT(*) - COUNT(DISTINCT accession)
        FROM new_db.record_locus WHERE locus_id = ?
        """,
        [locus_id],
    )
    assert duplicates == 0, (locus_id, duplicates)
    return result


def check_its(connection, ids: dict[str, int]) -> int:
    """Check that every ITS1 or ITS2 record is also an ITS record."""
    missing = scalar(
        connection,
        """
        SELECT COUNT(*)
        FROM (
            SELECT DISTINCT accession FROM new_db.record_locus
            WHERE locus_id IN (?, ?) AND status = 'present'
        ) AS s
        ANTI JOIN (
            SELECT accession FROM new_db.record_locus
            WHERE locus_id = ? AND status = 'present'
        ) AS i USING (accession)
        """,
        [*(ids[name] for name in ITS_LOCI), ids["its"]],
    )
    assert missing == 0
    return missing


def check_new_unknown(connection, locus_ids: list[int]) -> dict:
    """Check that only the organelle rule explains new unknown rows."""
    step6 = load_step6()
    complete_genome = step6.compile_complete_genome_pattern()
    organelle = step6.compile_organelle_sequence_pattern()
    connection.execute(
        """
        CREATE TEMP TABLE new_unknown AS
        SELECT n.accession
        FROM (
            SELECT accession FROM new_db.record_locus
            WHERE locus_id = ? AND status = 'unknown'
        ) AS n
        ANTI JOIN (
            SELECT accession FROM old_db.record_locus
            WHERE locus_id = ? AND status = 'unknown'
        ) AS o USING (accession)
        """,
        [locus_ids[0], locus_ids[0]],
    )
    records = scalar(connection, "SELECT COUNT(*) FROM new_unknown")
    wrong_status, rows = connection.execute(
        """
        SELECT COUNT(*) FILTER (status <> 'unknown'), COUNT(*)
        FROM new_db.record_locus
        SEMI JOIN new_unknown USING (accession)
        """
    ).fetchone()
    old_rows = scalar(
        connection,
        """
        SELECT COUNT(*) FROM old_db.record_locus
        SEMI JOIN new_unknown USING (accession)
        """,
    )
    titles = [row[0] or "" for row in connection.execute(
        """
        SELECT title FROM new_db.records
        SEMI JOIN new_unknown USING (accession)
        """
    ).fetchall()]
    unexplained = [
        title for title in titles
        if complete_genome.search(title) or not organelle.search(title)
    ]
    net_new = sum(
        sign * scalar(
            connection,
            f"""
            SELECT COUNT(*) FROM {name}.record_locus
            WHERE status = 'unknown'
            """,
        )
        for name, sign in (("new_db", 1), ("old_db", -1))
    )
    assert len(locus_ids) == N_LOCI
    assert len(titles) == records
    assert wrong_status == 0 and old_rows == 0
    assert rows == net_new == records * N_LOCI
    assert not unexplained, unexplained[:TITLE_EXAMPLES]
    return {"records": records, "rows": rows, "unexplained_titles": 0}


def check_named_records(connection, ids: dict[str, int]) -> dict:
    """Check the records named in the task brief."""
    species = {
        name: connection.execute(
            f"""
            SELECT r.accession, r.title, p.status
            FROM {name}.records AS r
            JOIN {name}.taxid_locus AS t USING (taxid)
            LEFT JOIN {name}.record_locus AS p
                ON p.accession = r.accession AND p.locus_id = ?
            WHERE t.rank_species = ?
            ORDER BY r.accession
            """,
            [ids["matk"], NAMED_SPECIES],
        ).fetchall()
        for name in ("old_db", "new_db")
    }
    matk_count = int(scalar(
        connection,
        f"""
        SELECT COALESCE(SUM(locus_{ids["matk"]}), 0)
        FROM new_db.taxid_locus WHERE rank_species = ?
        """,
        [NAMED_SPECIES],
    ))
    accession = {
        name: connection.execute(
            f"""
            SELECT r.taxid, r.title, p.status, t.locus_{ids["coi"]}
            FROM {name}.records AS r
            JOIN {name}.taxid_locus AS t USING (taxid)
            LEFT JOIN {name}.record_locus AS p
                ON p.accession = r.accession AND p.locus_id = ?
            WHERE r.accession = ?
            """,
            [ids["coi"], NAMED_ACCESSION],
        ).fetchall()
        for name in ("old_db", "new_db")
    }
    result = {
        f"{NAMED_SPECIES} matK": species,
        f"{NAMED_SPECIES} matK count": matk_count,
        f"{NAMED_ACCESSION} COI": accession,
    }
    print(json.dumps(result, indent=2, ensure_ascii=False), flush=True)
    genomes = [row for row in species["new_db"] if row[2] == "unknown"]
    assert matk_count == 0
    assert len(genomes) == NAMED_GENOMES
    assert accession["old_db"][0][2] is None
    assert accession["new_db"][0][2] == "present"
    return result


def main():
    """Run every check and save the results."""
    args = parse_arguments()
    args.temp_dir.mkdir(exist_ok=True)
    sample = json.loads(
        args.sample_summary.read_text(encoding="utf-8")
    )["present_rows_by_locus"]
    connection = connect(args)

    try:
        ids = dict(connection.execute(
            "SELECT DISTINCT name, locus_id FROM new_db.loci"
        ).fetchall())
        old_ids = dict(connection.execute(
            "SELECT DISTINCT name, locus_id FROM old_db.loci"
        ).fetchall())
        assert ids == old_ids
        locus_ids = sorted(ids.values())

        results = {"totals": check_totals(connection)}
        print("Totals passed", flush=True)
        results["taxids"] = check_taxids(connection, locus_ids)
        print("TaxID counts passed", flush=True)
        results["loci"] = {}

        for name, locus_id in sorted(ids.items()):
            counts = check_locus(connection, locus_id)
            old, new = counts["old_db_present"], counts["new_db_present"]
            counts["gain_percent"] = round(100 * (new - old) / old, 2)
            counts["sample_gain_percent"] = round(
                100 * (sample[name]["new"] - sample[name]["old"])
                / sample[name]["old"], 2)
            results["loci"][name] = counts
            print(
                f"{name}: {old:,} -> {new:,} "
                f"(+{counts['gain_percent']}%, "
                f"sample +{counts['sample_gain_percent']}%)",
                flush=True,
            )

        results["its_missing"] = check_its(connection, ids)
        print("ITS rule passed", flush=True)
        results["new_unknown"] = check_new_unknown(connection, locus_ids)
        print(f"New unknown rows passed: {results['new_unknown']}",
              flush=True)
        results["named"] = check_named_records(connection, ids)
    finally:
        connection.close()

    with args.output.open("x", encoding="utf-8") as file:
        json.dump(results, file, indent=2, ensure_ascii=False)
        file.write("\n")

    print("All database checks passed", flush=True)


if __name__ == "__main__":
    main()
