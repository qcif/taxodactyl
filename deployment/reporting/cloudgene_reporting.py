#!/usr/bin/env python3
r"""Report Cloudgene jobs and samples submitted per user over a period.

Reads job working directories (default /mnt/data/cloudgene/workspace/job-*):
  - submission time:  parsed from the dir name  job-YYYYMMDD-HHMMSS-NNN
  - samples:          number of dirs matching  $JOB_DIR/outdir/query*
  - user:             first '/facility-name-<user>' in $JOB_DIR/outdir/run.log,
                      falling back to ncbi_user_email, then analyst_name, in
                      step1-params.json (normalised: '.', '@', spaces -> '-')

Writes a self-contained HTML report (no third-party dependencies) and,
optionally, a CSV of per-job rows. Intended to be run from cron, e.g.:

  0 7 1 * *  /usr/bin/python3 /mnt/data/reporting/cloudgene_reporting.py \
               -o /mnt/data/reporting/reports/report-$(date +\%Y\%m).html

Examples:
  cloudgene_reporting.py                # last 1 month, dev users excluded
  cloudgene_reporting.py --period 2w    # last 2 weeks (units: d, w, m, y)
  cloudgene_reporting.py --since 2026-07-01 --until 2026-10-01
  cloudgene_reporting.py --include-dev --csv jobs.csv

For running this on the cloudgene web server, this script should be located
at /mnt/data/reporting/cloudgene_reporting.py.

"""

import argparse
import csv
import glob
import html
import json
import os
import re
import sys
from collections import defaultdict
from datetime import datetime, timedelta

DEFAULT_WORKSPACE = "/mnt/data/cloudgene/workspace"
# Users whose names start with any of these prefixes are treated as developers.
DEFAULT_DEV_USERS = "magdalena,cameron,admin,c-hyde,chyde,melissa-danks"
JOB_RE = re.compile(r"^job-(\d{8}-\d{6})")
FACILITY_RE = re.compile(r"/facility-name-([A-Za-z0-9-]+)")
UNKNOWN = "(unknown)"


# --------------------------------------------------------------------------- #
# Data collection
# --------------------------------------------------------------------------- #

def normalise_user(name):
    return re.sub(r"[.@_\s]+", "-", name.strip()).lower()


def user_from_runlog(path):
    try:
        with open(path, errors="replace") as fh:
            for line in fh:
                if "/facility-name-" in line:
                    m = FACILITY_RE.search(line)
                    if m:
                        return normalise_user(m.group(1))
    except OSError:
        pass
    return None


def user_from_params(job_dir):
    try:
        with open(os.path.join(job_dir, "step1-params.json")) as fh:
            params = json.load(fh)
    except (OSError, ValueError):
        return None
    name = params.get("ncbi_user_email") or params.get("analyst_name") or ""
    return normalise_user(name) if name.strip() else None


def collect_jobs(workspace, since, until):
    jobs = []
    for job_dir in sorted(glob.glob(os.path.join(workspace, "job-*"))):
        if not os.path.isdir(job_dir):
            continue
        name = os.path.basename(job_dir)
        m = JOB_RE.match(name)
        if not m:
            continue
        submitted = datetime.strptime(m.group(1), "%Y%m%d-%H%M%S")
        if not (since <= submitted < until):
            continue
        outdir = os.path.join(job_dir, "outdir")
        samples = sum(1 for p in glob.glob(os.path.join(outdir, "query*"))
                      if os.path.isdir(p))
        runlog = os.path.join(outdir, "run.log")
        has_log = os.path.isfile(runlog)
        user = (user_from_runlog(runlog) if has_log else None) \
            or user_from_params(job_dir) or UNKNOWN
        jobs.append({
            "job": name,
            "submitted": submitted,
            "user": user,
            "samples": samples,
            "completed": has_log and samples > 0,
        })
    return jobs


def is_dev(user, prefixes):
    return any(user.startswith(p) for p in prefixes)


# --------------------------------------------------------------------------- #
# Period handling
# --------------------------------------------------------------------------- #

def subtract_months(dt, n):
    month = dt.month - n
    year = dt.year + (month - 1) // 12
    month = (month - 1) % 12 + 1
    # clamp day to end of target month
    for day in (dt.day, 30, 29, 28):
        try:
            return dt.replace(year=year, month=month, day=day)
        except ValueError:
            continue


