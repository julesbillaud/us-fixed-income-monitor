"""
Tab 4 - Credit: CDX IG and HY spreads, HY beta to IG, spread of index yields to the 10Y Treasury,
fixed-income segment total returns, hyperscaler capex projections (Goldman Sachs).

Issuer CDS are not shown yet (to be specified).
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from . import analytics as an
from .catalog import CATALOG, FI_SEGMENTS
from .charts import (chart_title, render, scatter_changes, section, show_sources, sources_note,
                     stats_caption, time_chart)
from .components import render_tiles, series_tile
from .formatting import fmt_level
from .theme import CONTEXT, SERIES, style_figure

SECTIONS = ["Spreads", "Performance", "AI capex"]
TILES = ["cdx_ig", "cdx_hy", "cdx_ratio", "ig_pickup", "hy_pickup", "ig_ytw", "hy_ytw", "ig_tr", "hy_tr", "vix"]


def _with_average(df, keys, start, end, height, title="") -> go.Figure:
    """Spread levels on one bp axis, each with its window average as a dashed line of the same colour."""
    fig = time_chart(df, keys, start, end, height=height, title=title)
    for i, k in enumerate(keys):
        s = df.loc[start:end, k].dropna()
        if s.empty:
            continue
        avg = float(s.mean())
        fig.add_trace(go.Scatter(x=[s.index[0], s.index[-1]], y=[avg, avg], mode="lines",
                                 name=f"{CATALOG[k].label} average ({fmt_level(k, avg)})",
                                 line=dict(color=SERIES[i], width=1.5, dash="dash"),
                                 hovertemplate=f"{CATALOG[k].label} period average: {fmt_level(k, avg)}<extra></extra>"))
    return fig


def _spreads(df, end, start):
    section("CDX IG and HY spreads")
    render(_with_average(df, ["cdx_ig", "cdx_hy"], start, end, height=460), "c_cdx")
    sources_note(["cdx_ig", "cdx_hy"], f"Dashed lines = average from {start:%d %b %Y} to {end:%d %b %Y}, "
                                       "same colour as the index. Both in bp on one axis.")

    left, right = st.columns(2)
    with left:
        section("How HY reacts to IG")
        fig, stats = scatter_changes(df, "cdx_ig", "cdx_hy", start, end, height=430)
        render(fig, "c_beta_sc")
        st.markdown(f'<div class="src-note">{stats_caption(stats, "cdx_ig", "cdx_hy")}</div>', unsafe_allow_html=True)
    with right:
        section("HY spread in multiples of IG")
        render(time_chart(df, ["cdx_ratio"], start, end, height=430), "c_ratio")
        sources_note(["cdx_ratio"], "Rising = HY widens more than IG in relative terms (decompression).")

    section("Index spread to the 10Y Treasury")
    render(_with_average(df, ["ig_pickup", "hy_pickup"], start, end, height=420), "c_pickup")
    sources_note(["ig_pickup", "hy_pickup"],
                 "Index yield to worst minus the H.15 10Y yield, in bp. Treasuries are not callable, so their "
                 "yield to maturity equals their yield to worst: both legs are on the same yield basis. Not an "
                 "OAS: index maturities are not matched to 10 years (HY index duration is close to 3-4 years).")


def _performance(df, end, start):
    section("Fixed income segments: total return")
    pick = st.pills("Indices", FI_SEGMENTS, selection_mode="multi", default=FI_SEGMENTS, key="c_seg_pick",
                    format_func=lambda k: CATALOG[k].label, label_visibility="collapsed")
    keys = [k for k in FI_SEGMENTS if k in (pick or [])] or ["agg_tr"]
    colors = [SERIES[FI_SEGMENTS.index(k)] for k in keys]
    fig = make_subplots(rows=2, cols=1, row_heights=[0.64, 0.36], vertical_spacing=0.15,
                        subplot_titles=(f"Base 100 on {start:%d %b %Y}",
                                        f"Total return {start:%d %b %Y} to {end:%d %b %Y} (%)"))
    rets = []
    for k, c in zip(keys, colors):
        r = an.rebase(df.loc[:end, k], start)
        if not r.empty:
            fig.add_trace(go.Scatter(x=r.index, y=r.values, mode="lines", name=CATALOG[k].label,
                                     line=dict(color=c, width=2), legendgroup=k,
                                     hovertemplate=CATALOG[k].label + ": %{y:.2f}<extra></extra>"), row=1, col=1)
        chg = an.change_since(df[k], end, start, k).value
        if chg is not None:
            rets.append((k, c, chg))
    fig.add_trace(go.Bar(x=[CATALOG[k].label for k, _, _ in rets], y=[v for _, _, v in rets],
                         marker=dict(color=[c for _, c, _ in rets], line=dict(width=0)), showlegend=False,
                         text=[f"{v:+.2f}%" for _, _, v in rets], textposition="outside", cliponaxis=False,
                         hovertemplate="%{x}: %{text}<extra></extra>", width=0.5), row=2, col=1)
    fig.add_hline(y=100, line=dict(color=CONTEXT, width=1), row=1, col=1)
    style_figure(fig, height=720)
    fig.update_layout(legend=dict(y=1.06), margin=dict(t=60))
    fig.update_yaxes(title=dict(text="base 100", font=dict(color="#7A6A58", size=12)), row=1, col=1)
    lim = max([abs(v) for _, _, v in rets] or [1]) * 1.3
    fig.update_yaxes(title=dict(text="%", font=dict(color="#7A6A58", size=12)), ticksuffix="%", zeroline=True,
                     zerolinecolor=CONTEXT, range=[min(0, -lim if min(v for _, _, v in rets) < 0 else 0), lim]
                     if rets else None, row=2, col=1)
    for ann in fig.layout.annotations:
        ann.update(font=dict(family="Georgia, serif", size=14, color="#4A2E1B"), x=0, xanchor="left", yshift=6)
    render(fig, "c_segments")
    sources_note(keys, "Bloomberg total-return indices (price + coupon), USD unhedged, rebased to 100 on the "
                       "start date.")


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
        fig.update_yaxes(title=dict(text="USD trillions", font=dict(color="#7A6A58", size=11)))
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
        if show_sources():
            st.markdown('<div class="src-note">Source: Goldman Sachs projections, as entered in the workbook '
                        "(Cross-Assets sheet, side table). Annual, not market data.</div>", unsafe_allow_html=True)

def render_tab(data: dict, df: pd.DataFrame, end: pd.Timestamp, start: pd.Timestamp) -> None:
    render_tiles([series_tile(k, df, end, start) for k in TILES])
    part = st.radio("Section", SECTIONS, horizontal=True, key="credit_section", label_visibility="collapsed")
    if part == "Spreads":
        _spreads(df, end, start)
    elif part == "Performance":
        _performance(df, end, start)
    else:
        _capex(data)
