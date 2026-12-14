import json
from datetime import datetime, timezone
from pathlib import Path

import pytest
from lib.comparison import COUNT_FLEX
from lib.driver import make_driver

JSON_REPORT_PATH = Path("test-report.json")


def pytest_addoption(parser):
    group = parser.getgroup(
        "selenium",
        "Selenium report-validation tests",
    )
    group.addoption(
        "--dir",
        "--reports-dir",
        action="store",
        dest="reports_dir",
        required=True,
        help=(
            "Directory containing HTML reports to test against. Reports "
            "are matched to expected/*.yaml fixtures by sample_id, so "
            "timestamps in the report filename may differ. Point this at "
            "expected/reports/ to self-test the framework against the "
            "checked-in reference reports."
        ),
    )
    group.addoption(
        "--watch",
        action="store_true",
        default=False,
        dest="watch",
        help="Run Chrome in watch (visible) mode instead of headless.",
    )


@pytest.fixture(scope="session")
def reports_dir(request):
    return Path(request.config.getoption("--reports-dir"))


@pytest.fixture
def driver(request):
    watch = request.config.getoption("--watch")
    driver = make_driver(headless=not watch)
    yield driver
    driver.quit()


# ---------------------------------------------------------------------------
# JSON test report emitter — writes ./test-report.json at session end.
# ---------------------------------------------------------------------------


def _serialise_value(value):
    if isinstance(value, Path):
        return str(value)
    if isinstance(value, dict):
        return {str(k): _serialise_value(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_serialise_value(v) for v in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def _drift_records(report) -> list:
    """Report changed leaves rather than repeating whole scientific tables."""
    records = []
    for assertion in report.drifted():
        differences = assertion.differences()
        for path, expected, observed in differences:
            records.append({
                "component": assertion.component,
                "assertion_id": (
                    assertion.assertion_id + (f".{path}" if path else "")
                ),
                "subject": assertion.subject,
                "type": assertion.assertion_type,
                "flex": (
                    COUNT_FLEX
                    if assertion.assertion_type == "target_rows"
                    and isinstance(expected, dict)
                    and "allowed" in expected
                    else assertion.flex
                ),
                "expected": _serialise_value(expected),
                "observed": _serialise_value(observed),
            })
    return records


def pytest_configure(config):
    """Initialize report review data and evidence for every collected test."""
    config._selenium_json_results = []
    config._selenium_tests = {}
    config._selenium_collection_errors = []


def pytest_collection_finish(session):
    """Keep unexecuted node IDs visible after interruption or fail-fast."""
    for item in session.items:
        session.config._selenium_tests[item.nodeid] = {
            "nodeid": item.nodeid,
            "suite": _suite(item.nodeid),
            "outcome": "incomplete",
            "phases": [],
        }


def _suite(nodeid):
    """Identify the contributing suite without relying on report fixtures."""
    filename = Path(nodeid.split("::", 1)[0]).name
    return {
        "test_reports.py": "reports",
        "test_assertions.py": "assertion tools",
        "test_report_mutations.py": "mutations",
    }.get(filename, "other")


@pytest.hookimpl(hookwrapper=True)
def pytest_make_collect_report(collector):
    """Save collection errors even when no test body can run."""
    outcome = yield
    result = outcome.get_result()
    if result.failed:
        collector.config._selenium_collection_errors.append({
            "nodeid": result.nodeid,
            "outcome": "error",
            "error_message": getattr(
                getattr(result.longrepr, "reprcrash", None),
                "message", str(result.longrepr)),
        })


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_makereport(item, call):
    """Merge test phases, retaining teardown failures and report
    differences."""
    outcome = yield
    result = outcome.get_result()
    config = item.config
    nodeid = item.nodeid
    entry = config._selenium_tests.setdefault(
        nodeid,
        {
            "nodeid": nodeid,
            "suite": _suite(nodeid),
            "outcome": "incomplete",
            "phases": [],
        },
    )
    non_assert_error = result.failed and (
        result.when != "call"
        or (
            call.excinfo and not isinstance(call.excinfo.value, AssertionError)
        )
    )
    phase_outcome = "error" if non_assert_error else result.outcome
    phase = {
        "when": result.when,
        "outcome": phase_outcome,
        "duration_s": round(result.duration, 3),
    }
    if result.failed or result.skipped:
        phase["error_message"] = (
            str(call.excinfo.value) if call.excinfo else str(result.longrepr)
        )
    entry["phases"].append(phase)
    outcomes = [phase["outcome"] for phase in entry["phases"]]
    if "error" in outcomes:
        entry["outcome"] = "error"
    elif "failed" in outcomes:
        entry["outcome"] = "failed"
    elif "skipped" in outcomes:
        entry["outcome"] = "skipped"
    elif result.when == "teardown" and any(
        phase["when"] == "call" for phase in entry["phases"]
    ):
        entry["outcome"] = "passed"
    entry["error_message"] = "\n".join(
        f"{phase['when']}: {phase['error_message']}"
        for phase in entry["phases"]
        if phase.get("error_message")
    )

    report = item.funcargs.get("report")
    if report is None:
        report = getattr(getattr(item, "callspec", None), "params", {}).get(
            "report"
        )
    if report is None:
        return
    saved = next(
        (
            row
            for row in config._selenium_json_results
            if row["nodeid"] == nodeid
        ),
        None,
    )
    if saved is None:
        saved = {
            "nodeid": nodeid,
            "sample_id": report.sample_id,
            "drifted": [],
        }
        config._selenium_json_results.append(saved)
    for key, attribute in (
        ("fixture", "fixture_path"),
        ("observed_html", "observed_html_path"),
        ("reference_html", "reference_html_path"),
    ):
        value = getattr(report, attribute, None)
        saved[key] = str(value) if value else None
    saved.update(
        outcome=entry["outcome"],
        duration_s=sum(p["duration_s"] for p in entry["phases"]),
        error_message=entry["error_message"],
    )
    if result.failed and result.when == "call":
        saved["drifted"] = _drift_records(report)


def pytest_sessionfinish(session, exitstatus):
    """Persist report details and complete run accounting with pytest
    status."""
    config = session.config
    results = config._selenium_json_results
    for row in results:
        if row["outcome"] == "incomplete":
            row.update(outcome="error", error_message="Test did not complete")
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "reports_dir": str(Path(config.getoption("--reports-dir")).resolve()),
        "results": results,
        "run": {
            "exitstatus": int(exitstatus),
            "finished": True,
            "tests": list(config._selenium_tests.values()),
            "collection_errors": config._selenium_collection_errors,
        },
    }
    JSON_REPORT_PATH.write_text(json.dumps(payload, indent=2))