def parse_period(text, end):
    m = re.fullmatch(r"\s*(\d+)\s*([dwmy])\s*", text.lower())
    if not m:
        raise argparse.ArgumentTypeError(
            f"invalid period {text!r}; use e.g. 30d, 2w, 1m, 1y")
    n, unit = int(m.group(1)), m.group(2)
    if unit == "d":
        return end - timedelta(days=n)
    if unit == "w":
        return end - timedelta(weeks=n)
    if unit == "m":
        return subtract_months(end, n)
    return subtract_months(end, 12 * n)


def parse_date(text):
    for fmt in ("%Y-%m-%d", "%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M"):
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            pass
    raise argparse.ArgumentTypeError(f"invalid date {text!r}; use YYYY-MM-DD")


# --------------------------------------------------------------------------- #
# Aggregation
# --------------------------------------------------------------------------- #

def summarise(jobs):
    per_user = defaultdict(lambda: {"jobs": 0, "completed": 0, "samples": 0})
    for j in jobs:
        u = per_user[j["user"]]
        u["jobs"] += 1
        u["completed"] += int(j["completed"])
        u["samples"] += j["samples"]
    return dict(per_user)


def time_buckets(since, until):
    """Daily buckets for periods up to ~45 days, weekly (Mon) up to ~1 year,
    monthly beyond that. Returns (label_fn, list of bucket start datetimes)."""
    span = (until - since).days
    if span <= 45:
        start = since.replace(hour=0, minute=0, second=0, microsecond=0)
        step = "day"
    elif span <= 370:
        d = since.replace(hour=0, minute=0, second=0, microsecond=0)
        start = d - timedelta(days=d.weekday())
        step = "week"
    else:
        start = since.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        step = "month"
    buckets = []
    cur = start
    while cur < until:
        buckets.append(cur)
        if step == "day":
            cur += timedelta(days=1)
        elif step == "week":
            cur += timedelta(weeks=1)
        else:
            cur = subtract_months(cur, -1)
    return step, buckets


def bucket_counts(jobs, buckets):
    jobs_c = [0] * len(buckets)
    samp_c = [0] * len(buckets)
    for j in jobs:
        idx = 0
        for i, b in enumerate(buckets):
            if j["submitted"] >= b:
                idx = i
            else:
                break
        jobs_c[idx] += 1
        samp_c[idx] += j["samples"]
    return jobs_c, samp_c


# --------------------------------------------------------------------------- #
# HTML rendering (inline SVG, no dependencies)
# --------------------------------------------------------------------------- #

CSS = """
:root {
  color-scheme: light;
  --page: #f9f9f9; --surface: #ffffff; --ink: #191919; --ink-2: #666666;
  --grid: #e7e7e7; --axis: #c2c2c2; --border: rgba(11,11,11,0.10);
  --s1: #257de0; --s2: #f47230;
}
@media (prefers-color-scheme: dark) {
  :root {
    color-scheme: dark;
    --page: #0b0b0b; --surface: #191919; --ink: #efefef; --ink-2: #9c9c9c;
    --grid: #303030; --axis: #474747; --border: rgba(255,255,255,0.10);
    --s1: #338ced; --s2: #e76624;
  }
}
* { box-sizing: border-box; }
body { margin: 0; background: var(--page); color: var(--ink);
  font: 14px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; }
main { max-width: 1080px; margin: 0 auto; padding: 32px 24px 64px; }
h1 { font-size: 22px; margin: 0 0 4px; }
h2 { font-size: 15px; margin: 0 0 2px; }
.sub { color: var(--ink-2); margin: 0 0 24px; }
.note { color: var(--ink-2); font-size: 12px; margin: 0 0 12px; }
.tiles { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 12px; margin-bottom: 16px; }
.tile, .card { background: var(--surface); border: 1px solid var(--border);
  border-radius: 10px; padding: 16px 18px; }
.tile .label { color: var(--ink-2); font-size: 12px; }
.tile .value { font-size: 28px; font-weight: 600; }
.grid2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr));
  gap: 16px; margin-bottom: 16px; }
.card { margin-bottom: 16px; }
.grid2 .card { margin-bottom: 0; }
svg { display: block; width: 100%; height: auto; overflow: visible; }
svg text { fill: var(--ink-2); font-size: 11px; font-variant-numeric: tabular-nums; }
svg text.val { fill: var(--ink); }
svg .grid { stroke: var(--grid); stroke-width: 1; }
svg .axis { stroke: var(--axis); stroke-width: 1; }
svg .hit { fill: transparent; }
svg g.mark:hover .hit { fill: var(--grid); opacity: .5; }
svg .pt { fill: var(--s1); fill-opacity: .8; stroke: var(--surface); stroke-width: 2; }
svg .pt-fail { fill: var(--s2); }
svg g.dot:hover .pt { fill-opacity: 1; stroke: var(--ink); }
.legend { display: flex; gap: 16px; color: var(--ink-2); font-size: 12px; margin: 4px 0 8px; }
.legend i { display: inline-block; width: 10px; height: 10px; border-radius: 2px;
  margin-right: 6px; vertical-align: -1px; }
table { width: 100%; border-collapse: collapse; font-variant-numeric: tabular-nums; }
th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid var(--grid); }
th { color: var(--ink-2); font-weight: 500; font-size: 12px; }
td.n, th.n { text-align: right; }
tfoot td { font-weight: 600; border-bottom: none; }
details summary { cursor: pointer; color: var(--ink-2); }
#tip { position: fixed; pointer-events: none; background: var(--surface);
  color: var(--ink); border: 1px solid var(--border); border-radius: 6px;
  padding: 6px 9px; font-size: 12px; box-shadow: 0 2px 8px rgba(0,0,0,.15);
  display: none; white-space: nowrap; z-index: 10; }
"""

