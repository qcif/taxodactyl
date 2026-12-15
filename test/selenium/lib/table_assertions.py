"""Named table differences with a narrow policy for live DB record counts."""

import re

from lib.comparison import count_bounds
from lib.table_layout import TARGET_CELL_OFFSET

MISSING = "<missing>"
NA_COUNTS = ("", "-", "NA", "N/A")


def display_count(value):
    """Parse a displayed non-negative integer, including thousands
    separators."""
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    if isinstance(value, str) and re.fullmatch(
        r"(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)", value.strip()
    ):
        return int(value.strip().replace(",", ""))
    return None


def leaves(expected, observed, path=()):
    """Walk positional leaves without hiding missing rows or type
    differences."""
    if type(expected) is not type(observed):
        yield path, expected, observed
    elif isinstance(expected, dict):
        for key in sorted(expected.keys() | observed.keys()):
            if key not in expected or key not in observed:
                yield (
                    path + (key,),
                    expected.get(key, MISSING),
                    observed.get(key, MISSING),
                )
            else:
                yield from leaves(expected[key], observed[key], path + (key,))
    elif isinstance(expected, list):
        for index in range(max(len(expected), len(observed))):
            if index >= len(expected) or index >= len(observed):
                yield (
                    path + (index,),
                    (expected[index] if index < len(expected) else MISSING),
                    (observed[index] if index < len(observed) else MISSING),
                )
            else:
                yield from leaves(
                    expected[index], observed[index], path + (index,)
                )
    else:
        yield path, expected, observed


def lookup(value, path):
    """Look up context without confusing an absent row with an empty cell."""
    try:
        for token in path:
            value = value[token]
        return value
    except (IndexError, KeyError, TypeError):
        return MISSING


def row_identity(row):
    """Return a known table row's subject or a semantic dictionary identity."""
    if isinstance(row, dict):
        return (
            row.get("taxon") or row.get("title") or row.get("accession") or ""
        )
    if isinstance(row, list) and row and isinstance(row[0], str):
        return row[0]
    return ""


def field_label(path, expected, observed, field, metadata):
    """Attach table, old/new row identity and header to an unambiguous raw
    path."""
    raw = "".join(
        f"[{token}]" if isinstance(token, int) else f".{token}"
        for token in path
    ).lstrip(".")
    target = field == "target_rows"
    table_index = (
        path[0] if target and path and isinstance(path[0], int) else 0
    )
    table = metadata[table_index] if table_index < len(metadata) else {}
    row_path = path[:2] if target else path[:1]
    left = row_identity(lookup(expected, row_path))
    right = row_identity(lookup(observed, row_path))
    identity = (
        f"{left or MISSING} → {right or MISSING}" if left != right else left
    )
    header = ""
    column = None
    if target:
        if len(path) == 4 and path[2] == "cells":
            column = path[3] + TARGET_CELL_OFFSET
        elif len(path) == 3:
            column = {"taxon": 0, "match": 1}.get(path[2])
    elif len(path) == 2 and isinstance(path[1], int):
        column = path[1]
    columns = table.get("columns", [])
    if column is not None and column < len(columns):
        header = columns[column]
    role = table.get("title", "") or (
        ("Preliminary ID", "Taxa of Interest")[table_index]
        if target and table_index < 2
        else ""
    )
    labels = [str(label) for label in (role, identity, header) if label]
    return raw + (f" ({' / '.join(labels)})" if labels else "")


def table_differences(expected, observed, field, metadata=(), strict=False):
    """Compare every cell, applying tolerance only to target DB record
    leaves."""
    for path, left, right in leaves(expected, observed):
        label = field_label(path, expected, observed, field, metadata)
        count_cell = (
            field == "target_rows"
            and len(path) == 4
            and path[2:] == ("cells", 0)
        )
        if not count_cell:
            if type(left) is not type(right) or left != right:
                yield label, left, right
            continue
        baseline, actual = display_count(left), display_count(right)
        if baseline is None:
            if not (
                isinstance(left, str)
                and left in NA_COUNTS
                and type(left) is type(right)
                and left == right
            ):
                yield label, left, right
            continue
        low, high = count_bounds(baseline, strict)
        if actual is None or not low <= actual <= high:
            yield label, {"count": left, "allowed": [low, high]}, right
