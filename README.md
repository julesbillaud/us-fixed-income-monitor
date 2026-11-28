# US Fixed Income Monitor

Streamlit dashboard for a US fixed-income portfolio manager: rates, Fed pricing, credit, macro and
cross-asset drivers, built on a Bloomberg export (Dec-2020 to today, weekly Friday closes and month-ends).

## Run

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Update the data

```bash
python scripts/update_excel_labels.py   # row 1 of ../Data Dashboard.xlsx from input/series_dictionary.csv
python scripts/export_inputs.py         # ../Data Dashboard.xlsx -> input/*.csv
python scripts/build_methodology.py     # regenerate Methodology.xlsx
```

## Inputs (`input/`)

Each CSV keeps the workbook layout: row 1 = description, row 2 = Bloomberg ticker | field, data from row 3.

| File | Content |
|---|---|
| `rates.csv` | UST H.15 curve, UST total-return buckets, TIPS, breakevens, inflation swaps, Fed and SOFR OIS |
| `credit.csv` | Bloomberg credit total-return indices, IG/HY yield to worst, IG spread duration, CDX IG/HY |
| `cross_assets.csv` | MOVE, VIX, FX, commodities, equity indices, GS FCI, Germany/UK/Japan 2Y and 10Y |
| `macro.csv` | Inflation, labour, PMIs, GDP (monthly, dated at the reference month) |
| `synthetic_cds.csv` | 33 single-name 5Y CDS (monthly), not used yet |
| `hyperscaler_capex_gs.csv` | Goldman Sachs hyperscaler capex projections (annual) |
| `series_dictionary.csv` | Name, family, unit, frequency, sector, status for every ticker (single source) |
| `series_catalog.csv` | Dictionary + measured coverage (first/last date, observations) |

## Code (`fi_dashboard/`)

| File | Role |
|---|---|
| `catalog.py` | Short keys, formats, change units, colour rules and derived formulas (names/units from the dictionary) |
| `data.py` | Loads the CSVs, derived metrics, weekly and month-end grids |
| `analytics.py` | Changes, volatility-scaled move scores, percentiles, rebasing, drawdown, rolling beta, curve labels |
| `charts.py` | Chart helpers that refuse to put different units on one axis; source and "to confirm" notes |
| `components.py` | KPI tiles and the change heatmap |
| `tab_summary.py`, `tab_rates.py`, `tab_credit.py` | The three tabs |
| `theme.py` | Beige / brown visual identity and validated colour palettes |

## Rules

1. Only series of the same nature and unit share an axis; otherwise separate panels or base 100 on the same date.
2. Units are printed on every axis (%, bp, base 100, index points, thousands, years).
3. Weekly and monthly data are never mixed in one calculation; monthly charts say so.
4. Tickers are preferred to calculations; every derived metric shows its formula.
5. Series still to be confirmed on Bloomberg are flagged on screen.
6. No interpolation, no fill: missing data is N/A.

Header controls: observation grid (weekly / month-end), as-of date, period or custom reference date, and a
"Show tickers & methodology" toggle that prints sources and method notes in light grey.
