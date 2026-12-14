import json
import re
from copy import deepcopy
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Iterator, Optional

import yaml
from lib.chart_assertions import (CHART_TYPES, count_differences,
                                  membership_differences,
                                  selected_counts_for_yaml)
from lib.comparison import COUNT_FLEX, count_bounds, normalize_whitespace
from lib.report_helpers import coverage_subject, open_tab
from lib.schema import (COMPONENT_ORDER, GROUPED_COMPONENTS, REQUIRED_FIELDS,
                        SIMPLE_COMPONENTS)
from lib.table_assertions import (leaves, lookup, row_identity,
                                  table_differences)
from selenium.webdriver.common.by import By
from yaml import safe_dump

_SENTINEL = object()

FLAG_BADGE_PREFIX = "Flag "

# Drift labels name the target taxon of each grouped row, e.g.
# "database_coverage.chart_counts (Homo sapiens)". Coverage rows take the
# taxon from the modal title; publication rows from the row name.
COVERAGE_COMPONENT_ID = "database_coverage"
PUBLICATION_COMPONENT_ID = "publication_modal"
PUBLICATION_GROUP = "candidates"
# Workflow output: `[<prefix>_]report_<sample_id>_<YYYY-MM-DD>_...`.
# Reference HTMLs (expected/reports/): shorter `<prefix>_<sample_id>.html`.
# The sample_id may itself contain underscores (e.g. VE24-1351_COI), so we
# anchor on the date component (for workflow output) or end-of-string (for
# reference files) to know where the sample_id ends.
_SAMPLE_ID_RE = re.compile(r"^(?:\d+_)?report_(.+?)_\d{4}-\d{2}-\d{2}_")
_SAMPLE_ID_SHORT_RE = re.compile(r"^\d+_(.+?)\.html?$")
_DATE_RE = re.compile(
    r"_(\d{4}-\d{2}-\d{2})_(\d{2})_(\d{2})_(\d{2})(?=\.html?$|_|$)"
)


def extract_sample_id(filename: str) -> str:
    """Return the sample id embedded in a report filename, or ''.

    Handles both workflow output (`[N_]report_<sample>_<date>_...html`)
    and reference files (`N_<sample>.html`).
    """
    m = _SAMPLE_ID_RE.match(filename)
    if m:
        return m.group(1)
    m = _SAMPLE_ID_SHORT_RE.match(filename)
    return m.group(1) if m else ""


def extract_report_date(filename: str) -> str:
    """Return the ISO-8601 timestamp embedded in a report filename
    (e.g. '2025-12-11T07:30:03') or '' if not found."""
    m = _DATE_RE.search(filename)
    if not m:
        return ""
    return f"{m.group(1)}T{m.group(2)}:{m.group(3)}:{m.group(4)}"


def find_report_html(sample_id: str, reports_dir: Path) -> Optional[Path]:
    """Return the first *.html file in `reports_dir` whose extracted
    sample_id matches, or None."""
    candidates = sorted(reports_dir.glob("*.html"))
    for p in candidates:
        if extract_sample_id(p.name) == sample_id:
            return p
    return None


def extract_flag_badge(container) -> str:
    """Return the first 'Flag X' badge text found within the container."""
    for badge in container.find_elements(By.CSS_SELECTOR, "span.badge"):
        text = badge.text.strip()
        if text.startswith(FLAG_BADGE_PREFIX):
            return text
    return ""


def extract_labelled_paragraph(container, label: str) -> str:
    """Return the text following a `<strong>Label:</strong> ...` pattern.

    Trims at the next newline so it returns just the label's own line.
    """
    label_clean = label.rstrip(":").lower()
    for strong in container.find_elements(By.TAG_NAME, "strong"):
        if strong.text.strip().rstrip(":").lower() == label_clean:
            parent = strong.find_element(By.XPATH, "..")
            full = parent.text
            idx = full.find(strong.text)
            remaining = full[idx + len(strong.text):] if idx >= 0 else full
            return remaining.split("\n")[0].strip()
    return ""


def first_h_text(container, tag: str = "h2") -> str:
    elements = container.find_elements(By.TAG_NAME, tag)
    return elements[0].text.strip() if elements else ""


