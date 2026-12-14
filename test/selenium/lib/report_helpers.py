"""Browser navigation and subject labels without report-model dependencies."""

from typing import Optional

from lib.comparison import normalize_whitespace
from selenium.webdriver.common.by import By
from selenium.webdriver.remote.webdriver import WebDriver
from selenium.webdriver.remote.webelement import WebElement
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

COVERAGE_TITLE_PREFIX = "Database coverage of "
COVERAGE_ROLE_PREFIXES = (
    "Preliminary Morphology ID ",
    "Taxon of Interest ",
    "Candidate ",
)


def open_tab(
    driver: WebDriver,
    tab_id: str,
    pane_id: str,
    expected_header: str = None,
    timeout: int = 10,
) -> WebElement:
    """Open a tab and wait for its pane to become active."""
    wait = WebDriverWait(driver, timeout)

    tab_element = wait.until(EC.element_to_be_clickable((By.ID, tab_id)))
    driver.execute_script("arguments[0].scrollIntoView(true);", tab_element)
    driver.execute_script("arguments[0].click();", tab_element)

    pane = wait.until(EC.presence_of_element_located((By.ID, pane_id)))
    wait.until(lambda d: "show" in pane.get_attribute("class"))

    if expected_header:
        assert (
            expected_header.lower() in pane.text.lower()
        ), f"Expected header '{expected_header}'"

    return pane


def coverage_subject(title) -> Optional[str]:
    """Return the target taxon from a database coverage modal title, e.g.
    "Database coverage of Taxon of Interest Nicotiana tabacum" ->
    "Nicotiana tabacum". Unrecognised titles are returned unchanged."""
    if isinstance(title, (list, tuple)):
        title = title[0] if title else None
    if title is None:
        return None
    text = normalize_whitespace(str(title))
    if not text:
        return None
    if text.startswith(COVERAGE_TITLE_PREFIX):
        text = text[len(COVERAGE_TITLE_PREFIX):]
    for prefix in COVERAGE_ROLE_PREFIXES:
        if text.startswith(prefix):
            text = text[len(prefix):]
            break
    return text.strip() or None


def close_modal(modal, driver):
    """Dismiss a modal and wait until it is hidden."""
    modal.find_element(By.CSS_SELECTOR, "button.btn-close").click()
    WebDriverWait(driver, 10).until(EC.invisibility_of_element(modal))
