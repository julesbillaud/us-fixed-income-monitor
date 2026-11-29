"""
Tab 2 - Macro: labour market, activity surveys, wages vs inflation, growth.

Monthly data dated at the end of the reference month (released in the following weeks). Windows run
from the release of the start date's month (or the latest before it) to the release of the end date's
month (or the latest before it).
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from .catalog import CATALOG
from .charts import panels, render, section, time_chart
from .components import render_tiles, series_tile
from .data import month_obs
from .formatting import fmt_level
from .theme import SERIES, style_figure

TILES = ["cpi", "core_cpi", "core_pce", "ahe", "gdp", "nfp", "unemp", "claims_init", "ism_mfg", "ism_svc"]
LABOUR = [("nfp", "Nonfarm payrolls, monthly change (thousands)"), ("unemp", "Unemployment rate (%)"),
          ("claims_init", "Initial jobless claims (thousands)"),
          ("claims_cont", "Continuing jobless claims (thousands)")]


def _labour_grid(macro: pd.DataFrame, start, end) -> go.Figure:
    fig = make_subplots(rows=2, cols=2, subplot_titles=[t for _, t in LABOUR], vertical_spacing=0.16,
                        horizontal_spacing=0.08)
    for i, (k, _) in enumerate(LABOUR):
        r, c = divmod(i, 2)
        s = macro.loc[start:end, k].dropna()
        txt = [fmt_level(k, v) for v in s.values]
        kw = dict(x=s.index, y=s.values, name=CATALOG[k].label, text=txt, showlegend=False,
                  hovertemplate=f"{CATALOG[k].label} %{{x|%b %Y}}: %{{text}}<extra></extra>")
        if k == "nfp":
            fig.add_trace(go.Bar(marker=dict(color=SERIES[0], line=dict(width=0)), textposition="none", **kw),
                          row=r + 1, col=c + 1)
        else:
            fig.add_trace(go.Scatter(mode="lines", line=dict(color=SERIES[0], width=2.6), **kw), row=r + 1, col=c + 1)
        fig.update_yaxes(title=dict(text="%" if CATALOG[k].level_fmt == "pct" else "thousands",
                                    font=dict(color="#000000", size=14)), row=r + 1, col=c + 1)
    style_figure(fig, height=700)
    fig.update_layout(hovermode="closest")
    for ann in fig.layout.annotations:
        ann.update(font=dict(family="Georgia, serif", size=15, color="#52321E"), yshift=8)
    return fig


def render_tab(data: dict, df: pd.DataFrame, end: pd.Timestamp, start: pd.Timestamp) -> None:
    macro = data["macro"]
    m_start = month_obs(macro["cpi"], start) or macro.index[0]
    m_end = end + pd.offsets.MonthEnd(0)
    render_tiles([series_tile(k, macro, end, start) for k in TILES])

    section("Labour market")
    render(_labour_grid(macro, m_start, m_end), "m_labour")

    left, right = st.columns(2)
    with left:
        section("Activity surveys")
        keys = ["ism_mfg", "ism_svc", "pmi_mfg_spg", "pmi_svc_spg"]
        render(time_chart(macro, keys, m_start, m_end, hlines=[(50, "50 = no change")], height=480), "m_pmi")
    with right:
        section("Wages vs inflation")
        fig = panels(macro, [["ahe", "cpi"], ["real_wage"]], m_start, m_end,
                     titles=["YoY (%)", "Real wage growth = AHE - CPI (pp)"], heights=[0.62, 0.38],
                     bar_keys=("real_wage",), height_per_panel=185, hlines={2: [(0, "")]})
        render(fig, "m_wages")

    section("Growth")
    q = macro[["gdp"]].dropna()
    fig = panels(q, [["gdp"]], month_obs(q["gdp"], start) or q.index[0], m_end,
                 titles=["Real GDP, QoQ annualised (%), quarterly"], bar_keys=("gdp",), height_per_panel=300)
    render(fig, "m_gdp")
