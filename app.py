"""
US Fixed Income Monitor - Streamlit entry point.

Run:   streamlit run app.py
Data:  data/processed/*.csv, produced by scripts/build_data.py from the Bloomberg export.
"""

from pathlib import Path

import pandas as pd
import streamlit as st

from fi_dashboard import tab_credit, tab_multi, tab_rates, tab_summary
from fi_dashboard.data import load_dashboard_data
from fi_dashboard.theme import CSS

st.set_page_config(page_title="US Fixed Income Monitor", layout="wide", initial_sidebar_state="collapsed")
st.markdown(CSS, unsafe_allow_html=True)


ROOT = Path(__file__).parent


def _data_version() -> float:
    """Latest modification time of the CSVs and data code: any change invalidates the cache."""
    files = list((ROOT / "data" / "processed").glob("*.csv")) + list((ROOT / "fi_dashboard").glob("*.py"))
    return max(f.stat().st_mtime for f in files)


@st.cache_data(show_spinner=False)
def _load(version: float):
    return load_dashboard_data()


raw, ts = _load(_data_version())
dates = list(ts.index)

# ---- Header --------------------------------------------------------------------
def _fmt_date(d) -> str:
    return f"{pd.Timestamp(d):%d %b %Y}"


def _default_start(asof: pd.Timestamp, older: list[pd.Timestamp]) -> int:
    """Default 'From' date: last observation on or before as-of minus one month, else the earliest one."""
    target = asof - pd.DateOffset(months=1)
    candidates = [d for d in older if d <= target]
    return older.index(candidates[0]) if candidates else len(older) - 1


logo = ROOT / "assets" / "logo.png"
h1, h2 = st.columns([3, 2])
with h1:
    if logo.exists():
        st.image(str(logo), width=180)
    st.markdown("# US Fixed Income Monitor")
    st.markdown('<div class="hdr-sub">Rates, Fed pricing and credit: weekly and month-end market review</div>',
                unsafe_allow_html=True)
with h2:
    c_from, c_asof = st.columns(2)
    with c_asof:
        asof = pd.Timestamp(st.selectbox("As of", dates[::-1], index=0, format_func=_fmt_date, key="asof",
                                         help="Latest observation used everywhere in the dashboard."))
    older = [d for d in dates[::-1] if d < asof]          # most recent first
    with c_from:
        if older:
            start = pd.Timestamp(st.selectbox("From", older, index=_default_start(asof, older), format_func=_fmt_date,
                                              key=f"start_{asof:%Y%m%d}",
                                              help="Start of the analysis period: chart windows, 'since' changes, "
                                                   "comparison curves and bars all start here."))
        else:
            start = asof
            st.selectbox("From", ["No earlier observation"], disabled=True, key="start_none")
    st.toggle("Show tickers & methodology", value=True, key="show_sources",
              help="Light-grey Bloomberg tickers, formulas and methodology notes under every tile and chart.")

n_obs = int(((ts.index >= start) & (ts.index <= asof)).sum())
weeks = (asof - start).days / 7
st.markdown(
    f'<div class="period-banner"><b>As of {asof:%d %b %Y}</b> &nbsp;&middot;&nbsp; From {start:%d %b %Y}'
    f' &nbsp;&middot;&nbsp; {weeks:.0f} weeks, {n_obs} observations'
    f' &nbsp;&middot;&nbsp; <span class="pb-muted">data available {dates[0]:%d %b %Y} to {dates[-1]:%d %b %Y}</span></div>',
    unsafe_allow_html=True)

summary, rates, credit, multi = st.tabs(["Summary", "Rates & Fed", "Credit", "Multi-asset"])
with summary:
    tab_summary.render(ts, asof, start)
with rates:
    tab_rates.render(ts, asof, start)
with credit:
    tab_credit.render(ts, asof, start)
with multi:
    tab_multi.render(ts, asof, start)

# ---- Footer --------------------------------------------------------------------
st.markdown(
    '<div class="footer">Source: Bloomberg (BQL export). Weekly observations (Friday close) and month-end. '
    f"Data as of {asof:%d %B %Y}, analysis period from {start:%d %B %Y}. Every figure shows its Bloomberg ticker | field; derived spreads show their "
    "formula. Missing data is shown as N/A and never estimated. Full methodology: Methodology.xlsx.</div>",
    unsafe_allow_html=True,
)
