"""Browser regressions proving non-first values and missing sections are
checked."""

import json
import math
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace

import pytest
from conftest import _drift_records
from lib.additions import (coverage_additions, coverage_charts, hit_additions,
                           observe_group_details, overview_additions,
                           publication_additions)
from lib.complete import (collect_coverage, collect_hits, collect_publications,
                          collect_tree, evaluate, hit_selection, pane_values)
from lib.render import render_html
from lib.report import Assertion, Report, find_report_html, parse_yaml
from lib.report_helpers import open_tab
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import Select

MUTATIONS = [
    (
        "hit_details",
        (
            "const original = showBlastHit; showBlastHit = function(i) {"
            " original(i); if (i === 4)"
            " document.querySelector('#selectedHitAlignment').textContent ="
            " 'WRONG_ALIGNMENT'; };"
        ),
    ),
    (
        "hit_details",
        (
            "const original = showBlastHit; showBlastHit = function(i) {"
            " original(i); if (i === 4)"
            " document.querySelector('#selectedHitTaxonomy td').textContent ="
            " 'WRONG_TAXONOMY'; };"
        ),
    ),
    (
        "hit_details",
        (
            "const original = showBlastHit; showBlastHit = function(i) {"
            " original(i); if (i === 0)"
            " document.querySelector('#selectedHitTaxonomy tr:last-child td')"
            " .textContent += ' WRONG_TAXONOMY'; };"
        ),
    ),
    (
        "hits",
        (
            "document.querySelectorAll('#blastHitsModal"
            " tr.interactive')[1].remove();"
        ),
    ),
    (
        "publications",
        (
            "document.querySelector('.source tbody tr td a').textContent ="
            " 'WRONG_SOURCE';"
        ),
    ),
    (
        "publications",
        (
            "const e = document.querySelector('.modal[id^=publicationsModal]"
            " .badge'); e.textContent = 'Flag 4Z';"
        ),
    ),
    (
        "coverage",
        (
            "document.querySelector('[id^=dbCovCountry] p.alert"
            " strong').textContent = 'Flag 5.3Z:';"
        ),
    ),
    (
        "coverage",
        (
            "const p ="
            " document.querySelector('[id^=dbcov-plot-relatedCountry]'); const"
            " values = p.data[0].y.slice(); values[1] = 'Wrong species';"
            " Plotly.restyle(p, {y: [values]});"
        ),
    ),
    ("tree", "leafNames[Object.keys(leafNames)[1]].label = 'Wrong leaf';"),
    ("coverage", "document.querySelector('[id^=dbCovRelated]').remove();"),
    (
        "overview",
        (
            "const table = document.querySelectorAll('#results-summary"
            " table')[1]; const row = table.querySelector('tbody tr'); const"
            " extra = row.cloneNode(true);"
            " extra.querySelector('td').textContent = 'Unexpected target';"
            " row.parentNode.appendChild(extra);"
        ),
    ),
]


