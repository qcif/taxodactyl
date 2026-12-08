"""Browser regressions proving non-first values and missing sections are checked."""

from pathlib import Path

import pytest

from lib.complete import (
    collect_coverage, collect_hits, collect_publications, collect_tree, pane_values, hit_selection,
)
from lib.report import Report, exact_differences, find_report_html, parse_yaml
from lib.render import render_html
from lib.additions import hit_additions, publication_additions, coverage_additions, overview_additions, coverage_charts
from conftest import _drift_records


MUTATIONS = [
    ('hit_details', "const original = showBlastHit; showBlastHit = function(i) { original(i); if (i === 4) document.querySelector('#selectedHitAlignment').textContent = 'WRONG_ALIGNMENT'; };"),
    ('hit_details', "const original = showBlastHit; showBlastHit = function(i) { original(i); if (i === 4) document.querySelector('#selectedHitTaxonomy td').textContent = 'WRONG_TAXONOMY'; };"),
    ('hits', "document.querySelectorAll('#blastHitsModal tr.interactive')[1].children[1].textContent = 'WRONG_ACCESSION';"),
    ('publications', "document.querySelector('.source tbody tr td a').textContent = 'WRONG_SOURCE';"),
    ('publications', "const e = document.querySelector('.modal[id^=publicationsModal] .badge'); e.textContent = 'Flag 4Z';"),
    ('coverage', "document.querySelector('[id^=dbCovCountry] p.alert strong').textContent = 'Flag 5.3Z:';"),
    ('coverage', "const p = document.querySelector('[id^=dbcov-plot-relatedCountry]'); const values = p.data[0].y.slice(); values[1] = 'Wrong species'; Plotly.restyle(p, {y: [values]});"),
    ('tree', "leafNames[Object.keys(leafNames)[1]].label = 'Wrong leaf';"),
    ('coverage', "document.querySelector('[id^=dbCovRelated]').remove();"),
    ('overview', "const table = document.querySelectorAll('#results-summary table')[1]; const row = table.querySelector('tbody tr'); const extra = row.cloneNode(true); extra.querySelector('td').textContent = 'Unexpected target'; row.parentNode.appendChild(extra);"),
]


@pytest.mark.parametrize('field,mutation', MUTATIONS, ids=[
    'selected-alignment', 'selected-taxonomy', 'unselected-hit', 'source-accession', 'flag-4', 'flag-5-3',
    'later-country-bar', 'tree-leaf', 'missing-section', 'extra-target',
])
def test_changed_report_value_fails(driver, reports_dir, tmp_path, field, mutation):
    """Mutate only a disposable report and require a field-level difference."""
    original = find_report_html('Scenario_01', reports_dir)
    assert original is not None, 'Scenario_01 is required for browser mutation checks'
    html = original.read_text()
    injection = '<script>document.addEventListener("DOMContentLoaded", () => {' + mutation + '});</script>'
    mutated = tmp_path / original.name
    mutated.write_text(html.replace('</body>', injection + '</body>'))
    driver.get(mutated.as_uri())
    if field == 'hit_details':
        observed = hit_additions(*collect_hits(driver, hit_selection('Scenario_01')))['selected_details']
    elif field == 'hits':
        observed = hit_additions(*collect_hits(driver, hit_selection('Scenario_01')))['later_rows']
    elif field == 'publications':
        observed = publication_additions(collect_publications(driver)[0])
    elif field == 'coverage':
        value = collect_coverage(driver)[0]
        observed = coverage_charts(value)['chart_species'] if 'Wrong species' in mutation else coverage_additions(value)
    elif field == 'tree':
        observed = collect_tree(driver)
    else:
        observed = overview_additions(pane_values(driver, 'results-summary-tab', 'results-summary'))['target_rows']
    report = parse_yaml(Path(__file__).resolve().parent / 'expected/13_Scenario_01.yaml')
    if field == 'publications':
        assertion = report.publication_modal.candidates[0].details
    elif field == 'coverage':
        assertion = (report.database_coverage.pmi[0].chart_species if 'Wrong species' in mutation
                     else report.database_coverage.pmi[0].details)
    else:
        component, name = {'hits': ('blast_modal', 'later_rows'),
                           'tree': ('tree_modal', 'tree'),
                           'overview': ('overview_tab', 'target_rows'),
                           'hit_details': ('blast_modal', 'selected_details')}[field]
        assertion = getattr(getattr(report, component), name)
    assert assertion.expected is not None, f"Missing baseline: {field}"
    assertion.set_observed(observed)
    assert assertion.is_drifted(), f'Mutation escaped {field}'
    differences = assertion.differences()
    markers = {
        'hits': 'WRONG_ACCESSION',
        'tree': 'Wrong leaf',
        'overview': 'Unexpected target',
    }
    marker = markers.get(field)
    if field == 'hit_details':
        marker = 'WRONG_ALIGNMENT' if 'WRONG_ALIGNMENT' in mutation else 'WRONG_TAXONOMY'
    if field == 'publications':
        marker = 'WRONG_SOURCE' if 'WRONG_SOURCE' in mutation else 'Flag 4Z'
    if field == 'coverage':
        if '5.3Z' in mutation:
            marker = 'Flag 5.3Z'
        elif 'Wrong species' in mutation:
            marker = 'Wrong species'
        else:
            assert any('related.present' in path and old is True and new is False
                       for path, old, new in differences)
    if marker:
        assert any(marker in str(new) for _, _, new in differences), differences
    (tmp_path / 'differences.txt').write_text(repr(differences))
    review = {'results': [{
        'sample_id': report.sample_id, 'outcome': 'failed',
        'observed_html': str(mutated), 'reference_html': str(original.resolve()),
        'drifted': _drift_records(Report(report.sample_id, [assertion])),
    }]}
    (tmp_path / 'review.html').write_text(render_html(review))


