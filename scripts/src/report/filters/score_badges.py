"""Template filters for the hit grade and coverage badges."""

from src.blast.parse_xml import GRADE_FULL_LENGTH_NT

COVERAGE_SUCCESS_MIN = 0.9
COVERAGE_WARNING_MIN = 0.75
GRADE_SUCCESS_MIN = 90
GRADE_WARNING_MIN = 75


def threshold_bs_class(
    value: float,
    success_min: float,
    warning_min: float,
) -> str:
    """Return the Bootstrap class for a value scored against two thresholds."""
    if value >= success_min:
        return "success"
    if value >= warning_min:
        return "warning"
    return "danger"


def coverage_bs_class(coverage: float) -> str:
    """Return the Bootstrap class for a coverage fraction (0-1)."""
    return threshold_bs_class(
        coverage,
        COVERAGE_SUCCESS_MIN,
        COVERAGE_WARNING_MIN,
    )


def grade_bs_class(grade: float) -> str:
    """Return the Bootstrap class for a hit grade (0-100)."""
    return threshold_bs_class(grade, GRADE_SUCCESS_MIN, GRADE_WARNING_MIN)


def grade_tooltip(identity: float, longest_hsp_length: int) -> str:
    """Explain how a hit's grade was derived from its identity."""
    identity_text = f"Identity {identity * 100:.1f}%"
    if longest_hsp_length >= GRADE_FULL_LENGTH_NT:
        return (
            f"{identity_text}, not reduced: the longest continuous"
            f" alignment is {longest_hsp_length} nt"
        )
    return (
        f"{identity_text}, reduced because the longest continuous alignment"
        f" is {longest_hsp_length} nt (no reduction at"
        f" {GRADE_FULL_LENGTH_NT} nt or more)"
    )
