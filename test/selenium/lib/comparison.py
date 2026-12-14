"""Shared scalar normalization and integer tolerance boundaries."""

import math

COUNT_FLEX = 0.1


def count_bounds(value, strict=False, flex=COUNT_FLEX):
    """Keep subtraction/addition rounding for the existing integer
    tolerance."""
    if strict:
        return value, value
    delta = abs(value) * flex
    return math.floor(value - delta), math.ceil(value + delta)


def normalize_whitespace(value):
    """Collapse display whitespace, passing non-string values through."""
    return " ".join(value.split()) if isinstance(value, str) else value
