"""
US Fixed Income Monitor - Streamlit entry point.

Run:    streamlit run app.py
Inputs: input/*.csv, exported from the Bloomberg workbook by scripts/export_inputs.py.

Header controls (apply to every tab)
  * Start date : first observation of every chart window, base-100 date, comparison curve, and the
                 base of the "change" shown on every tile.
  * End date   : last observation used. The Summary heatmap horizons (1W ... 1Y) are measured back
                 from the end date only.
  Dates are Friday closes (exchange-holiday repeats removed): one observation grid, never mixed.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from fi_dashboard import tab_credit, tab_macro, tab_rates, tab_summary
from fi_dashboard.components import date_picker
from fi_dashboard.data import GRIDS, holiday_rows, load, nearest_on_or_before, on_grid
from fi_dashboard.theme import CSS

st.set_page_config(page_title="US Fixed Income Monitor", layout="wide", initial_sidebar_state="collapsed")
st.markdown(CSS, unsafe_allow_html=True)
ROOT = Path(__file__).parent


def _version() -> float:
    files = list((ROOT / "input").glob("*.csv")) + list((ROOT / "fi_dashboard").glob("*.py"))
    return max(f.stat().st_mtime for f in files)


@st.cache_data(show_spinner=False)
def _load(version: float) -> dict:
    return load()


data = _load(_version())
df = on_grid(data["weekly"], GRIDS[0])
dates = list(df.index)

# ---- Header --------------------------------------------------------------------
h1, h2 = st.columns([2.3, 2])
with h1:
    st.markdown("# US Fixed Income Monitor")
    st.markdown('<div class="hdr-sub">Rates, Fed pricing, credit and macro drivers: Bloomberg weekly review</div>',
                unsafe_allow_html=True)
with h2:
    c1, c2, c3 = st.columns([1, 1, 1.05])
    with c2:
        end = date_picker("End date", dates, dates[-1], "end", prefer_last=True)
    default_start = nearest_on_or_before(df.index, end - pd.DateOffset(years=1)) or dates[0]
    with c1:
        start = date_picker("Start date", [d for d in dates if d < end] or dates[:1], default_start, "start",
                            prefer_last=False)
    with c3:
        st.markdown('<div class="hdr-label">&nbsp;</div>', unsafe_allow_html=True)
        st.toggle("Show tickers & methodology", value=True, key="show_sources",
                  help="Light-grey Bloomberg tickers, formulas and method notes under every chart.")

if start >= end:
    st.warning("The start date must be before the end date.")
    st.stop()

summary, macro, rates, credit = st.tabs(["Summary", "Macro", "Rates", "Credit"])
with summary:
    tab_summary.render_tab(data, df, end, start)
with macro:
    tab_macro.render_tab(data, df, end, start)
with rates:
    tab_rates.render_tab(data, df, end, start)
with credit:
    tab_credit.render_tab(data, df, end, start)

# ---- Footer --------------------------------------------------------------------
removed = holiday_rows(data["weekly"])
st.markdown(
    '<div class="footer">Source: Bloomberg, weekly (Friday close) and month-end data, exported to input/*.csv '
    f"(scripts/export_inputs.py). Window {start:%d %B %Y} to {end:%d %B %Y}. "
    + (f"Exchange-holiday repeats removed from the weekly grid: {', '.join(f'{d:%d %b %Y}' for d in removed)}. "
       if removed else "")
    + "Series names and units: input/series_dictionary.csv. Missing data is shown as N/A and never estimated.</div>",
    unsafe_allow_html=True)
