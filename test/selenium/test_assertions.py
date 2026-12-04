"""Failure semantics for complete report-value assertions."""

import pytest

from lib.report import Assertion, Report, parse_yaml


def exact(expected, observed):
    """Build an exact assertion without any production extraction logic."""
    assertion = Assertion(
        {'id': 'rows', 'type': 'exact', 'value': expected},
        'report_values', 'sample',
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
    field = next(iter(SIMPLE_COMPONENTS['report_values']))
    assertion = exact({'species': [['a', 0]], 'empty': []}, None)
    assertion.assertion_id = field
    report = Report('sample', [assertion])
    path = tmp_path / 'sample.yaml'
    report.to_yaml(path, source='expected')
    restored = parse_yaml(path)
    assert getattr(restored.report_values, field).expected == assertion.expected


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
    path.write_text('sample_id: sample\ncomponents:\n- id: report_values\n  assertions: []\n')
    report = parse_yaml(path)
    assert report.report_values.hits.is_drifted()


def test_exact_type_cannot_be_weakened(tmp_path):
    """A partial-match fixture type cannot override the strict schema."""
    path = tmp_path / 'weak.yaml'
    path.write_text('sample_id: sample\ncomponents:\n- id: report_values\n  assertions:\n  - id: hits\n    type: contains\n    value: x\n')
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
