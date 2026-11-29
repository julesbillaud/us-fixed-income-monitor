"""
Tab 4 - Credit: CDX IG and HY spreads, HY beta to IG, HY/IG ratio, fixed-income segment total
returns, hyperscaler capex projections (Goldman Sachs).

Credit spreads are CDX only: the dashboard has no maturity-matched cash spread (OAS) in its export.
Issuer CDS are not shown yet (to be specified).
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import analytics as an
from .catalog import CATALOG, FI_SEGMENTS
from .charts import chart_title, render, scatter_changes, section, time_chart
from .components import render_tiles, series_tile
from .formatting import fmt_level
from .theme import CONTEXT, SERIES, style_figure

SECTIONS = ["Spreads", "Performance", "AI capex"]
TILES = ["cdx_ig", "cdx_hy", "cdx_ratio", "ig_ytw", "hy_ytw", "ig_tr", "hy_tr", "tsy_tr", "agg_tr", "vix"]
LINE = 2.6


def _dual_axis(df, low: str, high: str, start, end, height=500) -> go.Figure:
    """Two spreads on two bp axes (left = `low`, right = `high`), each with its window average as a
    dashed line of the same colour. Axis ranges put `high` in the upper part of the chart and `low`
    in the lower part, so the two lines never sit on top of each other."""
    fig = go.Figure()
    for k, color, axis in ((low, SERIES[1], "y"), (high, SERIES[0], "y2")):
        s = df.loc[start:end, k].dropna()
        if s.empty:
            continue
        avg = float(s.mean())
        fig.add_trace(go.Scatter(x=s.index, y=s.values, mode="lines", name=f"{CATALOG[k].label} (bp, "
                                 f"{'left' if axis == 'y' else 'right'} axis)", yaxis=axis,
                                 line=dict(color=color, width=LINE), text=[fmt_level(k, v) for v in s.values],
                                 hovertemplate=f"{CATALOG[k].label}: %{{text}}<extra></extra>"))
        fig.add_trace(go.Scatter(x=[s.index[0], s.index[-1]], y=[avg, avg], mode="lines", yaxis=axis,
                                 name=f"{CATALOG[k].label} period average ({fmt_level(k, avg)})",
                                 line=dict(color=color, width=1.6, dash="dash"),
                                 hovertemplate=f"{CATALOG[k].label} period average: {fmt_level(k, avg)}"
                                               "<extra></extra>"))
    style_figure(fig, height=height)
    lo, hi = df.loc[start:end, low].dropna(), df.loc[start:end, high].dropna()
    if not lo.empty and not hi.empty:
        r_lo, r_hi = max(lo.max() - lo.min(), 1.0), max(hi.max() - hi.min(), 1.0)
        fig.update_layout(
            yaxis=dict(range=[lo.min() - 0.08 * r_lo, lo.max() + 1.25 * r_lo]),
            yaxis2=dict(range=[hi.min() - 1.25 * r_hi, hi.max() + 0.08 * r_hi]))
    fig.update_layout(
        yaxis=dict(title=dict(text=f"{CATALOG[low].label} (bp)", font=dict(size=14, color="#000000"))),
        yaxis2=dict(title=dict(text=f"{CATALOG[high].label} (bp)", font=dict(size=14, color="#000000")),
                    overlaying="y", side="right", showgrid=False, tickfont=dict(size=14, color="#000000")),
        margin=dict(r=78))
    return fig


def _spreads(df, end, start):
    section("CDX IG and HY spreads")
    render(_dual_axis(df, "cdx_ig", "cdx_hy", start, end), "c_cdx")

    left, right = st.columns(2)
    with left:
        section("How HY reacts to IG")
        fig, _ = scatter_changes(df, "cdx_ig", "cdx_hy", start, end, height=440)
        render(fig, "c_beta_sc")
    with right:
        section("HY spread in multiples of IG")
        render(time_chart(df, ["cdx_ratio"], start, end, height=440), "c_ratio")


def _performance(df, end, start):
    section("Fixed income segments: total return")
    pick = st.pills("Indices", FI_SEGMENTS, selection_mode="multi", default=FI_SEGMENTS, key="c_seg_pick",
                    format_func=lambda k: CATALOG[k].label, label_visibility="collapsed")
    keys = [k for k in FI_SEGMENTS if k in (pick or [])] or ["agg_tr"]
    colors = [SERIES[FI_SEGMENTS.index(k)] for k in keys]
    render(time_chart(df, keys, start, end, mode="rebased", colors=colors, height=560), "c_segments")


def _capex(data):
    capex = data["capex"].copy()
    capex.columns = [c.strip() for c in capex.columns]
    section("Hyperscaler capex projections (Goldman Sachs)")
    left, right = st.columns([1.5, 1])
    with left:
        chart_title("Capex by component (USD trillions)")
        fig = go.Figure()
        for i, comp in enumerate(["Compute", "Data Centers", "Power"]):
            fig.add_trace(go.Bar(x=capex["Year"].astype(str), y=capex[comp], name=comp,
                                 marker=dict(color=SERIES[i], line=dict(color="#F6F1E7", width=2)),
                                 hovertemplate=comp + " %{x}: USD %{y:.3f}tn<extra></extra>"))
        fig.add_trace(go.Scatter(x=capex["Year"].astype(str), y=capex["Total"], mode="text",
                                 text=[f"{v:.2f}" for v in capex["Total"]], textposition="top center",
                                 showlegend=False, hoverinfo="skip"))
        style_figure(fig, height=400)
        fig.update_layout(barmode="stack", hovermode="closest", bargap=0.35)
        fig.update_yaxes(title=dict(text="USD trillions", font=dict(size=14)))
        render(fig, "c_capex")
    with right:
        first, last = capex.iloc[0], capex.iloc[-1]
        years = int(last["Year"] - first["Year"])
        rows = []
        for comp in ["Compute", "Data Centers", "Power", "Total"]:
            cagr = ((last[comp] / first[comp]) ** (1 / years) - 1) * 100
            share = last[comp] / last["Total"] * 100 if comp != "Total" else 100
            rows.append(f"<tr><td class='name left'>{comp}</td><td class='level'>{first[comp]:.3f}</td>"
                        f"<td class='level'>{last[comp]:.3f}</td><td class='flat'>{cagr:+.1f}%</td>"
                        f"<td class='flat'>{share:.0f}%</td></tr>")
        chart_title(f"Growth {int(first['Year'])}-{int(last['Year'])}")
        st.markdown(f"<table class='hm'><thead><tr><th class='left'>Component</th><th>{int(first['Year'])} (USD tn)</th>"
                    f"<th>{int(last['Year'])} (USD tn)</th><th>CAGR</th><th>Share {int(last['Year'])}</th></tr></thead>"
                    f"<tbody>{''.join(rows)}</tbody></table>", unsafe_allow_html=True)

def render_tab(data: dict, df: pd.DataFrame, end: pd.Timestamp, start: pd.Timestamp) -> None:
    render_tiles([series_tile(k, df, end, start) for k in TILES])
    part = st.radio("Section", SECTIONS, horizontal=True, key="credit_section", label_visibility="collapsed")
    if part == "Spreads":
        _spreads(df, end, start)
    elif part == "Performance":
        _performance(df, end, start)
    else:
        _capex(data)
