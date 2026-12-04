"""Complete, typed observations of the report's scientific result surfaces."""

from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC

from lib.report import open_tab
from lib.candidate import close_modal


DOM_HELPERS = r"""
const text = element => {
    if (!element) return '';
    const copy = element.cloneNode(true);
    copy.querySelectorAll('.modal, script, style, .info-badge').forEach(e => e.remove());
    copy.querySelectorAll('br').forEach(e => e.replaceWith(' '));
    copy.querySelectorAll('svg.bi-check-circle-fill, svg.bi-x-circle-fill').forEach(
        e => e.replaceWith(e.classList.contains('bi-check-circle-fill') ? '[yes]' : '[no]'));
    return copy.textContent.replace(/\s+/g, ' ').trim();
};
const rows = table => Array.from(table.querySelectorAll('tr'))
    .filter(row => row.closest('table') === table && !row.querySelector('a[onclick^="togglePublicationsCollapse"]'))
    .map(row => Array.from(row.children).filter(c => c.tagName === 'TD').map(text))
    .filter(row => row.length);
const tables = pane => Array.from(pane.querySelectorAll('table'))
    .filter(t => !t.closest('.modal')).map(rows);
const alerts = scope => Array.from(scope.querySelectorAll('.alert'))
    .filter(e => !e.parentElement.closest('.alert') && !e.closest('.modal'))
    .map(text);
const modalAlerts = scope => Array.from(scope.querySelectorAll('.alert'))
    .filter(e => !e.parentElement.closest('.alert')).map(text);
"""


def evaluate(driver, script, *args):
    """Read semantic DOM values with whitespace-only normalization."""
    return driver.execute_script(DOM_HELPERS + script, *args)


def open_report_modal(driver, modal_id):
    """Open a report modal and wait for Bootstrap to finish its transition."""
    modal = driver.find_element(By.ID, modal_id)
    pane = driver.execute_script(
        'const p = arguments[0].closest(".tab-pane"); return p ? [p.getAttribute("aria-labelledby"), p.id] : null;', modal)
    if pane:
        open_tab(driver, *pane)
    driver.execute_script('bootstrap.Modal.getOrCreateInstance(arguments[0]).show();', modal)
    WebDriverWait(driver, 10).until(EC.visibility_of(modal))
    WebDriverWait(driver, 10).until(
        lambda d: d.execute_script(
            'return !bootstrap.Modal.getInstance(arguments[0])._isTransitioning;', modal))
    return modal


def pane_values(driver, tab, pane_id):
    """Read complete table rows, flag codes and result explanations in a tab."""
    pane = open_tab(driver, tab, pane_id)
    return evaluate(driver, """
        const pane = arguments[0];
        return {
            tables: tables(pane),
            flags: Array.from(pane.querySelectorAll('span.badge'))
                .filter(e => !e.closest('.modal') && /^Flag /.test(text(e))).map(text),
            messages: alerts(pane),
        };
    """, pane)


def collect_hits(driver):
    """Read every unfiltered hit row and exercise each row's detail renderer."""
    if not driver.find_elements(By.ID, 'blastHitsModal'):
        return [], []
    modal = open_report_modal(driver, 'blastHitsModal')
    result = evaluate(driver, """
        const modal = arguments[0];
        const table = modal.querySelector('table');
        const hitRows = Array.from(table.querySelectorAll('tr.interactive'));
        if (hitRows.some(row => row.style.display === 'none'))
            throw Error('All-hits modal is unexpectedly filtered');
        const details = hitRows.map(row => {
            row.click();
            return {
                accession: text(row.children[1]),
                alignment: text(modal.querySelector('#selectedHitAlignment')),
                taxonomy: Array.from(modal.querySelectorAll('#selectedHitTaxonomy tr'))
                    .map(r => Array.from(r.children).map(text)),
            };
        });
        return [rows(table), details];
    """, modal)
    close_modal(modal, driver)
    return result


def collect_publications(driver):
    """Read every source group, expanding publication rows before observation."""
    result = []
    modal_ids = [e.get_attribute('id') for e in driver.find_elements(
        By.CSS_SELECTOR, '.modal[id^="publicationsModal-"]')]
    for modal_id in modal_ids:
        modal = open_report_modal(driver, modal_id)
        for toggle in modal.find_elements(By.CSS_SELECTOR, 'a[onclick^="togglePublicationsCollapse"]'):
            driver.execute_script('arguments[0].click();', toggle)
        result.append(evaluate(driver, """
            const modal = arguments[0];
            return {
                title: text(modal.querySelector('.modal-title')),
                flags: (text(modal.querySelector('.modal-body')).match(/Flag 4[A-Z]+/g) || []),
                messages: modalAlerts(modal),
                sources: Array.from(modal.querySelectorAll('div.source')).map(
                    s => rows(s.querySelector('table'))),
            };
        """, modal))
        close_modal(modal, driver)
    return result


