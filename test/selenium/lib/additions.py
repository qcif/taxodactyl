"""Project newly covered values without reasserting legacy cells or flags."""

import re

from lib.report_helpers import coverage_subject
from lib.table_layout import COVERAGE_LAYOUTS, TARGET_CELL_OFFSET


def explanations(messages):
    """Keep outcome/reason text without the separately asserted flag code."""
    return [
        re.sub(r"^.*?Outcome: ", "Outcome: ", text)
        for text in messages
        if "Outcome:" in text
    ]


def overview_additions(value):
    """Retain new cells without duplicating the first TOI green tick.

    OverviewCollector._extract_toi_green_tick_first_row checks only the tick.
    A negative match must still have an explicit cross.
    """
    tables = value["tables"]
    return {
        "summary_rows": tables[0] if tables else [],
        "target_rows": [
            [
                {
                    "taxon": row[0],
                    "cells": row[TARGET_CELL_OFFSET:],
                    **(
                        {} if role == 1 and index == 0 and row[1] == "[yes]"
                        else {"match": row[1]}
                    ),
                }
                for index, row in enumerate(table)
                if len(row) > 1
            ]
            for role, table in enumerate(tables[1:])
        ],
        "explanations": explanations(
            value["messages"]
            + [row[0] for table in tables for row in table if len(row) == 1]
        ),
    }


def candidate_additions(value):
    """Keep analysis settings and reasoning outside legacy count/flag cells."""
    tables = value["tables"]
    return {
        "analysis_settings": tables[0] if tables else [],
        "explanations": explanations(value["messages"]),
    }


def membership(value):
    """Check row membership and order without shadowing legacy cell values."""
    return [row[0] for row in value if row]


def hit_additions(rows, details):
    """Count all hits and retain selected rows, the last row and details."""
    fixed = {detail["accession"] for detail in details}
    return {
        "row_count": len(rows),
        "selected_rows": [
            row for rank, row in enumerate(rows[1:], 2)
            if rank == len(rows) or row[1] in fixed
        ],
        "selected_details": details,
    }


def publication_subject(item):
    """Extract the candidate name from a publication modal title."""
    return item["title"].split(" - ", 1)[-1]


def publication_additions(value):
    """Keep source associations and flag 4 without duplicating source
    counts."""
    return {
        "sources": value["sources"],
        "flag4": value["flags"],
        "explanations": [
            re.sub(r" \(Found .*? sources?\)$", "", text)
            for text in explanations(value["messages"])
        ] if value["sources"] else value["messages"],
    }


def coverage_additions(value):
    """Keep new section states, country results, chart tails and map
    outcomes."""
    result = {"maps": value["maps"]}
    section_messages = [
        text
        for section in ("target", "related", "country")
        for text in value[section].get("messages", [])
    ]
    result["messages"] = [
        text for text in value["messages"] if text not in section_messages
    ]
    for name in ("target", "related", "country"):
        source = value[name]
        section = {"present": source["present"]}
        if source["present"]:
            section["heading"] = source["heading"]
            if name == "country":
                section["flag3"] = [
                    match.group(0)
                    for text in source["messages"]
                    for match in re.finditer(r"Flag 5\.3[A-Z]+", text)
                ]
                section["numbers"] = source["numbers"]
            elif name == "related":
                section["coverage_percent"] = [
                    match.group(0)
                    for text in source["numbers"]
                    for match in re.finditer(r"[0-9.]+%", text)
                ]
            section["messages"] = [
                re.sub(r"^Flag [0-9.]+[A-Z]+: ?", "", text)
                for text in source["messages"]
                if name != "country" or text.startswith("Flag ")
            ]
        result[name] = section
    return result


def coverage_targets(overview, candidates):
    """Retain every role/target row, including targets with no modal."""
    result = []
    for role, table in zip(("pmi", "toi"), overview["tables"][1:]):
        state_column, minimum_cells = COVERAGE_LAYOUTS[role]
        result.extend(
            {"role": role, "taxon": row[0], "state": row[state_column]}
            for row in table
            if len(row) >= minimum_cells
        )
    tables = candidates["tables"]
    if len(tables) > 2:
        state_column, minimum_cells = COVERAGE_LAYOUTS["candidate"]
        result.extend(
            {"role": "candidate", "taxon": row[0], "state": row[state_column]}
            for row in tables[2]
            if len(row) >= minimum_cells
        )
    return result


def observe_group_details(report, component, group, values):
    """Associate new observations by taxon without changing legacy row
    order."""
    rows = getattr(getattr(report, component), group)
    if component == "publication_modal":
        names = {getattr(row, "_name", "") for row in rows}
        for item in values:
            name = publication_subject(item)
            if name not in names:
                report.extend_group(component, group, name=name)
                names.add(name)
    for index, row in enumerate(rows):
        title = getattr(row, "title", None)
        expected = title.expected if title is not None else None
        if expected is None and title is not None:
            expected = title.observed
        name = (
            coverage_subject(expected)
            if component == "database_coverage"
            else getattr(row, "_name", "")
        )
        found = next(
            (
                item
                for item in values
                if (
                    coverage_subject(item["title"])
                    if component == "database_coverage"
                    else publication_subject(item)
                )
                == name
            ),
            None,
        )
        details = (
            {"present": False}
            if found is None
            else (
                coverage_additions(found)
                if component == "database_coverage"
                else publication_additions(found)
            )
        )
        report.set_observed(
            component, {"details": details}, group=group, index=index
        )
        if component == "database_coverage":
            observations = (
                coverage_charts(found)
                if found is not None
                else {"chart_species": None, "chart_counts": None}
            )
            report.set_observed(
                component, observations, group=group, index=index
            )


def coverage_charts(value):
    """Keep chart identity and every observed row for named comparisons."""
    charts = {}
    for section in ("related", "country"):
        for chart in value[section].get("charts", []):
            key = f"{section}/{chart['id']}"
            if key in charts:
                raise ValueError(f"Duplicate coverage chart {key}")
            charts[key] = chart["rows"]
    return {
        "chart_species": {
            key: [row[0] for row in rows] for key, rows in charts.items()
        },
        "chart_counts": charts,
    }
