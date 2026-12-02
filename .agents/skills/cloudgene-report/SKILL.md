---
name: "cloudgene-report"
description: "Generate a Cloudgene usage report (jobs and samples per user over a period): copy deployment/reporting/cloudgene_reporting.py to the Cloudgene server (`ssh cloudgene`), run it there, and copy the HTML report back."
metadata:
  author: "neoformit"
---

## Background

[deployment/reporting/cloudgene_reporting.py](../../../deployment/reporting/cloudgene_reporting.py)
reads Cloudgene job directories under `/mnt/data/cloudgene/workspace/job-*`
and writes a self-contained HTML report of jobs and samples per user. It only
uses the Python standard library, so it runs with the server's
`/usr/bin/python3`.

| What                | Where                                              |
|---------------------|----------------------------------------------------|
| Server              | `ssh cloudgene`                                    |
| Script (remote)     | `/mnt/data/reporting/cloudgene_reporting.py`       |
| Reports (remote)    | `/mnt/data/reporting/reports/`                     |
| Reports (local)     | `deployment/reporting/reports/`                    |

Before starting, test the connection with
`ssh -o BatchMode=yes -o ConnectTimeout=10 cloudgene true`. If it fails, tell
the user they need an SSH config entry for `cloudgene` to use this skill, and
stop.

## Arguments

Pass any arguments the user gives straight through to the script. Supported
options (see `python3 deployment/reporting/cloudgene_reporting.py --help`):

- `--period Nd|Nw|Nm|Ny` — look-back period (default `1m`)
- `--since YYYY-MM-DD` / `--until YYYY-MM-DD` — explicit date range
- `--include-dev` — include developer accounts (excluded by default)
- `--dev-users a,b,c` — override developer user-name prefixes
- `--csv` — also produce a per-job CSV (handled by this skill, see below)

If the user gives no arguments, use the script defaults (last month, dev users
excluded). Translate natural-language requests, e.g. "last quarter" →
`--period 3m`, "since July" → `--since <year>-07-01`.

Do not pass `-o`/`--output` or a `--csv` path from the user; the skill sets
these itself.

## Steps

1. **Name the report.** Build a name from the current timestamp so runs don't
   overwrite each other:

   ```
   NAME=cloudgene-report-$(date +%Y%m%d-%H%M%S)
   ```

2. **Copy the script to the server** (overwrites the previous copy, so the
   server always runs the local version):

   ```
   scp deployment/reporting/cloudgene_reporting.py \
     cloudgene:/mnt/data/reporting/cloudgene_reporting.py
   ```

3. **Run it over SSH**, writing into the remote reports directory:

   ```
   ssh cloudgene \
     "mkdir -p /mnt/data/reporting/reports \
     && /usr/bin/python3 /mnt/data/reporting/cloudgene_reporting.py \
       -o /mnt/data/reporting/reports/$NAME.html \
       <ARGS>"
   ```

   If the user asked for a CSV, add
   `--csv /mnt/data/reporting/reports/$NAME.csv`. Quote any argument values
   that contain spaces. The script prints a per-user text summary to stdout;
   keep it for step 5. If the script fails, show the error and stop.

4. **Copy the report back:**

   ```
   mkdir -p deployment/reporting/reports
   scp cloudgene:/mnt/data/reporting/reports/$NAME.html \
     deployment/reporting/reports/
   ```

   Also copy `$NAME.csv` if one was generated.

5. **Report to the user:** the period covered, the text summary table printed
   by the script, and a clickable link to the local HTML file(s). Do not
   commit the reports to git.

## Rules

- On the server, only write to `/mnt/data/reporting/`. Never modify, move or
  delete anything under `/mnt/data/cloudgene/`.
- Don't delete old reports on the server or locally unless the user asks.
