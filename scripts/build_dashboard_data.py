#!/usr/bin/env python3
"""Convert a "Daily Maintenance Report" Excel export into dashboard/data.js.

Usage:
    python3 scripts/build_dashboard_data.py path/to/DAILY_MAINTENANCE_REPORT.xlsx

Reads the "DAILY ENTRIES" (work order log) and "QLC REGISTER" (fleet list)
sheets and writes dashboard/data.js as `window.DASHBOARD_DATA = {...}`.

dashboard/data.js is gitignored on purpose: it can contain real names and
operational data, so it stays on your machine and is never committed. The
dashboard falls back to dashboard/data.sample.js (safe, synthetic data) when
data.js hasn't been generated yet.
"""
import datetime as dt
import json
import sys
from pathlib import Path

try:
    import openpyxl
except ImportError:
    sys.exit("Missing dependency: pip install openpyxl")

REPO_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = REPO_ROOT / "dashboard" / "data.js"

ENTRIES_HEADER_MARKERS = {"PLANT TYPE", "REPAIRS STATUS", "PLANT NO."}
FLEET_HEADER_MARKERS = {"DESC", "UNIT NO", "STATUS"}

ENTRIES_FIELD_MAP = {
    "T": "date",
    "PLANNER": "planner",
    "WORK ORDER NO.2": "workOrderNo",
    "REPORTED BY": "reportedBy",
    "TIME  DOWN": "timeDown",
    "BD DATE & TIME": "breakdownDateTime",
    "OWNERSHIP": "ownership",
    "PLANT NO.": "plantNo",
    "PLANT TYPE": "plantType",
    "SERIAL. NO": "serialNo",
    "HM/KM": "hmKm",
    "MAINTENANCE TYPE": "maintenanceType",
    "FUNCTION GROUP": "functionGroup",
    "BRIEF DESC. OF PROBLEM": "problem",
    "REPAIRS STATUS": "repairsStatus",
    "PARTS REQUESTED": "partsRequested",
    "PARTS ORDER STATUS": "partsOrderStatus",
    "DATE COMPLETED": "dateCompleted",
    "TIME COMPLETED": "timeCompleted",
    "DATE & TIME COMPLETED": "dateTimeCompleted",
    "TOTAL DOWN TIME (HRS)": "downtimeHrs",
    "TOTAL DOWN TIME (DD/Hs/Mm/Ss)": "downtimeDisplay",
    "WARRANTY": "warranty",
    "PARTS REQUISITION NO.": "partsRequisitionNo",
    "JOB DONE BY": "jobDoneBy",
    "SUPERVISOR": "supervisor",
    "TECHNICIANS": "technicians",
    "TOTAL WORKED HOURS": "workedHours",
    "PLANT STATUS": "plantStatus",
    "REMARKS": "remarks",
}

FLEET_FIELD_MAP = {
    "DESC": "desc",
    "UNIT NO": "unitNo",
    "MODEL": "model",
    "MAKE/TYPE": "make",
    "LOCATION": "location",
    "END USER": "endUser",
    "REGISTRATION NO": "registrationNo",
    "SERIAL NO": "serialNo",
    "STATUS": "status",
}


def find_sheet(wb, name_fragment):
    for name in wb.sheetnames:
        if name_fragment.upper() in name.upper():
            return wb[name]
    return None


def find_header_row(ws, markers, max_scan_rows=15):
    for r in range(1, max_scan_rows + 1):
        values = {
            str(ws.cell(row=r, column=c).value).strip().upper()
            for c in range(1, ws.max_column + 1)
            if ws.cell(row=r, column=c).value is not None
        }
        if markers.issubset(values):
            return r
    raise ValueError(f"Could not locate a header row containing {markers}")


def cell_json(value):
    if isinstance(value, (dt.datetime, dt.date)):
        return value.isoformat()
    if isinstance(value, str):
        stripped = value.strip()
        return stripped
    return value


def read_sheet(ws, header_row, field_map):
    headers = {}
    for c in range(1, ws.max_column + 1):
        raw = ws.cell(row=header_row, column=c).value
        if raw is None:
            continue
        key = str(raw).strip()
        if key in field_map:
            headers[c] = field_map[key]

    records = []
    for r in range(header_row + 1, ws.max_row + 1):
        first_col = min(headers) if headers else 1
        anchor = ws.cell(row=r, column=first_col).value
        if anchor is None or str(anchor).strip() == "":
            continue
        record = {}
        for c, field in headers.items():
            record[field] = cell_json(ws.cell(row=r, column=c).value)
        records.append(record)
    return records


def build(xlsx_path: Path):
    wb = openpyxl.load_workbook(xlsx_path, data_only=True)

    entries_ws = find_sheet(wb, "DAILY ENTRIES")
    fleet_ws = find_sheet(wb, "QLC REGISTER") or find_sheet(wb, "REGISTER")

    if entries_ws is None:
        sys.exit('No sheet matching "DAILY ENTRIES" found in workbook.')

    entries_header_row = find_header_row(entries_ws, ENTRIES_HEADER_MARKERS)
    work_orders = read_sheet(entries_ws, entries_header_row, ENTRIES_FIELD_MAP)

    fleet = []
    if fleet_ws is not None:
        fleet_header_row = find_header_row(fleet_ws, FLEET_HEADER_MARKERS)
        fleet = read_sheet(fleet_ws, fleet_header_row, FLEET_FIELD_MAP)

    return {
        "meta": {
            "sourceFile": xlsx_path.name,
            "generatedAt": dt.datetime.now().isoformat(timespec="seconds"),
            "workOrderCount": len(work_orders),
            "fleetCount": len(fleet),
        },
        "workOrders": work_orders,
        "fleet": fleet,
    }


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    xlsx_path = Path(sys.argv[1]).expanduser().resolve()
    if not xlsx_path.exists():
        sys.exit(f"File not found: {xlsx_path}")

    data = build(xlsx_path)

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_PATH.open("w") as f:
        f.write("// Generated by scripts/build_dashboard_data.py — do not edit by hand.\n")
        f.write("// This file is gitignored: it can contain real operational data.\n")
        f.write("window.DASHBOARD_DATA = ")
        json.dump(data, f, indent=2, default=str)
        f.write(";\n")

    print(
        f"Wrote {OUTPUT_PATH.relative_to(REPO_ROOT)} "
        f"({len(data['workOrders'])} work orders, {len(data['fleet'])} fleet units)"
    )


if __name__ == "__main__":
    main()
