"""Complete, typed observations of the report's scientific result surfaces."""

import json
from pathlib import Path

from lib.report_helpers import close_modal, open_tab
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

DOM_HELPERS = r"""
const statusIcons = {
  'bi-check-circle-fill': '[yes]',
  'bi-x-circle-fill': '[no]',
  'bi-x': '[no]',
  'bi-exclamation-circle-fill': '[warning]',
  'bi-exclamation-triangle-fill': '[danger]',
  'bi-dash-circle-fill': '[unavailable]',
};
const text = element => {
  if (!element) return '';
  const copy = element.cloneNode(true);
  copy.querySelectorAll('.modal, script, style, .info-badge').forEach(
    e => e.remove());
  copy.querySelectorAll('br').forEach(e => e.replaceWith(' '));
  copy.querySelectorAll('svg').forEach(icon => {
    const key = Array.from(icon.classList).find(c => c in statusIcons);
    if (key) icon.replaceWith(statusIcons[key]);
  });
  return copy.textContent.replace(/\s+/g, ' ').trim();
};
const rows = table => Array.from(table.querySelectorAll('tr'))
  .filter(row => row.closest('table') === table && !row.querySelector(
    'a[onclick^="togglePublicationsCollapse"]'))
  .map(row => Array.from(row.children).filter(c => c.tagName === 'TD')
    .map(text))
  .filter(row => row.length);
const tables = pane => Array.from(pane.querySelectorAll('table'))
  .filter(t => !t.closest('.modal')).map(rows);
const alerts = scope => Array.from(scope.querySelectorAll('.alert'))
  .filter(e => !e.parentElement.closest('.alert') && !e.closest(
    '.modal'))
  .map(text);
const modalAlerts = scope => Array.from(scope.querySelectorAll(
    '.alert'))
  .filter(e => !e.parentElement.closest('.alert')).map(text);
"""


def evaluate(driver, script, *args):
    """Read semantic DOM values with whitespace-only normalization."""
    return driver.execute_script(DOM_HELPERS + script, *args)


def open_report_modal(driver, modal_id):
    """Open a report modal and wait for Bootstrap to finish its transition."""
    modal = driver.find_element(By.ID, modal_id)
    pane = driver.execute_script(
        'const p = arguments[0].closest(".tab-pane"); return p ?'
        ' [p.getAttribute("aria-labelledby"), p.id] : null;',
        modal,
    )
    if pane:
        open_tab(driver, *pane)
    driver.execute_script(
        "bootstrap.Modal.getOrCreateInstance(arguments[0]).show();", modal
    )
    WebDriverWait(driver, 10).until(EC.visibility_of(modal))
    WebDriverWait(driver, 10).until(
        lambda d: d.execute_script(
            "return"
            " !bootstrap.Modal.getInstance(arguments[0])._isTransitioning;",
            modal,
        )
    )
    return modal


def pane_values(driver, tab, pane_id):
    """Read complete table rows, flag codes and result explanations in a
    tab."""
    pane = open_tab(driver, tab, pane_id)
    return evaluate(
        driver,
        r"""
const pane = arguments[0];
return {
  tables: tables(pane),
  table_metadata: Array.from(pane.querySelectorAll('table'))
    .filter(t => !t.closest('.modal')).map(t => {
      const headings = Array.from(t.querySelectorAll('tr'))
        .filter(r => r.closest('table') === t && r.querySelector(
          'th'));
      const columns = headings.find(r => Array.from(r.children)
        .filter(c => c.tagName === 'TH' && c.colSpan === 1).length >
        1);
      const title = headings.find(r => r.children.length === 1 && r
        .children[0].colSpan > 1);
      return {
        title: title ? text(title) : '',
        columns: columns ? Array.from(columns.children).map(text) : []
      };
    }),
  flags: Array.from(pane.querySelectorAll('span.badge'))
    .filter(e => !e.closest('.modal') && /^Flag /.test(text(e))).map(
      text),
  messages: alerts(pane),
};
""",
        pane,
    )


def collect_hits(driver, selection):
    """Read every unfiltered hit row and exercise fixed accession/rank
    selections."""
    if not driver.find_elements(By.ID, "blastHitsModal"):
        return [], []
    modal = open_report_modal(driver, "blastHitsModal")
    result = evaluate(
        driver,
        r"""
const modal = arguments[0];
const table = modal.querySelector('table');
const hitRows = Array.from(table.querySelectorAll('tr.interactive'));
if (hitRows.some(row => row.style.display === 'none'))
  throw Error('All-hits modal is unexpectedly filtered');
const details = arguments[1].map(selected => {
  const row = hitRows.find(row => text(row.children[1]) === selected
    .accession);
  if (!row) return {
    accession: selected.accession,
    missing: true
  };
  row.click();
  return {
    accession: text(row.children[1]),
    rank: Number(text(row.children[0])),
    alignment: text(modal.querySelector('#selectedHitAlignment')),
    taxonomy: Array.from(modal.querySelectorAll(
        '#selectedHitTaxonomy tr'))
      .map(r => Array.from(r.children).map(text)),
  };
});
return [rows(table), details];
""",
        modal,
        selection,
    )
    close_modal(modal, driver)
    return result


