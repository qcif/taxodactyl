"""Template filters for the hit grade and coverage badges."""

import math

COVERAGE_SUCCESS_MIN = 0.9
COVERAGE_WARNING_MIN = 0.75

GRADE_COLOUR_MAX = 100
GRADE_COLOUR_MIN = 75
GRADE_COLOUR_CURVE = 5
GRADE_HUE_MAX = 120
GRADE_HUE_MIN = 0
GRADE_SATURATION = "75%"
GRADE_LIGHTNESS = "80%"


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


def grade_colour_scale(grade: float) -> float:
    """Place a hit grade on the badge colour scale, from 0 (red) to 1 (green).

    The scale is logarithmic in the distance below GRADE_COLOUR_MAX, so a
    one-point drop near the top changes colour about as much as several
    points lower down. GRADE_COLOUR_CURVE sets how strong that effect is:
    larger values make the scale closer to linear.
    """
    shortfall = min(
        max(GRADE_COLOUR_MAX - grade, 0),
        GRADE_COLOUR_MAX - GRADE_COLOUR_MIN,
    )
    full_range = GRADE_COLOUR_MAX - GRADE_COLOUR_MIN
    return 1 - (
        math.log1p(shortfall / GRADE_COLOUR_CURVE)
        / math.log1p(full_range / GRADE_COLOUR_CURVE)
    )


def grade_colour(grade: float) -> str:
    """Return the CSS background colour for a hit grade badge."""
    position = grade_colour_scale(grade)
    hue = GRADE_HUE_MIN + (GRADE_HUE_MAX - GRADE_HUE_MIN) * position
    return f"hsl({hue:.0f}, {GRADE_SATURATION}, {GRADE_LIGHTNESS})"
