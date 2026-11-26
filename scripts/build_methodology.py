"""
Generates Methodology.xlsx from the code itself (series catalog, analytics
parameters, data-quality log), so the documentation always matches the code.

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
from fi_dashboard import charts as ch  # noqa: E402
from fi_dashboard.catalog import (CATALOG, CORR_UNIVERSE, CREDIT_SECTORS, CREDIT_TILES_CARRY,  # noqa: E402
                                  CREDIT_TILES_SPREADS, CREDIT_UNIVERSE, CURVE_LEGS, CURVES, GLOBAL_10Y,
                                  HEATMAP_ROWS, IG_EXCESS_RETURNS, MULTI_PERF, MULTI_TILES, SECTOR_PE, SLOPES,
                                  SUMMARY_TILES)

OUT = ROOT / "Methodology.xlsx"
BROWN, BEIGE, LINE = "4A2E1B", "F6F1E7", "E3D8C6"
F_TITLE = Font(name="Arial", size=14, bold=True, color=BROWN)
F_HEAD = Font(name="Arial", size=10, bold=True, color="FFFFFF")
F_BODY = Font(name="Arial", size=10)
FILL_HEAD = PatternFill("solid", fgColor=BROWN)
FILL_ALT = PatternFill("solid", fgColor=BEIGE)
BORDER = Border(bottom=Side(style="thin", color=LINE))
WRAP = Alignment(wrap_text=True, vertical="top")


def sheet(wb: Workbook, name: str, title: str, headers: list[str], rows: list[list], widths: list[int]):
    ws = wb.create_sheet(name)
    ws["A1"] = title
    ws["A1"].font = F_TITLE
    for j, h in enumerate(headers, 1):
        c = ws.cell(row=3, column=j, value=h)
        c.font, c.fill, c.alignment = F_HEAD, FILL_HEAD, WRAP
    for i, r in enumerate(rows, 4):
        for j, v in enumerate(r, 1):
            c = ws.cell(row=i, column=j, value=v)
            c.font, c.alignment, c.border = F_BODY, WRAP, BORDER
            if i % 2 == 1:
                c.fill = FILL_ALT
    for j, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.freeze_panes = "A4"
    ws.sheet_view.showGridLines = False
    return ws


FMT = {"pct": "4.95% (2 decimals)", "bp": "386 bp (no decimal)", "num2": "6,910.39 (2 decimals)",
       "num4": "1.0968 (4 decimals)", "ratio": "5.92x (2 decimals)", "yrs": "6.42 yrs (2 decimals)"}
CHG = {"bp_from_pct": "bp: (new - old) x 100", "bp": "bp: new - old", "pct": "%: new / old - 1",
       "pts": "points: new - old", "abs": "absolute: new - old (x or yrs)"}
COLOUR = {1: "Red if up, green if down", -1: "Red if down, green if up", 0: "Neutral (blue), no PnL sign"}

FIXES = {
    "LUACTRUU Index | OAS_SPREAD_MID": "Index OAS is not exposed under OAS_SPREAD_MID. Search FLDS on the index for the OAS field (Bloomberg index field family INDEX_OAS_*), then re-export.",
    "LF98TRUU Index | OAS_SPREAD_MID": "Same as IG: use the index OAS field found via FLDS.",
    "LUACTRUU Index | DURATION_MID": "Field not applicable to indices; use the index modified-duration field found via FLDS.",
    "LF98TRUU Index | DURATION_MID": "Field not applicable to indices; use the index modified-duration field found via FLDS.",
    "LUACTRUU Index | CONVEXITY_MID": "Field not applicable to indices; use the index convexity field found via FLDS.",
    "LF98TRUU Index | CONVEXITY_MID": "Field not applicable to indices; use the index convexity field found via FLDS.",
    "CDX NA IG Index": "Invalid ticker. CDX IG is already covered by IBOXUMAE Curncy; a generic alternative is CDX IG CDSI GEN 5Y Corp.",
    "CDX.NA.IG.S43 5Y": "Invalid ticker. Use IBOXUMAE Curncy or the generic CDX IG CDSI GEN 5Y Corp.",
    "CDXHY5 Index": "Invalid ticker. CDX HY is already covered by IBOXHYSE Curncy.",
    "CDXIG5 Index": "Invalid ticker. CDX IG is already covered by IBOXUMAE Curncy.",
    "US Country | implied_overnight_rate": "Invalid security in BQL. Implied policy path is available on the Terminal via WIRP; not used by the dashboard.",
    "CT2 Govt": "Price field empty; the dashboard uses yields (GT2 Govt | YLD_YTM_MID), not prices.",
    "CT5 Govt": "Price field empty; the dashboard uses yields (GT5 Govt | YLD_YTM_MID), not prices.",
}


def main() -> None:
    wb = Workbook()
    wb.remove(wb.active)
    dq = pd.read_csv(ROOT / "data" / "processed" / "data_quality.csv")
    first, last = dq["first_date"].min(), dq["last_date"].max()

    sheet(wb, "Overview", "US Fixed Income Monitor - methodology", ["Item", "Description"], [
        ["Purpose", "Weekly review dashboard for a US fixed-income portfolio manager: rates, Fed pricing, credit and cross-asset context."],
        ["Data source", "Bloomberg, exported with BQL into 'Data Dashboard.xlsx'. Only the '... Value' sheets (pasted values) are read, so the dashboard runs without a Terminal."],
        ["Frequency", f"Weekly observations (Friday close) and month-end. Current sample: {first} to {last}."],
        ["Guiding principle 1", "Every number on screen is a Bloomberg ticker | field, shown next to it. A ticker is always preferred to a computation (e.g. breakevens are USGGBE05/USGGBE10, not nominal minus real)."],
        ["Guiding principle 2", "Derived metrics are limited to market-standard spreads between two tradable tickers (curve slopes, OIS vs SOFR). Each one is listed with its formula in 'Derived_Metrics'."],
        ["Guiding principle 3", "No interpolation, no forward-fill, no proxy series. Missing data is shown as N/A. Two sources of one curve (H.15 and on-the-run) are never mixed."],
        ["Tab 1 - Summary", "8 key levels (tiles) and a cross-asset change heatmap (1W, MTD, 6M, YTD) coloured by move size relative to volatility."],
        ["Tab 2 - Rates & Fed", "Policy-rate tiles; Treasury curve comparison (nominal / real / breakeven, up to 4 dates, change bars, bull/bear steepening label); Fed vs market pricing; curve slopes; free time-series comparison."],
        ["Tab 3 - Credit", "Spread tiles (cash OAS, CDX, HY/IG ratio) and carry tiles (yields, HY-IG gap, spread duration, breakeven widening); modular IG vs HY comparison; sector total returns over a chosen period; IG excess return by horizon; credit betas (scatter)."],
        ["Tab 4 - Multi-asset", "Cross-asset tiles; performance ranking over a chosen period; global 10Y yields; modular comparison across all series; stock-bond scatter; correlation matrix of changes; S&P 500 sector P/E."],
        ["Show tickers & methodology", "Header toggle. When on, every tile, heatmap row and chart shows its Bloomberg ticker | field (or formula) and the methodology in light grey, so the data can be checked on screen. Switch off for a clean presentation."],
        ["How to run", "pip install -r requirements.txt ; python scripts/build_data.py ; streamlit run app.py"],
        ["How to update", "Replace 'Data Dashboard.xlsx' with a new Bloomberg export keeping the same sheet and column names, then run python scripts/build_data.py and python scripts/build_methodology.py."],
    ], [24, 120])

    sheet(wb, "Pipeline", "Step-by-step pipeline", ["Step", "File", "What it does", "Why"], [
        [1, "scripts/build_data.py", "Reads the four '... Value' sheets, converts Bloomberg error strings to empty cells, parses and sorts dates, writes data/processed/*.csv and data_quality.csv.", "Freeze the data so the dashboard is reproducible and runs offline. Every gap is logged with the Bloomberg message."],
        [2, "fi_dashboard/catalog.py", "Defines every series: Bloomberg column, label, category, display format, change unit, colour rule, provisional volatility. Also the screen layouts.", "Single source of truth: the screen and this workbook are both generated from it."],
        [3, "fi_dashboard/data.py", "Joins the CSVs on date, maps Bloomberg columns to catalog keys, computes the derived spreads.", "All transformations happen in one visible place."],
        [4, "fi_dashboard/analytics.py", "Changes over horizons, move size relative to volatility, curve-move classification.", "Pure functions, independent of the display, easy to audit."],
        [5, "fi_dashboard/formatting.py", "Number formats and red / green / neutral colour rules.", "Identical conventions on every tile, table and chart."],
        [6, "fi_dashboard/charts.py", "Reusable chart blocks: compare over time, scatter, correlation matrix, performance bars, level-versus-date bars, source notes.", "Same rules (units, colours, sources, no estimation) on every tab."],
        [7, "fi_dashboard/components.py, tab_summary.py, tab_rates.py, tab_credit.py, tab_multi.py, theme.py", "Tiles, heatmap, tab layouts and visual identity.", "Presentation only: no data logic in these files."],
        [8, "app.py", "Streamlit entry point: header, as-of date selector, tabs, source footer.", "streamlit run app.py"],
        [9, "scripts/build_methodology.py", "Regenerates this workbook.", "Documentation always matches the code."],
    ], [7, 34, 70, 60])

    used = set(SUMMARY_TILES) | {k for v in HEATMAP_ROWS.values() for k in v} | set(SLOPES) | \
        {k for layer in CURVES.values() for _, _, k in layer} | {"fdtr_upper", "fdtr_lower", "effr", "sofr", "ois1m", "ois3m", "ois6m", "ois1y", "ffz6", "fed12m"} | \
        set(CREDIT_TILES_SPREADS + CREDIT_TILES_CARRY + CREDIT_SECTORS + IG_EXCESS_RETURNS + ["ig_tr_mtd"]) | \
        set(MULTI_TILES + MULTI_PERF + GLOBAL_10Y + SECTOR_PE + CORR_UNIVERSE)
    rows = []
    for s in CATALOG.values():
        rows.append([s.key, s.label, s.category, s.source if s.source != "derived" else "Derived (see Derived_Metrics)",
                     s.description, FMT[s.level_fmt], CHG[s.change], COLOUR[s.sign], s.sigma_daily,
                     "Yes" if s.key in used else "Comparison selectors only"])
    sheet(wb, "Series_Catalog", "Series catalog (one row per dashboard series)",
          ["Key", "Label", "Category", "Bloomberg ticker | field", "Description", "Level format", "Change unit",
           "Colour rule", "Provisional 1-day vol (change units)", "Shown on screen"], rows,
          [13, 24, 20, 34, 55, 20, 22, 26, 16, 18])

    sheet(wb, "Derived_Metrics", "Derived metrics: formula, inputs, rationale",
          ["Key", "Label", "Formula", "Preferred Bloomberg ticker (used if exported)", "Rationale and caveats"],
          [[s.key, s.label, s.formula, s.preferred_ticker or "-", s.description]
           for s in CATALOG.values() if s.source == "derived"], [13, 22, 34, 26, 90])

    calc = [
        ["Analysis period (From / As of)", "Two header selectors set the period used everywhere. As of = latest observation used. From = start of the analysis (default: last observation on or before As of minus one month). A fixed banner at the top always shows both dates and the number of observations. From drives: the second change line on every tile ('since From'), the first heatmap column, the window of every time chart, scatter and correlation, the default comparison curves and bars, and the 'Since start' period of the ranking charts. The fixed heatmap horizons (1W, MTD, 6M, YTD) stay anchored on As of. Weekly and month-end observations are merged on one date axis; nothing is resampled."],
        ["Change vs previous observation", "Last valid value strictly before the as-of date. Shown on the tiles ('vs 13 Nov'). With daily data this becomes the day-on-day change automatically."],
        ["1W", f"Base = last valid value on or before as-of - 7 days, accepted only if within {an.TOLERANCE_DAYS['1W']} days of that target."],
        ["MTD", f"Base = last valid value on or before the last calendar day of the previous month, within {an.TOLERANCE_DAYS['MTD']} days (i.e. the prior month-end close)."],
        ["6M", f"Base = last valid value on or before as-of - 6 calendar months, within {an.TOLERANCE_DAYS['6M']} days."],
        ["YTD", f"Base = last valid value on or before 31 December of the prior year, within {an.TOLERANCE_DAYS['YTD']} days."],
        ["No stale data", "If the as-of value is missing, every change is N/A (an older value is never carried forward). If no base observation exists in the tolerance window, the change is N/A (a later observation is never used as a proxy)."],
        ["Change units", "Yields/rates in %: (new - old) x 100 bp. Spreads/slopes in bp: new - old. Indices, FX, commodities: new / old - 1 in %. Vol indices: new - old in points."],
        ["Move score (heatmap colour)", f"score = change / (daily vol x sqrt(business days between base and as-of)). Colour saturates at |score| = {an.SCORE_CAP}. Square-root-of-time scaling assumes independent daily moves (standard first-order assumption)."],
        ["Daily vol", f"Realised: standard deviation of 1-day changes over the trailing year if at least {an.MIN_DAILY_OBS_1Y} daily obs, or of weekly changes / sqrt(5) if at least {an.MIN_WEEKLY_OBS_1Y} weekly obs. Otherwise the provisional calibration from Series_Catalog is used and the tooltip says so. It only drives colour intensity, never a displayed number."],
        ["Curve-move label", f"Front/back legs: " + "; ".join(f"{k}: {v[0]} / {v[1]}" for k, v in CURVE_LEGS.items()) + f". Slope change = back - front. |slope change| < {an.SLOPE_THRESHOLD_BP:.0f} bp: parallel shift (or 'little changed' if |average| < {an.LEVEL_THRESHOLD_BP:.0f} bp). Legs moving in opposite directions by at least {an.LEVEL_THRESHOLD_BP:.0f} bp each: twist. Otherwise bull (average down) or bear (average up), steepening (slope up) or flattening (slope down)."],
        ["Fed vs market chart", "Target range band = FDTRFTRL to FDTR. SOFR OIS term rates plotted at the end of their tenor: an OIS rate is the average expected SOFR over the tenor, so the line is a smoothed path, not a forward curve. FFZ6 implied = 100 - price, plotted mid-December 2026 (average EFFR over the contract month). EFFR-based and SOFR-based instruments are labelled separately."],
        ["Period changes (bars)", "'Since start' compares As of with the From date (N/A if either value is missing). Prev. obs, 1W, MTD, 6M, YTD use the rules above."],
        ["Compare over time", f"Up to {ch.MAX_SERIES} series. Level = raw level. Change = level minus the first valid level in the analysis period (bp for rates and spreads, % for prices, points for vol). Rebased = 100 x level / first valid level (only for strictly positive series). Series sharing one chart must share one unit; otherwise one panel per series is forced. Never a dual axis."],
        ["Scatter", f"One point per observation date, darker = more recent. Levels or observation-to-observation changes. OLS beta and R² shown only with at least {ch.MIN_REG_OBS} points."],
        ["Correlation matrix", f"Pearson correlation of observation-to-observation changes over the analysis period (From to As of), shown only with at least {ch.MIN_CORR_OBS} changes. Correlating changes rather than levels avoids spurious correlation between trending series."],
        ["Sector total returns", "Change in the Bloomberg total-return index level over the period (price + coupon), USD unhedged."],
        ["IG excess return", "Bloomberg INDEX_EXCESS_RETURN fields: IG return minus duration-matched Treasury return, i.e. the spread contribution."],
        ["Curve sources", "Nominal curve: either Fed H.15 constant maturity (H15T*, 1M-30Y) or Bloomberg on-the-run generics (GT* Govt, 2Y-30Y), user-selected, never mixed. Real curve: current on-the-run TIPS (CTII* Govt) 5Y-30Y. Breakevens: USGGBE05 and USGGBE10 only (2 points), because no breakeven ticker exists in the export for other tenors."],
    ]
    sheet(wb, "Calculations", "Calculation rules", ["Rule", "Definition"], calc, [28, 130])

    sheet(wb, "Display_Conventions", "Display conventions", ["Type", "Level", "Change", "Colour"], [
        ["Yields, rates, breakevens", "4.95%", "+19 bp", "Red if up (bond prices fall)"],
        ["Credit spreads, CDX", "386 bp", "+30 bp", "Red if wider"],
        ["Fed priced (12M), FFZ6", "57 bp / 4.04%", "+15 bp", "Red if more tightening priced"],
        ["Curve slopes, fly", "30 bp", "-4 bp", "Neutral (blue): a steeper curve is not good or bad per se"],
        ["S&P 500", "6,910.39", "-8.83%", "Red if down"],
        ["VIX, MOVE", "35.89", "+16.59 pts", "Red if up"],
        ["FX, commodities", "1.0968 / 158.57 / 92.57", "-0.49%", "Neutral (blue)"],
        ["Ratios (CDX HY/IG, P/E)", "5.92x", "-0.05x", "CDX ratio: red if up (decompression); P/E neutral"],
        ["Spread duration", "6.42 yrs", "+0.04 yrs", "Neutral"],
        ["Financial conditions (GS FCI)", "99.53", "+0.46 pts", "Red if up (tighter conditions)"],
        ["Missing", "N/A", "N/A", "Grey"],
    ], [28, 26, 16, 60])

    bad = dq[dq["status"] != "OK"].copy()
    sheet(wb, "Data_Quality", "Data gaps in the current Bloomberg export",
          ["CSV", "Bloomberg column", "Status", "Valid / total obs", "Bloomberg message", "Suggested fix"],
          [[r.csv_file, r.bloomberg_column, r.status, f"{r.valid_values} / {r.observations}",
            r.bloomberg_message if isinstance(r.bloomberg_message, str) else "",
            FIXES.get(r.bloomberg_column, "Check the ticker with DES and the field with FLDS, then re-export.")]
           for r in bad.itertuples()]
          + [["credit.csv / rates.csv", "LD08TRUU, I28804, G0Q1-G0Q4, LT01-LT12 TRUU Index", "NOT DISPLAYED", "4 / 4",
              "", "Valid data, but the exact index definition (maturity bucket / provider) must be confirmed with DES before it is labelled on screen."],
             ["credit.csv", "IBOXHYSE Curncy", "TO CHECK", "4 / 4", "",
              "Treated as the CDX HY 5Y spread in bp (level ~386 is consistent). Confirm quote type (spread vs price) with DES."],
             ["rates.csv", "H15T5Y, H15T7Y, H15T20Y, H15T30Y", "TO CHECK", "4 / 4",
              "", "Values on 20 Nov 2026 are identical to 30 Oct 2026 for these four tenors. Possible stale H.15 values in the export; compare with GT* Govt and re-pull. H.15 is also published with a one-day lag."]],
          [12, 38, 11, 14, 30, 90])

    wb.save(OUT)
    print(f"Methodology -> {OUT}")


if __name__ == "__main__":
    main()
