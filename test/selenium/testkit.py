#!/usr/bin/env python3

"""testkit — CLI companion to the Selenium report test suite.

Subcommands:

  ingest   Extract observed values from an HTML report and write a new
           expected/*.yaml fixture. Use on freshly generated reports that
           have been manually verified.

  promote  Merge observed values into an existing expected/*.yaml when
           legitimate drift is observed (e.g. new sequence records in
           the reference database).

Run from `test/selenium/` with the venv activated:

    python testkit.py ingest /path/to/report_FOO_2026-01-15_08_00_00.html
    python testkit.py ingest /path/to/reports_dir/
    python testkit.py promote 1_report_SME25-218_2025-12-11_07_30_03.yaml
"""

import argparse
import json
import re
import shutil
import sys
import webbrowser
from pathlib import Path

from lib.collect import collect_all
from lib.driver import make_driver
from lib.promote import promote_yaml
from lib.render import render_csv, render_html, render_summary
from lib.report import Report, extract_report_date, extract_sample_id

EXPECTED_DIR = Path("expected")
REPORTS_DIR = EXPECTED_DIR / "reports"
DEFAULT_JSON_REPORT = Path("test-report.json")
DEFAULT_HTML_REVIEW = Path("review.html")

PREFIX_RE = re.compile(r"^(\d+)_")


def _next_prefix() -> int:
    prefixes = []
    for p in EXPECTED_DIR.glob("*.yaml"):
        m = PREFIX_RE.match(p.name)
        if m:
            prefixes.append(int(m.group(1)))
    return (max(prefixes) + 1) if prefixes else 1


def _target_yaml_path(sample_id: str, prefix: int = None) -> Path:
    if prefix is None:
        prefix = _next_prefix()
    return EXPECTED_DIR / f"{prefix}_{sample_id}.yaml"


def _ensure_html_in_reports(html_path: Path) -> Path:
    REPORTS_DIR.mkdir(parents=True, exist_ok=True)
    if html_path.parent.resolve() == REPORTS_DIR.resolve():
        return html_path
    target = REPORTS_DIR / html_path.name
    if not target.exists():
        shutil.copy2(html_path, target)
    return target


def _open_and_collect(html_path: Path, report: Report) -> None:
    driver = make_driver(headless=True)
    try:
        driver.get(html_path.resolve().as_uri())
        collect_all(driver, report)
    finally:
        driver.quit()


def cmd_ingest(args) -> int:
    html_path = Path(args.html).resolve()
    if not html_path.exists():
        print(f"error: {html_path} not found", file=sys.stderr)
        return 1

    if html_path.is_dir():
        if args.out:
            print(
                "error: --out cannot be used with a directory input "
                "(multiple reports would collide on one output path)",
                file=sys.stderr,
            )
            return 1
        if args.prefix is not None:
            print(
                "error: --prefix cannot be used with a directory input "
                "(multiple reports would collide on one prefix)",
                file=sys.stderr,
            )
            return 1

        html_files = sorted(html_path.glob("*.html"))
        if not html_files:
            print(
                f"error: no *.html files found in {html_path}", file=sys.stderr
            )
            return 1

        failures = 0
        for f in html_files:
            print(f"\n== {f.name} ==")
            code = _ingest_one(f, prefix=None, out=None, force=args.force)
            if code != 0:
                failures += 1
        print(
            f"\nIngested {len(html_files) - failures}/{len(html_files)} "
            "report(s)."
        )
        return 1 if failures else 0

    return _ingest_one(
        html_path, prefix=args.prefix, out=args.out, force=args.force
    )


def _ingest_one(html_path: Path, prefix, out, force) -> int:
    sample_id = extract_sample_id(html_path.name)
    if not sample_id:
        print(
            f"error: cannot extract sample_id from '{html_path.name}'. "
            "Expected pattern: [<prefix>_]report_<sample_id>_<YYYY-MM-DD>_...",
            file=sys.stderr,
        )
        return 3
    date = extract_report_date(html_path.name)

    target = Path(out) if out else _target_yaml_path(sample_id, prefix=prefix)

    if target.exists() and not force:
        print(
            f"error: {target} already exists. Use `testkit promote "
            f"{target.name}` to merge drift, or pass --force to overwrite.",
            file=sys.stderr,
        )
        return 2

    reports_html = _ensure_html_in_reports(html_path)

    report = Report.from_schema(sample_id, date=date)
    _open_and_collect(reports_html, report)
    report.to_yaml(target, source="observed")

    print(f"Wrote {target}")
    print("Spot-check the values before committing.")
    return 0


def _resolve_yaml_target(target: str) -> Path:
    """Accept any of: 'foo.yaml', 'expected/foo.yaml', a bare stem, or a
    numeric prefix (e.g. '1' resolves to expected/1_<sample>.yaml)."""
    p = Path(target)
    if p.exists():
        return p

    if target.isdigit():
        matches = sorted(EXPECTED_DIR.glob(f"{target}_*.yaml"))
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            print(
                f"error: prefix '{target}' matches multiple fixtures: "
                + ", ".join(m.name for m in matches),
                file=sys.stderr,
            )
            return p

    stem = p.name
    if not stem.endswith(".yaml"):
        stem += ".yaml"
    candidate = EXPECTED_DIR / stem
    if candidate.exists():
        return candidate
    return p


