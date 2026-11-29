"""
Generates Methodology.xlsx from the code (catalog, analytics parameters, input coverage),
so the documentation always matches what the dashboard does.

    python scripts/build_methodology.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from fi_dashboard import analytics as an  # noqa: E402
from fi_dashboard.catalog import CATALOG  # noqa: E402
from fi_dashboard.tab_summary import NOT_AVAILABLE  # noqa: E402

OUT = ROOT / "Methodology.xlsx"
BROWN, BEIGE, LINE = "4A2E1B", "F6F1E7", "E3D8C6"
F_TITLE = Font(name="Arial", size=14, bold=True, color=BROWN)
F_HEAD = Font(name="Arial", size=10, bold=True, color="FFFFFF")
F_BODY = Font(name="Arial", size=10)
WRAP = Alignment(wrap_text=True, vertical="top")


def sheet(wb, name, title, headers, rows, widths):
    ws = wb.create_sheet(name)
    ws["A1"], ws["A1"].font = title, F_TITLE
    for j, h in enumerate(headers, 1):
        c = ws.cell(row=3, column=j, value=h)
        c.font, c.fill, c.alignment = F_HEAD, PatternFill("solid", fgColor=BROWN), WRAP
    for i, r in enumerate(rows, 4):
        for j, v in enumerate(r, 1):
            c = ws.cell(row=i, column=j, value=v)
            c.font, c.alignment = F_BODY, WRAP
            c.border = Border(bottom=Side(style="thin", color=LINE))
            if i % 2:
                c.fill = PatternFill("solid", fgColor=BEIGE)
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes, ws.sheet_view.showGridLines = "A4", False


FMT = {"pct": "4.95%", "bp": "386 bp", "num2": "6,910.39", "num4": "1.0968", "num1": "54.9", "k": "165k",
       "yrs": "6.42 yrs", "ratio": "5.92x"}
CHG = {"bp_from_pct": "bp = (new - old) x 100", "bp": "bp = new - old", "pct": "% = new / old - 1",
       "pts": "points = new - old", "pp": "percentage points = new - old", "k": "thousands = new - old",
       "abs": "new - old"}
COLOUR = {1: "red if up", -1: "red if down", 0: "neutral (blue)"}


def main() -> None:
    wb = Workbook()
    wb.remove(wb.active)
    cov = pd.read_csv(ROOT / "input" / "series_catalog.csv").set_index("bloomberg_ticker")

    sheet(wb, "Overview", "US Fixed Income Monitor - methodology", ["Item", "Description"], [
        ["Purpose", "Dashboard for a US fixed-income portfolio manager preparing a macro and positioning review: "
                    "rates, Fed pricing, credit, macro and cross-asset drivers."],
        ["Data", "Bloomberg data copied into 'Data Dashboard.xlsx' (5 sheets), exported to input/*.csv with the same "
                 "layout: row 1 = description, row 2 = ticker | field, data from row 3."],
        ["Series dictionary", "input/series_dictionary.csv: readable name, family, unit, frequency, GICS sector, "
                              "status (confirmed / to confirm) and note for every ticker. It writes row 1 of the "
                              "workbook and drives every label, unit and warning on screen."],
        ["Header", "Start date and end date (year, then month, then Friday close). Every chart window runs from "
                   "the start to the end date; tiles show the level on the end date and the change since the start "
                   "date; the start date is the base-100 date and the comparison curve."],
        ["Tab 1 - Summary", "Key levels; US macro snapshot; market-moves heatmap (1W, 1M, 3M, YTD, 1Y back from the "
                            "end date) with 3-year percentile; data dictionary."],
        ["Tab 2 - Macro", "Labour market (payrolls, unemployment, initial and continuing claims, 2x2), activity "
                          "surveys, wages vs CPI, GDP."],
        ["Tab 3 - Rates", "Curve & Fed (H.15 curve and change bars, key yields incl. TIPS and other countries, "
                          "slopes incl. 2s5s and TIPS slopes, Fed upper bound and SOFR, SOFR OIS by tenor); "
                          "Inflation (one chart: breakevens, inflation swaps, CPI/PCE, TIPS, nominal yields, energy "
                          "in its own USD panel); Carry & duration (UST buckets)."],
        ["Tab 4 - Credit", "Spreads (CDX IG and HY with period averages, HY vs IG changes, HY/IG ratio, index spread "
                           "to UST 10Y); Performance (selectable total-return indices, base 100 and period return "
                           "bars); AI capex (Goldman Sachs projections)."],
        ["Comparability rule", "Only series of the same nature and unit share an axis (enforced in code). Otherwise "
                               "separate panels, or rebasing to 100 on the same date."],
        ["How to run", "pip install -r requirements.txt ; streamlit run app.py"],
        ["How to update", "Replace 'Data Dashboard.xlsx', then: python scripts/update_excel_labels.py (row 1 from the "
                          "dictionary) ; python scripts/export_inputs.py (CSVs) ; python scripts/build_methodology.py."],
    ], [24, 130])

    sheet(wb, "Pipeline", "Step-by-step pipeline", ["Step", "File", "What it does"], [
        [1, "input/series_dictionary.csv", "Hand-maintained dictionary: name, family, unit, frequency, sector, status, note."],
        [2, "scripts/update_excel_labels.py", "Writes row 1 of the workbook from the dictionary (row-1 cells only, "
                                              "edited in the XML; data untouched; timestamped backup in ../old)."],
        [3, "scripts/export_inputs.py", "Exports the 5 sheets to input/*.csv (same layout), the GS capex side table "
                                        "to its own CSV, and series_catalog.csv (dictionary + measured coverage)."],
        [4, "fi_dashboard/catalog.py", "Short keys, display formats, change units, colour rules, derived formulas."],
        [5, "fi_dashboard/data.py", "Loads the CSVs, computes derived metrics, builds the weekly / month-end grids."],
        [6, "fi_dashboard/analytics.py", "Changes over horizons, volatility scaling, percentiles, rebasing, "
                                         "drawdown, rolling beta / correlation, curve-move labels."],
        [7, "fi_dashboard/charts.py", "Chart helpers that refuse to mix units on one axis; source and warning notes."],
        [8, "fi_dashboard/tab_*.py, components.py, theme.py, app.py", "Screens, tiles, heatmap, header controls."],
    ], [7, 40, 110])

    rows = []
    for s in CATALOG.values():
        c = cov.loc[s.ticker] if s.ticker in cov.index else None
        rows.append([s.key, s.label, s.source, s.name, s.family, s.unit, "Monthly" if s.freq == "M" else
                     "Weekly + month-end", FMT[s.level_fmt], CHG[s.change], COLOUR[s.sign], s.status,
                     None if c is None else c["first_date"], None if c is None else c["last_date"], s.note])
    sheet(wb, "Series", "Every series used by the dashboard",
          ["Key", "Label", "Ticker | field or formula", "Name", "Family", "Unit", "Frequency", "Level format",
           "Change unit", "Colour", "Status", "First date", "Last date", "Note"], rows,
          [13, 24, 34, 40, 22, 14, 18, 12, 26, 14, 12, 12, 12, 50])

    sheet(wb, "Calculations", "Calculation rules", ["Rule", "Definition"], [
        ["Observation grid", "Friday closes; a Friday identical to the previous one on every series (exchange holiday) "
                             "is removed so it is not counted as a zero change."],
        ["Start / end dates", "Chosen in the header. Start = comparison curve, base-100 date, first observation of every "
                              "chart and base of tile changes. End = last observation used; heatmap horizons are "
                              "measured back from it."],
        ["Changes", f"Base = last valid observation on or before the horizon target, within a tolerance "
                    f"({an.TOLERANCE_DAYS}); otherwise N/A. Units: yields bp, spreads bp, prices %, vol points, "
                    "macro pp, payrolls/claims thousands."],
        ["Move score", f"change / (daily vol x sqrt(business days)); daily vol = std of observation-to-observation "
                       f"changes over the past year / sqrt(median business days between observations); needs at "
                       f"least {an.MIN_CHANGES_FOR_VOL} changes. Heatmap colour saturates at {an.SCORE_CAP} sd."],
        ["3Y percentile", "Share of the weekly observations of the past 3 years (end date included) at or below the "
                          "level on the end date; N/A with fewer than 20 observations."],
        ["Rebase", "100 x level / level on the reference date; all series of a chart rebased on the same date."],
        ["Curve-move label", f"From the 2Y and 10Y changes: parallel if |slope change| < {an.SLOPE_THRESHOLD_BP:.0f} bp; "
                             "twist if the legs move in opposite directions; otherwise bull/bear steepening/flattening."],
        ["10Y decomposition", "Change in nominal (H.15) vs change in real (GTII10) and breakeven (USGGBE10); the "
                              "residual reflects different instruments (constant maturity vs TIPS generic)."],
        ["Synthetic relative performance", "100 x credit TR index / Treasury TR index of similar duration (IG vs "
                                           "LUATTRUU, HY vs LT02TRUU 3-5Y). Not an excess return."],
        ["Spread to UST 10Y", "Index yield to worst minus the H.15 10Y, in bp. Treasuries are not callable, so their "
                              "yield to maturity equals their yield to worst. Not an OAS: maturities not matched."],
        ["Beta / correlation", "OLS / Pearson on observation-to-observation changes; rolling versions over 26 observations."],
        ["Return vs volatility", "Total return over the window and annualised std of returns between observations."],
    ], [26, 130])

    pending = [[s.label, s.source, s.note] for s in CATALOG.values() if s.status == "to confirm" and s.ticker]
    sheet(wb, "To_confirm", "Series to confirm on Bloomberg (shown with a warning on screen)",
          ["Series", "Ticker | field", "Why"], pending, [28, 40, 110])
    sheet(wb, "Not_available", "Comparisons not possible with the current export", ["Item"],
          [[t] for t in NOT_AVAILABLE], [140])
    wb.save(OUT)
    print(f"Methodology -> {OUT}")


if __name__ == "__main__":
    main()
