# first-pr-practice

A tiny calculator module, used to practice the GitHub pull request workflow.

## Usage

```python
from calculator import add, subtract, multiply, divide

add(2, 3)       # 5
subtract(5, 3)  # 2
multiply(4, 3)  # 12
divide(6, 3)    # 2.0
```

## Tests

```bash
pytest
```

## Dashboard

`dashboard/` contains a static, offline dashboard that replaces a "Daily
Maintenance Report" Excel workbook with KPIs, charts, and searchable
fleet/maintenance tables. See [`dashboard/README.md`](dashboard/README.md)
for how to point it at your own data (kept local, never committed) and how
to open it.