TIP_JS = """
const tip = document.getElementById('tip');
document.querySelectorAll('[data-tip]').forEach(el => {
  el.addEventListener('mousemove', e => {
    tip.innerHTML = el.dataset.tip; tip.style.display = 'block';
    const x = Math.min(e.clientX + 14, innerWidth - tip.offsetWidth - 8);
    tip.style.left = x + 'px'; tip.style.top = (e.clientY + 14) + 'px';
  });
  el.addEventListener('mouseleave', () => tip.style.display = 'none');
});
"""


def esc(s):
    return html.escape(str(s), quote=True)


def nice_max(v):
    if v <= 0:
        return 1
    for mag in (1, 10, 100, 1000, 10000, 100000):
        for m in (1, 2, 2.5, 5, 10):
            if m * mag >= v:
                return m * mag
    return v


def ticks(vmax, n=4):
    top = nice_max(vmax)
    step = top / n
    return [round(step * i, 6) for i in range(n + 1)], top


def fmt(v):
    return f"{int(v):,}" if float(v).is_integer() else f"{v:,.1f}"


def hbar_chart(rows, total_key, seg_keys=None, width=500):
    """Horizontal bars, one per user. rows: list of (user, dict).
    seg_keys: optional [(key, css_var, label)] to stack segments."""
    label_w, val_w, bar_h, gap, top = 210, 48, 18, 10, 8
    plot_w = width - label_w - val_w
    vmax = max((r[total_key] for _, r in rows), default=0)
    tvals, tmax = ticks(vmax)
    h = top + len(rows) * (bar_h + gap) + 22
    out = [f'<svg viewBox="0 0 {width} {h}" role="img">']
    for t in tvals:
        x = label_w + plot_w * t / tmax
        out.append(f'<line class="grid" x1="{x:.1f}" x2="{x:.1f}" y1="{top - 4}" '
                   f'y2="{h - 18}"/>')
        out.append(f'<text x="{x:.1f}" y="{h - 4}" text-anchor="middle">{fmt(t)}</text>')
    for i, (user, r) in enumerate(rows):
        y = top + i * (bar_h + gap)
        tip = f"<b>{esc(user)}</b><br>{esc(total_key)}: {r[total_key]:,}"
        segs = seg_keys or [(total_key, "--s1", total_key)]
        if seg_keys:
            tip += "".join(f"<br>{esc(lbl)}: {r[k]:,}" for k, _, lbl in seg_keys)
        out.append(f'<g class="mark" data-tip="{esc(tip)}">')
        out.append(f'<rect class="hit" x="0" y="{y - gap / 2}" width="{width}" '
                   f'height="{bar_h + gap}" rx="4"/>')
        disp = user if len(user) <= 32 else user[:31] + "…"
        out.append(f'<text x="{label_w - 8}" y="{y + bar_h / 2 + 4}" '
                   f'text-anchor="end">{esc(disp)}</text>')
        x = label_w
        drawn = [(k, var) for k, var, _ in segs if r[k] > 0]
        for si, (k, var) in enumerate(drawn):
            w = plot_w * r[k] / tmax
            last = si == len(drawn) - 1
            gap_px = 0 if last else 2
            ww = max(w - gap_px, 1)
            if last:
                # rounded data-end only on the outermost segment
                out.append(_rounded_right(x, y, ww, bar_h, var))
            else:
                out.append(f'<rect x="{x:.1f}" y="{y}" width="{ww:.1f}" '
                           f'height="{bar_h}" fill="var({var})"/>')
            x += w
        out.append(f'<text class="val" x="{label_w + plot_w * r[total_key] / tmax + 6:.1f}" '
                   f'y="{y + bar_h / 2 + 4}">{r[total_key]:,}</text>')
        out.append('</g>')
    out.append(f'<line class="axis" x1="{label_w}" x2="{label_w}" y1="{top - 4}" '
               f'y2="{h - 18}"/>')
    out.append('</svg>')
    return "\n".join(out)