class Collector:
    """Base collector for a single component.

    Subclasses declare `component_id` (matching a key in SIMPLE_COMPONENTS or
    GROUPED_COMPONENTS) and implement `_extract_<field>(container)` per
    schema-declared assertion field. Fields without an `_extract_<field>`
    method are silently skipped — their `.observed` stays None, so
    `report.assert_all()` won't raise on them.
    """

    component_id: str = ""

    def collect(self, driver, report) -> None:
        container = self._open(driver)
        report.set_observed(self.component_id, self._collect_dict(container))

    def _open(self, driver):
        raise NotImplementedError

    def _field_ids(self) -> list:
        if self.component_id in SIMPLE_COMPONENTS:
            return list(SIMPLE_COMPONENTS[self.component_id].keys())
        if self.component_id in GROUPED_COMPONENTS:
            return list(GROUPED_COMPONENTS[self.component_id]["fields"].keys())
        return []

    def _collect_dict(self, container) -> dict:
        return {
            field: getattr(self, f"_extract_{field}")(container)
            for field in self._field_ids()
            if hasattr(self, f"_extract_{field}")
        }


class TabCollector(Collector):
    """Collector whose container is a Bootstrap tab pane opened by id."""

    tab_id: str = ""
    pane_id: str = ""

    def _open(self, driver):
        return open_tab(driver, self.tab_id, self.pane_id)


def _coverage_row_subject(ns) -> Optional[str]:
    """Taxon for a coverage row, preferring the fixture's expected title so
    the label matches the YAML a reviewer would edit."""
    title = getattr(ns, "title", None)
    if not isinstance(title, Assertion):
        return None
    return coverage_subject(title.expected) or coverage_subject(title.observed)


def _fallback_subject(group: str, index: int) -> str:
    return f"{group} row {index + 1}"


def _set_row_subject(ns, subject: str) -> None:
    for a in vars(ns).values():
        if isinstance(a, Assertion):
            a.subject = subject


def exact_differences(expected, observed, path=""):
    """Yield changed leaves with shared traversal and semantic row
    identities."""
    for tokens, left, right in leaves(expected, observed):
        if type(left) is type(right) and left == right:
            continue
        label = path
        for index, token in enumerate(tokens):
            if isinstance(token, int):
                old = row_identity(lookup(expected, tokens[: index + 1]))
                new = row_identity(lookup(observed, tokens[: index + 1]))
                identity = (
                    f"{old} → {new}"
                    if old and new and old != new
                    else old or new
                )
                label += f"[{token}]" + (f" ({identity})" if identity else "")
            else:
                label += ("." if label else "") + token
        yield label, left, right


