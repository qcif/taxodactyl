"""Failure semantics for complete report-value assertions."""

import csv
import io
import json
import os
import subprocess
import sys
from html import unescape
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
import testkit
from conftest import _drift_records, pytest_runtest_makereport
from lib import complete as complete_module
from lib.additions import hit_additions
from lib.comparison import count_bounds
from lib.complete import hit_selection
from lib.promote import promote_charts
from lib.render import render_csv, render_html, render_summary
from lib.report import Assertion, Report, exact_differences, parse_yaml
from lib.report_helpers import coverage_subject
from testkit import cmd_render


def exact(expected, observed):
    """Build an exact assertion without any production extraction logic."""
    assertion = Assertion(
        {"id": "rows", "type": "exact", "value": expected},
        "blast_modal",
        "sample",
    )
    assertion.set_observed(observed)
    return assertion


@pytest.mark.parametrize(
    "expected,observed",
    [
        ([], []),
        ({"a": []}, {"a": []}),
        (False, False),
        ("", ""),
        ([["taxon", 1]], [["taxon", 1]]),
    ],
)
def test_exact_accepts_complete_values(expected, observed):
    """Empty and false values are real expectations."""
    assert not exact(expected, observed).is_drifted()


@pytest.mark.parametrize(
    "expected,observed",
    [
        ([], ["extra"]),
        (["a"], []),
        (["a"], ["a", "a"]),
        (["a", "b"], ["b", "a"]),
        (["a"], ["abc"]),
        ({"taxon": 1}, {"other": 1}),
        ({"taxon": 1}, {"taxon": "1"}),
        ([], None),
        (None, []),
        (None, None),
        (False, 0),
    ],
)
def test_exact_rejects_incomplete_or_changed_values(expected, observed):
    """Missing observations and membership, order, type changes fail."""
    assertion = exact(expected, observed)
    assert assertion.is_drifted()
    with pytest.raises(AssertionError):
        assertion.assert_value()


def test_exact_round_trip(tmp_path):
    """Structured values retain their types through fixture serialization."""
    field = "selected_rows"
    assertion = exact({"species": [["a", 0]], "empty": []}, None)
    assertion.assertion_id = field
    report = Report("sample", [assertion])
    path = tmp_path / "sample.yaml"
    report.to_yaml(path, source="expected")
    restored = parse_yaml(path)
    assert getattr(restored.blast_modal, field).expected == assertion.expected


def test_legacy_list_semantics_unchanged():
    """Legacy substring expectations continue to behave as before."""
    assertion = Assertion(
        {"id": "old", "type": "list", "value": ["a"]}, "overview_tab", "sample"
    )
    assertion.set_observed(["abc", "extra"])
    assert not assertion.is_drifted()


def test_missing_complete_component_fails(tmp_path):
    """Omitting the new component cannot silently remove coverage."""
    path = tmp_path / "missing.yaml"
    path.write_text("sample_id: sample\ncomponents: []\n")
    report = parse_yaml(path)
    with pytest.raises(AssertionError):
        report.assert_all()


def test_missing_complete_field_fails(tmp_path):
    """Omitting one expected field must leave a failing required assertion."""
    path = tmp_path / "missing.yaml"
    path.write_text(
        "sample_id: sample\ncomponents:\n- id: blast_modal\n  assertions: []\n"
    )
    report = parse_yaml(path)
    assert report.blast_modal.row_count.is_drifted()


def test_exact_type_cannot_be_weakened(tmp_path):
    """A partial-match fixture type cannot override the strict schema."""
    path = tmp_path / "weak.yaml"
    path.write_text(
        "sample_id: sample\ncomponents:\n- id: blast_modal\n  assertions:\n  -"
        " id: row_count\n    type: contains\n    value: x\n"
    )
    with pytest.raises(ValueError, match="must use exact"):
        parse_yaml(path)


def test_exact_diagnostics_include_identity():
    """The changed leaf is reported with the accession identifying its row."""
    differences = list(
        exact_differences(
            [{"accession": "ABC", "taxonomy": {"species": "old"}}],
            [{"accession": "ABC", "taxonomy": {"species": "new"}}],
        )
    )
    assert differences == [("[0] (ABC).taxonomy.species", "old", "new")]


def test_grouped_exact_fields_round_trip(tmp_path):
    """Root membership and named row details survive grouped serialization."""
    report = Report.from_schema("sample")
    report.database_coverage.targets.raw_value = [
        {"role": "pmi", "taxon": "A"}
    ]
    row = report.extend_group("database_coverage", "pmi", name="A")
    row.details.raw_value = {"country": {"species": [["A", 2]]}}
    path = tmp_path / "group.yaml"
    report.to_yaml(path, source="expected")
    restored = parse_yaml(path)
    assert restored.database_coverage.targets.expected == [
        {"role": "pmi", "taxon": "A"}
    ]
    assert restored.database_coverage.pmi[0].details.expected == {
        "country": {"species": [["A", 2]]}
    }
    assert restored.database_coverage.pmi[0]._name == "A"


def test_missing_group_details_fails(tmp_path):
    """A row cannot silently drop its exact coverage observations."""
    path = tmp_path / "group.yaml"
    path.write_text(
        "sample_id: sample\ncomponents:\n- id: database_coverage\n  pmi:\n  -"
        " name: A\n    assertions: []\n"
    )
    report = parse_yaml(path)
    assert report.database_coverage.pmi[0].details.is_drifted()


def test_all_sample_selections_match_fixture_membership():
    """Every core fixture pins the promised number and identity of detail
    hits."""
    expected_dir = Path(__file__).resolve().parent / "expected"
    paths = sorted(expected_dir.glob("*.yaml"))
    assert len(paths) == 20
    for path in paths:
        report = parse_yaml(path)
        selection = hit_selection(report.sample_id)
        modal = report.blast_modal
        assert not hasattr(modal, "accessions")
        count = modal.row_count.expected
        fixed = {entry["rank"]: entry["accession"] for entry in selection}
        assert len(fixed) == len(selection) == min(20, count)
        assert all(1 <= rank <= count for rank in fixed)
        assert modal.accession.expected == fixed[1]
        labels = [
            "Domain", "Kingdom", "Phylum", "Class",
            "Order", "Family", "Genus", "Species",
        ]
        assert all(not hasattr(modal, name.lower()) for name in labels)
        for detail in modal.selected_details.expected:
            assert [name for name, value in detail["taxonomy"]] == labels
        rows = modal.selected_rows.expected
        assert [int(row[0]) for row in rows] == sorted(
            (set(fixed) | {count}) - {1}
        )
        for row in rows:
            rank = int(row[0])
            if rank in fixed:
                assert row[1] == fixed[rank]
        assert len({row["accession"] for row in selection}) == len(selection)
        assert [
            {"rank": row["rank"], "accession": row["accession"]}
            for row in report.blast_modal.selected_details.expected
        ] == selection


def test_later_chart_maximum_is_not_treated_as_legacy():
    """A selected maximum in a later chart is still checked by species."""
    assertion = chart_assertion(
        "species_counts",
        {"related/second": {"B": 100}},
        {"related/first": [["A", 4]], "related/second": [["B", 111]]},
    )
    assert assertion.is_drifted()
    assert assertion.differences()[0][1]["allowed"] == [90, 110]


def chart_assertion(kind, expected, observed):
    """Build a typed chart assertion from controlled inputs."""
    assertion = Assertion(
        {"id": "chart", "type": kind, "value": expected},
        "database_coverage",
        "sample",
    )
    assertion.set_observed(observed)
    return assertion


