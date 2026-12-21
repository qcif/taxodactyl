from pathlib import Path

import pytest
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait

from lib.candidate import open_modal_from_button
from lib.collect import collect_all
from lib.report import find_report_html, parse_yaml
from lib.report_helpers import close_modal, open_tab

EXPECTED_DIR = Path(__file__).resolve().parent / "expected"
REFERENCE_REPORTS_DIR = EXPECTED_DIR / "reports"


def _load_reports():
    """Load fixtures beside the suite regardless of the invocation
    directory."""
    paths = sorted(EXPECTED_DIR.glob("*.yaml"))
    if not paths:
        raise pytest.UsageError(
            f"No Selenium fixtures found in {EXPECTED_DIR}"
        )
    out = []
    for yaml_path in paths:
        report = parse_yaml(yaml_path)
        report.fixture_path = yaml_path.resolve()
        out.append(report)
    return out


reports = _load_reports()


@pytest.mark.parametrize("report", reports, ids=lambda r: r.sample_id)
def test_reports(driver, reports_dir, report):
    observed = find_report_html(report.sample_id, reports_dir)
    assert observed is not None, (
        f"No HTML report for sample_id '{report.sample_id}' found in "
        f"{reports_dir}"
    )
    observed = observed.resolve()

    reference = find_report_html(report.sample_id, REFERENCE_REPORTS_DIR)
    report.observed_html_path = observed
    report.reference_html_path = (
        reference.resolve() if reference is not None else None
    )

    driver.get(observed.as_uri())

    collect_all(driver, report)
    report.assert_all()


