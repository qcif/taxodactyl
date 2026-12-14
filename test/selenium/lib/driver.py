"""Chrome WebDriver factory shared by pytest and testkit CLI."""

import os

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from webdriver_manager.chrome import ChromeDriverManager


def make_driver(headless: bool = True):
    """Create Chrome, allowing explicit locally provisioned binaries."""
    options = Options()
    if os.environ.get("SELENIUM_CHROME_BINARY"):
        options.binary_location = os.environ["SELENIUM_CHROME_BINARY"]
    if os.environ.get("SELENIUM_NO_SANDBOX") == "1":
        options.add_argument("--no-sandbox")
    options.add_argument("--window-size=1920,1080")
    if headless:
        options.add_argument("--headless=new")
    return webdriver.Chrome(
        service=Service(
            os.environ.get("SELENIUM_CHROMEDRIVER")
            or ChromeDriverManager().install()
        ),
        options=options,
    )