def test_species_membership_is_unordered_and_grouped():
    """Reordering passes and membership drift reports names once."""
    assertion = chart_assertion(
        "species_membership",
        {"related/chart": ["A", "B"]},
        {"related/chart": ["B", "A"]},
    )
    assert not assertion.is_drifted()
    assertion.set_observed({"related/chart": ["B", "C"]})
    assert assertion.is_drifted()
    differences = assertion.differences()
    assert len(differences) == 1
    assert differences[0][2] == {
        "missing": ["A"],
        "unexpected": ["C"],
        "duplicates": [],
    }


@pytest.mark.parametrize(
    "observed",
    [None, {}, {"country/chart": ["A"]}, {"related/chart": ["A", "A"]}],
)
def test_species_membership_rejects_missing_wrong_chart_and_duplicates(
    observed,
):
    """Missing observations, wrong associations and duplicate names fail."""
    assert chart_assertion(
        "species_membership", {"related/chart": ["A"]}, observed
    ).is_drifted()


@pytest.mark.parametrize(
    "expected,observed,passes",
    [
        (0, 0, True),
        (0, 1, False),
        (1, 0, True),
        (1, 2, True),
        (1, 3, False),
        (5, 4, True),
        (5, 6, True),
        (5, 3, False),
        (5, 7, False),
        (100, 90, True),
        (100, 110, True),
        (100, 89, False),
        (100, 111, False),
        (1, -1, False),
        (5, None, False),
        (5, "5", False),
        (5, True, False),
        (5, 5.5, False),
    ],
)
def test_sampled_counts_use_existing_integer_tolerance(
    expected, observed, passes
):
    """Named count checks use the existing rounded inclusive bounds."""
    assertion = chart_assertion(
        "species_counts",
        {"related/chart": {"A": expected}},
        {"related/chart": [["B", 999], ["A", observed]]},
    )
    assert assertion.is_drifted() is not passes
    assert assertion.flex == 0.1


def test_sampled_counts_ignore_unselected_counts_but_keep_species_identity():
    """New or reordered rows never retarget an existing count assertion."""
    assertion = chart_assertion(
        "species_counts",
        {"related/chart": {"A": 100}},
        {"related/chart": [["B", 1000], ["A", 105]]},
    )
    assert not assertion.is_drifted()
    assert assertion.is_drifted(strict=True)
    assertion.set_observed({"related/chart": [["B", 100]]})
    assert assertion.is_drifted()
    assert "A" in assertion.differences()[0][0]


@pytest.mark.parametrize("kind", ["species_membership", "species_counts"])
def test_chart_empty_and_missing_are_distinct(kind):
    """An empty chart contract passes only with a collected empty result."""
    assert not chart_assertion(kind, {}, {}).is_drifted()
    assert chart_assertion(kind, {}, None).is_drifted()
    assert chart_assertion(kind, None, {}).is_drifted()


def test_chart_contract_round_trip_and_review(tmp_path):
    """Typed chart fields retain fixed names and tolerance in YAML and
    review."""
    report = Report.from_schema("sample")
    row = report.extend_group("database_coverage", "pmi", name="Target")
    row.chart_species.raw_value = {"related/chart": ["A", "B"]}
    row.chart_counts.raw_value = {"related/chart": {"A": 100}}
    path = tmp_path / "charts.yaml"
    report.to_yaml(path, source="expected")
    restored = parse_yaml(path)
    row = restored.database_coverage.pmi[0]
    assert row.chart_counts.expected == {"related/chart": {"A": 100}}
    assert row.chart_counts.flex == 0.1
    row.chart_species.set_observed({"related/chart": ["B", "C"]})
    row.chart_counts.set_observed({"related/chart": [["A", 111], ["C", 200]]})
    partial = Report("sample", [row.chart_species, row.chart_counts])
    partial.database_coverage.pmi = [row]
    partial.database_coverage.toi = []
    partial.database_coverage.candidate = []
    records = [
        r
        for r in _drift_records(partial)
        if r["type"] in ("species_counts", "species_membership")
    ]
    assert len(records) == 2
    page = render_html({
        "results": [{
            "sample_id": "sample",
            "outcome": "failed",
            "drifted": records,
        }]
    })
    assert "missing" in page and "unexpected" in page and "allowed" in page
    assert row.chart_counts.observed_for_yaml() == {
        "related/chart": {"A": 111}
    }


