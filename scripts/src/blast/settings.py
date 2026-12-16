"""Validation for BLAST retrieval and context selection settings."""


def positive_hit_cap(value):
    """Accept positive integers without truncating fractional input."""
    message = "blast_max_target_seqs must be an integer >= 1"
    try:
        result = int(str(value))
    except (ValueError, TypeError):
        raise ValueError(message) from None
    if result < 1:
        raise ValueError(message)
    return result


def context_identity(value):
    """Accept a finite identity fraction, including both endpoints."""
    message = "blast_context_min_identity must be a finite number in [0, 1]"
    try:
        result = float(value)
    except (ValueError, TypeError):
        raise ValueError(message) from None
    if isinstance(value, bool) or not 0 <= result <= 1:
        raise ValueError(message)
    return result