def _rounded_right(x, y, w, h, var):
    r = min(4, w / 2, h / 2)
    return (f'<path fill="var({var})" d="M{x:.1f},{y} h{w - r:.1f} '
            f'a{r},{r} 0 0 1 {r},{r} v{h - 2 * r} a{r},{r} 0 0 1 -{r},{r} '
            f'h-{w - r:.1f} z"/>')


def vbar_chart(labels, values, tips, width=500, height=200):
    left, bottom, top = 40, 34, 10
    plot_w, plot_h = width - left - 6, height - bottom - top
    tvals, tmax = ticks(max(values, default=0))
    n = max(len(values), 1)
    slot = plot_w / n
    bw = max(min(slot - 2, 28), 1)
    out = [f'<svg viewBox="0 0 {width} {height}" role="img">']
    for t in tvals:
        y = top + plot_h * (1 - t / tmax)
        out.append(f'<line class="grid" x1="{left}" x2="{width - 6}" y1="{y:.1f}" y2="{y:.1f}"/>')
        out.append(f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end">{fmt(t)}</text>')
    every = max(1, round(n / 8))
    for i, (lab, v, tip) in enumerate(zip(labels, values, tips)):
        cx = left + slot * (i + .5)
        out.append(f'<g class="mark" data-tip="{esc(tip)}">')
        out.append(f'<rect class="hit" x="{left + slot * i:.1f}" y="{top}" '
                   f'width="{slot:.1f}" height="{plot_h}"/>')
        if v > 0:
            bh = plot_h * v / tmax
            r = min(4, bw / 2, bh)
            x0, y0 = cx - bw / 2, top + plot_h - bh
            out.append(f'<path fill="var(--s1)" d="M{x0:.1f},{top + plot_h} '
                       f'v-{bh - r:.1f} a{r},{r} 0 0 1 {r},-{r} h{bw - 2 * r:.1f} '
                       f'a{r},{r} 0 0 1 {r},{r} v{bh - r:.1f} z"/>')
        out.append('</g>')
        if i % every == 0:
            out.append(f'<text x="{cx:.1f}" y="{height - bottom + 16}" '
                       f'text-anchor="middle">{esc(lab)}</text>')
    out.append(f'<line class="axis" x1="{left}" x2="{width - 6}" '
               f'y1="{top + plot_h}" y2="{top + plot_h}"/>')
    out.append('</svg>')
    return "\n".join(out)


def job_timeline_chart(jobs, since, until, step, buckets, failed=False,
                       width=1000, height=220):
    """Dot chart of individual jobs over time.

    failed=False: scatter of successful jobs at their exact submission time,
                  y = number of samples.
    failed=True:  stacked dot plot of jobs with no output, one column per day,
                  y = job number within that day (sample count is unknown).
    """
    left, right, bottom, top = 40, 10, 34, 10
    plot_w, plot_h = width - left - right, height - bottom - top
    span = (until - since).total_seconds()
    day_w = plot_w * 86400 / span
    points = []  # (job, x datetime, y value, tooltip line)
    if failed:
        by_day = defaultdict(list)
        for j in sorted(jobs, key=lambda j: j["submitted"]):
            if not j["completed"]:
                by_day[j["submitted"].date()].append(j)
        for day, day_jobs in by_day.items():
            # centre of the part of this day that falls inside the period
            d0 = max(datetime.combine(day, datetime.min.time()), since)
            d1 = min(datetime.combine(day, datetime.min.time()) + timedelta(days=1), until)
            mid = d0 + (d1 - d0) / 2
            for n, j in enumerate(day_jobs, start=1):
                points.append((j, mid, n, f"failed job {n} of {len(day_jobs)} "
                                          f"on {day:%d %b}"))
        r_pt = max(2.0, min(4.5, day_w / 2 - 0.5))
        vmax = max((v for _, _, v, _ in points), default=1)
        tstep = max(1, -(-vmax // 5))
        tvals = list(range(0, vmax + 1, tstep))
        tmax = vmax + 0.6
    else:
        points = [(j, j["submitted"], j["samples"], f"samples: {j['samples']:,}")
                  for j in sorted(jobs, key=lambda j: j["submitted"])
                  if j["samples"] > 0]
        r_pt = 4.5
        tvals, tmax = ticks(max((v for _, _, v, _ in points), default=0))
    r_hit = max(r_pt + 2, min(9, day_w / 2)) if failed else 9
    pt_class = "pt pt-fail" if failed else "pt"

    def xpos(dt):
        return left + plot_w * (dt - since).total_seconds() / span

    out = [f'<svg viewBox="0 0 {width} {height}" role="img">']
    for t in tvals:
        y = top + plot_h * (1 - t / tmax)
        out.append(f'<line class="grid" x1="{left}" x2="{width - right}" y1="{y:.1f}" y2="{y:.1f}"/>')
        out.append(f'<text x="{left - 6}" y="{y + 4:.1f}" text-anchor="end">{fmt(t)}</text>')
    # x-axis ticks at bucket boundaries inside the period, thinned to <= ~12
    inside = [b for b in buckets if b >= since]
    every = max(1, -(-len(inside) // 12))
    lab_fmt = "%b %Y" if step == "month" else "%d %b"
    for b in inside[::every]:
        x = xpos(b)
        out.append(f'<line class="grid" x1="{x:.1f}" x2="{x:.1f}" y1="{top + plot_h}" '
                   f'y2="{top + plot_h + 4}"/>')
        out.append(f'<text x="{x:.1f}" y="{height - bottom + 16}" '
                   f'text-anchor="middle">{b.strftime(lab_fmt)}</text>')
    for j, xdt, v, line in points:
        cx = xpos(xdt)
        cy = top + plot_h - plot_h * v / tmax
        tip = (f"<b>{esc(j['job'])}</b><br>{j['submitted']:%a %d %b %Y %H:%M}"
               f"<br>user: {esc(j['user'])}<br>{line}")
        out.append(f'<g class="mark dot" data-tip="{esc(tip)}">')
        out.append(f'<circle class="hit" cx="{cx:.1f}" cy="{cy:.1f}" r="{r_hit:.1f}"/>')
        out.append(f'<circle class="{pt_class}" cx="{cx:.1f}" cy="{cy:.1f}" r="{r_pt:.1f}"/>')
        out.append('</g>')
    out.append(f'<line class="axis" x1="{left}" x2="{width - right}" '
               f'y1="{top + plot_h}" y2="{top + plot_h}"/>')
    out.append('</svg>')
    return "\n".join(out)


def render_html(jobs, per_user, since, until, include_dev, dev_prefixes,
                excluded_users, workspace):
    tot_jobs = sum(u["jobs"] for u in per_user.values())
    tot_done = sum(u["completed"] for u in per_user.values())
    tot_samples = sum(u["samples"] for u in per_user.values())
    rows = []
    for user, u in per_user.items():
        rows.append((user, {**u, "no output": u["jobs"] - u["completed"]}))
    by_jobs = sorted(rows, key=lambda r: (-r[1]["jobs"], r[0]))
    by_samples = sorted(rows, key=lambda r: (-r[1]["samples"], r[0]))

    step, buckets = time_buckets(since, until)
    jc, sc = bucket_counts(jobs, buckets)
    lab_fmt = {"day": "%d %b", "week": "%d %b", "month": "%b %Y"}[step]
    labels = [b.strftime(lab_fmt) for b in buckets]
    pre = {"day": "", "week": "Week of ", "month": ""}[step]
    jtips = [f"<b>{pre}{b.strftime('%a %d %b %Y' if step != 'month' else '%B %Y')}</b>"
             f"<br>jobs: {j:,}<br>samples: {s:,}" for b, j, s in zip(buckets, jc, sc)]

    period = f"{since:%d %b %Y} – {(until - timedelta(seconds=1)):%d %b %Y}"
    dev_note = ("Developer accounts included." if include_dev else
                "Developer accounts excluded"
                + (f" ({len(excluded_users)} user(s) hidden)" if excluded_users else "")
                + ". Use --include-dev to include them.")

    p = [f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cloudgene usage report · {esc(period)}</title>
<style>{CSS}</style></head><body><main>
<h1>Cloudgene usage report</h1>
<p class="sub">{esc(period)} · generated {datetime.now():%Y-%m-%d %H:%M} from
<code>{esc(workspace)}</code><br>{esc(dev_note)}</p>
<div class="tiles">
  <div class="tile"><div class="label">Jobs submitted</div><div class="value">{tot_jobs:,}</div></div>
  <div class="tile"><div class="label">Jobs with output</div><div class="value">{tot_done:,}</div></div>
  <div class="tile"><div class="label">Samples submitted</div><div class="value">{tot_samples:,}</div></div>
  <div class="tile"><div class="label">Active users</div><div class="value">{len(per_user):,}</div></div>
</div>"""]

    if not per_user:
        p.append('<div class="card"><p>No jobs submitted in this period.</p></div>')
    else:
        p.append(f"""<div class="grid2">
<div class="card"><h2>Jobs by user</h2>
<div class="legend"><span><i style="background:var(--s1)"></i>with output</span>
<span><i style="background:var(--s2)"></i>no output (failed / running / cancelled)</span></div>
{hbar_chart(by_jobs, "jobs", [("completed", "--s1", "with output"), ("no output", "--s2", "no output")])}
</div>
<div class="card"><h2>Samples by user (successful jobs)</h2>
<p class="note">Samples = <code>outdir/query*</code> directories per job</p>
{hbar_chart(by_samples, "samples")}
</div></div>
<div class="grid2">
<div class="card"><h2>Jobs per {step}</h2><p class="note">All users in report</p>
{vbar_chart(labels, jc, jtips)}</div>
<div class="card"><h2>Samples per {step}</h2><p class="note">All users in report</p>
{vbar_chart(labels, sc, jtips)}</div>
</div>
<div class="card"><h2>Samples per job</h2>
<p class="note">One point per successful job at its submission time · hover for job details</p>
{job_timeline_chart(jobs, since, until, step, buckets)}</div>
<div class="card"><h2>Failed / cancelled jobs</h2>
<p class="note">One dot per job with no output (failed, cancelled or still running),
stacked by submission day · y = number of such jobs that day · hover for job details</p>
{job_timeline_chart(jobs, since, until, step, buckets, failed=True)
 if tot_jobs > tot_done else "<p>No failed or cancelled jobs in this period.</p>"}</div>""")

        p.append('<div class="card"><h2>Summary by user</h2><table><thead><tr>'
                 '<th>User</th><th class="n">Jobs</th><th class="n">With output</th>'
                 '<th class="n">No output</th><th class="n">Samples</th>'
                 '<th class="n">Samples / job</th></tr></thead><tbody>')
        for user, r in by_jobs:
            spj = r["samples"] / r["completed"] if r["completed"] else 0
            p.append(f'<tr><td>{esc(user)}</td><td class="n">{r["jobs"]:,}</td>'
                     f'<td class="n">{r["completed"]:,}</td><td class="n">{r["no output"]:,}</td>'
                     f'<td class="n">{r["samples"]:,}</td><td class="n">{spj:,.1f}</td></tr>')
        p.append(f'</tbody><tfoot><tr><td>Total</td><td class="n">{tot_jobs:,}</td>'
                 f'<td class="n">{tot_done:,}</td><td class="n">{tot_jobs - tot_done:,}</td>'
                 f'<td class="n">{tot_samples:,}</td><td></td></tr></tfoot></table></div>')

        p.append('<div class="card"><details><summary>All jobs in period '
                 f'({len(jobs)})</summary><table><thead><tr><th>Job</th><th>Submitted</th>'
                 '<th>User</th><th class="n">Samples</th><th>Status</th></tr></thead><tbody>')
        for j in sorted(jobs, key=lambda j: j["submitted"], reverse=True):
            p.append(f'<tr><td><code>{esc(j["job"])}</code></td>'
                     f'<td>{j["submitted"]:%Y-%m-%d %H:%M}</td><td>{esc(j["user"])}</td>'
                     f'<td class="n">{j["samples"]:,}</td>'
                     f'<td>{"output" if j["completed"] else "no output"}</td></tr>')
        p.append('</tbody></table></details></div>')

    p.append(f'<div id="tip"></div><script>{TIP_JS}</script></main></body></html>')
    return "\n".join(p)


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #

def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", default=DEFAULT_WORKSPACE,
                    help=f"Cloudgene workspace dir (default: {DEFAULT_WORKSPACE})")
    ap.add_argument("--period", default="1m",
                    help="Look-back period ending at --until: Nd, Nw, Nm, Ny "
                         "(default: 1m). Ignored if --since is given.")
    ap.add_argument("--since", type=parse_date, help="Start date YYYY-MM-DD (inclusive)")
    ap.add_argument("--until", type=parse_date,
                    help="End date YYYY-MM-DD (exclusive; default: now)")
    ap.add_argument("--include-dev", action="store_true",
                    help="Include developer accounts in the report")
    ap.add_argument("--dev-users", default=DEFAULT_DEV_USERS,
                    help=f"Comma-separated user-name prefixes treated as developers "
                         f"(default: {DEFAULT_DEV_USERS})")
    ap.add_argument("-o", "--output", default="job_report.html",
                    help="HTML report path (default: ./job_report.html)")
    ap.add_argument("--csv", help="Also write per-job rows to this CSV file")
    ap.add_argument("-q", "--quiet", action="store_true",
                    help="Don't print the text summary to stdout")
    args = ap.parse_args(argv)

    until = args.until or datetime.now()
    since = args.since or parse_period(args.period, until)
    if since >= until:
        ap.error("start of period must be before end")

    dev_prefixes = [p.strip().lower() for p in args.dev_users.split(",") if p.strip()]
    jobs = collect_jobs(args.workspace, since, until)
    excluded = set()
    if not args.include_dev:
        excluded = {j["user"] for j in jobs if is_dev(j["user"], dev_prefixes)}
        jobs = [j for j in jobs if j["user"] not in excluded]
    per_user = summarise(jobs)

    out_dir = os.path.dirname(os.path.abspath(args.output))
    os.makedirs(out_dir, exist_ok=True)
    with open(args.output, "w") as fh:
        fh.write(render_html(jobs, per_user, since, until, args.include_dev,
                             dev_prefixes, excluded, args.workspace))

    if args.csv:
        with open(args.csv, "w", newline="") as fh:
            w = csv.writer(fh)
            w.writerow(["job", "submitted", "user", "samples", "has_output"])
            for j in jobs:
                w.writerow([j["job"], j["submitted"].isoformat(), j["user"],
                            j["samples"], int(j["completed"])])

    if not args.quiet:
        print(f"Period: {since:%Y-%m-%d %H:%M} -> {until:%Y-%m-%d %H:%M}"
              f"{'' if args.include_dev else '  (dev users excluded)'}")
        print(f"{'user':40} {'jobs':>6} {'output':>7} {'samples':>8}")
        for user, u in sorted(per_user.items(), key=lambda kv: -kv[1]["jobs"]):
            print(f"{user:40} {u['jobs']:>6} {u['completed']:>7} {u['samples']:>8}")
        print(f"{'TOTAL':40} {sum(u['jobs'] for u in per_user.values()):>6} "
              f"{sum(u['completed'] for u in per_user.values()):>7} "
              f"{sum(u['samples'] for u in per_user.values()):>8}")
        print(f"Report written to {os.path.abspath(args.output)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