@pytest.mark.parametrize(
    "field,mutation",
    MUTATIONS,
    ids=[
        "selected-alignment",
        "selected-taxonomy",
        "first-hit-taxonomy",
        "missing-hit-row",
        "source-accession",
        "flag-4",
        "flag-5-3",
        "later-country-bar",
        "tree-leaf",
        "missing-section",
        "extra-target",
    ],
)
def test_changed_report_value_fails(
    driver, reports_dir, tmp_path, field, mutation
):
    """Mutate only a disposable report and require a field-level difference."""
    original = find_report_html("Scenario_01", reports_dir)
    assert (
        original is not None
    ), "Scenario_01 is required for browser mutation checks"
    html = original.read_text()
    injection = (
        '<script>document.addEventListener("DOMContentLoaded", () => {'
        + mutation
        + "});</script>"
    )
    mutated = tmp_path / original.name
    mutated.write_text(html.replace("</body>", injection + "</body>"))
    driver.get(mutated.as_uri())
    if field == "hit_details":
        observed = hit_additions(
            *collect_hits(driver, hit_selection("Scenario_01"))
        )["selected_details"]
    elif field == "hits":
        observed = hit_additions(
            *collect_hits(driver, hit_selection("Scenario_01"))
        )["row_count"]
    elif field == "publications":
        observed = publication_additions(collect_publications(driver)[0])
    elif field == "coverage":
        value = collect_coverage(driver)[0]
        observed = (
            coverage_charts(value)["chart_species"]
            if "Wrong species" in mutation
            else coverage_additions(value)
        )
    elif field == "tree":
        observed = collect_tree(driver)
    else:
        observed = overview_additions(
            pane_values(driver, "results-summary-tab", "results-summary")
        )["target_rows"]
    report = parse_yaml(
        Path(__file__).resolve().parent / "expected/13_Scenario_01.yaml"
    )
    if field == "publications":
        assertion = report.publication_modal.candidates[0].details
    elif field == "coverage":
        assertion = (
            report.database_coverage.pmi[0].chart_species
            if "Wrong species" in mutation
            else report.database_coverage.pmi[0].details
        )
    else:
        component, name = {
            "hits": ("blast_modal", "row_count"),
            "tree": ("tree_modal", "tree"),
            "overview": ("overview_tab", "target_rows"),
            "hit_details": ("blast_modal", "selected_details"),
        }[field]
        assertion = getattr(getattr(report, component), name)
    assert assertion.expected is not None, f"Missing baseline: {field}"
    assertion.set_observed(observed)
    assert assertion.is_drifted(), f"Mutation escaped {field}"
    differences = assertion.differences()
    if field == "hits":
        assert observed == assertion.expected - 1
    markers = {
        "tree": "Wrong leaf",
        "overview": "Unexpected target",
    }
    marker = markers.get(field)
    if field == "hit_details":
        marker = (
            "WRONG_ALIGNMENT"
            if "WRONG_ALIGNMENT" in mutation
            else "WRONG_TAXONOMY"
        )
    if field == "publications":
        marker = "WRONG_SOURCE" if "WRONG_SOURCE" in mutation else "Flag 4Z"
    if field == "coverage":
        if "5.3Z" in mutation:
            marker = "Flag 5.3Z"
        elif "Wrong species" in mutation:
            marker = "Wrong species"
        else:
            assert any(
                "related.present" in path and old is True and new is False
                for path, old, new in differences
            )
    if marker:
        assert any(
            marker in str(new) for _, _, new in differences
        ), differences
    (tmp_path / "differences.txt").write_text(repr(differences))
    review = {
        "results": [{
            "sample_id": report.sample_id,
            "outcome": "failed",
            "observed_html": str(mutated),
            "reference_html": str(original.resolve()),
            "drifted": _drift_records(Report(report.sample_id, [assertion])),
        }]
    }
    (tmp_path / "review.html").write_text(render_html(review))


def save_chart_review(
    tmp_path, report, assertions, observed_html, label, role="pmi"
):
    """Save only the chart assertions exercised by a disposable mutation."""
    isolated = Report(report.sample_id, [])
    isolated.database_coverage = SimpleNamespace(
        pmi=[], toi=[], candidate=[]
    )
    row = SimpleNamespace(**{a.assertion_id: a for a in assertions})
    getattr(isolated.database_coverage, role).append(row)
    payload = {
        "results": [{
            "sample_id": report.sample_id,
            "outcome": "failed" if isolated.drifted() else "passed",
            "observed_html": str(observed_html),
            "drifted": _drift_records(isolated),
        }]
    }
    (tmp_path / f"{label}.json").write_text(json.dumps(payload, indent=2))
    (tmp_path / f"{label}.html").write_text(render_html(payload))