class Assertion:
    """A single leaf in a Report: id, type, expected value, observed value.

    `expected` is populated by parse_yaml() (or left None when the Report is
    built from schema for ingest). `observed` is populated in-place by the
    collectors via `Report.set_observed`.
    """

    def __init__(
        self,
        assertion_data: Optional[dict],
        component_id: str,
        sample_id: str,
        assertion_id: Optional[str] = None,
        assertion_type: Optional[str] = None,
    ):
        self.report_sample_id = sample_id
        self.component = component_id
        self.observed = None
        self.table_metadata = []
        # Fractional tolerance for numeric comparison (e.g. 0.1 = +/-10%).
        # Set by collectors via Report.set_observed; the value read from the
        # fixture is kept as fixture_flex so promote can detect changes.
        self.flex = None
        self.fixture_flex = None
        # Target taxon of the grouped row this assertion belongs to; set by
        # Report.annotate_subjects() and shown in drift labels.
        self.subject: Optional[str] = None

        if assertion_data is None:
            if assertion_id is None or assertion_type is None:
                raise ValueError(
                    "Assertion requires assertion_data or "
                    "(assertion_id, assertion_type)"
                )
            self.assertion_id = assertion_id
            self.assertion_type = assertion_type
            self.raw_value = None
        else:
            self.assertion_id = assertion_data["id"]
            raw_type = str(assertion_data.get("type") or "").strip().lower()
            self.assertion_type = raw_type if raw_type else "contains"
            self.raw_value = assertion_data.get("value")
            raw_flex = assertion_data.get("flex")
            if raw_flex is not None:
                self.fixture_flex = float(raw_flex)
                self.flex = self.fixture_flex

        if self.assertion_type == "species_counts":
            if self.fixture_flex not in (None, COUNT_FLEX):
                raise ValueError("species_counts must use flex 0.1")
            self.flex = COUNT_FLEX

        self.label = self.assertion_id.replace("_", " ").strip()
        self.expected = self._parse_value()

    @property
    def display_id(self) -> str:
        """`component.assertion_id`, followed by the row's target taxon in
        parentheses when known."""
        base = f"{self.component}.{self.assertion_id}"
        return f"{base} ({self.subject})" if self.subject else base

    def set_observed(self, value: Any) -> None:
        self.observed = value

    def _parse_value(self) -> Any:
        if self.assertion_type in ("exact", "target_rows", *CHART_TYPES):
            return deepcopy(self.raw_value)
        if self.raw_value is None:
            return None

        if self.assertion_type == "list":
            if isinstance(self.raw_value, list):
                items = [
                    str(item).strip()
                    for item in self.raw_value
                    if str(item).strip()
                ]
                return items if items else None
            raw_str = str(self.raw_value).strip()
            if not raw_str:
                return None
            return [raw_str]

        if isinstance(self.raw_value, list):
            return [self._parse_scalar(str(item)) for item in self.raw_value]

        return self._parse_scalar(str(self.raw_value).strip())

    def _parse_scalar(self, raw_str: str) -> Any:
        if raw_str == "":
            return None
        if self.assertion_type == "int":
            return int(raw_str)
        if self.assertion_type == "min":
            return float(raw_str) if "." in raw_str else int(raw_str)
        if self.assertion_type == "bool":
            return raw_str.upper() == "TRUE"
        if self.assertion_type == "float":
            return float(raw_str)
        return raw_str

    def _resolve_actual(self, actual):
        if actual is _SENTINEL:
            return self.observed
        return actual

    def _within_flex(self, actual, expected) -> bool:
        """True when `actual` is within +/- flex of `expected` (both
        numeric). Bounds are widened outward to whole numbers so small
        counts get some tolerance (e.g. 4 +/- 10% accepts 3-5). Returns
        False if either side is not a number."""
        try:
            a = float(str(actual).replace(",", ""))
            e = float(str(expected).replace(",", ""))
        except (TypeError, ValueError):
            return False
        low, high = count_bounds(e, flex=self.flex)
        return low <= a <= high

    def _flex_label(self) -> str:
        return f" ±{self.flex:.0%}" if self.flex is not None else ""

    def assert_equals(
        self,
        actual=_SENTINEL,
        context: str = "",
        strict: bool = False,
    ):
        actual = self._resolve_actual(actual)
        if self.expected is None:
            return

        actual_cmp = normalize_whitespace(actual)
        expected_cmp = normalize_whitespace(self.expected)
        if actual_cmp == expected_cmp:
            return

        # Flex only ever relaxes the strict comparison above
        if self.flex is not None and not strict:
            expected = self.expected
            if isinstance(expected, list):
                assert (
                    isinstance(actual, (list, tuple))
                    and len(actual) == len(expected)
                    and all(
                        normalize_whitespace(a) == normalize_whitespace(e)
                        or self._within_flex(a, e)
                        for a, e in zip(actual, expected)
                    )
                ), (
                    f"{context} Expected '{expected}'{self._flex_label()} "
                    f"but got '{actual}'"
                )
                return
            assert self._within_flex(actual, expected), (
                f"{context} Expected '{expected}'{self._flex_label()} "
                f"but got '{actual}'"
            )
            return

        raise AssertionError(
            f"{context} Expected '{self.expected}' but got '{actual}'"
        )

    def assert_min(self, actual=_SENTINEL, context: str = ""):
        actual = self._resolve_actual(actual)
        if self.expected is None:
            return

        assert (
            actual >= self.expected
        ), f"{context} Expected value >= {self.expected} but got {actual}"

    def assert_contains(self, actual=_SENTINEL, context: str = ""):
        actual = self._resolve_actual(actual)
        if self.expected is None:
            return

        actual_cmp = normalize_whitespace(str(actual)).lower()
        expected_cmp = normalize_whitespace(str(self.expected)).lower()

        assert (
            expected_cmp in actual_cmp
        ), f"{context} Expected '{expected_cmp}' to be in '{actual_cmp}'"

    def assert_list_contains(
        self,
        actual=_SENTINEL,
        context: str = "",
        strict: bool = False,
    ):
        actual = self._resolve_actual(actual)
        if not self.expected:
            return

        normalized_actual = [
            normalize_whitespace(str(item)) for item in actual
        ]
        use_flex = self.flex is not None and not strict
        for expected_item in self.expected:
            needle = normalize_whitespace(str(expected_item))
            if self._list_item_matches(needle, normalized_actual):
                continue
            # Flex only ever relaxes the strict substring match above
            if use_flex and self._is_number(needle):
                assert any(
                    self._within_flex(item, needle)
                    for item in normalized_actual
                ), (
                    f"{context} Expected '{needle}'{self._flex_label()} "
                    f"not found in {normalized_actual}"
                )
                continue
            raise AssertionError(f"{context} Expected '{needle}' not found")

    @classmethod
    def _list_item_matches(cls, needle: str, items: list) -> bool:
        """True when `needle` is found in `items`. Numbers must equal a
        numeric item exactly - a substring match would accept '0' in '10'
        or '41226' in '412262'. Text is matched as a substring."""
        if cls._is_number(needle):
            value = float(needle.replace(",", ""))
            return any(
                cls._is_number(item) and float(item.replace(",", "")) == value
                for item in items
            )
        return any(needle in item for item in items)

    @staticmethod
    def _is_number(value: str) -> bool:
        try:
            float(value.replace(",", ""))
        except ValueError:
            return False
        return True

    def assert_bool(self, actual=_SENTINEL, context: str = ""):
        actual = self._resolve_actual(actual)
        if self.expected is None:
            return

        assert bool(actual) == bool(
            self.expected
        ), f"{context} Expected {self.expected} but got {actual}"

    def assert_value(self, actual=_SENTINEL, strict: bool = False, **kwargs):
        """Assert observed against expected. `strict=True` ignores flex
        (used by promote, which should offer every changed value)."""
        if self.assertion_type in CHART_TYPES:
            actual = self._resolve_actual(actual)
            differences = (
                membership_differences(self.expected, actual)
                if self.assertion_type == "species_membership"
                else count_differences(
                    self.expected, actual, self._within_flex, strict
                )
            )
            assert (
                not differences
            ), f"{self.report_sample_id} {self.display_id}: {differences}"
            return
        if self.assertion_type == "target_rows":
            actual = self._resolve_actual(actual)
            assert (
                self.expected is not None and actual is not None
            ), f"{self.display_id}: missing table"
            differences = list(
                table_differences(
                    self.expected,
                    actual,
                    self.assertion_id,
                    self.table_metadata,
                    strict,
                )
            )
            assert not differences, f"{self.display_id}: {differences}"
            return
        if self.assertion_type == "exact":
            actual = self._resolve_actual(actual)
            assert (
                self.expected is not None
            ), f"{self.display_id}: missing expectation"
            assert (
                actual is not None
            ), f"{self.display_id}: missing observation"
            assert json.dumps(actual, sort_keys=True) == json.dumps(
                self.expected, sort_keys=True
            ), f"{self.display_id}: exact value differs"
            return
        if self.expected is None:
            return

        if self.assertion_type == "equals":
            self.assert_equals(actual, strict=strict, **kwargs)
        elif self.assertion_type == "contains":
            self.assert_contains(actual, **kwargs)
        elif self.assertion_type == "list":
            self.assert_list_contains(actual, strict=strict, **kwargs)
        elif self.assertion_type == "bool":
            self.assert_bool(actual, **kwargs)
        elif self.assertion_type == "int":
            self.assert_equals(actual, strict=strict, **kwargs)
        elif self.assertion_type == "float":
            self.assert_equals(actual, strict=strict, **kwargs)
        elif self.assertion_type == "min":
            self.assert_min(actual, **kwargs)
        else:
            raise ValueError(f"Unknown assertion type: {self.assertion_type}")

    def is_drifted(self, strict: bool = False) -> bool:
        """True when the observed value violates the expected value under
        this assertion's type semantics. Returns False when either side is
        None (nothing to compare). `strict=True` ignores flex, and also
        reports a blank expected value that now has an observed value, so
        promote can fill in fields that were empty when the fixture was
        written."""
        if self.assertion_type in ("exact", "target_rows", *CHART_TYPES):
            try:
                self.assert_value(strict=strict)
            except AssertionError:
                return True
            return False
        if self.expected is None:
            return strict and not _is_blank(self.observed)
        if self.observed is None:
            return False
        try:
            self.assert_value(strict=strict)
        except AssertionError:
            return True
        return False

    def differences(self, strict=False):
        """Return compact typed differences for CLI, JSON and HTML review."""
        if self.assertion_type == "species_membership":
            return membership_differences(self.expected, self.observed)
        if self.assertion_type == "species_counts":
            return count_differences(
                self.expected, self.observed, self._within_flex, strict
            )
        if self.assertion_type == "target_rows" or (
            self.component == "overview_tab"
            and self.assertion_id == "summary_rows"
        ):
            return list(
                table_differences(
                    self.expected,
                    self.observed,
                    self.assertion_id,
                    self.table_metadata,
                    strict,
                )
            ) or [("", self.expected, self.observed)]
        if self.assertion_type == "exact":
            return list(exact_differences(self.expected, self.observed)) or [
                ("", self.expected, self.observed)
            ]
        return [("", self.expected, self.observed)]

    def observed_for_yaml(self) -> Any:
        """Return the observed value shaped for YAML serialisation."""
        val = self.observed
        if (self.assertion_type == "species_membership"
                and isinstance(val, dict)):
            return {
                key: {"rows": len(value)}
                if isinstance((self.expected or {}).get(key), dict)
                and isinstance(value, list)
                else deepcopy(value)
                for key, value in val.items()
            }
        if self.assertion_type == "species_counts":
            return selected_counts_for_yaml(self.expected, val)
        if self.assertion_type in (
            "exact",
            "target_rows",
            "species_membership",
        ):
            return deepcopy(val)
        if val is None:
            return None
        if self.assertion_type == "list":
            if isinstance(val, (list, tuple)):
                return [normalize_whitespace(str(item)) for item in val]
            return [normalize_whitespace(str(val))]
        if self.assertion_type == "bool":
            return "TRUE" if bool(val) else "FALSE"
        if self.assertion_type in ("int", "float", "min"):
            return str(val)
        return normalize_whitespace(str(val))


