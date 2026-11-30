"""Compare live GenBank counts before and after a loci.json change.

Run from the repository root in scripts/venv, with USER_EMAIL and
NCBI_API_KEY unset and the contact address in ENTREZ_CONTACT_EMAIL.
The address is sent to NCBI but is never printed or saved. Results
aren't cached.
"""

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
EMAIL_VARIABLE = "ENTREZ_CONTACT_EMAIL"
SAMPLE_SIZE = 20
MAX_REQUESTS_PER_SYNONYM = 5
AMBIGUOUS = "ambiguous_synonyms"
NON_AMBIGUOUS = "non_ambiguous_synonyms"
TAXA = {
    7240: "Drosophila simulans",
    7107: "Spodoptera exigua",
    7159: "Aedes aegypti",
    5507: "Fusarium oxysporum",
    5599: "Alternaria alternata",
    4787: "Phytophthora infestans",
    3702: "Arabidopsis thaliana",
    4530: "Oryza sativa",
    317: "Pseudomonas syringae",
    2371: "Xylella fastidiosa",
    446: "Legionella pneumophila",
}

sys.path.insert(0, str(REPO_ROOT / "scripts"))

from Bio import Entrez  # noqa: E402
from src.entrez import genbank  # noqa: E402
from src.utils.locus import GENBANK_RESTRICTED_FIELDS, Locus  # noqa: E402
from src.utils.throttle import ENDPOINTS, Throttle  # noqa: E402