def collect_coverage(driver):
    """Read every role/target modal, its state messages, charts and map outcome."""
    result = []
    modal_ids = [e.get_attribute('id') for e in driver.find_elements(
        By.CSS_SELECTOR, '.modal[id^="pmi-"], .modal[id^="toi-"], .modal[id^="candidate-"]')]
    for modal_id in modal_ids:
        modal = open_report_modal(driver, modal_id)
        for button in modal.find_elements(By.CSS_SELECTOR, '.accordion-button.collapsed'):
            driver.execute_script('arguments[0].click();', button)
        for chart in modal.find_elements(By.CSS_SELECTOR, '.verticalScrollChart'):
            WebDriverWait(driver, 10).until(lambda d: d.execute_script(
                'return !!arguments[0].data;', chart))
        for picture in modal.find_elements(By.CSS_SELECTOR, '.occurrence-map img'):
            WebDriverWait(driver, 10).until(lambda d: d.execute_script(
                'return arguments[0].complete;', picture))
        result.append(evaluate(driver, """
            const modal = arguments[0];
            const section = prefix => {
                const scope = modal.querySelector(`[id^="${prefix}"]`);
                if (!scope) return {present: false};
                return {
                    present: true,
                    heading: text(scope.querySelector('h3')),
                    messages: modalAlerts(scope),
                    numbers: Array.from(scope.querySelectorAll('.big-number, .small-number')).map(text),
                    species: Array.from(scope.querySelectorAll('.verticalScrollChart')).map(plot => {
                        if (!plot.data || plot.data.length !== 1) throw Error('Missing or unexpected chart series');
                        return plot.data[0].y.map((name, i) => [name, plot.data[0].x[i]]);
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
                maps: Array.from(modal.querySelectorAll('.occurrence-map')).map(box => ({
                    caption: text(box.querySelector('p')),
                    images: Array.from(box.querySelectorAll('img')).map(img => ({
                        alt: img.alt, loaded: img.complete && img.naturalWidth > 0,
                    })),
                })),
            };
        """, modal))
        close_modal(modal, driver)
    return result


def collect_tree(driver):
    """Read leaf labels from the displayed tree, including its query leaf."""
    if not driver.find_elements(By.ID, 'distanceTreeModal'):
        return {'present': False, 'leaves': []}
    modal = open_report_modal(driver, 'distanceTreeModal')
    WebDriverWait(driver, 10).until(lambda d: d.execute_script(
        "return typeof phyloTreeModal !== 'undefined' && !!phyloTreeModal;"))
    result = driver.execute_script(r"""
        return {
            present: true,
            leaves: Object.entries(leafNames).map(([accession, value]) => [accession, value.label]).sort(),
            query: /(?:\(|,)QUERY(?=[:),;])/.test(newickString),
            canvas: !!document.querySelector('#phylotree-modal canvas'),
        };
    """)
    close_modal(modal, driver)
    return result


class CompleteReportCollector:
    """Populate independently baselined fields without altering legacy checks."""

    def collect(self, driver, report):
        """Collect all complete fields before the legacy collectors run."""
        component = 'report_values'
        modal = open_report_modal(driver, 'inputFastaModal')
        fasta = modal.find_element(By.TAG_NAME, 'pre').text.splitlines()
        report.set_observed(component, {'input_sequence': {
            'header': fasta[0], 'sequence': ''.join(fasta[1:]),
        }})
        close_modal(modal, driver)
        pane = open_tab(driver, 'overview-tab', 'overview')
        report.set_observed(component, {'input_metadata': evaluate(driver, """
            return rows(arguments[0].querySelector('table.table-striped'));
        """, pane)})
        for field, tab, pane_id in (
            ('overview', 'results-summary-tab', 'results-summary'),
            ('candidates', 'candidate-species-tab', 'results-candidate-species'),
            ('toi', 'taxa-of-interest-tab', 'results-taxa-of-interest'),
        ):
            report.set_observed(component, {field: pane_values(driver, tab, pane_id)})
        open_tab(driver, 'candidate-species-tab', 'results-candidate-species')
        hits, details = collect_hits(driver)
        report.set_observed(component, {'hits': hits, 'hit_details': details})
        report.set_observed(component, {'publications': collect_publications(driver)})
        report.set_observed(component, {'coverage': collect_coverage(driver)})
        report.set_observed(component, {'tree': collect_tree(driver)})
        report.set_observed(component, {'candidate_plot': evaluate(driver, """
            return Array.from(document.querySelectorAll('img[alt^="Boxplot of BLAST"]')).map(img => ({
                alt: img.alt, loaded: img.complete && img.naturalWidth > 0,
            }));
        """)})
        open_tab(driver, 'overview-tab', 'overview')
