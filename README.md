# US Fixed Income Monitor

A Streamlit dashboard for a US fixed-income portfolio manager: rates, Fed pricing,
credit and cross-asset context, built on a Bloomberg (BQL) export.

## Run it

```bash
pip install -r requirements.txt
python scripts/build_data.py          # Bloomberg Excel -> data/processed/*.csv
python scripts/build_methodology.py   # regenerate Methodology.xlsx
streamlit run app.py
```

## Project layout

| Path | Role |
|---|---|
| `scripts/build_data.py` | Reads the `... Value` sheets of `../Data Dashboard.xlsx`, turns Bloomberg errors into empty cells, writes clean CSVs and a data-quality log. No interpolation or filling. |
| `data/processed/` | `rates.csv`, `credit.csv`, `markets.csv`, `macro.csv`, `data_quality.csv` |
| `fi_dashboard/catalog.py` | Single source of truth: every series, its Bloomberg ticker/field, display format, colour rule, and the screen layouts |
| `fi_dashboard/data.py` | Joins the CSVs, maps tickers to series keys, computes the few derived spreads (each with a documented formula) |
| `fi_dashboard/analytics.py` | Changes over horizons (prev, 1W, MTD, 6M, YTD), move size versus volatility, curve-move classification |
| `fi_dashboard/formatting.py` | Number formats (%, bp, points) and red / green / neutral colour rules |
| `fi_dashboard/components.py` | KPI tiles and the HTML change heatmap |
| `fi_dashboard/tab_summary.py` | Tab 1: key levels and market-moves heatmap |
| `fi_dashboard/tab_rates.py` | Tab 2: policy-rate tiles, Treasury curve comparison, Fed vs market, slopes, time series |
| `fi_dashboard/tab_credit.py` | Tab 3: spread and carry tiles, IG vs HY comparison, sector total returns, IG excess returns, credit betas |
| `fi_dashboard/tab_multi.py` | Tab 4: cross-asset tiles, performance ranking, global 10Y yields, free comparison, stock-bond scatter, correlation matrix, sector P/E |
| `fi_dashboard/charts.py` | Reusable chart blocks (compare over time, scatter, correlation, bars) and the grey source notes |
| `fi_dashboard/theme.py` | Visual identity (beige surface, brown headings, validated chart palette) |
| `app.py` | Streamlit entry point: header, as-of selector, tabs, source footer |
| `scripts/build_methodology.py` | Generates `Methodology.xlsx` from the code |
| `Methodology.xlsx` | Full methodology: pipeline, series catalog, derived metrics, calculation rules, conventions, data gaps |

## Principles

1. **Tickers before calculations.** Each figure shows its Bloomberg ticker | field.
   Breakevens come from `USGGBE05` / `USGGBE10`, not from nominal minus real.
2. **Derived metrics are minimal and documented.** Only market-standard spreads between
   two tradable tickers (curve slopes, 1Y SOFR OIS minus SOFR, 100 minus futures price).
   If an official ticker for a spread is exported (e.g. `USYC2Y10 Index`), it replaces the formula.
3. **No invented data.** Missing values show as N/A; no forward-fill, no proxy; two sources of
   the same curve are never spliced.

## Analysis period

Two selectors in the header, **From** and **As of**, set the period used by every tab; a banner at
the top of the page always shows both dates. Tiles show the change versus the previous observation and
since From; the heatmap starts with a "Since From" column; all time charts, scatters and correlations
use the From to As of window.

## Checking the data on screen

The header toggle **Show tickers & methodology** prints, in light grey, the Bloomberg ticker | field
(or the formula) under every tile, heatmap row and chart, plus the methodology notes. Switch it off
for a clean presentation.

## Updating the data

Export from Bloomberg with the same sheet and column names, save as `Data Dashboard.xlsx`
in the parent folder (or pass a path to `build_data.py`), then rerun the two scripts.
With daily history, tiles switch to day-on-day changes and heatmap colours switch from the
provisional calibration to realised volatility automatically.
