"""Browser regressions proving non-first values and missing sections are checked."""

from pathlib import Path

import pytest

from lib.complete import (
    collect_coverage, collect_hits, collect_publications, collect_tree, pane_values,
)
from lib.report import Report, exact_differences, find_report_html, parse_yaml
from lib.render import render_html
from conftest import _drift_records


MUTATIONS = [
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
    'second-hit', 'source-accession', 'flag-4', 'flag-5-3',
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
    if field == 'hits':
        observed = collect_hits(driver)[0]
    elif field == 'publications':
        observed = collect_publications(driver)
    elif field == 'coverage':
        observed = collect_coverage(driver)
    elif field == 'tree':
        observed = collect_tree(driver)
    else:
        observed = pane_values(driver, 'results-summary-tab', 'results-summary')
    report = parse_yaml(Path('expected/13_Scenario_01.yaml'))
    assertion = getattr(report.report_values, field)
    assert assertion.expected is not None, f"Missing baseline: {field}"
    assertion.set_observed(observed)
    assert assertion.is_drifted(), f'Mutation escaped {field}'
    differences = list(exact_differences(assertion.expected, observed))
    markers = {
        'hits': 'WRONG_ACCESSION',
        'tree': 'Wrong leaf',
        'overview': 'Unexpected target',
    }
    marker = markers.get(field)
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