@pytest.mark.parametrize("section", ["related", "country"])
@pytest.mark.parametrize(
    "selection_index", [0, 1, 2], ids=["first", "middle", "last"]
)
def test_selected_chart_count_after_reorder(
    driver, reports_dir, tmp_path, section, selection_index
):
    """Reordering cannot retarget any fixed first/middle/last species count."""
    original = find_report_html("Scenario_01", reports_dir)
    assert original is not None
    copied = tmp_path / original.name
    copied.write_bytes(original.read_bytes())
    driver.get(copied.as_uri())
    report = parse_yaml(
        Path(__file__).resolve().parent / "expected/13_Scenario_01.yaml"
    )
    row = report.database_coverage.pmi[0]
    chart = next(
        key
        for key in row.chart_counts.expected
        if key.startswith(section + "/")
    )
    selected = row.chart_counts.expected[chart]
    species = list(selected)[selection_index]
    value = collect_coverage(driver)[0]
    observed = coverage_charts(value)
    rows = observed["chart_counts"][chart]
    positions = [0, (len(rows) - 1) // 2, len(rows) - 1]
    assert [rows[index][0] for index in positions] == list(selected)
    driver.execute_script(
        r"""
const p = document.getElementById(arguments[0]);
const pairs = p.data[0].y.map((name, i) => [name, p.data[0].x[i]])
  .reverse();
pairs.find(row => row[0] === arguments[1])[1] = arguments[2];
return Plotly.restyle(p, {
  y: [pairs.map(row => row[0])],
  x: [pairs.map(row => row[1])]
});
""",
        chart.split("/", 1)[1],
        species,
        math.ceil(selected[species] + selected[species] * 0.1) + 1,
    )
    observed = coverage_charts(collect_coverage(driver)[0])
    row.chart_species.set_observed(observed["chart_species"])
    row.chart_counts.set_observed(observed["chart_counts"])
    assert not row.chart_species.is_drifted()
    assert row.chart_counts.is_drifted()
    differences = row.chart_counts.differences()
    assert len(differences) == 1 and f"({species})" in differences[0][0]
    save_chart_review(
        tmp_path,
        report,
        [row.chart_species, row.chart_counts],
        copied,
        "selected-count",
    )


@pytest.mark.parametrize("section,role", [
    ("related", "pmi"), ("country", "pmi"), ("related", "toi"),
])
def test_chart_membership_and_unselected_counts(
    driver, reports_dir, tmp_path, section, role
):
    """Exercise order, extra/missing/duplicate species and unselected
    counts."""
    original = find_report_html("Scenario_01", reports_dir)
    assert original is not None
    copied = tmp_path / original.name
    copied.write_bytes(original.read_bytes())
    driver.get(copied.as_uri())
    report = parse_yaml(
        Path(__file__).resolve().parent / "expected/13_Scenario_01.yaml"
    )
    row = getattr(report.database_coverage, role)[0]
    repeated = role == "toi"

    def read_charts():
        """Read the tested role from the disposable browser report."""
        target = next(item for item in collect_coverage(driver)
                      if item["role"] == role)
        return coverage_charts(target)

    initial = read_charts()
    chart = next(
        key
        for key in row.chart_counts.expected
        if key.startswith(section + "/")
    )
    selected = row.chart_counts.expected[chart]
    rows = initial["chart_counts"][chart]
    unselected = next(name for name, count in rows if name not in selected)
    selected_name = next(iter(selected))
    for change in (
        "reorder",
        "insert",
        "remove",
        "replace",
        "duplicate",
        "unselected-count",
        "missing-selected",
    ):
        pairs = deepcopy(rows)[::-1]
        if change == "insert":
            pairs.insert(0, ["Unexpected species", 123])
        elif change == "remove":
            pairs = [pair for pair in pairs if pair[0] != unselected]
        elif change == "replace":
            pairs = (
                [pair for pair in pairs if pair[0] != unselected]
                + [["Unexpected species", 123]]
            )
        elif change == "duplicate":
            pairs.append(
                next(pair for pair in pairs if pair[0] == selected_name)
            )
        elif change == "unselected-count":
            next(pair for pair in pairs if pair[0] == unselected)[1] += 1000
        elif change == "missing-selected":
            pairs = [pair for pair in pairs if pair[0] != selected_name]
        driver.execute_script(
            r"""
return Plotly.restyle(document.getElementById(arguments[0]), {
  y: [arguments[1].map(row => row[0])],
  x: [arguments[1].map(row => row[1])]
});
""",
            chart.split("/", 1)[1],
            pairs,
        )
        observed = read_charts()
        row.chart_species.set_observed(observed["chart_species"])
        row.chart_counts.set_observed(observed["chart_counts"])
        assert row.chart_species.is_drifted() == (
            change not in ("reorder", "unselected-count")
            and not (repeated and change == "replace")
        )
        assert row.chart_counts.is_drifted() == (
            change in ("duplicate", "missing-selected")
        )
        if change == "replace" and not repeated:
            assert row.chart_species.differences()[0][2] == {
                "missing": [unselected],
                "unexpected": ["Unexpected species"],
                "duplicates": [],
            }
        save_chart_review(
            tmp_path,
            report,
            [row.chart_species, row.chart_counts],
            copied,
            change,
            role=role,
        )


@pytest.mark.parametrize(
    "count,percentage,passes",
    [("110", "35%", True), ("111", "35%", False), ("110", "36%", False)],
)
def test_overview_count_policy_and_labels(
    driver, reports_dir, tmp_path, count, percentage, passes
):
    """Real table headers label changed cells while adjacent percentages stay
    exact."""
    original = find_report_html("Scenario_01", reports_dir)
    copied = tmp_path / original.name
    copied.write_bytes(original.read_bytes())
    driver.get(copied.as_uri())
    values = pane_values(driver, "results-summary-tab", "results-summary")
    baseline = overview_additions(values)["target_rows"]
    baseline[0][0]["cells"][0] = "100"
    baseline[0][0]["cells"][1] = "35%"
    driver.execute_script(
        r"""
const table = Array.from(document.querySelectorAll(
    '#results-summary table'))
  .filter(t => !t.closest('.modal'))[1];
const cells = table.querySelector('tbody tr').children;
cells[2].textContent = arguments[0];
cells[3].textContent = arguments[1];
""",
        count,
        percentage,
    )
    assertion = Assertion(
        {"id": "target_rows", "type": "target_rows", "value": baseline},
        "overview_tab",
        "Scenario_01",
    )
    observed = pane_values(driver, "results-summary-tab", "results-summary")
    assertion.table_metadata = observed["table_metadata"][1:]
    assertion.set_observed(overview_additions(observed)["target_rows"])
    assert assertion.is_drifted() is not passes
    if not passes:
        paths = [path for path, _, _ in assertion.differences()]
        assert all(baseline[0][0]["taxon"] in path for path in paths)
        assert any(
            ("DB records" if count == "111" else "Genus coverage") in path
            for path in paths
        )


def test_selected_and_boundary_hit_cells(driver, reports_dir, tmp_path):
    """Change selected, unselected and last cells in a disposable report."""
    original = find_report_html("Scenario_01", reports_dir)
    copied = tmp_path / original.name
    copied.write_bytes(original.read_bytes())
    driver.get(copied.as_uri())
    path = Path(__file__).parent / "expected/13_Scenario_01.yaml"
    report = parse_yaml(path)
    selection = hit_selection(report.sample_id)
    ranks = {entry["rank"] for entry in selection}
    selected_limit = report.blast_modal.row_count.expected
    other = next(i for i in range(2, selected_limit) if i not in ranks)
    selected = min(ranks - {1})
    driver.execute_script("""
        const rows = document.querySelectorAll(
            '#blastHitsModal tr.interactive');
        rows[arguments[0] - 1].children[1].textContent = 'UNSELECTED';
        rows[arguments[1] - 1].children[2].textContent = 'SELECTED_CELL';
        rows[rows.length - 1].children[2].textContent = 'LAST_CELL';
    """, other, selected)
    observed = hit_additions(*collect_hits(driver, selection))
    assert observed["selected_details"] == (
        report.blast_modal.selected_details.expected
    )
    assert observed["row_count"] == report.blast_modal.row_count.expected
    assertion = report.blast_modal.selected_rows
    assertion.set_observed(observed["selected_rows"])
    assert assertion.is_drifted()
    changes = [new for _, _, new in assertion.differences()]
    assert changes == ["SELECTED_CELL", "LAST_CELL"]


@pytest.mark.parametrize("source,ids", [
    ("(QUERY:1,A:1);", ["A"]),
    ("(QUERY:1,A:1,B:1,C:1);", ["A", "B", "C"]),
    ("(A:1,B:1);", ["A", "B"]),
])
def test_tree_membership(driver, reports_dir, tmp_path, source, ids):
    """Vary only the tree source while keeping the same label lookup."""
    original = find_report_html("Scenario_01", reports_dir)
    copied = tmp_path / original.name
    html = original.read_text().replace(
        "source: newickString,", f"source: {json.dumps(source)},"
    ).replace(
        "const leafNames = {",
        "const leafNames = {A: {label: 'Alpha'}, B: {label: 'Beta'},",
    )
    copied.write_text(html)
    driver.get(copied.as_uri())
    tree = collect_tree(driver)
    assert tree["query"] == ("QUERY" in source)
    labels = {"A": "Alpha", "B": "Beta", "C": "C"}
    assert tree["leaves"] == [[key, labels[key]] for key in ids]


def test_status_icons(driver):
    """Removing a negative or swapping warning levels changes the cell."""
    driver.get("data:text/html,<table><tr><td></td></tr></table>")
    values = evaluate(driver, """
const cell = document.querySelector('td');
return ['x', '', 'exclamation-circle-fill', 'exclamation-triangle-fill',
        'dash-circle-fill', 'check-circle-fill'].map(icon => {
  cell.innerHTML = icon ? '<svg class="bi bi-' + icon + '"></svg>' : '';
  return text(cell);
});
""")
    assert values == [
        "[no]", "", "[warning]", "[danger]", "[unavailable]", "[yes]"
    ]


def test_publication_ingestion():
    """Add a buttonless taxon once and preserve existing source rows."""
    report = Report.from_schema("sample")
    report.extend_group("publication_modal", "candidates", name="B")
    message = "No publication data available for A."
    values = [
        dict(title="Publications - A", sources=[], flags=[],
             messages=[message]),
        dict(title="Publications - B", sources=[["one"]], flags=[],
             messages=[]),
    ]
    for _ in range(2):
        observe_group_details(
            report, "publication_modal", "candidates", values
        )
    rows = report.publication_modal.candidates
    assert [row._name for row in rows] == ["B", "A"]
    assert rows[0].details.observed["sources"] == [["one"]]
    assert rows[1].details.observed == {
        "sources": [], "flag4": [], "explanations": [message]
    }


def test_first_negative_match(driver, reports_dir):
    """A missing cross must fail even when the green tick stays absent."""
    original = find_report_html("Scenario_02", reports_dir)
    driver.get(original.resolve().as_uri())
    report = parse_yaml(Path(__file__).parent / "expected/14_Scenario_02.yaml")
    assertion = report.overview_tab.target_rows
    for removed in (False, True):
        if removed:
            driver.execute_script("""
const tables = Array.from(document.querySelectorAll('#results-summary table'))
  .filter(table => !table.closest('.modal'));
tables[2].querySelector('tbody tr td:nth-child(2) svg.bi-x').remove();
""")
        pane = pane_values(driver, "results-summary-tab", "results-summary")
        assertion.set_observed(overview_additions(pane)["target_rows"])
        assert assertion.is_drifted() == removed


OVERRIDE_FLAG_BADGES = {"Flag 1B", "Flag 1C", "Flag 1D"}
NO_OVERRIDE_FLAG_BADGES = {"Flag 1A", "Flag 1E"}
OVERRIDE_SELECT_IDS = {
    "species": "conclusionOverrideSpecies",
    "genus": "conclusionOverrideGenus",
}
OVERRIDE_NOTE = (
    "Analyst conclusion: Conclusion updated by the analyst: {name} ({rank}),"
    " based on the reported evidence."
)
CONCLUSION_STATE = r"""
const alert = document.querySelector('#results-summary .alert');
const headline = alert.querySelector('p');
const emphasis = headline.querySelector('em');
const note = document.getElementById('analystConclusionNote');
const section = document.getElementById('conclusionOverride');
const visible = element => element.offsetParent !== null;
const radios = Array.from(document.querySelectorAll(
  '[name="conclusionOverride"]'));
const lastRadioBottom = radios.length ? radios[radios.length - 1]
  .closest('.form-check').getBoundingClientRect().bottom : null;
const selects = ['conclusionOverrideSpecies', 'conclusionOverrideGenus']
  .map(id => document.getElementById(id)).filter(Boolean);
const taxonomyCheck = Array.from(document.querySelectorAll('#conclusions h3'))
  .find(h => text(h) === 'Taxonomy Check');
return {
  alert_classes: Array.from(alert.classList).sort(),
  headline_classes: Array.from(headline.classList).sort(),
  headline: text(headline),
  name: emphasis ? text(emphasis) : null,
  icons: Array.from(headline.querySelectorAll('svg')).map(
    svg => svg.getAttribute('class')),
  flag_row: text(alert.querySelector('.row')),
  note: note ? text(note) : null,
  section_visible: section ? visible(section) : null,
  before_taxonomy_check: section && taxonomyCheck ? Boolean(
    section.compareDocumentPosition(taxonomyCheck)
    & Node.DOCUMENT_POSITION_FOLLOWING) : null,
  radios: radios.map(radio => [radio.value, radio.checked, radio.disabled]),
  selects: selects.map(
    select => [select.value, select.disabled, visible(select)]),
  visible_selects_below_radios: selects.filter(visible).every(
    select => select.getBoundingClientRect().top >= lastRadioBottom),
};
"""
DISPLAYED_STATE_KEYS = (
    "alert_classes", "headline_classes", "headline", "name", "icons",
    "flag_row", "note",
)
CAPTURE_SAVED_REPORT = """
const [readonly, done] = arguments;
window.showSaveFilePicker = async () => ({
  createWritable: async () => {
    let html = '';
    return {
      write: async data => { html = data; },
      close: async () => done(html),
    };
  },
});
saveReport(readonly);
"""


def _flag1_badge(driver, path):
    """Open a report and return its Overview tab Flag 1 badge text."""
    driver.get(path.resolve().as_uri())
    return evaluate(
        driver,
        "return text(document.querySelector("
        "'#results-summary .alert span.badge'));",
    )


def _click(driver, element):
    """Scroll an element to the middle of the window, then click it."""
    driver.execute_script(
        "arguments[0].scrollIntoView("
        "{block: 'center', behavior: 'instant'});", element)
    element.click()


def _answer_positive_id(driver, answer):
    """Answer "A positive species identification has been made"."""
    _click(driver, driver.find_element(
        By.CSS_SELECTOR, f'label[for="conclusion_chk_1_{answer}"]'))


def _open_override_report(driver, reports_dir, confirm=True):
    """Open the first Flag 1B/1C/1D report on its Conclusions tab, and
    answer "Yes" to the positive identification check unless told not to."""
    for path in sorted(reports_dir.glob("*.html")):
        if _flag1_badge(driver, path) in OVERRIDE_FLAG_BADGES:
            open_tab(driver, "conclusions-tab", "conclusions")
            if confirm:
                _answer_positive_id(driver, "yes")
            return path
    pytest.fail(f"No Flag 1B, 1C or 1D report found in {reports_dir}")


def _conclusion_state(driver):
    """Read the Overview headline and the override form's state."""
    return evaluate(driver, CONCLUSION_STATE)


def _displayed(state):
    """Keep only the parts of a conclusion state shown on the Overview tab."""
    return {key: state[key] for key in DISPLAYED_STATE_KEYS}


def _choose_override(driver, value, option_index=None):
    """Check an override radio and pick an option; return the option text."""
    _click(driver, driver.find_element(By.ID, f"conclusionOverride_{value}"))
    if option_index is None:
        return None
    element = driver.find_element(By.ID, OVERRIDE_SELECT_IDS[value])
    _click(driver, element)
    select = Select(element)
    select.select_by_index(option_index)
    return select.first_selected_option.text


def _option_count(driver, value):
    """Count the options in an override select."""
    select = Select(driver.find_element(By.ID, OVERRIDE_SELECT_IDS[value]))
    return len(select.options)


def _expected_override(before, name, rank, level, icon):
    """Describe the Overview headline after an analyst override."""
    original_class = next(
        c for c in before["alert_classes"] if c.startswith("alert-"))
    original_box = next(
        c for c in before["headline_classes"] if c.startswith("box-"))
    return {
        "alert_classes": sorted(
            set(before["alert_classes"]) - {original_class}
            | {f"alert-{level}"}),
        "headline_classes": sorted(
            set(before["headline_classes"]) - {original_box}
            | {f"box-{level}"}),
        "name": name,
        "icons": [f"bi bi-{icon}"],
        "flag_row": before["flag_row"],
        "note": OVERRIDE_NOTE.format(name=name, rank=rank),
    }


def _visible_selects(state):
    """Return whether each override select is shown."""
    return [visible for _, _, visible in state["selects"]]


def test_conclusion_override_default(driver, reports_dir):
    """The form is hidden until a positive ID is confirmed, then starts on
    "keep" with no list shown and the Overview headline unchanged."""
    _open_override_report(driver, reports_dir, confirm=False)
    hidden = _conclusion_state(driver)
    assert hidden["section_visible"] is False
    assert hidden["before_taxonomy_check"] is True
    assert "Inconclusive" in hidden["headline"]
    assert hidden["name"] is None
    assert hidden["note"] == ""
    pane = pane_values(driver, "results-summary-tab", "results-summary")
    assert "Conclusion updated by the analyst" not in pane["messages"][0]

    open_tab(driver, "conclusions-tab", "conclusions")
    _answer_positive_id(driver, "yes")
    shown = _conclusion_state(driver)
    assert shown["section_visible"] is True
    assert shown["radios"] == [
        ["keep", True, False],
        ["species", False, False],
        ["genus", False, False],
    ]
    assert _visible_selects(shown) == [False, False]
    assert _displayed(shown) == _displayed(hidden)


def test_conclusion_override_species(driver, reports_dir):
    """A non-first species turns the headline green with an analyst note;
    only the species list is shown, below the radio buttons."""
    _open_override_report(driver, reports_dir)
    assert _option_count(driver, "species") >= 2
    before = _conclusion_state(driver)
    species = _choose_override(driver, "species", 1)
    after = _conclusion_state(driver)
    expected = _expected_override(
        before, species, "species", "success", "check-circle-fill")
    assert {key: after[key] for key in expected} == expected
    assert after["selects"][0] == [species, False, True]
    assert _visible_selects(after) == [True, False]
    assert after["visible_selects_below_radios"] is True


def test_conclusion_override_genus(driver, reports_dir):
    """A genus replaces an earlier species choice with a yellow headline;
    only the genus list is shown, below the radio buttons."""
    _open_override_report(driver, reports_dir)
    before = _conclusion_state(driver)
    _choose_override(driver, "species", 1)
    last_genus = _option_count(driver, "genus") - 1
    genus = _choose_override(driver, "genus", last_genus)
    after = _conclusion_state(driver)
    expected = _expected_override(
        before, genus, "genus", "warning", "exclamation-circle-fill")
    assert {key: after[key] for key in expected} == expected
    assert after["selects"][1] == [genus, False, True]
    assert _visible_selects(after) == [False, True]
    assert after["visible_selects_below_radios"] is True


def test_conclusion_override_reset(driver, reports_dir):
    """Choosing "keep" again restores the automated headline exactly."""
    _open_override_report(driver, reports_dir)
    before = _conclusion_state(driver)
    _choose_override(driver, "species", 1)
    assert _displayed(_conclusion_state(driver)) != _displayed(before)
    _choose_override(driver, "keep")
    after = _conclusion_state(driver)
    assert _displayed(after) == _displayed(before)
    assert _visible_selects(after) == [False, False]


def test_conclusion_override_positive_id_no(driver, reports_dir):
    """Answering "No" hides the form and restores the automated headline."""
    _open_override_report(driver, reports_dir)
    before = _conclusion_state(driver)
    _choose_override(driver, "species", 1)
    _answer_positive_id(driver, "no")
    after = _conclusion_state(driver)
    assert after["section_visible"] is False
    assert after["radios"][0] == ["keep", True, False]
    assert _displayed(after) == _displayed(before)


@pytest.mark.parametrize(
    "readonly", [False, True], ids=["editable", "readonly"])
def test_conclusion_override_saved_copy(driver, reports_dir, tmp_path,
                                        readonly):
    """A saved copy keeps the override; an editable copy can still reset."""
    _open_override_report(driver, reports_dir)
    automated = _conclusion_state(driver)
    species = _choose_override(driver, "species", 1)
    overridden = _conclusion_state(driver)
    saved = tmp_path / "saved.html"
    saved.write_text(
        driver.execute_async_script(CAPTURE_SAVED_REPORT, readonly),
        encoding="utf-8",
    )

    driver.get(saved.as_uri())
    open_tab(driver, "conclusions-tab", "conclusions")
    state = _conclusion_state(driver)
    assert _displayed(state) == _displayed(overridden)
    assert state["section_visible"] is True
    assert state["selects"][0][0] == species
    assert _visible_selects(state) == [True, False]
    if readonly:
        assert [radio[1:] for radio in state["radios"]] == [
            [False, True], [True, True], [False, True]]
        assert [select[1] for select in state["selects"]] == [True, True]
        return
    assert state["radios"] == overridden["radios"]
    assert state["selects"] == overridden["selects"]
    _choose_override(driver, "keep")
    assert _displayed(_conclusion_state(driver)) == _displayed(automated)


def test_conclusion_override_absent(driver, reports_dir):
    """Flag 1A and 1E reports have no override form and no analyst note."""
    checked = []
    for path in sorted(reports_dir.glob("*.html")):
        if _flag1_badge(driver, path) not in NO_OVERRIDE_FLAG_BADGES:
            continue
        checked.append(path.name)
        assert not driver.find_elements(By.NAME, "conclusionOverride")
        assert _conclusion_state(driver)["note"] in (None, "")
    if not checked:
        pytest.fail(f"No Flag 1A or 1E report found in {reports_dir}")
