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
    """A selected maximum in a later chart is still checked by species."""
    assertion = chart_assertion('species_counts', {'related/second': {'B': 100}},
                                {'related/first': [['A', 4]], 'related/second': [['B', 111]]})
    assert assertion.is_drifted()
    assert assertion.differences()[0][1]['allowed'] == [90, 110]


def chart_assertion(kind, expected, observed):
    """Build a typed chart assertion from controlled inputs."""
    assertion = Assertion({'id': 'chart', 'type': kind, 'value': expected}, 'database_coverage', 'sample')
    assertion.set_observed(observed)
    return assertion


def test_species_membership_is_unordered_and_grouped():
    """Reordering passes and membership drift reports names once."""
    assertion = chart_assertion('species_membership', {'related/chart': ['A', 'B']}, {'related/chart': ['B', 'A']})
    assert not assertion.is_drifted()
    assertion.set_observed({'related/chart': ['B', 'C']})
    assert assertion.is_drifted()
    differences = assertion.differences()
    assert len(differences) == 1
    assert differences[0][2] == {'missing': ['A'], 'unexpected': ['C'], 'duplicates': []}


@pytest.mark.parametrize('observed', [None, {}, {'country/chart': ['A']}, {'related/chart': ['A', 'A']}])
def test_species_membership_rejects_missing_wrong_chart_and_duplicates(observed):
    """Missing observations, wrong associations and duplicate names fail."""
    assert chart_assertion('species_membership', {'related/chart': ['A']}, observed).is_drifted()


@pytest.mark.parametrize('expected,observed,passes', [
    (0, 0, True), (0, 1, False), (1, 0, True), (1, 2, True), (1, 3, False),
    (5, 4, True), (5, 6, True), (5, 3, False), (5, 7, False),
    (100, 90, True), (100, 110, True), (100, 89, False), (100, 111, False),
    (1, -1, False), (5, None, False), (5, '5', False), (5, True, False), (5, 5.5, False),
])
def test_sampled_counts_use_existing_integer_tolerance(expected, observed, passes):
    """Named count checks use the existing rounded inclusive bounds."""
    assertion = chart_assertion('species_counts', {'related/chart': {'A': expected}}, {'related/chart': [['B', 999], ['A', observed]]})
    assert assertion.is_drifted() is not passes
    assert assertion.flex == 0.1


def test_sampled_counts_ignore_unselected_counts_but_keep_species_identity():
    """New or reordered rows never retarget an existing count assertion."""
    assertion = chart_assertion('species_counts', {'related/chart': {'A': 100}}, {'related/chart': [['B', 1000], ['A', 105]]})
    assert not assertion.is_drifted()
    assert assertion.is_drifted(strict=True)
    assertion.set_observed({'related/chart': [['B', 100]]})
    assert assertion.is_drifted()
    assert 'A' in assertion.differences()[0][0]


@pytest.mark.parametrize('kind', ['species_membership', 'species_counts'])
def test_chart_empty_and_missing_are_distinct(kind):
    """An empty chart contract passes only with a collected empty result."""
    assert not chart_assertion(kind, {}, {}).is_drifted()
    assert chart_assertion(kind, {}, None).is_drifted()
    assert chart_assertion(kind, None, {}).is_drifted()


def test_chart_contract_round_trip_and_review(tmp_path):
    """Typed chart fields retain fixed names and tolerance in YAML and review."""
    from conftest import _drift_records
    from lib.render import render_html
    report = Report.from_schema('sample')
    row = report.extend_group('database_coverage', 'pmi', name='Target')
    row.chart_species.raw_value = {'related/chart': ['A', 'B']}
    row.chart_counts.raw_value = {'related/chart': {'A': 100}}
    path = tmp_path / 'charts.yaml'
    report.to_yaml(path, source='expected')
    restored = parse_yaml(path)
    row = restored.database_coverage.pmi[0]
    assert row.chart_counts.expected == {'related/chart': {'A': 100}}
    assert row.chart_counts.flex == 0.1
    row.chart_species.set_observed({'related/chart': ['B', 'C']})
    row.chart_counts.set_observed({'related/chart': [['A', 111], ['C', 200]]})
    partial = Report('sample', [row.chart_species, row.chart_counts])
    partial.database_coverage.pmi = [row]
    partial.database_coverage.toi = []
    partial.database_coverage.candidate = []
    records = [r for r in _drift_records(partial) if r['type'] in ('species_counts', 'species_membership')]
    assert len(records) == 2
    page = render_html({'results': [{'sample_id': 'sample', 'outcome': 'failed', 'drifted': records}]})
    assert 'missing' in page and 'unexpected' in page and 'allowed' in page
    assert row.chart_counts.observed_for_yaml() == {'related/chart': {'A': 111}}


@pytest.mark.parametrize('names', [[], ['A'], ['A', 'B'], ['A', 'B', 'C'], ['A', 'B', 'C', 'D']])
def test_ingest_selection_cardinality(names):
    """Initial selection covers small charts without selecting a species twice."""
    assertion = chart_assertion('species_counts', None, {'related/chart': [[name, 10] for name in names]})
    selected = assertion.observed_for_yaml()['related/chart']
    assert len(selected) == min(3, len(names))
    if names:
        assert list(selected) == list(dict.fromkeys([names[0], names[(len(names)-1)//2], names[-1]]))


def test_coverage_fixture_selections_are_complete_and_fixed():
    """Every chart retains full membership and its provenance-backed selection."""
    from pathlib import Path
    paths = sorted((Path(__file__).resolve().parent / 'expected').glob('*.yaml'))
    assert len(paths) == 20
    for path in paths:
        report = parse_yaml(path)
        provenance = report.provenance['database_coverage']['chart_selection']
        for role in ('pmi', 'toi', 'candidate'):
            for row in getattr(report.database_coverage, role):
                from lib.report import coverage_subject
                target = coverage_subject(row.title.expected)
                evidence = next(record for record in provenance if record['role'] == role and record['taxon'] == target)
                assert row.chart_counts.flex == 0.1
                assert row.chart_counts.expected.keys() == row.chart_species.expected.keys()
                for chart, species in row.chart_species.expected.items():
                    counts = row.chart_counts.expected[chart]
                    assert len(counts) == min(3, len(species))
                    assert set(counts) <= set(species)
                    record = next(record for record in evidence['charts'] if record['chart'] == chart)
                    assert counts == {entry['species']: entry['count'] for entry in record['selected']}
                    assert [species[entry['position'] - 1] for entry in record['selected']] == list(counts)