def save_chart_review(tmp_path, report, assertions, observed_html, label):
    """Save only the chart assertions exercised by a disposable mutation."""
    import json
    from types import SimpleNamespace
    isolated = Report(report.sample_id, [])
    isolated.database_coverage = SimpleNamespace(pmi=[SimpleNamespace(**{a.assertion_id: a for a in assertions})], toi=[], candidate=[])
    payload = {'results': [{'sample_id': report.sample_id, 'outcome': 'failed' if isolated.drifted() else 'passed',
                           'observed_html': str(observed_html), 'drifted': _drift_records(isolated)}]}
    (tmp_path / f'{label}.json').write_text(json.dumps(payload, indent=2))
    (tmp_path / f'{label}.html').write_text(render_html(payload))


@pytest.mark.parametrize('section', ['related', 'country'])
@pytest.mark.parametrize('selection_index', [0, 1, 2], ids=['first', 'middle', 'last'])
def test_selected_chart_count_after_reorder(driver, reports_dir, tmp_path, section, selection_index):
    """Reordering cannot retarget any fixed first/middle/last species count."""
    import math
    original = find_report_html('Scenario_01', reports_dir)
    assert original is not None
    copied = tmp_path / original.name
    copied.write_bytes(original.read_bytes())
    driver.get(copied.as_uri())
    report = parse_yaml(Path(__file__).resolve().parent / 'expected/13_Scenario_01.yaml')
    row = report.database_coverage.pmi[0]
    chart = next(key for key in row.chart_counts.expected if key.startswith(section + '/'))
    selected = row.chart_counts.expected[chart]
    species = list(selected)[selection_index]
    value = collect_coverage(driver)[0]
    observed = coverage_charts(value)
    rows = observed['chart_counts'][chart]
    positions = [0, (len(rows)-1)//2, len(rows)-1]
    assert [rows[index][0] for index in positions] == list(selected)
    driver.execute_script('''
        const p = document.getElementById(arguments[0]);
        const pairs = p.data[0].y.map((name, i) => [name, p.data[0].x[i]]).reverse();
        pairs.find(row => row[0] === arguments[1])[1] = arguments[2];
        return Plotly.restyle(p, {y: [pairs.map(row => row[0])], x: [pairs.map(row => row[1])]});
    ''', chart.split('/', 1)[1], species, math.ceil(selected[species] + selected[species]*0.1) + 1)
    observed = coverage_charts(collect_coverage(driver)[0])
    row.chart_species.set_observed(observed['chart_species'])
    row.chart_counts.set_observed(observed['chart_counts'])
    assert not row.chart_species.is_drifted()
    assert row.chart_counts.is_drifted()
    differences = row.chart_counts.differences()
    assert len(differences) == 1 and f'({species})' in differences[0][0]
    save_chart_review(tmp_path, report, [row.chart_species, row.chart_counts], copied, 'selected-count')


@pytest.mark.parametrize('section', ['related', 'country'])
def test_chart_membership_and_unselected_counts(driver, reports_dir, tmp_path, section):
    """Exercise order, extra/missing/duplicate species and unselected counts."""
    from copy import deepcopy
    original = find_report_html('Scenario_01', reports_dir)
    assert original is not None
    copied = tmp_path / original.name
    copied.write_bytes(original.read_bytes())
    driver.get(copied.as_uri())
    report = parse_yaml(Path(__file__).resolve().parent / 'expected/13_Scenario_01.yaml')
    row = report.database_coverage.pmi[0]
    initial = coverage_charts(collect_coverage(driver)[0])
    chart = next(key for key in row.chart_counts.expected if key.startswith(section + '/'))
    selected = row.chart_counts.expected[chart]
    rows = initial['chart_counts'][chart]
    unselected = next(name for name, count in rows if name not in selected)
    selected_name = next(iter(selected))
    for change in ('reorder', 'insert', 'replace', 'duplicate', 'unselected-count', 'missing-selected'):
        pairs = deepcopy(rows)[::-1]
        if change == 'insert':
            pairs.insert(0, ['Unexpected species', 123])
        elif change == 'replace':
            pairs = [pair for pair in pairs if pair[0] != unselected] + [['Unexpected species', 123]]
        elif change == 'duplicate':
            pairs.append(next(pair for pair in pairs if pair[0] == selected_name))
        elif change == 'unselected-count':
            next(pair for pair in pairs if pair[0] == unselected)[1] += 1000
        elif change == 'missing-selected':
            pairs = [pair for pair in pairs if pair[0] != selected_name]
        driver.execute_script('''
            return Plotly.restyle(document.getElementById(arguments[0]),
                {y: [arguments[1].map(row => row[0])], x: [arguments[1].map(row => row[1])]});
        ''', chart.split('/', 1)[1], pairs)
        observed = coverage_charts(collect_coverage(driver)[0])
        row.chart_species.set_observed(observed['chart_species'])
        row.chart_counts.set_observed(observed['chart_counts'])
        assert row.chart_species.is_drifted() == (change not in ('reorder', 'unselected-count'))
        assert row.chart_counts.is_drifted() == (change in ('duplicate', 'missing-selected'))
        if change == 'replace':
            assert row.chart_species.differences()[0][2] == {
                'missing': [unselected], 'unexpected': ['Unexpected species'], 'duplicates': []}
        save_chart_review(tmp_path, report, [row.chart_species, row.chart_counts], copied, change)


@pytest.mark.parametrize('count,percentage,passes', [('110', '35%', True), ('111', '35%', False), ('110', '36%', False)])
def test_overview_count_policy_and_labels(driver, reports_dir, tmp_path, count, percentage, passes):
    """Real table headers label changed cells while adjacent percentages stay exact."""
    original = find_report_html('Scenario_01', reports_dir)
    copied = tmp_path / original.name
    copied.write_bytes(original.read_bytes())
    driver.get(copied.as_uri())
    values = pane_values(driver, 'results-summary-tab', 'results-summary')
    baseline = overview_additions(values)['target_rows']
    baseline[0][0]['cells'][0] = '100'
    baseline[0][0]['cells'][1] = '35%'
    driver.execute_script('''
        const table = Array.from(document.querySelectorAll('#results-summary table'))
            .filter(t => !t.closest('.modal'))[1];
        const cells = table.querySelector('tbody tr').children;
        cells[2].textContent = arguments[0]; cells[3].textContent = arguments[1];
    ''', count, percentage)
    from lib.report import Assertion
    assertion = Assertion({'id': 'target_rows', 'type': 'target_rows', 'value': baseline}, 'overview_tab', 'Scenario_01')
    observed = pane_values(driver, 'results-summary-tab', 'results-summary')
    assertion.table_metadata = observed['table_metadata'][1:]
    assertion.set_observed(overview_additions(observed)['target_rows'])
    assert assertion.is_drifted() is not passes
    if not passes:
        paths = [path for path, _, _ in assertion.differences()]
        assert all(baseline[0][0]['taxon'] in path for path in paths)
        assert any(('DB records' if count == '111' else 'Genus coverage') in path for path in paths)