@pytest.mark.parametrize(
    "names", [[], ["A"], ["A", "B"], ["A", "B", "C"], ["A", "B", "C", "D"]]
)
def test_ingest_selection_cardinality(names):
    """Initial selection covers small charts without selecting a species
    twice."""
    assertion = chart_assertion(
        "species_counts",
        None,
        {"related/chart": [[name, 10] for name in names]},
    )
    selected = assertion.observed_for_yaml()["related/chart"]
    assert len(selected) == min(3, len(names))
    if names:
        assert list(selected) == list(
            dict.fromkeys([names[0], names[(len(names) - 1) // 2], names[-1]])
        )


def test_coverage_fixture_selections_are_complete_and_fixed():
    """Only repeated related targets may omit full membership."""
    paths = sorted(
        (Path(__file__).resolve().parent / "expected").glob("*.yaml")
    )
    assert len(paths) == 20
    for path in paths:
        report = parse_yaml(path)
        seen = set()
        for role in ("pmi", "toi", "candidate"):
            for row in getattr(report.database_coverage, role):
                target = coverage_subject(row.title.expected)
                assert row.chart_counts.flex == 0.1
                assert (
                    row.chart_counts.expected.keys()
                    == row.chart_species.expected.keys()
                )
                for chart, species in row.chart_species.expected.items():
                    counts = row.chart_counts.expected[chart]
                    key = target.casefold()
                    related = chart.startswith("related/dbcov-plot")
                    repeated = related and key in seen
                    if related:
                        seen.add(key)
                    if repeated:
                        assert set(species) == {"rows"}
                        assert len(counts) == min(3, species["rows"])
                    else:
                        assert isinstance(species, list)
                        assert len(counts) == min(3, len(species))
                        assert set(counts) <= set(species)
        assert "chart_promotions" not in report.provenance
        assert "chart_selection" not in report.provenance["database_coverage"]


def target_assertion(expected, observed):
    """Build the scoped overview table assertion with independent values."""
    assertion = Assertion(
        {"id": "target_rows", "type": "target_rows", "value": expected},
        "overview_tab",
        "sample",
    )
    assertion.set_observed(observed)
    assertion.table_metadata = [{
        "title": "Preliminary ID",
        "columns": ["Taxon", "Confirmed?", "DB records", "Genus coverage"],
    }]
    return assertion


@pytest.mark.parametrize(
    "expected,observed,passes",
    [
        (100, 90, True),
        (100, 110, True),
        (100, 111, False),
        (0, 1, False),
        (1, 2, True),
        (5, 6, True),
        (5, 7, False),
    ],
)
def test_target_record_tolerance(expected, observed, passes):
    """Only database count leaves use rounded ten-percent boundaries."""
    assertion = target_assertion(
        [[{"taxon": "A", "cells": [str(expected), "35%"]}]],
        [[{"taxon": "A", "cells": [str(observed), "35%"]}]],
    )
    assert assertion.is_drifted() is not passes
    assert assertion.is_drifted(strict=True)
    if not passes:
        path, baseline, actual = assertion.differences()[0]
        assert (
            "A" in path and "DB records" in path and "Preliminary ID" in path
        )
        assert baseline["allowed"] and actual == str(observed)


@pytest.mark.parametrize("observed", ["-1", "1.5", "bad", None, True])
def test_target_record_invalid_counts(observed):
    """Malformed and missing counts never receive a numeric tolerance."""
    assertion = target_assertion(
        [[{"taxon": "A", "cells": ["100", "35%"]}]],
        [[{"taxon": "A", "cells": [observed, "35%"]}]],
    )
    assert assertion.is_drifted()


def test_target_neighbors_and_markers_remain_exact():
    """Names, percentages, missing rows and NA remain meaningful assertions."""
    baseline = [[{"taxon": "A", "cells": ["-", "35%"]}]]
    assert not target_assertion(baseline, baseline).is_drifted()
    for actual in (
        [[{"taxon": "A", "cells": ["0", "35%"]}]],
        [],
        [[{"taxon": "B", "cells": ["-", "35%"]}]],
        [[{"taxon": "A", "cells": ["-", "36%"]}]],
    ):
        assert target_assertion(baseline, actual).is_drifted()
    assert not target_assertion(
        [[{"taxon": "A", "cells": ["1,000"]}]],
        [[{"taxon": "A", "cells": ["1,100"]}]],
    ).is_drifted()


def test_summary_labels_keep_both_changed_species():
    """A row replacement names both taxa and keeps the raw column path."""
    assertion = Assertion(
        {"id": "summary_rows", "type": "exact", "value": [["A", "100"]]},
        "overview_tab",
        "sample",
    )
    assertion.table_metadata = [
        {"title": "Candidates", "columns": ["Species", "Hits"]}
    ]
    assertion.set_observed([["B", "101"]])
    changes = assertion.differences()
    assert any(
        "A → B" in path and "Hits" in path and "[0][1]" in path
        for path, _, _ in changes
    )


def test_csv_matches_differences_and_errors():
    """CSV preserves quoted values, field context and explicit collection
    errors."""
    data = {
        "results": [
            {
                "sample_id": "β",
                "outcome": "failed",
                "drifted": [{
                    "component": "overview_tab",
                    "assertion_id": "target_rows.A.DB records",
                    "subject": "A",
                    "type": "target_rows",
                    "flex": 0.1,
                    "expected": {"count": 100, "allowed": [90, 110]},
                    "observed": 'a,"b"\nc',
                }],
            },
            {
                "sample_id": "err",
                "outcome": "error",
                "error_message": "No chart",
                "drifted": [],
            },
        ]
    }
    rows = list(csv.reader(io.StringIO(render_csv(data))))
    assert rows[0] == ["Sample", "Field", "Type", "Expected", "Observed"]
    assert len(rows) == 3
    assert rows[1] == [
        "err",
        "collection",
        "error",
        "Collected report",
        "No chart",
    ]
    assert rows[2][0] == "β" and rows[2][2] == "target_rows ±10%"
    assert rows[2][4] == 'a,"b"\nc'
    assert (
        render_csv({"results": []}).strip()
        == "Sample,Field,Type,Expected,Observed"
    )


def chart_report():
    """Build a real grouped report for chart-level promotion decisions."""
    report = Report.from_schema("sample")
    row = report.extend_group("database_coverage", "pmi", name="Target")
    row.chart_species.raw_value = row.chart_species.expected = {
        "related/chart": ["A", "B", "C"]
    }
    row.chart_counts.raw_value = row.chart_counts.expected = {
        "related/chart": {"A": 10, "B": 20, "C": 30}
    }
    row.chart_species.set_observed({"related/chart": ["B", "D", "E", "F"]})
    row.chart_counts.set_observed(
        {"related/chart": [["B", 20], ["D", 40], ["E", 50], ["F", 60]]}
    )
    return report, row


def test_chart_promotion_reselects_atomically(tmp_path, monkeypatch):
    """Reviewed membership and new first/middle/last counts move together."""
    report, row = chart_report()
    html = tmp_path / "report.html"
    html.write_text("evidence")
    answers = iter(["y", "y"])
    monkeypatch.setattr("lib.promote._prompt", lambda _: next(answers))
    assert (
        promote_charts(report, {"accept_all": False, "quit": False}, html) == 2
    )
    assert row.chart_species.raw_value == {
        "related/chart": ["B", "D", "E", "F"]
    }
    assert row.chart_counts.raw_value == {
        "related/chart": {"B": 20, "D": 40, "F": 60}
    }
    db = report.provenance["database_coverage"]
    source = db["chart_sources"]["related/chart"]
    assert source["chart_species"] == source["chart_counts"]
    assert source["chart_species"]["source_html"] == str(html.resolve())


@pytest.mark.parametrize("answers", [("y", "n"), ("y", "q"), ("n",)])
def test_chart_promotion_decline_preserves_pair(
    tmp_path, monkeypatch, answers
):
    """Rejecting required reselection or membership never writes half a
    chart."""
    report, row = chart_report()
    responses = iter(answers)
    monkeypatch.setattr("lib.promote._prompt", lambda _: next(responses))
    assert (
        promote_charts(
            report, {"accept_all": False, "quit": False}, tmp_path / "unused"
        )
        == 0
    )
    assert row.chart_species.raw_value["related/chart"] == ["A", "B", "C"]
    assert row.chart_counts.raw_value["related/chart"] == {
        "A": 10,
        "B": 20,
        "C": 30,
    }


@pytest.mark.parametrize(
    "rows,selection",
    [
        ([], {}),
        ([["X", 1]], {"X": 1}),
        ([["X", 1], ["Y", 2]], {"X": 1, "Y": 2}),
        ([["X", 1], ["Y", 2], ["Z", 3]], {"X": 1, "Y": 2, "Z": 3}),
        (
            [["V", 1], ["W", 2], ["X", 3], ["Y", 4], ["Z", 5]],
            {"V": 1, "X": 3, "Z": 5},
        ),
    ],
)
def test_reselection_small_and_odd_charts(
    tmp_path, monkeypatch, rows, selection
):
    """Explicit acceptance handles empty, small and odd-sized charts."""
    report, row = chart_report()
    row.chart_species.set_observed(
        {"related/chart": [name for name, _ in rows]}
    )
    row.chart_counts.set_observed({"related/chart": rows})
    html = tmp_path / "source.html"
    html.write_text("source")
    monkeypatch.setattr("lib.promote._prompt", lambda _: "y")
    assert (
        promote_charts(report, {"accept_all": False, "quit": False}, html) == 2
    )
    assert row.chart_counts.raw_value == {"related/chart": selection}


@pytest.mark.parametrize(
    "rows", [None, [["B", 1], ["B", 2]], [["B", -1]], [["B", None]]]
)
def test_promotion_refuses_broken_evidence(tmp_path, monkeypatch, rows):
    """Invalid rows cannot be promoted even with accept-all enabled."""
    report, row = chart_report()
    row.chart_counts.set_observed({"related/chart": rows})
    monkeypatch.setattr(
        "lib.promote._prompt",
        lambda _: pytest.fail("Invalid evidence must not prompt"),
    )
    assert (
        promote_charts(
            report, {"accept_all": True, "quit": False}, tmp_path / "unused"
        )
        == 0
    )
    assert row.chart_counts.raw_value["related/chart"]["A"] == 10


def test_accept_all_does_not_reselect(tmp_path, monkeypatch):
    """The generic accept-all choice never silently changes species
    selection."""
    report, row = chart_report()
    prompts = []

    def decline(prompt):
        """Record the explicit reselection question and decline it."""
        prompts.append(prompt)
        return "n"

    monkeypatch.setattr("lib.promote._prompt", decline)
    assert (
        promote_charts(
            report, {"accept_all": True, "quit": False}, tmp_path / "unused"
        )
        == 0
    )
    assert len(prompts) == 1 and "reselect" in prompts[0]


def test_count_only_promotion_keeps_selection(tmp_path, monkeypatch):
    """Count changes do not resample first/middle/last species."""
    report, row = chart_report()
    row.chart_species.set_observed({"related/chart": ["C", "A", "B"]})
    row.chart_counts.set_observed(
        {"related/chart": [["C", 33], ["A", 11], ["B", 22]]}
    )
    html = tmp_path / "source.html"
    html.write_text("source")
    monkeypatch.setattr("lib.promote._prompt", lambda _: "y")
    assert (
        promote_charts(report, {"accept_all": False, "quit": False}, html) == 1
    )
    assert row.chart_counts.raw_value == {
        "related/chart": {"A": 11, "B": 22, "C": 33}
    }
    assert row.chart_species.raw_value == {"related/chart": ["A", "B", "C"]}


def test_render_command_paths_and_invalid_input(tmp_path):
    """Render writes both outputs and rejects bad evidence without replacing
    files."""
    src = tmp_path / "evidence.json"
    src.write_text(json.dumps({"results": []}))
    output = tmp_path / "custom.html"
    args = SimpleNamespace(
        json=str(src), out=str(output), csv_out=None, open=False
    )
    assert cmd_render(args) == 0
    assert (
        output.exists()
        and output.with_suffix(".csv").read_text().strip()
        == "Sample,Field,Type,Expected,Observed"
    )
    args.csv_out = str(tmp_path / "different.csv")
    assert cmd_render(args) == 0 and (tmp_path / "different.csv").exists()
    src.write_text("{}")
    before = output.read_bytes()
    assert cmd_render(args) == 1
    assert output.read_bytes() == before


def test_target_fixture_round_trip_preserves_numbers(tmp_path):
    """Typed table policy survives serialization without baseline count
    refresh."""
    report = parse_yaml(Path(__file__).parent / "expected/18_SME25-218.yaml")
    original = report.overview_tab.target_rows.expected
    destination = tmp_path / "fixture.yaml"
    report.to_yaml(destination, source="expected")
    restored = parse_yaml(destination).overview_tab.target_rows
    assert restored.assertion_type == "target_rows"
    assert restored.expected == original


def test_chart_promotion_round_trip_keeps_other_chart(tmp_path, monkeypatch):
    """Accepted selections persist with provenance while unrelated charts stay
    fixed."""
    report, row = chart_report()
    row.chart_species.raw_value["country/other"] = ["Keep"]
    row.chart_counts.raw_value["country/other"] = {"Keep": 7}
    row.chart_species.observed["country/other"] = ["Keep"]
    row.chart_counts.observed["country/other"] = [["Keep", 7]]
    html = tmp_path / "source.html"
    html.write_text("source")
    monkeypatch.setattr("lib.promote._prompt", lambda _: "y")
    assert (
        promote_charts(report, {"accept_all": False, "quit": False}, html) == 2
    )
    destination = tmp_path / "fixture.yaml"
    report.to_yaml(destination, source="expected")
    restored = parse_yaml(destination)
    assert restored.database_coverage.pmi[0].chart_counts.expected == {
        "related/chart": {"B": 20, "D": 40, "F": 60},
        "country/other": {"Keep": 7},
    }
    db = restored.provenance["database_coverage"]
    assert "chart_selection" not in db
    assert set(db["chart_sources"]) == {"related/chart"}
    assert (
        db["chart_sources"]["related/chart"]["chart_counts"]["sha256"]
        == "41cf6794ba4200b839c53531555f0f3998df4cbb01a4d5cb0b94e3ca5e23947d"
    )


def test_table_roles_headers_and_missing_columns():
    """Duplicate taxa across roles remain distinct and absent cells still
    fail."""
    baseline = [
        [{"taxon": "A", "cells": ["100", "35%"]}],
        [{"taxon": "A", "cells": ["100", "35%"]}],
    ]
    observed = [
        [{"taxon": "A", "cells": ["89", "35%"]}],
        [{"taxon": "A", "cells": ["100"]}],
    ]
    assertion = target_assertion(baseline, observed)
    assertion.table_metadata = []
    differences = assertion.differences()
    assert len(differences) == 2
    assert "Preliminary ID / A" in differences[0][0]
    assert "Taxa of Interest / A" in differences[1][0]
    assert differences[1][2] == "<missing>"


def test_csv_rejects_malformed_result():
    """Malformed evidence cannot become an empty success CSV."""
    for data in (
        {},
        {"results": [{}]},
        {"results": [{"outcome": "failed", "drifted": ["bad"]}]},
    ):
        with pytest.raises(ValueError):
            render_csv(data)


def test_browser_setup_error_remains_visible_in_review():
    """A browser setup failure produces an error record even before report
    fixtures run."""
    report = Report("sample", [])
    config = SimpleNamespace(_selenium_json_results=[], _selenium_tests={})
    item = SimpleNamespace(
        nodeid="test_reports.py::setup_error",
        funcargs={},
        callspec=SimpleNamespace(params={"report": report}),
        config=config,
    )
    call = SimpleNamespace(
        excinfo=SimpleNamespace(value=RuntimeError("Browser unavailable"))
    )
    result = SimpleNamespace(
        when="setup", failed=True, outcome="failed", duration=0.1
    )
    hook = pytest_runtest_makereport(item, call)
    next(hook)
    with pytest.raises(StopIteration):
        hook.send(SimpleNamespace(get_result=lambda: result))
    records = config._selenium_json_results
    assert len(records) == 1 and records[0]["outcome"] == "error"
    assert "Browser unavailable" in render_csv({"results": records})


@pytest.mark.parametrize("status", [0, 1, 2, 5])
def test_actions_summary_counts_and_status(status):
    """Report counts describe recorded tests while pytest controls run
    health."""
    data = {
        "results": [
            {"sample_id": "good", "outcome": "passed"},
            {"sample_id": "bad_[x]<tag>", "outcome": "failed"},
            {"sample_id": "broken", "outcome": "error"},
            {"sample_id": "skip", "outcome": "skipped"},
        ]
    }
    summary = render_summary(data, status)
    assert "| 4 | 1 | 1 | 1 | 1 |" in summary
    assert f"Pytest exit status: {status}" in summary
    assert "bad&#95;&#91;x&#93;&lt;tag&gt;" in summary
    assert "broken" in summary
    assert "Passed." not in summary
    assert "review.csv" in summary


@pytest.mark.parametrize("data", [{}, {"results": []}, {"results": [None]}])
def test_actions_summary_rejects_unavailable_results(data):
    """Missing or malformed evidence cannot render a successful summary."""
    with pytest.raises(ValueError):
        render_summary(data, 0)


def test_actions_summary_partial_results():
    """Passing call results cannot override a collection or setup failure."""
    data = {"results": [{"sample_id": "good", "outcome": "passed"}]}
    assert "Failed or incomplete" in render_summary(data, 0)
    assert "Failed or incomplete" in render_summary(data, 2)
    assert "unavailable" in render_summary(data, None)


@pytest.mark.parametrize("contents", ["{", "{}", '{"results": []}'])
def test_actions_summary_cli_invalid_input(tmp_path, contents):
    """Invalid JSON returns failure without publishing a success summary."""
    source = tmp_path / "input.json"
    source.write_text(contents)
    summary = tmp_path / "summary.md"
    assert (
        testkit.main([
            "render",
            str(source),
            "--out",
            str(tmp_path / "review.html"),
            "--summary-out",
            str(summary),
            "--pytest-status",
            "0",
        ])
        == 1
    )
    assert not summary.exists()


def test_actions_summary_cli(tmp_path):
    """The render CLI writes Markdown beside HTML and CSV without a browser."""
    source = tmp_path / "input.json"
    source.write_text(
        '{"results": [{"sample_id": "good", "outcome": "passed"}]}'
    )
    summary = tmp_path / "summary.md"
    assert (
        testkit.main([
            "render",
            str(source),
            "--out",
            str(tmp_path / "review.html"),
            "--summary-out",
            str(summary),
            "--pytest-status",
            "0",
        ])
        == 0
    )
    assert "Run evidence unavailable" in summary.read_text()


@pytest.mark.parametrize(
    "rows,selected",
    [
        ([], {}),
        ([["A", 1]], {"A": 1}),
        ([["A", 1], ["B", 2]], {"A": 1, "B": 2}),
        ([["A", 1], ["B", 2], ["C", 3]], {"A": 1, "B": 2, "C": 3}),
        ([["A", 1], ["B", 2], ["C", 3], ["D", 4]], {"A": 1, "B": 2, "D": 4}),
        (
            [["A", 1], ["B", 2], ["C", 3], ["D", 4], ["E", 5]],
            {"A": 1, "C": 3, "E": 5},
        ),
    ],
)
def test_new_chart_pair_roundtrip(tmp_path, monkeypatch, rows, selected):
    """New charts save both reviewed baselines and are not offered twice."""
    report, row = chart_report()
    row.chart_species.set_observed(
        {"related/chart": ["A", "B", "C"], "related/new": [v[0] for v in rows]}
    )
    row.chart_counts.set_observed({
        "related/chart": [["A", 10], ["B", 20], ["C", 30]],
        "related/new": rows,
    })
    html = tmp_path / "source.html"
    html.write_text("evidence")
    monkeypatch.setattr("lib.promote._prompt", lambda _: "y")
    assert (
        promote_charts(report, {"accept_all": False, "quit": False}, html) == 2
    )
    path = tmp_path / "fixture.yaml"
    report.to_yaml(path, source="expected")
    restored = parse_yaml(path)
    saved = restored.database_coverage.pmi[0]
    assert saved.chart_counts.expected["related/new"] == selected
    assert saved.chart_species.expected["related/new"] == [v[0] for v in rows]
    assert saved.chart_counts.expected["related/chart"] == {
        "A": 10,
        "B": 20,
        "C": 30,
    }
    saved.chart_species.set_observed(row.chart_species.observed)
    saved.chart_counts.set_observed(row.chart_counts.observed)
    assert not saved.chart_species.is_drifted()
    assert not saved.chart_counts.is_drifted()
    monkeypatch.setattr(
        "lib.promote._prompt",
        lambda _: pytest.fail("Already accepted chart prompted again"),
    )
    assert (
        promote_charts(restored, {"accept_all": False, "quit": False}, html)
        == 0
    )


@pytest.mark.parametrize("answers", [("n",), ("y", "n"), ("y", "q")])
def test_new_chart_declined_pair(tmp_path, monkeypatch, answers):
    """Rejecting membership or initial selection preserves both maps."""
    report, row = chart_report()
    row.chart_species.raw_value = row.chart_species.expected = {}
    row.chart_counts.raw_value = row.chart_counts.expected = {}
    replies = iter(answers)
    monkeypatch.setattr("lib.promote._prompt", lambda _: next(replies))
    assert (
        promote_charts(
            report, {"accept_all": False, "quit": False}, tmp_path / "unused"
        )
        == 0
    )
    assert row.chart_species.raw_value == row.chart_counts.raw_value == {}


def test_new_chart_accept_all_requires_selection(tmp_path, monkeypatch):
    """Accept-all cannot silently choose initial count species."""
    report, row = chart_report()
    row.chart_species.raw_value = row.chart_species.expected = {}
    row.chart_counts.raw_value = row.chart_counts.expected = {}
    prompts = []

    def decline(message):
        """Capture the mandatory selection confirmation."""
        prompts.append(message)
        return "n"

    monkeypatch.setattr("lib.promote._prompt", decline)
    assert (
        promote_charts(
            report, {"accept_all": True, "quit": False}, tmp_path / "unused"
        )
        == 0
    )
    assert len(prompts) == 1


@pytest.mark.parametrize("missing", ["chart_species", "chart_counts"])
def test_chart_half_baseline_refused(tmp_path, monkeypatch, missing):
    """A corrupt half-baseline is not treated as a newly observed chart."""
    report, row = chart_report()
    assertion = getattr(row, missing)
    assertion.raw_value = assertion.expected = {}
    monkeypatch.setattr(
        "lib.promote._prompt", lambda _: pytest.fail("Invalid pair prompted")
    )
    assert (
        promote_charts(
            report, {"accept_all": True, "quit": False}, tmp_path / "unused"
        )
        == 0
    )


@pytest.mark.parametrize(
    "rows",
    [
        None,
        [["A", -1]],
        [["A", True]],
        [["A", "2"]],
        [["A", 1], [" A ", 2]],
        [["A"]],
        [["", 1]],
    ],
)
def test_new_chart_invalid_observations(tmp_path, monkeypatch, rows):
    """New charts require valid complete observations before any review
    prompt."""
    report, row = chart_report()
    row.chart_species.raw_value = row.chart_species.expected = {}
    row.chart_counts.raw_value = row.chart_counts.expected = {}
    row.chart_species.set_observed({"related/new": ["A"]})
    row.chart_counts.set_observed({"related/new": rows})
    monkeypatch.setattr(
        "lib.promote._prompt", lambda _: pytest.fail("Invalid chart offered")
    )
    assert (
        promote_charts(
            report, {"accept_all": True, "quit": False}, tmp_path / "unused"
        )
        == 0
    )
    assert row.chart_species.raw_value == row.chart_counts.raw_value == {}


def test_actions_summary_named_reasons_and_limits():
    """Summaries retain named causes, deduplicate them and bound sample
    output."""
    rows = [
        {
            "component": "coverage",
            "assertion_id": "a",
            "subject": "taxon X / related",
            "type": "species_membership",
            "expected": {},
            "observed": {"missing": ["SECRET_PAYLOAD"]},
        },
        {
            "component": "coverage",
            "assertion_id": "b",
            "subject": "taxon X / count",
            "type": "species_counts",
            "expected": {"count": 10, "allowed": [9, 11]},
            "observed": 20,
        },
        {
            "component": "overview",
            "assertion_id": "c",
            "subject": "row X / DB records",
            "type": "exact",
            "expected": "SECRET_PAYLOAD",
            "observed": None,
        },
        {
            "component": "tree",
            "assertion_id": "d",
            "type": "exact",
            "expected": [],
            "observed": ["SECRET_PAYLOAD"],
        },
    ]
    results = [
        {
            "sample_id": f"sample{i:02}",
            "outcome": "failed",
            "drifted": rows + [rows[0]],
        }
        for i in range(22)
    ]
    summary = render_summary({"results": results}, 1)
    assert (
        "taxon X / related" in summary
        and "species membership changed" in summary
    )
    assert "count outside tolerance" in summary
    assert "row X / DB records" in summary and "missing observation" in summary
    assert "+1 more" in summary
    assert "SECRET_PAYLOAD" not in summary
    assert "2 more; see the detailed artifacts." in summary
    assert "sample20" not in summary
    assert "| 22 | 0 | 22 | 0 | 0 |" in summary
    for result in results:
        result["drifted"].reverse()
    assert summary == render_summary({"results": results[::-1]}, 1)


@pytest.mark.parametrize(
    "message,reason",
    [
        (
            (
                "\n  Browser <failed> [x]\nTraceback (most recent call"
                " last):\nSECRET_FRAME"
            ),
            "Browser &lt;failed&gt; &#91;x&#93;",
        ),
        (
            (
                'Traceback (most recent call last):\n  File "SECRET_FRAME",'
                " line 1\n    secret_code()\nValueError: broken"
            ),
            "ValueError: broken",
        ),
        ("", "reason unavailable; see detailed artifacts"),
    ],
)
def test_actions_summary_error_reasons(message, reason):
    """Errors show one meaningful escaped line without traceback frames."""
    summary = render_summary(
        {
            "results": [{
                "sample_id": "bad\nname",
                "outcome": "error",
                "error_message": message,
            }]
        },
        1,
    )
    assert reason in summary and "| bad name | error |" in summary
    assert "SECRET_FRAME" not in summary and "secret_code" not in summary
    assert "Traceback" not in summary


def test_actions_summary_bounded_changed_value_and_missing_details():
    """Long identities leave room for the cause and missing evidence stays
    visible."""
    data = {
        "results": [
            {
                "sample_id": "long",
                "outcome": "failed",
                "drifted": [{
                    "component": "hits",
                    "assertion_id": "[x]\n" + "a" * 400,
                    "type": "exact",
                    "expected": "SECRET_OLD",
                    "observed": "SECRET_NEW",
                }],
            },
            {"sample_id": "unknown", "outcome": "failed"},
        ]
    }
    summary = render_summary(data, 1)
    reason = next(
        line for line in summary.splitlines() if line.startswith("| long |")
    ).split(" | ")[2].removesuffix(" |")
    assert len(unescape(reason)) <= 180
    assert "value changed" in reason and "&#91;x&#93;" in reason
    assert "SECRET" not in summary
    assert (
        "| unknown | failed | reason unavailable; see detailed artifacts |"
        in summary
    )


@pytest.mark.parametrize(
    "value,bounds",
    [
        (0, (0, 0)),
        (1, (0, 2)),
        (5, (4, 6)),
        (100, (90, 110)),
        (-100, (-110, -90)),
    ],
)
def test_shared_count_boundaries(value, bounds):
    """Independent boundaries preserve rounding and legacy negative numbers."""
    assert count_bounds(value) == bounds
    assertion = Assertion(
        {"id": "count", "type": "int", "value": value, "flex": 0.1},
        "test",
        "sample",
    )
    for actual in bounds:
        assert assertion._within_flex(actual, value)
    assert not assertion._within_flex(bounds[0] - 1, value)
    assert not assertion._within_flex(bounds[1] + 1, value)
    assert count_bounds(value, strict=True) == (value, value)


def test_missing_selection_diagnostic(monkeypatch, tmp_path):
    """Name missing entries while keeping file and JSON errors distinct."""
    fake = tmp_path / "lib" / "complete.py"
    fake.parent.mkdir()
    monkeypatch.setattr(complete_module, "__file__", str(fake))
    selection = tmp_path / "hit_selection.json"
    with pytest.raises(FileNotFoundError):
        hit_selection("absent")
    selection.write_text("{")
    with pytest.raises(json.JSONDecodeError):
        hit_selection("absent")
    selection.write_text("{}")
    with pytest.raises(ValueError) as error:
        hit_selection("absent")
    assert "absent" in str(error.value)
    assert str(selection) in str(error.value)
    assert str(selection.with_suffix(".md")) in str(error.value)


def _controlled_pytest(tmp_path, files, *args):
    """Exercise the real evidence hooks in an isolated pytest subprocess."""
    suite = Path(__file__).resolve().parent
    (tmp_path / "conftest.py").write_text((suite / "conftest.py").read_text())
    for name, contents in files.items():
        (tmp_path / name).write_text(contents)
    env = {
        **os.environ,
        "PYTHONPATH": str(suite),
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
    }
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "--dir", str(tmp_path), *args],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=30,
    )
    data = json.loads((tmp_path / "test-report.json").read_text())
    summary = render_summary(data, result.returncode)
    (tmp_path / "summary.md").write_text(summary)
    return result.returncode, data, summary


def test_all_suite_evidence(tmp_path):
    """Report passes cannot hide tool failures, skips or teardown errors."""
    status, data, summary = _controlled_pytest(
        tmp_path,
        {
            "test_reports.py": """
import pytest
from types import SimpleNamespace
@pytest.fixture
def report():
    return SimpleNamespace(sample_id='good')
def test_report(report):
    pass
""",
            "test_assertions.py": """
import pytest
@pytest.fixture
def broken_setup():
    raise RuntimeError('setup problem')
@pytest.fixture
def broken_teardown():
    yield
    raise RuntimeError('teardown problem')
def test_failure():
    assert False, 'tool <failure>'
def test_setup(broken_setup):
    pass
def test_teardown(broken_teardown):
    pass
@pytest.mark.skip(reason='deliberate skip')
def test_skip():
    pass
""",
            "test_report_mutations.py": """
def test_failure():
    assert False, 'mutation problem'
""",
        },
    )
    assert status == 1
    assert len(data["run"]["tests"]) == 6
    assert len(data["results"]) == 1
    assert data["results"][0]["outcome"] == "passed"
    assert "| assertion tools | 4 | 0 | 1 | 2 | 1 | 0 |" in summary
    assert "| mutations | 1 | 0 | 1 | 0 | 0 | 0 |" in summary
    assert "| reports | 1 | 1 | 0 | 0 | 0 | 0 |" in summary
    assert "tool &lt;failure&gt;" in summary
    assert "teardown problem" in summary
    assert "Failed or incomplete" in summary
    assert "Passed." not in summary


@pytest.mark.parametrize("mode", ["collection", "interrupt", "failfast"])
def test_incomplete_run_evidence(tmp_path, mode):
    """Collection errors and unexecuted node IDs cannot look successful."""
    files = {"test_assertions.py": "def test_good():\n    pass\n"}
    args = []
    if mode == "collection":
        files["test_broken.py"] = 'raise RuntimeError("collection problem")\n'
        args = ["--continue-on-collection-errors"]
    else:
        failure = (
            "raise KeyboardInterrupt()"
            if mode == "interrupt"
            else ('assert False, "stop early"')
        )
        files["test_assertions.py"] = (
            f"def test_first():\n    {failure}\n"
            "def test_unexecuted():\n    pass\n"
        )
        if mode == "failfast":
            args = ["-x"]
    status, data, summary = _controlled_pytest(tmp_path, files, *args)
    assert status != 0
    assert "Passed." not in summary
    if mode == "collection":
        assert (
            data["run"]["collection_errors"][0]["nodeid"] == "test_broken.py"
        )
        assert "collection problem" in summary
    else:
        unexecuted = next(
            row
            for row in data["run"]["tests"]
            if row["nodeid"].endswith("test_unexecuted")
        )
        assert unexecuted["outcome"] == "incomplete"
        assert "incomplete" in summary


def test_missing_run_completion():
    """Partial saved evidence remains visibly incomplete with a zero status."""
    data = {
        "results": [],
        "run": {
            "tests": [],
            "collection_errors": [],
            "exitstatus": 0,
            "finished": False,
        },
    }
    summary = render_summary(data, 0)
    assert "evidence is incomplete" in summary
    assert "Passed." not in summary


def test_repeated_related_chart():
    """Retain chart presence and fixed counts, ignoring other names."""
    key = "related/dbcov-plot-related-toi-x"
    expected = {key: {"rows": 2}}
    check = chart_assertion("species_membership", expected, {key: ["A", "Z"]})
    assert not check.is_drifted()
    for changed in (["A"], ["A", "Z", "Extra"]):
        check.set_observed({key: changed})
        assert check.is_drifted()
        assert check.differences() == [(key + ".rows", 2, len(changed))]
    check.set_observed({key: ["A", "Other"]})
    assert not check.is_drifted()
    assert check.observed_for_yaml() == expected
    check.set_observed({})
    assert check.is_drifted()
    for rows in ([["Z", 1]], [["A", 111]], [["A", 100], ["A", 100]]):
        counts = chart_assertion("species_counts", {key: {"A": 100}},
                                 {key: rows})
        assert counts.is_drifted()


def test_first_hit_taxonomy_is_exact():
    """Extra text on a first-hit rank must appear in the differences."""
    first = {"rank": 1, "accession": "A", "taxonomy": [["Genus", "Test"]]}
    changed = {**first, "taxonomy": [["Genus", "Test extra"]]}
    observed = hit_additions([["1", "A"]], [changed])["selected_details"]
    assertion = exact([first], observed)
    assert assertion.is_drifted()
    assert [(old, new) for _, old, new in assertion.differences()] == [
        ("Test", "Test extra")
    ]


def test_compact_hit_coverage():
    """Check exact size and selected and boundary cells only."""
    rows = [[str(i), name, "text"] for i, name in enumerate("ABCD", 1)]
    details = [{"rank": 3, "accession": "C"}]
    baseline = hit_additions(rows, details)
    assert baseline == {
        "row_count": 4,
        "selected_rows": [rows[2], rows[3]],
        "selected_details": details,
    }
    for changed in (rows[:1] + rows[2:], rows + [rows[1]]):
        observed = hit_additions(changed, details)
        assert observed["row_count"] != baseline["row_count"]
    for i in (1, 2, 3):
        for column in (1, 2):
            changed = [row.copy() for row in rows]
            changed[i][column] = "changed"
            assert (hit_additions(changed, details) == baseline) == (i == 1)


def test_repeat_total_without_provenance(tmp_path):
    """Removing source metadata must leave all repeat checks intact."""
    path = Path(__file__).parent / "expected/13_Scenario_01.yaml"
    report = parse_yaml(path)
    report.provenance = None
    saved = tmp_path / "no-sources.yaml"
    report.to_yaml(saved, source="expected")
    repeat = parse_yaml(saved).database_coverage.toi[0]
    assertion = repeat.chart_species
    key = next(k for k in assertion.expected if k.startswith("related/"))
    assertion.set_observed({key: ["Species"] * 34})
    assert (key + ".rows", 35, 34) in assertion.differences()


def test_related_policy_round_trip(tmp_path):
    """A later chart keeps its own selections when saved and promoted."""
    path = Path(__file__).parent / "expected/13_Scenario_01.yaml"
    report = parse_yaml(path)
    first = report.database_coverage.pmi[0]
    repeat = report.database_coverage.toi[0]
    key = next(key for key in repeat.chart_species.expected
               if key.startswith("related/"))
    first_key = next(key for key in first.chart_species.expected
                     if key.startswith("related/"))
    assert isinstance(first.chart_species.expected[first_key], list)
    assert repeat.chart_species.expected[key] == {"rows": 35}
    values = repeat.chart_counts.expected[key].copy()
    values[next(iter(values))] += 1
    names = first.chart_species.expected[first_key]
    rows = [[name, values.get(name, 0)] for name in names]
    repeat.chart_counts.set_observed({key: rows})
    repeat.chart_species.set_observed({key: names})
    state = {"accept_all": True, "quit": False}
    assert promote_charts(report, state, path) == 1
    saved = tmp_path / "fixture.yaml"
    report.to_yaml(saved, source="expected")
    restored = parse_yaml(saved).database_coverage.toi[0]
    assert restored.chart_counts.expected[key] == values
    assert restored.chart_species.expected[key] == {"rows": 35}
    data = yaml.safe_load(saved.read_text())
    coverage = next(c for c in data["components"]
                    if c["id"] == "database_coverage")
    assertions = coverage["pmi"][0]["assertions"]
    field = next(a for a in assertions if a["id"] == "chart_species")
    field["value"][first_key] = {"rows": 35}
    saved.write_text(yaml.safe_dump(data))
    with pytest.raises(ValueError, match="first occurrence"):
        parse_yaml(saved)


@pytest.mark.parametrize("accept", [True, False])
def test_repeat_total_review(tmp_path, monkeypatch, accept):
    """A size-only review keeps selections and other charts intact."""
    path = Path(__file__).parent / "expected/13_Scenario_01.yaml"
    report = parse_yaml(path)
    coverage = report.database_coverage
    repeat = coverage.toi[0]
    key = next(k for k in repeat.chart_counts.expected if k.startswith(
        "related/"))
    counts = repeat.chart_counts.expected[key]
    first = coverage.pmi[0].chart_species.expected
    names = next(v for k, v in first.items() if k.startswith("related/"))
    changed = ["Extra", *names]
    repeat.chart_species.set_observed({key: changed})
    repeat.chart_counts.set_observed({
        key: [[name, counts.get(name, 0)] for name in changed]
    })
    answers = iter(["y" if accept else "n"])
    monkeypatch.setattr("lib.promote._prompt", lambda _: next(answers))
    state = {"accept_all": False, "quit": False}
    assert promote_charts(report, state, path) == int(accept)
    saved = tmp_path / "review.yaml"
    report.to_yaml(saved, source="expected")
    restored = parse_yaml(saved)
    assert "chart_promotions" not in restored.provenance
    assert restored.database_coverage.pmi[0].chart_species.expected == first
    row = restored.database_coverage.toi[0]
    assert row.chart_counts.expected[key] == counts
    assert row.chart_species.expected[key]["rows"] == (36 if accept else 35)
    row.chart_species.set_observed(repeat.chart_species.observed)
    row.chart_counts.set_observed(repeat.chart_counts.observed)
    if accept:
        db = restored.provenance["database_coverage"]
        assert "chart_selection" not in db
        sources = db["chart_sources"][key]
        assert sources["chart_species"]["source_html"] == str(path.resolve())
        assert sources["chart_counts"]["source_html"] != str(path.resolve())
        assert promote_charts(restored, state, path) == 0
    data = yaml.safe_load(saved.read_text())
    coverage = next(c for c in data["components"]
                    if c["id"] == "database_coverage")
    field = next(a for a in coverage["toi"][0]["assertions"]
                 if a["id"] == "chart_species")
    del field["value"][key]["rows"]
    saved.write_text(yaml.safe_dump(data))
    with pytest.raises(ValueError, match=f"Scenario_01.*{key}"):
        parse_yaml(saved)


@pytest.mark.parametrize("accept", [True, False])
def test_ingested_repeat_reselection(tmp_path, monkeypatch, accept):
    """Ingest records chart sizes and a lost selection requires approval."""
    report = Report.from_schema("sample")
    key = "related/dbcov-plot"
    for role in ("pmi", "toi"):
        row = report.extend_group("database_coverage", role, name="Target")
        row.title.set_observed("Target")
        row.chart_species.set_observed({key: list("ABCD")})
        row.chart_counts.set_observed({key: [[n, 1] for n in "ABCD"]})
    path = tmp_path / "sample.yaml"
    report.to_yaml(path)
    restored = parse_yaml(path)
    assert not restored.provenance
    repeat = restored.database_coverage.toi[0]
    assert repeat.chart_species.expected == {key: {"rows": 4}}
    repeat.chart_species.set_observed({key: list("ABCE")})
    repeat.chart_counts.set_observed({key: [[n, 2] for n in "ABCE"]})
    answers = iter(["y", "y" if accept else "n"])
    monkeypatch.setattr("lib.promote._prompt", lambda _: next(answers))
    state = {"accept_all": False, "quit": False}
    assert promote_charts(restored, state, path) == int(accept)
    restored.to_yaml(path, source="expected")
    result = parse_yaml(path).database_coverage.toi[0]
    expected = {"A": 2, "B": 2, "E": 2} if accept else {
        "A": 1, "B": 1, "D": 1
    }
    assert result.chart_counts.expected[key] == expected


def test_shared_chart_lists_are_independent(tmp_path):
    """Shared YAML lists can be edited independently after loading."""
    report = Report.from_schema("sample")
    key = "related/dbcov-plot"
    for target in ("One", "Two"):
        row = report.extend_group("database_coverage", "pmi", name=target)
        row.title.set_observed(target)
        row.chart_species.set_observed({key: ["Shared species"]})
        row.chart_counts.set_observed({key: [["Shared species", 1]]})
    path = tmp_path / "sample.yaml"
    report.to_yaml(path)
    assert path.read_text().count("- Shared species") == 1
    first, second = parse_yaml(path).database_coverage.pmi
    first.chart_species.raw_value[key].append("New")
    assert second.chart_species.raw_value[key] == ["Shared species"]


@pytest.mark.parametrize(
    "message,outcome,visible",
    [
        ("call: Drifted assertions for sample:\n"
         "  [coverage.chart] expected 'old', observed 'new'",
         "failed", False),
        ("Drifted assertions for sample:\n"
         "  [coverage.chart] expected 'old', observed 'new'",
         "failed", False),
        ("call: AssertionError: unrelated failure", "failed", True),
        ("setup: Browser unavailable", "error", True),
        ("call: Drifted assertions for sample:\n"
         "  [coverage.chart] expected 'old', observed 'new'\n"
         "teardown: Browser failed", "error", True),
    ],
)
def test_review_readable_drift_and_real_errors(message, outcome, visible):
    """Only duplicate drift disappears; values and genuine errors survive."""
    data = {"results": [{
        "sample_id": "sample", "outcome": outcome,
        "duration_s": 41.971000000000004, "error_message": message,
        "drifted": [{
            "component": "database_coverage",
            "assertion_id": "chart_species.related/dbcov-plot-pmi-550c",
            "subject": "<Pseudococcus>", "type": "exact",
            "expected": "old", "observed": "new",
        }],
    }]}
    page = render_html(data)
    assert ('<div class="error-message">' in page) is visible
    assert "41.971s" in page and "41.971000000000004" not in page
    assert "chart_<wbr>species.<wbr>related/<wbr>dbcov-<wbr>" in page
    assert "<br>(&lt;Pseudococcus&gt;)" in page
    assert "&#39;old&#39;" in page and "&#39;new&#39;" in page
    assert "table-layout: fixed" in page
    assert data["results"][0]["error_message"] == message
    data["results"][0]["drifted"] = []
    assert '<div class="error-message">' in render_html(data)


def test_summary_failure_table_and_suite_explanation():
    """Summary rows separate reasons and explain each contributing suite."""
    data = {
        "results": [{
            "sample_id": "sample|<x>", "outcome": "failed",
            "drifted": [
                {"component": "coverage", "assertion_id": name,
                 "type": "exact", "expected": "old", "observed": "new"}
                for name in ("a", "b")
            ],
        }],
        "run": {
            "finished": True, "exitstatus": 1, "collection_errors": [],
            "tests": [
                {"nodeid": suite, "suite": suite, "outcome": "passed"}
                for suite in ("assertion tools", "mutations", "reports")
            ],
        },
    }
    summary = render_summary(data, 1)
    assert "| Sample | Outcome | Reasons |" in summary
    assert "| sample&#124;&lt;x&gt; | failed |" in summary
    assert "value changed<br>coverage" in summary
    assert "Assertion tools: checks of comparison" in summary
    assert "Mutations: deliberately altered reports" in summary
    assert "Reports: browser checks of each sample report" in summary
    assert "Failed or incomplete" in summary


@pytest.mark.parametrize("extra_suite", [False, True])
def test_summary_counts_and_report_failures_appear_once(extra_suite):
    """One suite table and one sample row cover a recorded report failure."""
    report = {
        "sample_id": "sample", "nodeid": "report-node",
        "outcome": "failed", "drifted": [],
    }
    tests = [{"nodeid": "report-node", "suite": "reports",
              "outcome": "failed"}]
    if extra_suite:
        tests.append({"nodeid": "helper-node", "suite": "assertion tools",
                      "outcome": "error", "error_message": "helper broke"})
    summary = render_summary({
        "results": [report],
        "run": {"tests": tests, "finished": True, "exitstatus": 1,
                "collection_errors": []},
    }, 1)
    assert "### Test counts" in summary
    assert "### Failed or errored sample reports" in summary
    assert "### Review artifacts" in summary
    assert summary.count("| Suite | Total |") == 1
    assert summary.count("| reports | 1 | 0 | 1 | 0 | 0 | 0 |") == 1
    assert summary.count("| sample | failed |") == 1
    assert "Recorded report-test counts" not in summary
    assert "report&#45;node" not in summary
    assert ("### Additional failures" in summary) is extra_suite
    assert ("helper broke" in summary) is extra_suite


@pytest.mark.parametrize("run", [None, {
    "tests": [], "collection_errors": [], "exitstatus": 0,
    "finished": True,
}])
def test_summary_missing_evidence_has_labelled_fallback(run):
    """Missing run evidence produces a warning, not an empty suite section."""
    summary = render_summary({
        "results": [{"sample_id": "good", "outcome": "passed"}],
        "run": run,
    }, 0)
    assert "Run evidence unavailable" in summary
    assert "Recorded samples only" in summary
    assert "### Available counts" in summary
    assert "### Run evidence" in summary
    assert summary.count("| Suite | Total |") == 1
    assert "| reports | 1 | 1 | 0 | 0 | 0 | 0 |" in summary
    assert "Passed." not in summary
    assert "Additional failures" not in summary
    empty = {"results": [], "run": run}
    summary = render_summary(empty, 0)
    assert "| Suite |" not in summary
    assert "Run evidence unavailable" in summary


def test_summary_keeps_unmatched_and_incomplete_report_failures():
    """Deduplication never hides errors absent from the displayed samples."""
    results = [
        {"sample_id": f"sample{i:02}", "nodeid": f"node{i:02}",
         "outcome": "failed", "drifted": []}
        for i in range(21)
    ]
    tests = [
        {"nodeid": row["nodeid"], "suite": "reports", "outcome": "failed"}
        for row in results
    ] + [
        {"nodeid": "unmatched", "suite": "reports", "outcome": "error"},
        {"nodeid": "unfinished", "suite": "reports",
         "outcome": "incomplete"},
    ]
    tests[0]["outcome"] = "error"
    summary = render_summary({
        "results": results,
        "run": {"tests": tests, "finished": True, "exitstatus": 1,
                "collection_errors": [{"nodeid": "collection",
                                       "outcome": "error",
                                       "error_message": "cannot import"}]},
    }, 1)
    assert "| node00 | error |" in summary
    assert "| node20 | failed |" in summary
    assert "| node01 |" not in summary
    assert "| unmatched | error |" in summary
    assert "| unfinished | incomplete |" in summary
    assert "cannot import" in summary
