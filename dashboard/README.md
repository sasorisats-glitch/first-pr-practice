# Fleet Maintenance Dashboard

A static, offline dashboard that replaces the "Daily Maintenance Report" Excel
workbook for day-to-day viewing: fleet status, KPIs, downtime trends, and a
searchable maintenance log / work-in-progress list.

It's plain HTML/CSS/JS with no build step and no external dependencies —
open `index.html` in a browser and it works.

## Using it with your own data

Your real maintenance data (technician names, work orders, equipment
serials, etc.) should **never** be committed to this repo. The dashboard is
designed so that never has to happen:

1. Export your workbook from Excel (or point directly at your existing
   `.xlsx` file).
2. Generate the data file the dashboard reads:

   ```bash
   pip install openpyxl   # one-time
   python3 scripts/build_dashboard_data.py /path/to/DAILY_MAINTENANCE_REPORT.xlsx
   ```

   This writes `dashboard/data.js`, which is listed in `.gitignore` and will
   never be staged by `git add`.
3. Open `dashboard/index.html` in a browser (double-click it, or serve the
   folder with `python3 -m http.server` from inside `dashboard/`).

Re-run step 2 any time you have a fresh export — it fully replaces
`data.js`.

Without a generated `data.js`, the dashboard falls back to
`data.sample.js`, a small synthetic dataset (fake names, fake units) that
ships in the repo so the UI can be previewed with no setup.

## Expected workbook layout

The build script looks for two sheets by (fuzzy) name:

- **`DAILY ENTRIES`** — one row per work order, with columns such as
  `PLANT NO.`, `PLANT TYPE`, `MAINTENANCE TYPE`, `FUNCTION GROUP`,
  `REPAIRS STATUS`, `TOTAL DOWN TIME (HRS)`, `SUPERVISOR`, `TECHNICIANS`,
  etc.
- **`QLC REGISTER`** (or any sheet with "REGISTER" in its name) — the fleet
  list, with columns `DESC`, `UNIT NO`, `MODEL`, `MAKE/TYPE`, `LOCATION`,
  `END USER`, `STATUS`, etc.

If your export uses the same column headers (even in a different sheet
order), the script will find them automatically. If a sheet or header can't
be found, it prints an error naming what it was looking for.

## What's on the dashboard

- **Overview** — fleet size, work-order volume, total/average downtime,
  open repairs, and completion rate as KPI tiles; monthly trend charts for
  work-order volume and downtime; breakdowns by plant type, maintenance
  type, top units by downtime, and technician job involvement.
- **Fleet Register** — every unit, searchable and filterable by status and
  location.
- **Maintenance Log** — every work order, searchable and filterable by
  plant type and repair status, paginated.
- **Work In Progress** — everything currently `Ongoing` or `Outstanding`,
  sorted by downtime so far (the equivalent of the workbook's "Work In
  Progress Report" tab).

Every chart has a "View as table" toggle for an accessible, screen-reader
friendly equivalent of the same data.
