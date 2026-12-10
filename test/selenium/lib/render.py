"""Render the pytest JSON report into a single-file HTML review page."""

from html import escape
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, pass_eval_context

_LIB_DIR = Path(__file__).parent
_STATIC_DIR = _LIB_DIR / "static"
_TEMPLATE_DIR = _LIB_DIR / "templates"

FAVICON = (
    "data:image/svg+xml;utf8,"
    "<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24'>"
    "<path d='M9 2v12.5a3.5 3.5 0 007 0V2H9zm2 2h3v9h-3V4z' "
    "fill='%234f46e5'/>"
    "<circle cx='12' cy='16.5' r='1' fill='%234f46e5'/>"
    "</svg>"
)


def _link(label: str, path) -> str:
    if not path:
        return (
            "<span class='link' style='color:#9ca3af'>"
            f"{escape(label)}</span>"
        )
    raw = str(path)
    uri = raw if raw.startswith("file://") else Path(path).as_uri()
    return (
        f"<a class='link' href='{escape(uri)}' target='_blank'>"
        f"{escape(label)}</a>"
    )


def _pretty(value) -> str:
    if isinstance(value, list):
        return "[" + ", ".join(_pretty(v) for v in value) + "]"
    if isinstance(value, str):
        return repr(value)
    return str(value)


def _fixture_label(result: dict) -> str:
    fixture = result.get("fixture")
    return Path(fixture).name if fixture else "?"


def _promote_target(result: dict) -> str:
    fixture = result.get("fixture")
    if not fixture:
        return result.get("sample_id") or ""
    stem = Path(fixture).stem
    head = stem.split("_", 1)[0]
    return head if head.isdigit() else stem


def _promote_cmd(result: dict, reports_dir: str) -> str:
    target = _promote_target(result)
    if not target:
        return ""
    cmd = f"./testkit.py promote {target}"
    if reports_dir:
        cmd += f" -d {reports_dir}"
    return cmd


def _build_env() -> Environment:
    env = Environment(
        loader=FileSystemLoader(str(_TEMPLATE_DIR)),
        autoescape=False,
    )

    @pass_eval_context
    def pretty_filter(eval_ctx, value):
        return _pretty(value)

    env.filters["pretty"] = pretty_filter
    return env


def render_html(data: dict) -> str:
    results = review_results(data)
    reports_dir = data.get("reports_dir", "") or ""

    enriched = []
    for r in results:
        enriched.append({
            **r,
            "fixture_label": _fixture_label(r),
            "drift_count": len(r.get("drifted") or []),
            "observed_link": _link("observed", r.get("observed_html")),
            "reference_link": _link("reference", r.get("reference_html")),
            "promote_cmd": _promote_cmd(r, reports_dir),
        })

    env = _build_env()
    template = env.get_template("review.html.j2")
    return template.render(
        favicon=FAVICON,
        css=(_STATIC_DIR / "review.css").read_text(),
        js=(_STATIC_DIR / "review.js").read_text(),
        generated_at=data.get("generated_at", "?"),
        reports_dir=reports_dir,
        total=len(results),
        passed=sum(1 for r in results if r["outcome"] == "passed"),
        failed=sum(1 for r in results if r["outcome"] == "failed"),
        errored=sum(1 for r in results if r["outcome"] == "error"),
        results=enriched,
    )


def review_results(data):
    """Validate review input and sort the same differences for HTML and CSV."""
    if not isinstance(data, dict) or not isinstance(data.get('results'), list):
        raise ValueError('Review JSON must contain a results list')
    results = []
    for result in data['results']:
        if not isinstance(result, dict) or result.get('outcome') not in ('passed', 'failed', 'error', 'skipped'):
            raise ValueError('Malformed sample result')
        differences = result.get('drifted', [])
        if not isinstance(differences, list) or any(
            not isinstance(row, dict) or not {'component', 'assertion_id', 'type', 'expected', 'observed'} <= row.keys()
            for row in differences
        ):
            raise ValueError('Malformed review differences')
        results.append({**result, 'drifted': sorted(differences, key=field_name)})
    return sorted(results, key=lambda result: (str(result.get('sample_id') or ''), str(result.get('fixture') or '')))


def field_name(row):
    """Use the full diagnostic identity shared by review formats."""
    field = f"{row['component']}.{row['assertion_id']}"
    return field + (f" ({row['subject']})" if row.get('subject') else '')


