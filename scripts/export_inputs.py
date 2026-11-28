"""
Bloomberg Excel export  ->  clean CSV inputs (Python/input/).

The workbook "Data Dashboard.xlsx" has five data sheets. Each sheet has the same layout:
    row 1   "Underlying" + a plain-English description of every series
    row 2   "date"       + the Bloomberg ticker (and field, e.g. "GT10 Govt | YLD_YTM_MID")
    row 3+  one row per observation date

Every CSV keeps exactly that layout (description row, ticker row, data), so a reader can
check any number against the workbook line by line. Reading it in pandas:
    pd.read_csv(path, header=1, parse_dates=["date"])          # data, tickers as columns
    pd.read_csv(path, nrows=1, header=None)                      # description row

Cleaning rules (deliberately minimal):
  * dates written as ISO YYYY-MM-DD; rows without a date are dropped (blank rows at the
    bottom of the Macro sheet);
  * numbers written at full precision, exactly as stored in Excel; empty cells stay empty;
  * no interpolation, no fill, no rounding, no reordering of series;
  * the side table on the Cross-Assets sheet (GS hyperscaler capex projections, annual)
    is not a time series of the weekly grid: it is exported to its own CSV.

input/series_dictionary.csv (hand-maintained: readable name, family, unit, frequency, GICS sector,
status, note) is merged with the measured coverage into series_catalog.csv. The same dictionary
writes row 1 of the workbook (scripts/update_excel_labels.py) and drives the dashboard.

Usage:
    python scripts/export_inputs.py                       # default ../Data Dashboard.xlsx
    python scripts/export_inputs.py "path/to/export.xlsx"
"""

from __future__ import annotations

import calendar
import csv
import datetime as dt
import sys
from pathlib import Path

import openpyxl

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_XLSX = ROOT.parent / "Data Dashboard.xlsx"
OUT = ROOT / "input"

SHEETS = {                      # Excel sheet -> CSV file
    "Taux": "rates.csv",
    "Credit": "credit.csv",
    "Macro": "macro.csv",
    "Cross-Assets": "cross_assets.csv",
    "Synthetic CDS": "synthetic_cds.csv",
}
CAPEX_TITLE = "Hyperscalers capex projections (GS), USD trillions"

DICTIONARY = OUT / "series_dictionary.csv"   # name, family, unit, frequency, sector, status, note


def _dictionary() -> dict:
    with open(DICTIONARY, newline="", encoding="utf-8") as f:
        return {(r["sheet"], r["ticker"]): r for r in csv.DictReader(f)}


def _fmt(v) -> str:
    if v is None or v == "":
        return ""
    if isinstance(v, dt.datetime):
        return v.strftime("%Y-%m-%d")
    if isinstance(v, float):
        return repr(v)          # shortest exact representation, no rounding
    return str(v)


def _is_month_end(d: dt.datetime) -> bool:
    return d.day == calendar.monthrange(d.year, d.month)[1]


def _frequency(dates: list[dt.datetime]) -> str:
    me = sum(_is_month_end(d) for d in dates)
    if me == len(dates):
        return "Monthly (month-end)"
    return "Weekly (Friday) + month-end" if me else "Weekly (Friday)"


def export_sheet(ws, csv_name: str, catalog: list[dict], dictionary: dict) -> None:
    rows = list(ws.iter_rows(values_only=True))
    desc, tick = list(rows[0]), list(rows[1])
    # Keep only the series columns (a ticker in row 2); the Cross-Assets side table is handled apart.
    cols = [0] + [j for j in range(1, len(tick)) if tick[j] not in (None, "")
                  and not (ws.title == "Cross-Assets" and j >= _capex_col(rows))]
    data = [r for r in rows[2:] if isinstance(r[0], dt.datetime)]

    with open(OUT / csv_name, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([_fmt(desc[j]) for j in cols])
        w.writerow([_fmt(tick[j]) for j in cols])
        for r in data:
            w.writerow([_fmt(r[j]) if j < len(r) else "" for j in cols])

    dates = [r[0] for r in data]
    for j in cols[1:]:
        valid = [(r[0], r[j]) for r in data if j < len(r) and isinstance(r[j], (int, float))]
        meta = dictionary.get((ws.title, tick[j]), {})
        catalog.append({
            "csv_file": csv_name,
            "excel_sheet": ws.title,
            "column": j + 1,
            "bloomberg_ticker": tick[j],
            "name": meta.get("name", ""),
            "family": meta.get("family", ""),
            "unit": meta.get("unit", ""),
            "sector": meta.get("sector", ""),
            "status": meta.get("status", "not in dictionary"),
            "description_row1": desc[j] or "",
            "frequency": meta.get("frequency") or _frequency(dates),
            "first_date": valid[0][0].strftime("%Y-%m-%d") if valid else "",
            "last_date": valid[-1][0].strftime("%Y-%m-%d") if valid else "",
            "observations": len(valid),
            "missing_in_range": sum(1 for r in data if valid and valid[0][0] <= r[0] <= valid[-1][0]
                                    and not (j < len(r) and isinstance(r[j], (int, float)))),
            "last_value": valid[-1][1] if valid else "",
            "note": meta.get("note", ""),
        })
    print(f"{ws.title:<14} -> {csv_name:<18} {len(data)} rows x {len(cols) - 1} series "
          f"({dates[0]:%Y-%m-%d} to {dates[-1]:%Y-%m-%d}, {_frequency(dates)})")


def _capex_col(rows) -> int:
    """0-based column of the GS capex side table on the Cross-Assets sheet (or a large number)."""
    for j, v in enumerate(rows[0]):
        if v == CAPEX_TITLE:
            return j
    return 10 ** 6


def export_capex(ws) -> None:
    rows = list(ws.iter_rows(values_only=True))
    j0 = _capex_col(rows)
    if j0 >= 10 ** 6:
        return
    header = [v for v in rows[1][j0:j0 + 5]]
    body = [r[j0:j0 + 5] for r in rows[2:] if isinstance(r[j0], (int, float))]
    source = next((r[j0] for r in rows[2:] if isinstance(r[j0], str)), "")
    with open(OUT / "hyperscaler_capex_gs.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow([CAPEX_TITLE] + [""] * 4)
        w.writerow(header)
        for r in body:
            w.writerow([_fmt(v) for v in r])
    print(f"{'Cross-Assets':<14} -> hyperscaler_capex_gs.csv  {len(body)} years ({source})")


def main(xlsx: Path) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    wb = openpyxl.load_workbook(xlsx, data_only=True, read_only=True)
    catalog: list[dict] = []
    dictionary = _dictionary()
    for sheet, csv_name in SHEETS.items():
        export_sheet(wb[sheet], csv_name, catalog, dictionary)
    export_capex(wb["Cross-Assets"])
    with open(OUT / "series_catalog.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(catalog[0]))
        w.writeheader()
        w.writerows(catalog)
    print(f"series_catalog.csv: {len(catalog)} series, "
          f"{sum(c['status'] == 'to confirm' for c in catalog)} to confirm, "
          f"{sum(c['status'] == 'not in dictionary' for c in catalog)} missing from the dictionary")


if __name__ == "__main__":
    main(Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_XLSX)
