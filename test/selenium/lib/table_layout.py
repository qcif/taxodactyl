"""Column positions in conclusions/{pmi,toi}-table.html and candidates.

Target cells omit the Taxon and Match columns. Coverage layouts give the
Coverage report / Database coverage column and minimum full row width.
Exclude single-cell NA messages but keep full rows with an NA badge.
The candidate table has 10 columns in BLAST reports and 8 in BOLD reports;
Coverage is second to last in both, so it is indexed from the end.
"""

TARGET_CELL_OFFSET = 2
COVERAGE_LAYOUTS = {
    "pmi": (4, 6),
    "toi": (4, 6),
    "candidate": (-2, 8),
}
