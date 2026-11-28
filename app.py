"""
US Fixed Income Monitor - Streamlit entry point.

Run:    streamlit run app.py
Inputs: input/*.csv, exported from the Bloomberg workbook by scripts/export_inputs.py.

Header controls (apply to every tab)
  * Observation grid : weekly (Friday close) or month-end. Never mixed in one calculation.
  * As of            : latest observation used.
  * Period           : 1M ... Max, or a custom reference date. The reference date is the comparison
                       curve, the base-100 date and the start of every chart window.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from fi_dashboard import tab_credit, tab_rates, tab_summary
from fi_dashboard.data import GRIDS, holiday_rows, load, nearest_on_or_before, on_grid
from fi_dashboard.theme import CSS

st.set_page_config(page_title="US Fixed Income Monitor", layout="wide", initial_sidebar_state="collapsed")
st.markdown(CSS, unsafe_allow_html=True)
ROOT = Path(__file__).parent
PERIODS = {"1M": 1, "3M": 3, "6M": 6, "YTD": None, "1Y": 12, "3Y": 36, "Max": None, "Custom": None}


def _version() -> float:
    files = list((ROOT / "input").glob("*.csv")) + list((ROOT / "fi_dashboard").glob("*.py"))
    return max(f.stat().st_mtime for f in files)


@st.cache_data(show_spinner=False)
def _load(version: float) -> dict:
    return load()


def _fmt(d) -> str:
    return f"{pd.Timestamp(d):%d %b %Y}"


data = _load(_version())

# ---- Header --------------------------------------------------------------------
h1, h2 = st.columns([2.2, 3])
with h1:
    st.markdown("# US Fixed Income Monitor")
    st.markdown('<div class="hdr-sub">Rates, Fed pricing, credit and cross-asset drivers: weekly and month-end '
                "review</div>", unsafe_allow_html=True)
with h2:
    c1, c2, c3, c4 = st.columns([1.35, 1.1, 0.9, 1.1])
    grid = c1.radio("Observation grid", GRIDS, key="grid",
                    help="Weekly = Friday closes (exchange-holiday repeats removed). Month-end = last calendar "
                         "day of each month. Weekly and monthly observations are never mixed in one calculation.")
    df = on_grid(data["weekly"], grid)
    dates = list(df.index)
    asof = pd.Timestamp(c2.selectbox("As of", dates[::-1], index=0, format_func=_fmt, key=f"asof_{grid}"))
    period = c3.selectbox("Period", list(PERIODS), index=list(PERIODS).index("1Y"), key="period")
    older = [d for d in dates if d < asof]
    if period == "Custom":
        ref = pd.Timestamp(c4.selectbox("Reference date", older[::-1], index=min(51, len(older) - 1),
                                        format_func=_fmt, key=f"ref_{grid}_{asof:%Y%m%d}",
                                        help="E.g. the day before an event. Used as comparison date and base 100."))
    else:
        if period == "Max":
            target = df.index[0]
        elif period == "YTD":
            target = pd.Timestamp(year=asof.year - 1, month=12, day=31)
        else:
            target = asof - pd.DateOffset(months=PERIODS[period])
        ref = nearest_on_or_before(df.index, target) or df.index[0]
        c4.markdown(f'<div class="hdr-asof" style="text-align:left;margin-top:1.9rem">Reference: {_fmt(ref)}</div>',
                    unsafe_allow_html=True)
    st.toggle("Show tickers & methodology", value=True, key="show_sources",
              help="Light-grey Bloomberg tickers, formulas and method notes under every chart.")

if ref >= asof:
    st.warning("The reference date must be before the as-of date.")
    st.stop()

n_obs = int(((df.index >= ref) & (df.index <= asof)).sum())
st.markdown(
    f'<div class="period-banner"><b>As of {asof:%d %b %Y}</b> &nbsp;&middot;&nbsp; Reference {ref:%d %b %Y}'
    f" &nbsp;&middot;&nbsp; {grid.split(' (')[0].lower()} grid, {n_obs} observations"
    f' &nbsp;&middot;&nbsp; <span class="pb-muted">data {df.index[0]:%b %Y} to {df.index[-1]:%d %b %Y}</span></div>',
    unsafe_allow_html=True)

summary, rates, credit = st.tabs(["Summary", "Rates", "Credit"])
with summary:
    tab_summary.render_tab(data, df, asof, ref)
with rates:
    tab_rates.render_tab(data, df, asof, ref)
with credit:
    tab_credit.render_tab(data, df, asof, ref)

# ---- Footer --------------------------------------------------------------------
removed = holiday_rows(data["weekly"])
st.markdown(
    '<div class="footer">Source: Bloomberg, exported to input/*.csv (scripts/export_inputs.py). '
    f"{grid} grid; as of {asof:%d %B %Y}; reference date {ref:%d %B %Y}. "
    + (f"Exchange-holiday repeats removed from the weekly grid: {', '.join(f'{d:%d %b %Y}' for d in removed)}. "
       if removed else "")
    + "Series names, units and confirmation status: input/series_dictionary.csv. Missing data is shown as N/A "
      "and never estimated.</div>",
    unsafe_allow_html=True)
