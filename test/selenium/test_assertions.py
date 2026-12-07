"""Failure semantics for complete report-value assertions."""

import pytest

from lib.report import Assertion, Report, parse_yaml


def exact(expected, observed):
    """Build an exact assertion without any production extraction logic."""
    assertion = Assertion(
        {'id': 'rows', 'type': 'exact', 'value': expected},
        'blast_modal', 'sample',
    )
    assertion.set_observed(observed)
    return assertion


@pytest.mark.parametrize('expected,observed', [
    ([], []), ({'a': []}, {'a': []}), (False, False), ('', ''),
    ([['taxon', 1]], [['taxon', 1]]),
])
def test_exact_accepts_complete_values(expected, observed):
    """Empty and false values are real expectations."""
    assert not exact(expected, observed).is_drifted()


@pytest.mark.parametrize('expected,observed', [
    ([], ['extra']), (['a'], []), (['a'], ['a', 'a']),
    (['a', 'b'], ['b', 'a']), (['a'], ['abc']),
    ({'taxon': 1}, {'other': 1}), ({'taxon': 1}, {'taxon': '1'}),
    ([], None), (None, []), (None, None), (False, 0),
])
def test_exact_rejects_incomplete_or_changed_values(expected, observed):
    """Missing observations and membership, order, type changes fail."""
    assertion = exact(expected, observed)
    assert assertion.is_drifted()
    with pytest.raises(AssertionError):
        assertion.assert_value()


def test_exact_round_trip(tmp_path):
    """Structured values retain their types through fixture serialization."""
    from lib.schema import SIMPLE_COMPONENTS
    field = 'accessions'
    assertion = exact({'species': [['a', 0]], 'empty': []}, None)
    assertion.assertion_id = field
    report = Report('sample', [assertion])
    path = tmp_path / 'sample.yaml'
    report.to_yaml(path, source='expected')
    restored = parse_yaml(path)
    assert getattr(restored.blast_modal, field).expected == assertion.expected


def test_legacy_list_semantics_unchanged():
    """Legacy substring expectations continue to behave as before."""
    assertion = Assertion({'id': 'old', 'type': 'list', 'value': ['a']}, 'overview_tab', 'sample')
    assertion.set_observed(['abc', 'extra'])
    assert not assertion.is_drifted()


def test_missing_complete_component_fails(tmp_path):
    """Omitting the new component cannot silently remove coverage."""
    path = tmp_path / 'missing.yaml'
    path.write_text('sample_id: sample\ncomponents: []\n')
    report = parse_yaml(path)
    with pytest.raises(AssertionError):
        report.assert_all()


def test_missing_complete_field_fails(tmp_path):
    """Omitting one expected field must leave a failing required assertion."""
    path = tmp_path / 'missing.yaml'
    path.write_text('sample_id: sample\ncomponents:\n- id: blast_modal\n  assertions: []\n')
    report = parse_yaml(path)
    assert report.blast_modal.accessions.is_drifted()


def test_exact_type_cannot_be_weakened(tmp_path):
    """A partial-match fixture type cannot override the strict schema."""
    path = tmp_path / 'weak.yaml'
    path.write_text('sample_id: sample\ncomponents:\n- id: blast_modal\n  assertions:\n  - id: accessions\n    type: contains\n    value: x\n')
    with pytest.raises(ValueError, match='must use exact'):
        parse_yaml(path)


def test_exact_diagnostics_include_identity():
    """The changed leaf is reported with the accession identifying its row."""
    from lib.report import exact_differences
    differences = list(exact_differences(
        [{'accession': 'ABC', 'taxonomy': {'species': 'old'}}],
        [{'accession': 'ABC', 'taxonomy': {'species': 'new'}}],
    ))
    assert differences == [('[0] (ABC).taxonomy.species', 'old', 'new')]


def test_grouped_exact_fields_round_trip(tmp_path):
    """Root membership and named row details survive grouped serialization."""
    report = Report.from_schema('sample')
    report.database_coverage.targets.raw_value = [{'role': 'pmi', 'taxon': 'A'}]
    row = report.extend_group('database_coverage', 'pmi', name='A')
    row.details.raw_value = {'country': {'species': [['A', 2]]}}
    path = tmp_path / 'group.yaml'
    report.to_yaml(path, source='expected')
    restored = parse_yaml(path)
    assert restored.database_coverage.targets.expected == [{'role': 'pmi', 'taxon': 'A'}]
    assert restored.database_coverage.pmi[0].details.expected == {'country': {'species': [['A', 2]]}}
    assert restored.database_coverage.pmi[0]._name == 'A'


def test_missing_group_details_fails(tmp_path):
    """A row cannot silently drop its exact coverage observations."""
    path = tmp_path / 'group.yaml'
    path.write_text('sample_id: sample\ncomponents:\n- id: database_coverage\n  pmi:\n  - name: A\n    assertions: []\n')
    report = parse_yaml(path)
    assert report.database_coverage.pmi[0].details.is_drifted()


def test_all_sample_selections_match_fixture_membership():
    """Every core fixture pins the promised number and identity of detail hits."""
    from pathlib import Path
    from lib.complete import hit_selection
    expected_dir = Path(__file__).resolve().parent / 'expected'
    paths = sorted(expected_dir.glob('*.yaml'))
    assert len(paths) == 20
    for path in paths:
        report = parse_yaml(path)
        selection = hit_selection(report.sample_id)
        accessions = report.blast_modal.accessions.expected
        assert len(selection) == min(20, len(accessions))
        assert len({row['accession'] for row in selection}) == len(selection)
        assert [{'rank': row['rank'], 'accession': row['accession']}
                for row in report.blast_modal.selected_details.expected] == selection
        assert all(accessions[row['rank'] - 1] == row['accession'] for row in selection)


def test_later_chart_maximum_is_not_treated_as_legacy():
    """Only the first chart has a maximum count covered by a legacy check."""
    from copy import deepcopy
    from lib.additions import coverage_additions
    value = {'maps': [], 'messages': [], 'target': {'present': False},
             'country': {'present': False},
             'related': {'present': True, 'heading': 'Related', 'numbers': [],
                         'messages': [], 'species': [[['A', 4]], [['B', 8]]]}}
    changed = deepcopy(value)
    changed['related']['species'][1][0][1] = 9
    assert exact(coverage_additions(value), coverage_additions(changed)).is_drifted()