def _is_blank(value: Any) -> bool:
    """True for None, empty strings and lists holding only empty strings."""
    if value is None:
        return True
    if isinstance(value, (list, tuple)):
        return all(_is_blank(item) for item in value)
    return not str(value).strip()


class Report:
    def __init__(
        self,
        sample_id: str,
        assertions: list,
        date: str = "",
    ):
        self.sample_id = sample_id
        self.date = date
        self.assertions = assertions
        self.group_assertions()

    def group_assertions(self):
        for assertion in self.assertions:
            component = assertion.component

            if not hasattr(self, component):
                setattr(self, component, SimpleNamespace())

            component_ns = getattr(self, component)
            setattr(component_ns, assertion.assertion_id, assertion)

    def __getattr__(self, name):
        if name.startswith("_"):
            raise AttributeError(
                f"{self.__class__.__name__!r} object has no attribute {name!r}"
            )
        raise AttributeError(
            f"Component '{name}' is missing in report: {self.sample_id}"
        )

    # ------------------------------------------------------------------
    # Observed value plumbing (populated by collectors)
    # ------------------------------------------------------------------

    def iter_assertions(self) -> Iterator[Assertion]:
        """Flat iterator over every leaf assertion in the report,
        including grouped ones under database_coverage and publication_modal.
        """
        for component_id in COMPONENT_ORDER:
            comp = getattr(self, component_id, None)
            if comp is None:
                continue

            if component_id in GROUPED_COMPONENTS:
                for field in REQUIRED_FIELDS.get(component_id, ()):
                    a = getattr(comp, field, None)
                    if isinstance(a, Assertion):
                        yield a
                for group_key in GROUPED_COMPONENTS[component_id]["groups"]:
                    items = getattr(comp, group_key, [])
                    for item_ns in items:
                        for a in vars(item_ns).values():
                            if isinstance(a, Assertion):
                                yield a
            else:
                for a in vars(comp).values():
                    if isinstance(a, Assertion):
                        yield a

    def set_observed(
        self,
        component_id: str,
        values: dict,
        index: Optional[int] = None,
        group: Optional[str] = None,
        flex: Optional[dict] = None,
    ) -> None:
        """Set observed values on the assertions of `component_id`.

        For simple components pass `values` as a flat dict. For grouped
        components (database_coverage, publication_modal) pass `group` and
        `index` to select the row namespace. `flex` maps field id to a
        fractional tolerance; when given, it overrides the assertion's flex
        for every field in `values` (absent keys are cleared to None).
        """
        comp = getattr(self, component_id, None)
        if comp is None:
            return

        if group is not None:
            items = getattr(comp, group, None)
            if items is None or index is None or index >= len(items):
                return
            ns = items[index]
        else:
            ns = comp

        for key, value in values.items():
            assertion = getattr(ns, key, None)
            if isinstance(assertion, Assertion):
                assertion.set_observed(value)
                if flex is not None:
                    assertion.flex = flex.get(key)

    def annotate_subjects(self) -> None:
        """Set `subject` (the target taxon) on every assertion in
        database_coverage and publication_modal rows. Idempotent."""
        coverage = getattr(self, COVERAGE_COMPONENT_ID, None)
        if coverage is not None:
            for group in GROUPED_COMPONENTS[COVERAGE_COMPONENT_ID]["groups"]:
                for index, ns in enumerate(getattr(coverage, group, [])):
                    subject = _coverage_row_subject(ns) or _fallback_subject(
                        group, index
                    )
                    _set_row_subject(ns, subject)

        publications = getattr(self, PUBLICATION_COMPONENT_ID, None)
        if publications is not None:
            rows = getattr(publications, PUBLICATION_GROUP, [])
            for index, ns in enumerate(rows):
                subject = normalize_whitespace(
                    getattr(ns, "_name", None)
                ) or _fallback_subject(PUBLICATION_GROUP, index)
                _set_row_subject(ns, subject)

    def assert_all(self) -> None:
        drifted = self.drifted()
        if not drifted:
            return
        lines = [f"Drifted assertions for {self.sample_id}:"]
        for a in drifted:
            if a.assertion_type in ("exact", "target_rows", *CHART_TYPES):
                differences = a.differences()
                if not differences:
                    differences = [("", a.expected, a.observed)]
                for path, expected, observed in differences:
                    lines.append(
                        f"  [{a.display_id}.{path}] expected {expected!r},"
                        f" observed {observed!r}"
                    )
            else:
                lines.append(
                    f"  [{a.display_id}] "
                    f"expected {a.expected!r}, observed {a.observed!r}"
                )
        raise AssertionError("\n".join(lines))

    def drifted(self, strict: bool = False) -> list:
        self.annotate_subjects()
        return [
            a for a in self.iter_assertions() if a.is_drifted(strict=strict)
        ]

    def flex_changed(self) -> list:
        """Assertions whose collector-defined flex differs from the value
        stored in the fixture. Rows added by the collector (no fixture
        value) are excluded - they aren't a flex change."""
        return [
            a
            for a in self.iter_assertions()
            if a.raw_value is not None and a.flex != a.fixture_flex
        ]

    # ------------------------------------------------------------------
    # Serialisation
    # ------------------------------------------------------------------

    def to_yaml(self, path: Path, source: str = "observed") -> None:
        """Write the report to a YAML fixture.

        source='observed' writes collected values (used by `testkit ingest`).
        source='expected' round-trips the parsed YAML (used for testing).
        """
        if source not in ("observed", "expected"):
            raise ValueError(f"Unknown source: {source}")

        components = []

        for component_id in COMPONENT_ORDER:
            comp = getattr(self, component_id, None)
            if comp is None:
                continue

            if component_id in GROUPED_COMPONENTS:
                spec = GROUPED_COMPONENTS[component_id]
                block = {
                    "id": component_id,
                    "assertions": self._assertions_for_ns(
                        comp, SIMPLE_COMPONENTS.get(component_id, {}), source
                    ),
                }
                for group_key in spec["groups"]:
                    items = getattr(comp, group_key, [])
                    block[group_key] = []
                    for item_ns in items:
                        assertions_out = self._assertions_for_ns(
                            item_ns, spec["fields"], source
                        )
                        row = {"assertions": assertions_out}
                        # Preserve a `name` field if present on the ns
                        name = getattr(item_ns, "_name", None)
                        if name:
                            row = {"name": name, "assertions": assertions_out}
                        block[group_key].append(row)
                if component_id == COVERAGE_COMPONENT_ID:
                    _related_membership_policy(block, self.sample_id)
                    share_memberships(block)
                components.append(block)
            else:
                field_types = SIMPLE_COMPONENTS.get(component_id, {})
                assertions_out = self._assertions_for_ns(
                    comp, field_types, source
                )
                components.append({
                    "id": component_id,
                    "assertions": assertions_out,
                })

        data = {"sample_id": self.sample_id}
        if self.date:
            data["date"] = self.date
        if getattr(self, "provenance", None):
            data["provenance"] = self.provenance
        data["components"] = components
        with open(path, "w") as f:
            safe_dump(
                data,
                f,
                sort_keys=False,
                default_flow_style=False,
                width=1000,
            )

    @staticmethod
    def _assertions_for_ns(ns, field_types: dict, source: str) -> list:
        out = []
        for field_id, field_type in field_types.items():
            a = getattr(ns, field_id, None)
            if not isinstance(a, Assertion):
                out.append({
                    "id": field_id,
                    "type": field_type,
                    "value": None,
                })
                continue

            if source == "observed":
                value = a.observed_for_yaml()
            else:
                value = deepcopy(a.raw_value)

            entry = {"id": field_id, "type": field_type}
            if a.flex is not None:
                entry["flex"] = a.flex
            entry["value"] = value
            out.append(entry)
        return out

    # ------------------------------------------------------------------
    # Schema-only constructor (for testkit ingest of a brand-new HTML)
    # ------------------------------------------------------------------

    @classmethod
    def from_schema(cls, sample_id: str, date: str = "") -> "Report":
        """Build a skeleton Report with all schema-defined assertions in
        place but no expected/observed values.

        Grouped components (database_coverage, publication_modal) are
        created empty — the collector is responsible for extending them
        via `extend_group()` once it knows how many rows there are.
        """
        report = cls(sample_id, assertions=[], date=date)

        for component_id, field_types in SIMPLE_COMPONENTS.items():
            ns = SimpleNamespace()
            for field_id, field_type in field_types.items():
                setattr(
                    ns,
                    field_id,
                    Assertion(
                        assertion_data=None,
                        component_id=component_id,
                        sample_id=sample_id,
                        assertion_id=field_id,
                        assertion_type=field_type,
                    ),
                )
            setattr(report, component_id, ns)

        for component_id, spec in GROUPED_COMPONENTS.items():
            group_ns = getattr(report, component_id, SimpleNamespace())
            for group_key in spec["groups"]:
                setattr(group_ns, group_key, [])
            setattr(report, component_id, group_ns)

        return report

    def get_or_extend_group_row(
        self,
        component_id: str,
        group: str,
        index: int,
        name: Optional[str] = None,
    ) -> SimpleNamespace:
        """Return the row namespace at `index` in `component_id.group`,
        extending the group with empty rows as needed."""
        rows = getattr(getattr(self, component_id), group)
        while len(rows) <= index:
            self.extend_group(component_id, group, name=name)
        return rows[index]

    def extend_group(
        self,
        component_id: str,
        group: str,
        name: Optional[str] = None,
    ) -> SimpleNamespace:
        """Append an empty row namespace to a grouped component and return
        it. Used by collectors when the number of rows depends on the HTML."""
        spec = GROUPED_COMPONENTS[component_id]
        ns = SimpleNamespace()
        if name:
            ns._name = name
        for field_id, field_type in spec["fields"].items():
            setattr(
                ns,
                field_id,
                Assertion(
                    assertion_data=None,
                    component_id=component_id,
                    sample_id=self.sample_id,
                    assertion_id=field_id,
                    assertion_type=field_type,
                ),
            )
        getattr(getattr(self, component_id), group).append(ns)
        return ns