def test_print_report(driver, reports_dir, tmp_path):
    # Use a report with BLAST hits, candidates, and taxa of interest. The
    # input arrays embedded in the report are independent of its printed DOM.
    for path in sorted(reports_dir.glob("*.html")):
        driver.get(path.resolve().as_uri())
        report_data = driver.execute_script("""
            if (typeof HITS === 'undefined' || !document.getElementById('blastHitsModal')) {
              return null;
            }
            const candidate = Object.keys(DB_COVERAGE.candidate || {});
            const toi = Object.keys(DB_COVERAGE.toi || {});
            const toiButton = document.querySelector("#results-summary button[data-bs-target^='#toi-']");
            return HITS.length && candidate.length && toi.length && toiButton
              ? {accessions: HITS.map(hit => hit.accession), candidate, toi}
              : null;
        """)
        if report_data:
            break
    else:
        pytest.fail("A BLAST report with hits, candidate coverage and TOI coverage is required")

    panes = driver.find_elements(By.CSS_SELECTOR, "#mainTabsContent > .tab-pane")
    assert panes[0].is_displayed()
    assert not panes[-1].is_displayed()

    rows = driver.find_elements(By.CSS_SELECTOR, "#blastHitsModal tr.interactive")
    driver.execute_script("arguments[0].style.display = 'none';", rows[-1])
    driver.execute_cdp_cmd("Emulation.setEmulatedMedia", {"media": "print"})
    try:
        assert [pane.get_attribute("id") for pane in panes] == [
            "overview", "results-summary", "results-candidate-species",
            "results-taxa-of-interest", "conclusions",
        ]
        assert all(pane.is_displayed() for pane in panes)
        assert not driver.find_element(By.ID, "mainTabs").is_displayed()
        flag_buttons = driver.find_elements(By.CSS_SELECTOR, "button.print-static")
        assert flag_buttons and all(button.is_displayed() for button in flag_buttons)
        assert [
            element.text for element in driver.find_elements(
                By.CSS_SELECTOR,
                ".print-appendix-list > h2, .print-appendix-group > h2,"
                " .print-appendix h2.print-only",
            )
        ] == [
            "List of appendices",
            "Appendix 1 — Database coverage reports",
            "Appendix 2 — Publication assessments",
            "Appendix 3 — BLAST hits",
            "Appendix 4 — Flag definitions",
        ]
        assert all(row.is_displayed() for row in rows)
        assert [row.find_element(By.CSS_SELECTOR, "td:nth-child(2)").text
                for row in rows] == report_data["accessions"]

        for role, selector, names in (
            ("Candidate", "#appendix-coverage [id^='candidate-']", report_data["candidate"]),
            ("Taxon of Interest", "#appendix-coverage [id^='toi-']", report_data["toi"]),
        ):
            panels = driver.find_elements(By.CSS_SELECTOR, f"{selector}.print-panel")
            assert panels and all(panel.is_displayed() for panel in panels)
            assert all(panel.find_element(By.CSS_SELECTOR, "h5").text in {
                f"Database coverage of {role} {name}" for name in names
            } for panel in panels)
        publication_panels = driver.find_elements(
            By.CSS_SELECTOR, "#appendix-publications [id^='publicationsModal-'].print-panel"
        )
        assert publication_panels and all(panel.is_displayed() for panel in publication_panels)

        def check_printed_answers():
            assert driver.execute_script("""
                return ['conclusion_chk_1_yes', 'toi_chk_1_no', 'toi_not_matched_chk_1_yes']
                  .map(id => getComputedStyle(document.querySelector('label[for="' + id + '"]'),
                    '::before').backgroundColor !== 'rgba(0, 0, 0, 0)');
            """) == [True, True, False]
            assert driver.find_element(By.ID, "conclusionChecksPositiveId").is_displayed()
            assert driver.find_element(By.ID, "conclusionChecksToiNotMatched").is_displayed()
            assert not driver.find_element(By.ID, "conclusionChecksToiMatched").is_displayed()
            assert driver.find_element(By.CSS_SELECTOR, "#subjectiveFinal + p").text == (
                "First line\nSecond line"
            )
            assert driver.find_element(By.CSS_SELECTOR, "#subjective-1 + p").text == "Summary note"

        assert not driver.find_element(By.ID, "conclusionChecksPositiveId").is_displayed()
        driver.execute_script("""
            document.getElementById('conclusion_chk_1_yes').checked = true;
            document.getElementById('toi_chk_1_no').checked = true;
            document.getElementById('subjectiveFinal').value = 'First line\\nSecond line';
            document.getElementById('subjective-1').value = 'Summary note';
            window.dispatchEvent(new Event('beforeprint'));
        """)
        check_printed_answers()
    finally:
        driver.execute_cdp_cmd("Emulation.setEmulatedMedia", {"media": ""})

    assert panes[0].is_displayed()
    assert not panes[-1].is_displayed()
    assert rows[-1].get_attribute("style") == "display: none;"

    driver.execute_script("""
        document.addEventListener('shown.bs.modal', event => {
          window.shownModal = event.target.id;
        });
        document.addEventListener('hidden.bs.modal', event => {
          window.hiddenModal = event.target.id;
        });
    """)
    wait = WebDriverWait(driver, 10)

    def check_modal(button, attr):
        modal = open_modal_from_button(driver, button, attr)
        modal_id = modal.get_attribute("id")
        wait.until(lambda browser: browser.execute_script("return window.shownModal") == modal_id)
        close_modal(modal, driver)
        wait.until(lambda browser: browser.execute_script("return window.hiddenModal") == modal_id)

    summary = open_tab(driver, "results-summary-tab", "results-summary")
    button = summary.find_element(By.CSS_SELECTOR, "button[data-bs-target^='#toi-']")
    check_modal(button, "data-bs-target")

    candidates = open_tab(driver, "candidate-species-tab", "results-candidate-species")
    for selector, attr in (
        ("button[data-bs-target='#blastHitsModal']", "data-bs-target"),
        ("button[onclick*='candidate-']", "onclick"),
    ):
        button = candidates.find_element(By.CSS_SELECTOR, selector)
        check_modal(button, attr)

    saved_html = driver.execute_async_script("""
        const done = arguments[0];
        let html;
        window.showSaveFilePicker = async () => ({
            createWritable: async () => ({
                write: async value => { html = value; },
                close: async () => {}
            })
        });
        saveReport(true).then(() => done(html));
    """)
    assert saved_html
    saved_path = tmp_path / "saved.html"
    saved_path.write_text(saved_html, encoding="utf-8")
    driver.get(saved_path.as_uri())
    driver.execute_cdp_cmd("Emulation.setEmulatedMedia", {"media": "print"})
    check_printed_answers()