def collect_publications(driver):
    """Read every source group, expanding publication rows before
    observation."""
    result = []
    modal_ids = [
        e.get_attribute("id")
        for e in driver.find_elements(
            By.CSS_SELECTOR, '.modal[id^="publicationsModal-"]'
        )
    ]
    for modal_id in modal_ids:
        modal = open_report_modal(driver, modal_id)
        for toggle in modal.find_elements(
            By.CSS_SELECTOR, 'a[onclick^="togglePublicationsCollapse"]'
        ):
            driver.execute_script("arguments[0].click();", toggle)
        result.append(
            evaluate(
                driver,
                r"""
const modal = arguments[0];
return {
  title: text(modal.querySelector('.modal-title')),
  flags: (text(modal.querySelector('.modal-body')).match(
    /Flag 4[A-Z]+/g) || []),
  messages: modalAlerts(modal),
  sources: Array.from(modal.querySelectorAll('div.source')).map(
    s => rows(s.querySelector('table'))),
};
""",
                modal,
            )
        )
        close_modal(modal, driver)
    return result


def collect_coverage(driver):
    """Read every role/target modal, its state messages, charts and map
    outcome."""
    result = []
    modal_ids = [
        e.get_attribute("id")
        for e in driver.find_elements(
            By.CSS_SELECTOR,
            '.modal[id^="pmi-"], .modal[id^="toi-"], .modal[id^="candidate-"]',
        )
    ]
    for modal_id in modal_ids:
        modal = open_report_modal(driver, modal_id)
        for button in modal.find_elements(
            By.CSS_SELECTOR, ".accordion-button.collapsed"
        ):
            driver.execute_script("arguments[0].click();", button)
        for chart in modal.find_elements(
            By.CSS_SELECTOR, ".verticalScrollChart"
        ):
            WebDriverWait(driver, 10).until(
                lambda d: d.execute_script(
                    "return !!arguments[0].data;", chart
                )
            )
        for picture in modal.find_elements(
            By.CSS_SELECTOR, ".occurrence-map img"
        ):
            WebDriverWait(driver, 10).until(
                lambda d: d.execute_script(
                    "return arguments[0].complete;", picture
                )
            )
        result.append(
            evaluate(
                driver,
                r"""
const modal = arguments[0];
const section = prefix => {
  const scope = modal.querySelector(`[id^="${prefix}"]`);
  if (!scope) return {
    present: false
  };
  return {
    present: true,
    heading: text(scope.querySelector('h3')),
    messages: modalAlerts(scope),
    numbers: Array.from(scope.querySelectorAll(
      '.big-number, .small-number')).map(text),
    charts: Array.from(scope.querySelectorAll('.verticalScrollChart'))
      .map(plot => {
        if (!plot.data || plot.data.length !== 1) throw Error(
          'Missing or unexpected chart series');
        const axis = plot._fullLayout.yaxis;
        const rows = plot.data[0].y.map((name, i) => [name, plot
          .data[0].x[i]
        ]);
        rows.sort((a, b) => axis.l2p(axis._categories.indexOf(a[
          0])) - axis.l2p(axis._categories.indexOf(b[0])));
        return {
          id: plot.id,
          rows
        };
      }),
  };
};
return {
  role: modal.id.split('-')[0],
  title: text(modal.querySelector('.modal-title')),
  messages: modalAlerts(modal),
  target: section('dbCovTarget-'),
  related: section('dbCovRelated-'),
  country: section('dbCovCountry-'),
  maps: Array.from(modal.querySelectorAll('.occurrence-map')).map(box =>
    ({
      caption: text(box.querySelector('p')),
      images: Array.from(box.querySelectorAll('img')).map(img => ({
        alt: img.alt,
        loaded: img.complete && img.naturalWidth > 0,
      })),
    })),
};
""",
                modal,
            )
        )
        close_modal(modal, driver)
    return result


def collect_tree(driver):
    """Read leaf labels from the displayed tree, including its query leaf."""
    if not driver.find_elements(By.ID, "distanceTreeModal"):
        return {"present": False, "leaves": []}
    modal = open_report_modal(driver, "distanceTreeModal")
    WebDriverWait(driver, 10).until(
        lambda d: d.execute_script(
            "return typeof phyloTreeModal !== 'undefined' && !!phyloTreeModal;"
        )
    )
    result = driver.execute_script(r"""
const leaves = phyloTreeModal.getGraphAfterLayout().leaves;
return {
  present: true,
  leaves: leaves.filter(node => node.id !== 'QUERY')
    .map(node => [node.id, node.label]).sort(),
  query: leaves.filter(node => node.id === 'QUERY').length === 1,
  canvas: !!document.querySelector('#phylotree-modal canvas'),
};
""")
    close_modal(modal, driver)
    return result


def hit_selection(sample_id):
    """Load a reviewed selection or name the required configuration repair."""
    path = Path(__file__).resolve().parents[1] / "hit_selection.json"
    selections = json.loads(path.read_text())
    if not isinstance(selections, dict):
        raise ValueError(f"Expected a sample mapping in {path}")
    if sample_id not in selections:
        raise ValueError(
            f"No reviewed hit selection for sample {sample_id!r} in {path}. "
            f"Add a reviewed fixed selection using {path.with_suffix('.md')}."
        )
    return selections[sample_id]
