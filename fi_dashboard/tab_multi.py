"""Tab 4 - Multi-asset: cross-asset performance, global yields, free comparison, betas,
correlations and equity sector valuations."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .catalog import CATALOG, CORR_UNIVERSE, GLOBAL_10Y, MULTI_PERF, MULTI_PRESETS, MULTI_TILES, SECTOR_PE
from .charts import (PLOT_CONFIG, compare_block, corr_block, level_bars, method_note, perf_bars,
                     period_controls, scatter_block, sources_note)
from .components import render_tiles, series_tile


def _compare_date(ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp, key: str):
    """Comparison date selector, defaulting to the start of the analysis period."""
    older = [d for d in ts.index if d < asof]
    if not older:
        return None
    return st.selectbox("Compare with", older, index=older.index(start) if start in older else 0,
                        key=f"{key}_{asof:%Y%m%d}_{start:%Y%m%d}", format_func=lambda d: f"{d:%d %b %Y}")


def render(ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp) -> None:
    st.markdown("## Cross-asset dashboard")
    method_note("Level on the as-of date, change versus the previous observation and since the start of the "
                "period. Red = adverse for risk "
                "assets (equities down, volatility up, tighter financial conditions). FX and commodities are "
                "neutral (blue).")
    render_tiles([series_tile(k, ts, asof, start) for k in MULTI_TILES])

    # ---- Performance and global yields -------------------------------------------------
    left, right = st.columns(2)
    with left:
        st.markdown("### Cross-asset performance")
        period = period_controls("multi_perf", start)
        st.plotly_chart(perf_bars(ts, asof, start, MULTI_PERF, period, ""), use_container_width=True,
                        config=PLOT_CONFIG, key="multi_perf_chart")
        sources_note(MULTI_PERF, "Price return in %, local quote convention (EURUSD and GBPUSD: USD per unit; "
                                 "USDJPY: JPY per USD, so a rise is a weaker yen).")
    with right:
        st.markdown("### Global 10Y government yields")
        cmp = _compare_date(ts, asof, start, "multi_g10_cmp")
        st.plotly_chart(level_bars(ts, asof, cmp, GLOBAL_10Y, "", labels=["US", "Germany", "UK", "Japan"]),
                        use_container_width=True, config=PLOT_CONFIG, key="multi_g10_chart")
        sources_note(GLOBAL_10Y + ["ust_bund"], "Generic 10Y benchmarks, mid yield to maturity. Label = change "
                                                "in bp versus the comparison date.")

    # ---- Modular comparison ------------------------------------------------------------
    st.markdown("## Compare across assets")
    method_note("Any series of the dashboard can be combined. Rebased (=100) is the natural mode across asset "
                "classes; series in different units otherwise go to separate panels.")
    universe = [k for k in CATALOG if not k.startswith("pe_")] + SECTOR_PE
    compare_block(ts, asof, start, universe, MULTI_PRESETS, key="multi_ts", default_mode="Rebased (=100)")

    # ---- Betas and correlations --------------------------------------------------------
    st.markdown("## Cross-asset relationships")
    c1, c2 = st.columns(2)
    with c1:
        scatter_block(ts, asof, start, universe, "spx", "ust10y", key="multi_sc",
                      title="Stock-bond relationship")
        method_note("Stock-bond sign: when equities fall and yields fall, Treasuries hedge equity risk; when "
                    "both fall together (yields up), the hedge fails, typical of inflation-driven regimes.")
    with c2:
        corr_block(ts, asof, start, CORR_UNIVERSE, key="multi_corr", title="Correlation of changes (selected period)")

    # ---- Equity valuation --------------------------------------------------------------
    st.markdown("## S&P 500 sector valuations")
    cmp_pe = _compare_date(ts, asof, start, "multi_pe_cmp")
    labels = [CATALOG[k].label.replace("P/E ", "") for k in SECTOR_PE]
    st.plotly_chart(level_bars(ts, asof, cmp_pe, SECTOR_PE, "Price / earnings (x), label = change",
                               labels=labels, horizontal=True),
                    use_container_width=True, config=PLOT_CONFIG, key="multi_pe_chart")
    sources_note(SECTOR_PE, "Bloomberg pe_ratio field (price / trailing earnings).")