def _build_ns_from_yaml_assertions(
    assertion_list: list,
    component_id: str,
    sample_id: str,
    name: Optional[str] = None,
) -> SimpleNamespace:
    ns = SimpleNamespace()
    if name:
        ns._name = name
    for a_data in assertion_list:
        a = Assertion(a_data, component_id, sample_id)
        setattr(ns, a.assertion_id, a)
    return ns


def share_memberships(component):
    """Let YAML alias identical ordered lists within this one fixture."""
    lists = {}
    for role in GROUPED_COMPONENTS[COVERAGE_COMPONENT_ID]["groups"]:
        for row in component.get(role, []):
            for field in row["assertions"]:
                if field["id"] != "chart_species":
                    continue
                charts = field["value"] or {}
                for key, species in charts.items():
                    if isinstance(species, list):
                        charts[key] = lists.setdefault(tuple(species), species)


def _related_membership_policy(component, sample_id):
    """Keep one full related list per report target in fixture role order."""
    seen = set()
    for role in GROUPED_COMPONENTS[COVERAGE_COMPONENT_ID]["groups"]:
        for row in component.get(role, []):
            fields = {
                a["id"]: a.get("value") for a in row.get("assertions", [])
            }
            target = coverage_subject(fields.get("title"))
            charts = fields.get("chart_species")
            if not isinstance(charts, dict):
                continue
            for chart, species in charts.items():
                if isinstance(species, list):
                    charts[chart] = species.copy()
                if not isinstance(chart, str) or not chart.startswith(
                    "related/dbcov-plot"
                ):
                    continue
                key = target.casefold() if target else None
                if key in seen:
                    if isinstance(species, list):
                        charts[chart] = {"rows": len(species)}
                    elif (not isinstance(species, dict)
                          or set(species) != {"rows"}
                          or type(species["rows"]) is not int
                          or species["rows"] < 0):
                        raise ValueError(
                            f"{sample_id} {role} {target} {chart}: "
                            "restore the reviewed chart_species rows total"
                        )
                elif isinstance(species, dict):
                    raise ValueError(
                        f"{sample_id} {role} {target} {chart} needs a full "
                        "species list on its first occurrence"
                    )
                elif key and isinstance(species, list):
                    seen.add(key)


