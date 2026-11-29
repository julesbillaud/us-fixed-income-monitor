# US Fixed Income Monitor

**Live dashboard: [us-fixed-income-monitor.streamlit.app](https://us-fixed-income-monitor.streamlit.app/)**
(opens in any browser, no account needed)

Interactive dashboard for a US fixed-income portfolio manager: Treasury curve, Fed pricing, inflation,
credit spreads, fixed-income performance and the macro backdrop, built on Bloomberg data
(31 Dec 2020 to 20 Nov 2026).

## What the dashboard shows

- **Summary**: key levels with the change between the two dates chosen in the header, US macro
  snapshot, and a heatmap of market moves (1W, 1M, 3M, YTD, 1Y) coloured by the size of each move
  relative to the series' own volatility.
- **Macro**: payrolls, unemployment, jobless claims, ISM and S&P Global PMIs, wages vs CPI, GDP.
- **Rates**: H.15 Treasury curve and its change, key yields (US, TIPS, Germany, UK, Japan), curve
  slopes, Fed funds target and SOFR, SOFR OIS by tenor, one inflation chart (breakevens, inflation
  swaps, CPI/PCE, TIPS, nominal yields, oil and gas), Treasury total return by maturity bucket.
- **Credit**: CDX IG and HY spreads with their period averages, HY sensitivity to IG, HY/IG ratio,
  total return of the US Aggregate, Treasury, IG, HY, MBS and CMBS indices, hyperscaler capex
  projections (Goldman Sachs).

The header holds two controls only: **start date** and **end date** (year, then month, then day).
Every chart, tile and comparison uses that window.

## Data choices

- **Source**: Bloomberg, downloaded into Excel with the Bloomberg add-in, then saved as values in
  `Data Dashboard.xlsx` (one sheet per asset class).
- **Weekly frequency (Friday close) plus month-ends**: enough granularity for a weekly portfolio
  review while keeping the download volume, and its cost, manageable. Macro data is monthly.
- **History from end-2020**: about six years covers the 2021-2022 inflation shock, the hiking cycle
  and the easing that followed, at a reasonable data cost.
- **One calendar for every series**: dates were cleaned so all series sit on the same Friday /
  month-end grid. On days without a price (exchange holidays), Bloomberg's `Fill = P` option
  repeats the previous value. The dashboard then removes any Friday that is an exact repeat of the
  previous one on every series, so a holiday never counts as a zero change.
- **No estimation in the code**: nothing is interpolated or filled in Python. A missing value
  stays missing.

## Workflow

1. **Excel**: Bloomberg data in `Data Dashboard.xlsx`. Row 1 = description, row 2 = ticker | field,
   data from row 3.
2. **Series dictionary**: `input/series_dictionary.csv` gives every ticker a readable name, family,
   unit, frequency and sector. `scripts/update_excel_labels.py` writes these descriptions into
   row 1 of the workbook (row 1 only, with a backup first).
3. **CSV export**: `scripts/export_inputs.py` turns each sheet into a clean CSV with the same layout
   (ISO dates, full-precision numbers) and builds `input/series_catalog.csv` (dictionary + measured
   coverage per series).
4. **Catalog**: `fi_dashboard/catalog.py` gives each series a short key, a display format, the unit
   of its changes (bp, %, points, pp, thousands) and its colour rule; derived metrics (slopes, Fed
   pricing, HY/IG ratio, real wages) are declared with their formula.
5. **Loading**: `fi_dashboard/data.py` reads the CSVs, computes the derived metrics and builds the
   Friday grid.
6. **Analytics**: `fi_dashboard/analytics.py` computes changes over horizons, volatility-scaled move
   scores, 3-year percentiles, rebasing to 100, drawdowns, betas and the curve-move label
   (bull/bear, steepening/flattening).
7. **Display**: `fi_dashboard/charts.py`, `components.py` and the four `tab_*.py` files draw the
   screens; `app.py` holds the header and the tabs.
8. **Documentation**: `scripts/build_methodology.py` generates `Methodology.xlsx` (every series,
   ticker, unit and calculation rule) from the code itself, so it always matches the dashboard.

## Run it locally

```bash
pip install -r requirements.txt
streamlit run app.py
```

## Update the data

```bash
python scripts/update_excel_labels.py   # row 1 of ../Data Dashboard.xlsx from the dictionary
python scripts/export_inputs.py         # ../Data Dashboard.xlsx -> input/*.csv
python scripts/build_methodology.py     # regenerate Methodology.xlsx
```

## Repository layout

| Path | Content |
|---|---|
| `app.py` | Entry point: header (start / end date) and the four tabs |
| `fi_dashboard/catalog.py` | Series keys, formats, change units, colour rules, derived formulas |
| `fi_dashboard/data.py` | CSV loading, derived metrics, Friday grid, monthly look-ups |
| `fi_dashboard/analytics.py` | Changes, move scores, percentiles, rebasing, drawdown, beta, curve label |
| `fi_dashboard/charts.py` | Chart helpers; refuse to put two units on one axis |
| `fi_dashboard/components.py` | Tiles, heatmap, date picker, series pickers |
| `fi_dashboard/formatting.py` | Number formats and red / green colour rules |
| `fi_dashboard/theme.py` | J.P. Morgan-style palette (dark brown, light blue, light brown on beige) |
| `fi_dashboard/tab_*.py` | Summary, Macro, Rates and Credit screens |
| `input/rates.csv` | H.15 curve, Treasury buckets, TIPS, breakevens, inflation swaps, Fed, SOFR OIS |
| `input/credit.csv` | Credit total-return indices, IG/HY yield to worst, CDX IG/HY |
| `input/cross_assets.csv` | MOVE, VIX, FX, commodities, equity indices, financial conditions, foreign yields |
| `input/macro.csv` | Inflation, labour market, PMIs, GDP (monthly) |
| `input/synthetic_cds.csv` | Single-name 5Y CDS (monthly), for the issuer CDS module to come |
| `input/hyperscaler_capex_gs.csv` | Goldman Sachs hyperscaler capex projections (annual) |
| `input/series_dictionary.csv` | Name, family, unit, frequency and sector of every ticker |
| `input/series_catalog.csv` | Dictionary + coverage (first and last date, observations) |
| `scripts/` | Workbook labels, CSV export, methodology workbook |
| `Methodology.xlsx` | Full documentation of series and calculations |

## Conventions

1. Only series of the same nature and unit share an axis. Otherwise they go in separate panels or
   are rebased to 100 on the same date. The one exception is CDX IG vs HY, drawn on two labelled
   bp axes to show their co-movement.
2. Yields and spreads change in bp (no decimals), prices in %, volatility indices in points, macro
   rates in percentage points.
3. Red = adverse for a long-duration / long-credit investor (higher yields, wider spreads),
   green = favourable, grey = no directional meaning (slopes, FX, commodities).
4. Bloomberg tickers are used directly wherever they exist; every derived metric has a stated formula.
5. Weekly and monthly data are never mixed in one calculation; monthly series are labelled as such.
6. Monthly data are dated at the end of their reference month. For a chosen date, the dashboard
   uses that month's release, or the latest one before it.

Data: Bloomberg (market data) and Goldman Sachs (capex projections), for illustration only.
