"""Tab 3 - Credit: spreads, carry, IG vs HY comparison, sector returns, IG excess returns, credit betas."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .catalog import (CATALOG, CREDIT_PRESETS, CREDIT_SECTORS, CREDIT_TILES_CARRY, CREDIT_TILES_SPREADS,
                      CREDIT_UNIVERSE, IG_EXCESS_RETURNS)
from .charts import (PLOT_CONFIG, compare_block, level_bars, method_note, perf_bars, period_controls,
                     scatter_block, sources_note)
from .components import render_tiles, series_tile
from .formatting import fmt_level


def render(ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp) -> None:
    # ---- Tiles -----------------------------------------------------------------
    st.markdown("## Spreads")
    method_note("Level on the as-of date, change versus the previous observation and since the start of the "
                "period. Red = wider spreads / "
                "higher yields / less carry protection. Cash OAS fields are empty in the current export and "
                "show N/A until the corrected Bloomberg field is exported.")
    render_tiles([series_tile(k, ts, asof, start) for k in CREDIT_TILES_SPREADS])
    st.markdown("## Yield and carry")
    render_tiles([series_tile(k, ts, asof, start) for k in CREDIT_TILES_CARRY])

    # ---- Chart 1: modular comparison -------------------------------------------------
    st.markdown("## Compare credit over time")
    method_note("Pick a preset or any combination of credit, rates and volatility series. Change mode puts IG "
                "and HY on one bp scale; Rebased compares relative widening (HY beta to IG).")
    compare_block(ts, asof, start, CREDIT_UNIVERSE, CREDIT_PRESETS, key="credit_ts", default_mode="Change")

    # ---- Charts 2 & 3 ----------------------------------------------------------------
    left, right = st.columns(2)
    with left:
        st.markdown("### Sector total returns")
        period = period_controls("credit_perf", start)
        st.plotly_chart(perf_bars(ts, asof, start, CREDIT_SECTORS, period, ""), use_container_width=True,
                        config=PLOT_CONFIG, key="credit_perf_chart")
        sources_note(CREDIT_SECTORS, "Return = change in the Bloomberg total-return index level over the period "
                                     "(coupon and price), USD unhedged.")
    with right:
        st.markdown("### IG excess return by horizon")
        older = [d for d in ts.index if d < asof]
        opts = [None] + older
        cmp = st.selectbox("Compare with", opts, index=opts.index(start) if start in opts else 0,
                           key=f"credit_er_cmp_{asof:%Y%m%d}_{start:%Y%m%d}",
                           format_func=lambda d: "None" if d is None else f"{d:%d %b %Y}")
        fig = level_bars(ts, asof, cmp, IG_EXCESS_RETURNS, "", labels=["MTD", "3M", "6M", "YTD", "12M"])
        st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG, key="credit_er_chart")
        tr = fmt_level("ig_tr_mtd", ts["ig_tr_mtd"].get(asof))
        sources_note(IG_EXCESS_RETURNS + ["ig_tr_mtd"],
                     f"Excess return = IG return minus the return of duration-matched Treasuries (Bloomberg "
                     f"definition): the pure spread contribution. IG total return MTD on the as-of date: {tr}. "
                     "Labels show the change versus the comparison date when one is selected.")

    # ---- Charts 4 & 5: betas -----------------------------------------------------------
    st.markdown("## Credit betas")
    method_note("Each point is one observation date. Use 'Changes between obs.' for hedge ratios: the OLS beta "
                "is displayed once at least 10 observations are available.")
    universe = list(dict.fromkeys(CREDIT_UNIVERSE + ["vix", "move", "spx", "ust10y", "be10y", "dxy", "brent"]))
    c1, c2 = st.columns(2)
    with c1:
        scatter_block(ts, asof, start, universe, "vix", "cdx_hy", key="credit_sc1", title="HY spread vs equity volatility")
    with c2:
        scatter_block(ts, asof, start, universe, "cdx_ig", "cdx_hy", key="credit_sc2", title="HY vs IG spread")