def parse_yaml(path: Path):
    with open(path, "r") as f:
        data = yaml.load(
            f, Loader=getattr(yaml, "CSafeLoader", yaml.SafeLoader)
        )

    sample_id = data.get("sample_id")
    if not sample_id:
        raise ValueError(f"{path} is missing a top-level 'sample_id' field")
    date = str(data.get("date") or "").strip()

    assertions = []
    special_components = []

    for component in data.get("components", []):
        component_id = component["id"]

        if component_id == "database_coverage" or "candidates" in component:
            special_components.append(component)
            continue

        for assertion_data in component.get("assertions", []):
            assertions.append(
                Assertion(assertion_data, component_id, sample_id)
            )

    report = Report(sample_id, assertions, date=date)
    report.provenance = data.get("provenance")
    for component in special_components:
        component_id = component["id"]

        if component_id == "database_coverage":
            _related_membership_policy(component, sample_id)
            db_ns = _build_ns_from_yaml_assertions(
                component.get("assertions", []), component_id, sample_id
            )
            for group_key in ("pmi", "toi", "candidate"):
                items = component.get(group_key, [])
                setattr(
                    db_ns,
                    group_key,
                    [
                        _build_ns_from_yaml_assertions(
                            item.get("assertions", []),
                            component_id,
                            sample_id,
                            name=item.get("name"),
                        )
                        for item in items
                    ],
                )
            setattr(report, "database_coverage", db_ns)

        elif "candidates" in component:
            comp_ns = _build_ns_from_yaml_assertions(
                component.get("assertions", []), component_id, sample_id
            )
            comp_ns.candidates = [
                _build_ns_from_yaml_assertions(
                    item.get("assertions", []),
                    component_id,
                    sample_id,
                    name=item.get("name"),
                )
                for item in component.get("candidates", [])
            ]
            setattr(report, component_id, comp_ns)

    for component_id, fields in REQUIRED_FIELDS.items():
        ns = getattr(report, component_id, None)
        if ns is None:
            ns = SimpleNamespace()
            setattr(report, component_id, ns)
        for field in fields:
            _require_exact(
                ns,
                component_id,
                field,
                sample_id,
                path,
                SIMPLE_COMPONENTS[component_id][field],
            )
    for component_id, spec in GROUPED_COMPONENTS.items():
        ns = getattr(report, component_id)
        for group in spec["groups"]:
            if not hasattr(ns, group):
                setattr(ns, group, [])
            for row in getattr(ns, group):
                _require_exact(row, component_id, "details", sample_id, path)
                if component_id == "database_coverage":
                    for field, kind in (
                        ("chart_species", "species_membership"),
                        ("chart_counts", "species_counts"),
                    ):
                        _require_exact(
                            row, component_id, field, sample_id, path, kind
                        )

    return report


def _require_exact(ns, component, field, sample_id, path, kind="exact"):
    """Make omitted required fields fail without changing legacy assertions."""
    existing = getattr(ns, field, None)
    if existing is not None and existing.assertion_type != kind:
        raise ValueError(f"{path}: {component}.{field} must use {kind}")
    if existing is None:
        setattr(
            ns,
            field,
            Assertion(
                None,
                component,
                sample_id,
                assertion_id=field,
                assertion_type=kind,
            ),
        )
