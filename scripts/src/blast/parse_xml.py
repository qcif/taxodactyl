"""Parse BLAST XML output to JSON format and extract FASTA sequences."""

import logging
import math

from Bio.Blast import NCBIXML
from Bio.Seq import Seq
from Bio.SeqRecord import SeqRecord

logger = logging.getLogger(__name__)

GRADE_MIN_LENGTH_NT = 30
GRADE_FULL_LENGTH_NT = 300
GRADE_COVERAGE_WEIGHT = 0.2
GRADE_LENGTH_WEIGHT = 0.1


def calculate_hit_bitscore(hsps):
    """Calculate the total scores of all hsps for a hit."""
    return sum(hsp.bits for hsp in hsps)


def calculate_hit_e_value(hit, effective_search_space):
    """Calculate the e_value for a hit."""
    if len(hit.hsps) == 1:
        return hit.hsps[0].expect
    return effective_search_space * 2 ** (-sum(hsp.bits for hsp in hit.hsps))


def calculate_hit_identity(hsps):
    """Calculate the total identity of all hsps for a hit."""
    total_hsps_identity = sum(hsp.identities for hsp in hsps)
    total_hsp_align_length = sum(
        hsp.align_length for hsp in hsps
    )
    hit_identity = round(
        total_hsps_identity / total_hsp_align_length,
        3,
    )
    return min(hit_identity, 1) if total_hsp_align_length > 0 else 0


def _coverage_fraction(aligned_length: int, total_length: int) -> float:
    """Return aligned / total to 3 dp, capped at 1; 0 if total is 0."""
    return min(round(
        aligned_length / total_length,
        3,
    ), 1) if total_length > 0 else 0


def calculate_hit_query_coverage(alignment_length, query_length):
    """Calculate query coverage as a percentage."""
    return _coverage_fraction(alignment_length, query_length)


def calculate_hit_subject_coverage(
    subject_alignment_length: int,
    subject_length: int,
) -> float:
    """Calculate the fraction of the subject covered by the alignment."""
    return _coverage_fraction(subject_alignment_length, subject_length)


def _merged_interval_length(intervals: list[tuple[int, int]]) -> int:
    """Count positions covered by the union of inclusive intervals.

    Intervals may be given in either direction (start > end on the minus
    strand); overlapping intervals are counted once.
    """
    regions = sorted(
        (min(start, end), max(start, end))
        for start, end in intervals
    )
    merged_regions = []
    for start, end in regions:
        if not merged_regions or merged_regions[-1][1] < start:
            merged_regions.append((start, end))
        else:
            merged_regions[-1] = (
                merged_regions[-1][0],
                max(merged_regions[-1][1], end),
            )

    return sum(
        end - start + 1
        for start, end in merged_regions
    )


def calculate_alignment_length(hsps: list[NCBIXML.HSP]) -> int:
    """Count query positions covered by the hit's HSPs."""
    return _merged_interval_length([
        (hsp.query_start, hsp.query_end)
        for hsp in hsps
    ])


def calculate_subject_alignment_length(hsps: list[NCBIXML.HSP]) -> int:
    """Count subject positions covered by the hit's HSPs."""
    return _merged_interval_length([
        (hsp.sbjct_start, hsp.sbjct_end)
        for hsp in hsps
    ])


def calculate_longest_hsp_length(hsps: list[NCBIXML.HSP]) -> int:
    """Return the largest HSP alignment length of a hit."""
    return max((hsp.align_length for hsp in hsps), default=0)


def calculate_grade_length_score(longest_hsp_length: int) -> float:
    """Score the longest HSP from 0 to 1 on a log scale.

    0 at or below GRADE_MIN_LENGTH_NT, 1 at or above GRADE_FULL_LENGTH_NT.
    """
    if longest_hsp_length <= GRADE_MIN_LENGTH_NT:
        return 0.0
    return min(
        math.log(longest_hsp_length / GRADE_MIN_LENGTH_NT)
        / math.log(GRADE_FULL_LENGTH_NT / GRADE_MIN_LENGTH_NT),
        1.0,
    )


def calculate_hit_grade(
    identity: float,
    query_coverage: float,
    subject_coverage: float,
    longest_hsp_length: int,
) -> float:
    """Score a hit from 0 to 100: identity, reduced for partial alignments.

    Up to GRADE_COVERAGE_WEIGHT is taken off for the uncovered part of the
    query or subject, whichever is better covered, and up to
    GRADE_LENGTH_WEIGHT for a short longest HSP.
    """
    coverage = max(query_coverage, subject_coverage)
    length_score = calculate_grade_length_score(longest_hsp_length)
    factor = (
        1
        - GRADE_COVERAGE_WEIGHT * (1 - coverage)
        - GRADE_LENGTH_WEIGHT * (1 - length_score)
    )
    return round(identity * 100 * factor, 1)