def cmd_promote(args) -> int:
    if args.all:
        targets = sorted(EXPECTED_DIR.glob("*.yaml"))
        if not targets:
            print(f"error: no YAMLs found in {EXPECTED_DIR}", file=sys.stderr)
            return 1
    else:
        if not args.target:
            print(
                "error: provide a YAML name or --all",
                file=sys.stderr,
            )
            return 2
        target = _resolve_yaml_target(args.target)
        if not target.exists():
            print(f"error: {target} not found", file=sys.stderr)
            return 1
        targets = [target]

    reports_dir = Path(args.reports) if args.reports else REPORTS_DIR
    if not reports_dir.is_dir():
        print(f"error: {reports_dir} is not a directory", file=sys.stderr)
        return 1

    total = 0
    for path in targets:
        total += promote_yaml(
            path,
            reports_dir=reports_dir,
            headless=True,
            auto_yes=args.yes,
        )
    print(f"\nPromoted {total} assertion(s) across {len(targets)} file(s).")
    return 0


def cmd_render(args) -> int:
    """Write review artifacts and an optional Actions summary from saved
    results."""
    src = Path(args.json) if args.json else DEFAULT_JSON_REPORT
    if not src.exists():
        print(
            f"error: {src} not found. Run `pytest test_reports.py` first.",
            file=sys.stderr,
        )
        return 1

    out = Path(args.out) if args.out else DEFAULT_HTML_REVIEW
    csv_out = Path(args.csv_out) if args.csv_out else out.with_suffix(".csv")
    summary_out = (
        Path(args.summary_out) if getattr(args, "summary_out", None) else None
    )
    paths = [src, out, csv_out] + ([summary_out] if summary_out else [])
    if len({path.resolve() for path in paths}) != len(paths):
        print(
            "error: input and output paths must be distinct", file=sys.stderr
        )
        return 1
    try:
        data = json.loads(src.read_text())
        html, csv_text = render_html(data), render_csv(data)
        summary = (
            render_summary(data, args.pytest_status) if summary_out else None
        )
    except (OSError, ValueError, TypeError, KeyError) as error:
        print(f"error: invalid review input: {error}", file=sys.stderr)
        return 1
    failed = False
    outputs = [(out, html), (csv_out, csv_text)]
    if summary_out:
        outputs.append((summary_out, summary))
    for destination, content in outputs:
        try:
            destination.write_text(content, encoding="utf-8")
            print(f"Wrote {destination}")
        except OSError as error:
            print(f"error: {destination}: {error}", file=sys.stderr)
            failed = True
    if failed:
        return 1

    if args.open:
        webbrowser.open(out.resolve().as_uri())
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="testkit", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    ingest = sub.add_parser(
        "ingest",
        help="Extract values from an HTML report into a new expected/*.yaml",
    )
    ingest.add_argument(
        "html",
        help=(
            "Path to a generated HTML report, or a directory containing "
            "multiple reports (*.html) to ingest in sequence"
        ),
    )
    ingest.add_argument(
        "--prefix",
        type=int,
        default=None,
        help="Numeric prefix for the new YAML filename (default: next free)",
    )
    ingest.add_argument(
        "--out",
        default=None,
        help="Explicit path for the YAML output (overrides --prefix)",
    )
    ingest.add_argument(
        "--force",
        action="store_true",
        help="Overwrite an existing expected/*.yaml at the target path",
    )
    ingest.set_defaults(func=cmd_ingest)

    promote = sub.add_parser(
        "promote",
        help=(
            "Merge observed values into an existing expected/*.yaml when "
            "legitimate drift is observed"
        ),
    )
    promote.add_argument(
        "target",
        nargs="?",
        help="YAML name, path, or stem (unused with --all)",
    )
    promote.add_argument(
        "--all",
        action="store_true",
        help="Promote every YAML in expected/",
    )
    promote.add_argument(
        "--yes",
        action="store_true",
        help="Skip prompts and accept every drift (dangerous)",
    )
    promote.add_argument(
        "-d",
        "--reports",
        default=None,
        help=(
            "Directory to search for the HTML report "
            "(default: expected/reports/). Reports are matched by "
            "sample_id, so timestamps in the report filename may differ."
        ),
    )
    promote.set_defaults(func=cmd_promote)

    render = sub.add_parser(
        "render",
        help=(
            "Render the pytest JSON test report into a review HTML page "
            "with links to observed + reference reports"
        ),
    )
    render.add_argument(
        "json",
        nargs="?",
        default=None,
        help=f"JSON report path (default: {DEFAULT_JSON_REPORT})",
    )
    render.add_argument(
        "--out",
        default=None,
        help=f"HTML output path (default: {DEFAULT_HTML_REVIEW})",
    )
    render.add_argument(
        "--summary-out", help="Optional Markdown Actions summary path"
    )
    render.add_argument(
        "--pytest-status",
        type=int,
        help="Captured pytest exit status for the summary",
    )
    render.add_argument(
        "--csv-out",
        default=None,
        help="CSV output path (default: HTML path with .csv suffix)",
    )
    render.add_argument(
        "--open",
        action="store_true",
        help="Open the rendered HTML page in the default browser",
    )
    render.set_defaults(func=cmd_render)

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