def parse_arguments():
    """Read command-line arguments."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--old-loci", type=Path, required=True)
    parser.add_argument("--new-loci", type=Path, required=True)
    parser.add_argument("--results-dir", type=Path, required=True)
    parser.add_argument(
        "--probe",
        action="store_true",
        help="Make one request, print the result, and stop.",
    )
    parser.add_argument(
        "--synonyms",
        nargs="+",
        help="Check only these synonyms and their loci.",
    )
    parser.add_argument(
        "--new-only",
        action="store_true",
        help="Skip the old taxon counts.",
    )
    parser.add_argument(
        "--max-requests",
        type=int,
        help="Stop before sending anything if more could be needed.",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Print the maximum number of requests, and stop.",
    )
    return parser.parse_args()


def configure_contact():
    """Set only the contact address, never an API key."""
    if genbank.config.user_email or genbank.config.ncbi_api_key:
        raise RuntimeError("Unset USER_EMAIL and NCBI_API_KEY first.")

    Entrez.email = os.environ[EMAIL_VARIABLE]
    Entrez.api_key = None


def request(endpoint, **kwargs):
    """Make an uncached request through the shared throttle."""
    def fetch(**parameters):
        handle = endpoint(**parameters)

        try:
            return Entrez.read(handle)
        finally:
            handle.close()

    return Throttle(ENDPOINTS.ENTREZ).with_retry(
        fetch, kwargs={"db": "nuccore", **kwargs})


def search(term: str, retmax: int = 0) -> dict:
    """Return the parts of an Entrez search needed for review."""
    result = request(Entrez.esearch, term=term, retmax=retmax)
    return {
        "count": int(result["Count"]),
        "ids": list(result["IdList"]),
        "translation": str(result.get("QueryTranslation", "")),
        "warnings": json.dumps(
            {
                key: result[key]
                for key in ("WarningList", "ErrorList")
                if key in result
            },
            ensure_ascii=False,
        ),
    }


def workflow_term(taxid: int, query: str) -> str:
    """Return the search term as fetch_gb_records() builds it."""
    return f"txid{taxid}[Organism]) AND ({query})"


def synonym_query(synonym: str, synonym_class: str) -> str:
    """Return the query text that one synonym adds."""
    if synonym_class == AMBIGUOUS:
        return " OR ".join(
            f"({synonym}[{field}])" for field in GENBANK_RESTRICTED_FIELDS
        )

    return f"({synonym})"


def find_added(
    old: dict,
    new: dict,
    only: list[str] | None,
) -> list[tuple[str, str, str]]:
    """Return the (locus, class, synonym) of each synonym to check."""
    return [
        (locus, synonym_class, synonym)
        for locus in new
        for synonym_class in (AMBIGUOUS, NON_AMBIGUOUS)
        for synonym in new[locus][synonym_class]
        if synonym not in old[locus][synonym_class]
        and (only is None or synonym in only)
    ]


def compare_taxa(
    old: dict,
    new: dict,
    changed: list[str],
    new_only: bool,
) -> list[dict]:
    """Compare old and new counts for each changed locus and taxon."""
    rows = []
    versions = {"new": new} if new_only else {"old": old, "new": new}

    for locus in changed:
        for taxid, name in TAXA.items():
            counts = {
                version: search(workflow_term(
                    taxid, Locus(locus, data[locus]).genbank_query_str
                ))["count"]
                for version, data in versions.items()
            }
            rows.append({
                "locus": locus,
                "taxid": taxid,
                "name": name,
                **counts,
                "queried_at": datetime.now(timezone.utc).isoformat(),
            })

        print(f"Compared {locus}", flush=True)

    return rows


def check_synonyms(
    old: dict,
    added: list[tuple[str, str, str]],
) -> tuple[list[dict], list[dict]]:
    """Test each added synonym and sample the records it adds."""
    rows = []
    titles = []
    organisms = " OR ".join(f"txid{taxid}[Organism]" for taxid in TAXA)

    for locus, synonym_class, synonym in added:
        old_query = Locus(locus, old[locus]).genbank_query_str
        query = synonym_query(synonym, synonym_class)
        added_query = f"({query}) NOT ({old_query})"
        alone = search(query)
        added_all = search(added_query, retmax=SAMPLE_SIZE)
        added_taxa = search(
            f"({organisms}) AND ({added_query})", retmax=SAMPLE_SIZE)
        rows.append({
            "locus": locus,
            "synonym": synonym,
            "class": synonym_class,
            "count": alone["count"],
            "added_all": added_all["count"],
            "added_in_taxa": added_taxa["count"],
            "translation": alone["translation"],
            "warnings": alone["warnings"],
            "queried_at": datetime.now(timezone.utc).isoformat(),
        })

        for scope, result in (("all", added_all), ("taxa", added_taxa)):
            if not result["ids"]:
                continue

            for item in request(
                Entrez.esummary, id=",".join(result["ids"])
            ):
                titles.append({
                    "locus": locus,
                    "synonym": synonym,
                    "scope": scope,
                    "accession": str(item["AccessionVersion"]),
                    "title": str(item["Title"]),
                })

        print(f"Checked {locus}: {synonym}", flush=True)

    return rows, titles


def write_csv(path: Path, rows: list[dict]):
    """Write rows to a new CSV file."""
    with path.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)


def main():
    """Run the Entrez check."""
    args = parse_arguments()
    old, new = (
        json.loads(path.read_text(encoding="utf-8"))
        for path in (args.old_loci, args.new_loci)
    )
    added = find_added(old, new, args.synonyms)

    if args.synonyms:
        missing = set(args.synonyms) - {item[2] for item in added}

        if missing:
            raise ValueError(f"Not added synonyms: {sorted(missing)}")

    changed = list(dict.fromkeys(item[0] for item in added))
    versions = 1 if args.new_only else 2
    maximum = (
        len(changed) * len(TAXA) * versions
        + len(added) * MAX_REQUESTS_PER_SYNONYM
    )
    print(
        f"{len(changed)} loci, {len(added)} synonyms, "
        f"up to {maximum} requests (not counting retries)",
        flush=True,
    )

    if args.dry_run:
        return

    if args.max_requests is not None and maximum > args.max_requests:
        raise RuntimeError("Too many requests could be needed.")

    configure_contact()

    if args.probe:
        locus = Locus("coi", new["coi"])
        result = search(workflow_term(7240, locus.genbank_query_str))
        print(json.dumps(result, indent=2, ensure_ascii=False))
        return

    args.results_dir.mkdir(parents=True)
    write_csv(
        args.results_dir / "taxon_counts.csv",
        compare_taxa(old, new, changed, args.new_only),
    )
    rows, titles = check_synonyms(old, added)
    write_csv(args.results_dir / "synonym_checks.csv", rows)

    if titles:
        write_csv(args.results_dir / "added_titles.csv", titles)


if __name__ == "__main__":
    main()