def _get_printed_alignment(hsp, length=80):
    """Wrap query, subject and midline strings into a printable alignment."""
    def string_chunk(sequence, chunk_size=10):
        return " ".join(
            sequence[i:i + chunk_size]
            for i in range(0, len(sequence), chunk_size)
        )

    alignment_str = ""
    for i in range(0, len(hsp.query), length):
        digits = max(
            len(str(hsp.query_start + i)),
            len(str(hsp.sbjct_start + i)),
        )
        pad = digits + 8
        query = string_chunk(hsp.query[i:i + length])
        subject = string_chunk(hsp.sbjct[i:i + length])
        midline = string_chunk(hsp.match[i:i + length])
        alignment_str += (
            f"Query  {str(hsp.query_start + i).rjust(digits)} {query}\n")
        alignment_str += f"{' ' * pad}{midline}\n"
        alignment_str += (
            f"Sbjct  {str(hsp.sbjct_start + i).zfill(digits)} {subject}\n\n")

    return alignment_str


def parse_hit_def(hit_def: str) -> str:
    """Parse hit definition and remove synonym identifiers."""
    return hit_def.split('>')[0].strip()


def parse_blast_xml(blast_xml_path: str) -> tuple[
    list[dict],
    list[list[SeqRecord]],
]:
    """Parse BLAST XML output file and extract information about alignments."""
    with open(blast_xml_path, "r") as handle:
        blast_records = NCBIXML.parse(handle)
        results = []
        fasta_results = []

        for i, blast_record in enumerate(blast_records):
            fastas = []
            query_record = {
                "query_title": blast_record.query,
                "query_length": blast_record.query_length,
                "hits": []
            }
            effective_search_space = blast_record.effective_search_space

            for alignment in blast_record.alignments:
                hit_score = calculate_hit_bitscore(alignment.hsps)
                hit_e_value = calculate_hit_e_value(
                    alignment,
                    effective_search_space)
                hit_identity = calculate_hit_identity(
                    alignment.hsps
                )
                alignment_length = calculate_alignment_length(alignment.hsps)
                hit_query_coverage = calculate_hit_query_coverage(
                    alignment_length,
                    blast_record.query_length,
                )
                subject_alignment_length = (
                    calculate_subject_alignment_length(alignment.hsps))
                hit_subject_coverage = calculate_hit_subject_coverage(
                    subject_alignment_length,
                    alignment.length,
                )
                longest_hsp_length = calculate_longest_hsp_length(
                    alignment.hsps)
                hit_def_stripped = parse_hit_def(alignment.hit_def)
                hit_record = {
                    "hit_id": alignment.hit_id,
                    "hit_subject": hit_def_stripped,
                    "accession": alignment.accession,
                    "alignment_length": alignment_length,
                    "subject_length": alignment.length,  # poor naming Bio?
                    "query_coverage": hit_query_coverage,
                    "subject_alignment_length": subject_alignment_length,
                    "subject_coverage": hit_subject_coverage,
                    "longest_hsp_length": longest_hsp_length,
                    "bitscore": hit_score,
                    "e_value": hit_e_value,
                    "identity": hit_identity,
                    "grade": calculate_hit_grade(
                        hit_identity,
                        hit_query_coverage,
                        hit_subject_coverage,
                        longest_hsp_length,
                    ),
                    "hsps": [],
                }

                for hsp in alignment.hsps:
                    hsp_record = {
                        "bitscore": hsp.bits,
                        "e_value": hsp.expect,
                        "identity": round(
                            hsp.identities / hsp.align_length,
                            3,
                        ),
                        "identities": hsp.identities,
                        "strand_query": hsp.strand[0],
                        "strand_subject": hsp.strand[1],
                        "gaps": hsp.gaps,
                        "query_start": hsp.query_start,
                        "query_end": hsp.query_end,
                        "subject_start": hsp.sbjct_start,
                        "subject_end": hsp.sbjct_end,
                        "alignment_length": hsp.align_length,
                        "alignment": _get_printed_alignment(hsp),
                    }
                    hit_record["hsps"].append(hsp_record)

                fastas.append(SeqRecord(
                    Seq(hsp.sbjct),
                    id=alignment.accession,
                    description=hit_def_stripped))
                query_record["hits"].append(hit_record)

            if not query_record["hits"]:
                logger.info(
                    "No BLAST hits found for query"
                    f" [{query_record['query_title']}]"
                )

            # Re-order hits by identity
            query_record["hits"].sort(
                key=lambda x: x["identity"],
                reverse=True,
            )

            logger.info(f"Query [{i}] - collected {len(query_record["hits"])}"
                        f" BLAST hits")
            fasta_results.append(fastas)
            results.append(query_record)

    return results, fasta_results
