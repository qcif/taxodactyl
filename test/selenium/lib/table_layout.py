"""Column positions in conclusions/{pmi,toi}-table.html and candidates.

Target cells omit the Taxon and Match columns. Coverage layouts give the
Coverage report / Database coverage column and minimum full row width.
Exclude single-cell NA messages but keep full rows with an NA badge.
"""

TARGET_CELL_OFFSET = 2
COVERAGE_LAYOUTS = {
    "pmi": (4, 6),
    "toi": (4, 6),
    "candidate": (6, 8),
}
