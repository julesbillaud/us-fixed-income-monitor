"""
Step 1 of the pipeline: Bloomberg Excel export  ->  clean CSV files.

Why this step exists
--------------------
The Excel workbook contains two copies of every block:
  * "Taux", "Crédit", "Macro", "Autres marchés"  -> live BQL array formulas
    (they only evaluate on a machine with a Bloomberg Terminal);
  * "... Value" sheets                            -> the same data pasted as values.

The dashboard must run anywhere (interview laptop, Streamlit Cloud) without a
Terminal, so we only read the "... Value" sheets and freeze them as CSV.

What the cleaning does (and deliberately does NOT do)
-----------------------------------------------------
  * Bloomberg error strings ("#N/A Invalid Security", "#N/A Field Not Applicable",
    ...) are converted to empty cells (NaN). They are logged in
    data_quality.csv so that every gap is traceable to its ticker.
  * Dates are parsed and sorted ascending.
  * NO interpolation, NO forward-fill, NO back-fill, NO proxy series.
    A missing value stays missing and is shown as "N/A" in the dashboard.
  * Column names are kept exactly as in the Bloomberg export
    (e.g. "GT10 Govt | YLD_YTM_MID") so every number on screen can be traced
    back to a ticker + field.

Usage
-----
    python scripts/build_data.py                      # default path ../Data Dashboard.xlsx
    python scripts/build_data.py "path/to/export.xlsx"
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_XLSX = ROOT.parent / "Data Dashboard.xlsx"
OUT_DIR = ROOT / "data" / "processed"

# Excel sheet (values copy)  ->  CSV file name
SHEETS = {
    "Taux Value": "rates.csv",
    "Crédit Value": "credit.csv",
    "Autres marchés Value": "markets.csv",
    "Macro Value": "macro.csv",
}


def _clean_market_sheet(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Time-series sheet: first column = observation date, other columns = series."""
    date_col = df.columns[0]
    df = df.rename(columns={date_col: "date"})
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    df = df.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)

    errors: dict[str, str] = {}
    for col in df.columns[1:]:
        raw = df[col]
        # Keep the first Bloomberg error message for the data-quality log.
        msgs = raw[raw.apply(lambda v: isinstance(v, str))]
        if not msgs.empty:
            errors[col] = str(msgs.iloc[0])
        df[col] = pd.to_numeric(raw, errors="coerce")
    return df, errors


def _clean_macro_sheet(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Macro sheet: one row per publication month. Columns after JOLTS are a BQL
    test block (CPI actual vs consensus) that is empty and is not exported."""
    keep = [c for c in df.columns if not str(c).startswith("Unnamed")]
    keep = keep[: keep.index("JOLTTOTL Index") + 1]
    df = df[keep].rename(columns={keep[0]: "date"})
    # The export mixes real dates and "08/31/2026" strings.
    df["date"] = pd.to_datetime(df["date"], errors="coerce", format="mixed")
    df = df.dropna(subset=["date"]).sort_values("date").reset_index(drop=True)
    errors: dict[str, str] = {}
    for col in df.columns[1:]:
        msgs = df[col][df[col].apply(lambda v: isinstance(v, str))]
        if not msgs.empty:
            errors[col] = str(msgs.iloc[0])
        df[col] = pd.to_numeric(df[col], errors="coerce")
    return df, errors


def main(xlsx_path: Path) -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    book = pd.read_excel(xlsx_path, sheet_name=list(SHEETS))
    quality_rows = []

    for sheet, csv_name in SHEETS.items():
        cleaner = _clean_macro_sheet if sheet == "Macro Value" else _clean_market_sheet
        df, errors = cleaner(book[sheet])
        df.to_csv(OUT_DIR / csv_name, index=False, date_format="%Y-%m-%d")

        for col in df.columns[1:]:
            n_ok = int(df[col].notna().sum())
            status = "OK" if n_ok == len(df) else ("EMPTY" if n_ok == 0 else "PARTIAL")
            quality_rows.append(
                {
                    "csv_file": csv_name,
                    "excel_sheet": sheet,
                    "bloomberg_column": col,
                    "observations": len(df),
                    "valid_values": n_ok,
                    "status": status,
                    "bloomberg_message": errors.get(col, ""),
                    "first_date": df["date"].min().date(),
                    "last_date": df["date"].max().date(),
                }
            )
        print(f"{sheet:<22} -> {csv_name:<12} {df.shape[0]} rows x {df.shape[1] - 1} series")

    pd.DataFrame(quality_rows).to_csv(OUT_DIR / "data_quality.csv", index=False)
    print(f"Data-quality log -> {OUT_DIR / 'data_quality.csv'}")


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else DEFAULT_XLSX
    main(path)