def render_csv(data):
    """Render the review's difference rows as a deterministic UTF-8 CSV string."""
    import csv
    import io
    import json
    output = io.StringIO(newline='')
    writer = csv.writer(output)
    writer.writerow(['Sample', 'Field', 'Type', 'Expected', 'Observed'])
    for result in review_results(data):
        sample = result.get('sample_id') or '?'
        if result['outcome'] == 'error':
            writer.writerow([sample, 'collection', 'error', 'Collected report', result.get('error_message') or 'Unknown collection error'])
        for row in result['drifted']:
            kind = row['type'] + (f" ±{row['flex']:.0%}" if row.get('flex') is not None else '')
            cells = [value if isinstance(value, str) else json.dumps(value, ensure_ascii=False, sort_keys=True)
                     for value in (row['expected'], row['observed'])]
            writer.writerow([sample, field_name(row), kind, *cells])
    return output.getvalue()


def _summary_escape(text):
    """Collapse whitespace and escape text for Markdown and HTML summaries."""
    return ''.join(f'&#{ord(char)};' if char in '\\`*_{}[]()#+-.!|' else escape(char)
                   for char in ' '.join(text.split()))


def _bounded_reason(identity, cause):
    """Keep the cause visible within the 180-character reason limit."""
    identity = ' '.join(identity.split())
    room = 180 - len(cause) - 2
    if len(identity) > room:
        identity = identity[:room - 1] + '…'
    return f'{identity}: {cause}' if identity else cause[:180]


def _difference_reason(row):
    """Describe the saved mismatch without repeating its expected/actual payload."""
    observed, expected = row['observed'], row['expected']
    if observed is None or (isinstance(observed, str) and observed in (
            '<missing>', 'missing chart', 'missing selected species')):
        cause = 'missing observation'
    elif row['type'] == 'species_membership' and isinstance(observed, dict):
        cause = 'species membership changed'
    elif (isinstance(expected, dict) and 'allowed' in expected
          and isinstance(observed, (int, float, str))
          and str(observed).replace(',', '').replace('.', '', 1).isdigit()):
        cause = 'count outside tolerance'
    elif row['type'] in ('int', 'float') and row.get('flex') is not None:
        cause = 'value outside tolerance'
    else:
        cause = 'value changed'
    return _bounded_reason(field_name(row), cause)


def _sample_reasons(result):
    """Return up to three distinct causes, or the first useful collection error."""
    unavailable = 'reason unavailable; see detailed artifacts'
    if result['outcome'] == 'error':
        message = result.get('error_message') or ''
        in_traceback = False
        for line in message.splitlines():
            text = line.strip()
            if text.startswith(('Traceback (', 'Stacktrace:')):
                in_traceback = True
                continue
            if not text or (in_traceback and (line[:1].isspace() or text.startswith(('File ', '^')))):
                continue
            return _summary_escape(_bounded_reason('', text))
        return unavailable
    reasons = sorted({_difference_reason(row) for row in result['drifted']})
    if not reasons:
        return unavailable
    summary = '; '.join(_summary_escape(reason) for reason in reasons[:3])
    if len(reasons) > 3:
        summary += f'; +{len(reasons) - 3} more'
    return summary


def render_summary(data, pytest_status):
    """Summarize recorded report tests without overriding pytest run health."""
    results = review_results(data)
    if not results or any(not isinstance(row.get('sample_id'), str) or not row['sample_id'] for row in results):
        raise ValueError('No complete report-test results available')
    counts = {outcome: sum(row['outcome'] == outcome for row in results)
              for outcome in ('passed', 'failed', 'error', 'skipped')}
    if pytest_status is None:
        verdict = 'Run status unavailable; recorded results only.'
    elif pytest_status != 0 or counts['failed'] or counts['error']:
        verdict = 'Failed or incomplete; recorded results may omit setup or collection failures.'
    else:
        verdict = 'Passed.'
    lines = ['## Selenium report tests', '', verdict,
             f"Pytest exit status: {pytest_status if pytest_status is not None else 'unavailable'}", '',
             'Recorded report-test counts (not individual assertions):', '',
             '| Total | Passed | Failed | Errored | Skipped |',
             '| --- | --- | --- | --- | --- |',
             f"| {len(results)} | {counts['passed']} | {counts['failed']} | {counts['error']} | {counts['skipped']} |", '']
    failures = [row for row in results if row['outcome'] in ('failed', 'error')]
    if failures:
        lines.extend(['Failed or errored samples:', ''])
        for row in failures[:20]:
            name = _summary_escape(row['sample_id'])
            lines.append(f"- {name}: {row['outcome']} — {_sample_reasons(row)}")
        if len(failures) > 20:
            lines.append(f'- {len(failures) - 20} more; see the detailed artifacts.')
        lines.append('')
    lines.append('See run artifacts `review.html`, `review.csv` and `test-report.json` for details.')
    return '\n'.join(lines) + '\n'
