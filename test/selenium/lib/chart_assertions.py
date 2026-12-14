"""Order-independent chart membership and fixed species count comparisons."""

import math
from collections import Counter

from lib.comparison import count_bounds, normalize_whitespace

CHART_TYPES = ("species_membership", "species_counts")


def names(values):
    """Normalize display whitespace without merging taxa or changing case."""
    return [normalize_whitespace(value) for value in values]


def mapping_problem(expected, observed):
    """Explain missing or malformed chart-level expectations and
    observations."""
    if not isinstance(expected, dict):
        return [("", "chart expectations", "missing or malformed expectation")]
    if not isinstance(observed, dict):
        return [("", "collected charts", "missing or malformed observation")]
    if any(
        not isinstance(key, str) or not key
        for value in (expected, observed)
        for key in value
    ):
        return [("", "stable chart identifiers", "malformed chart identifier")]
    return []


def membership_differences(expected, observed):
    """Report missing, unexpected and duplicate species once per chart."""
    problems = mapping_problem(expected, observed)
    if problems:
        return problems
    result = []
    for chart in sorted(expected.keys() | observed.keys()):
        if chart not in expected or chart not in observed:
            result.append((
                chart,
                "present" if chart in expected else "absent",
                "present" if chart in observed else "missing chart",
            ))
            continue
        left, right = expected[chart], observed[chart]
        if (chart.startswith("related/dbcov-plot")
                and isinstance(left, dict) and isinstance(right, list)):
            total = left.get("rows")
            if type(total) is not int or total < 0:
                result.append((chart, "reviewed row total", "missing total"))
            elif len(right) != total:
                result.append((chart + ".rows", total, len(right)))
            continue
        if not all(
            isinstance(value, list)
            and all(isinstance(name, str) and name.strip() for name in value)
            for value in (left, right)
        ):
            result.append(
                (chart, "species name lists", "malformed species membership")
            )
            continue
        left, right = names(left), names(right)
        duplicates_expected = sorted(
            name for name, count in Counter(left).items() if count > 1
        )
        if duplicates_expected:
            result.append((
                chart,
                "unique expected species",
                {"duplicates": duplicates_expected},
            ))
            continue
        difference = {
            "missing": sorted(set(left) - set(right)),
            "unexpected": sorted(set(right) - set(left)),
            "duplicates": sorted(
                name for name, count in Counter(right).items() if count > 1
            ),
        }
        if any(difference.values()):
            result.append((
                chart,
                {"missing": [], "unexpected": [], "duplicates": []},
                difference,
            ))
    return result


def valid_count(value):
    """Accept non-negative integer numbers, excluding booleans and strings."""
    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
        and math.isfinite(value)
        and value >= 0
        and int(value) == value
    )


def count_differences(expected, observed, within_flex, strict=False):
    """Compare selected species by name and retain named range diagnostics."""
    problems = mapping_problem(expected, observed)
    if problems:
        return problems
    result = []
    for chart, selected in expected.items():
        if not isinstance(selected, dict) or any(
            not isinstance(name, str) or not name.strip() for name in selected
        ):
            result.append(
                (chart, "named count expectations", "malformed expectation")
            )
            continue
        if len(set(names(selected))) != len(selected):
            result.append((
                chart,
                "unique selected species",
                "duplicate expected species",
            ))
            continue
        rows = observed.get(chart)
        if not isinstance(rows, list) or any(
            not isinstance(row, list)
            or len(row) != 2
            or not isinstance(row[0], str)
            for row in rows
        ):
            result.append((
                chart,
                {"selected_species": list(selected)},
                "missing chart or malformed count rows",
            ))
            continue
        for species, value in selected.items():
            label = f"{chart} ({species})"
            if not valid_count(value):
                result.append((label, "non-negative integer baseline", value))
                continue
            matches = [
                row[1]
                for row in rows
                if normalize_whitespace(row[0])
                == normalize_whitespace(species)
            ]
            low, high = count_bounds(value, strict)
            baseline = {"count": value, "allowed": [low, high]}
            if len(matches) != 1:
                result.append((
                    label,
                    baseline,
                    (
                        "missing selected species"
                        if not matches
                        else "duplicate selected species"
                    ),
                ))
                continue
            actual = matches[0]
            if not valid_count(actual) or (
                actual != value if strict else not within_flex(actual, value)
            ):
                result.append((label, baseline, actual))
    return result


def selected_counts_for_yaml(expected, observed):
    """Serialize observations for the same fixed species, without promotion."""
    if observed is None:
        return None
    result = {}
    for chart, rows in observed.items():
        selected = (
            expected.get(chart, {})
            if expected is not None
            else {
                rows[index][0]: None
                for index in sorted({0, (len(rows) - 1) // 2, len(rows) - 1})
                if rows
            }
        )
        result[chart] = {}
        for species in selected:
            matches = [
                count
                for name, count in rows
                if normalize_whitespace(name) == normalize_whitespace(species)
            ]
            if len(matches) > 1:
                raise ValueError(
                    f"{chart}: duplicate selected species {species}"
                )
            result[chart][species] = matches[0] if matches else None
    if expected is not None:
        for chart in expected.keys() - observed.keys():
            result[chart] = {species: None for species in expected[chart]}
    return result
