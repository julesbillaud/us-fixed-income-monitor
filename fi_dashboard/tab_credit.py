"""
Tab 3 - Credit: CDX spreads (bp and base 100), all-in yields vs Treasuries, fixed-income segment
performance, synthetic relative performance, credit vs risk appetite, AI capex (hyperscalers).

Issuer CDS are not shown yet (to be specified).
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from . import analytics as an
from .catalog import CATALOG, FI_SEGMENTS
from .charts import (mark_date, method_note, panels, question, render, scatter_changes, section,
                     sources_note, stats_caption, time_chart)
from .components import render_tiles, series_tile
from .formatting import fmt_change, fmt_level
from .theme import CONTEXT, SERIES, style_figure

SECTIONS = ["Spreads", "Yields & carry", "Performance", "Risk appetite", "AI capex"]


def _pct_caption(df, key, asof) -> str:
    p = an.percentile(df[key], asof)
    return "" if p is None else f"{CATALOG[key].label} at {fmt_level(key, df[key].get(asof))}: {p:.0f}th percentile of the last 3 years."


def _spreads(df, asof, ref):
    section("CDX indices in basis points")
    question("How wide are IG and HY spreads? (each on its own bp scale)")
    left, right = st.columns(2)
    for col, key, color in ((left, "cdx_ig", SERIES[0]), (right, "cdx_hy", SERIES[1])):
        with col:
            s = df.loc[ref:asof, key].dropna()
            fig = time_chart(df, [key], ref, asof, colors=[color], height=320, title=f"{CATALOG[key].label} (bp)",
                             hlines=[(float(s.mean()), "period average")] if len(s) else ())
            render(fig, f"c_{key}")
            st.markdown(f'<div class="src-note">{_pct_caption(df, key, asof)}</div>', unsafe_allow_html=True)
    sources_note(["cdx_ig", "cdx_hy"])

    section("IG vs HY on a common base")
    left, right = st.columns([1.4, 1])
    with left:
        question(f"Relative widening since {ref:%d %b %Y} (base 100)")
        fig = time_chart(df, ["cdx_ig", "cdx_hy"], ref, asof, mode="rebased", height=360)
        mark_date(fig, ref, "Ref. = 100")
        render(fig, "c_cdx_rebased")
        ig, hy = (an.change_since(df[k], asof, ref, k).value for k in ("cdx_ig", "cdx_hy"))
        if ig is not None and hy is not None:
            ig_pct = (df["cdx_ig"].get(asof) / df["cdx_ig"].get(ref) - 1) * 100
            hy_pct = (df["cdx_hy"].get(asof) / df["cdx_hy"].get(ref) - 1) * 100
            st.markdown(f'<div class="diag">Since {ref:%d %b %Y}: IG {fmt_change("cdx_ig", ig)} ({ig_pct:+.1f}%), '
                        f'HY {fmt_change("cdx_hy", hy)} ({hy_pct:+.1f}%): HY moved {hy / ig if ig else float("nan"):.1f}x '
                        f"IG in bp and {hy_pct / ig_pct if ig_pct else float('nan'):.1f}x in %.</div>", unsafe_allow_html=True)
    with right:
        question("HY spread in multiples of IG (decompression when rising)")
        render(time_chart(df, ["cdx_ratio"], ref, asof, height=360), "c_ratio")
    sources_note(["cdx_ig", "cdx_hy", "cdx_ratio"])

    section("How HY reacts to IG")
    left, right = st.columns(2)
    with left:
        question("Weekly changes in bp: HY vs IG")
        fig, stats = scatter_changes(df, "cdx_ig", "cdx_hy", ref, asof, height=380)
        render(fig, "c_beta_sc")
        st.markdown(f'<div class="src-note">{stats_caption(stats, "cdx_ig", "cdx_hy")}</div>', unsafe_allow_html=True)
    with right:
        question("Rolling 26-observation beta of HY on IG, in % changes and in bp changes")
        w = df.loc[:asof]
        pct_ig, pct_hy = w["cdx_ig"].pct_change(), w["cdx_hy"].pct_change()
        bp_ig, bp_hy = w["cdx_ig"].diff(), w["cdx_hy"].diff()
        b_pct = an.rolling_beta(pct_hy, pct_ig, 26).loc[ref:]
        b_bp = an.rolling_beta(bp_hy, bp_ig, 26).loc[ref:]
        fig = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.12,
                            subplot_titles=["Beta of % changes (unitless)", "Beta of bp changes (bp of HY per bp of IG)"])
        fig.add_trace(go.Scatter(x=b_pct.index, y=b_pct.values, mode="lines", line=dict(color=SERIES[0], width=2),
                                 name="% beta", hovertemplate="%{y:.2f}<extra>% beta</extra>"), row=1, col=1)
        fig.add_trace(go.Scatter(x=b_bp.index, y=b_bp.values, mode="lines", line=dict(color=SERIES[1], width=2),
                                 name="bp beta", hovertemplate="%{y:.2f}<extra>bp beta</extra>"), row=2, col=1)
        style_figure(fig, height=380)
        fig.update_layout(showlegend=False, margin=dict(t=30))
        for ann in fig.layout.annotations:
            ann.update(font=dict(family="Georgia, serif", size=12, color="#6E4B2E"), x=0, xanchor="left")
        render(fig, "c_beta_roll")
        method_note("Beta from observation-to-observation changes over the last 26 observations.")


def _yields(df, asof, ref):
    section("All-in yields vs Treasuries")
    left, right = st.columns(2)
    with left:
        question("Credit yields to worst vs the 10Y Treasury (%)")
        render(time_chart(df, ["ig_ytw", "hy_ytw", "ust10y"], ref, asof, height=380), "c_ytw")
        sources_note(["ig_ytw", "hy_ytw", "ust10y"])
    with right:
        question("Yield pickup over the 10Y Treasury (bp)")
        render(time_chart(df, ["ig_pickup", "hy_pickup"], ref, asof, height=380), "c_pickup")
        sources_note(["ig_pickup", "hy_pickup"], "YTW minus the H.15 10Y: a yield pickup, NOT an option-adjusted "
                                                 "spread (index durations differ from 10 years; OAS not in this export).")
    left, right = st.columns(2)
    with left:
        question("HY yield premium over IG (bp)")
        render(time_chart(df, ["hy_ig_gap"], ref, asof, height=320), "c_hy_ig")
        sources_note(["hy_ig_gap"])
    with right:
        question("IG index spread duration (years): sensitivity to a 1 bp spread move")
        render(time_chart(df, ["ig_sdur"], ref, asof, height=320), "c_sdur")
        sources_note(["ig_sdur"], "A duration in years, never a spread. " + _pct_caption(df, "ig_sdur", asof))


def _performance(df, asof, ref):
    section("Fixed income segments")
    left, right = st.columns([1.5, 1])
    with left:
        question(f"Total return since {ref:%d %b %Y} (base 100)")
        fig = time_chart(df, FI_SEGMENTS, ref, asof, mode="rebased", height=400)
        mark_date(fig, ref, "Ref. = 100")
        render(fig, "c_segments")
    with right:
        question("Total return over the period (%)")
        rows = [(k, an.change_since(df[k], asof, ref, k).value) for k in FI_SEGMENTS]
        rows = sorted([r for r in rows if r[1] is not None], key=lambda r: r[1])
        fig = go.Figure(go.Bar(y=[CATALOG[k].label for k, _ in rows], x=[v for _, v in rows], orientation="h",
                               marker=dict(color=[SERIES[FI_SEGMENTS.index(k)] for k, _ in rows], line=dict(width=0)),
                               text=[f"{v:+.2f}%" for _, v in rows], textposition="outside", cliponaxis=False,
                               hovertemplate="%{y}: %{text}<extra></extra>"))
        lim = max([abs(v) for _, v in rows] or [1]) * 1.4
        style_figure(fig, height=400)
        fig.update_layout(hovermode="closest", bargap=0.35)
        fig.update_xaxes(range=[-lim if min(v for _, v in rows) < 0 else 0, lim], ticksuffix="%",
                         zeroline=True, zerolinecolor=CONTEXT, showgrid=True, gridcolor="#E6DDCD")
        render(fig, "c_seg_bars")
    sources_note(FI_SEGMENTS, "Bloomberg total-return indices (price + coupon), USD unhedged, rebased on the "
                              "reference date.")

    section("Credit vs Treasuries of similar duration")
    question("Synthetic relative performance (base 100): rising = credit outperformed its Treasury benchmark")
    fig = time_chart(df, ["ig_vs_tsy", "hy_vs_tsy35"], ref, asof, mode="rebased", height=380)
    mark_date(fig, ref, "Ref. = 100")
    render(fig, "c_relative")
    sources_note(["ig_vs_tsy", "hy_vs_tsy35"], "Ratio of two total-return indices. NOT an excess return: "
                 "durations are only roughly matched (IG vs the whole Treasury index; HY vs the 3-5Y bucket).")


def _risk(df, asof, ref):
    section("Credit and risk appetite")
    left, right = st.columns([1.3, 1])
    with left:
        question("Do HY spreads follow equity volatility and financial conditions?")
        fig = panels(df, [["cdx_hy"], ["vix"], ["fci_us"]], ref, asof,
                     titles=["CDX HY 5Y (bp)", "VIX (index points)", "GS US financial conditions (100 = average, higher = tighter)"],
                     height_per_panel=170, hlines={3: [(100, "")]})
        render(fig, "c_risk_panels")
        sources_note(["cdx_hy", "vix", "fci_us"])
    with right:
        question("Sensitivity of credit to a risk driver (weekly changes)")
        c1, c2 = st.columns(2)
        x = c1.selectbox("Driver", ["vix", "spx", "move", "fci_us"], key="c_risk_x",
                         format_func=lambda k: CATALOG[k].label)
        y = c2.selectbox("Credit", ["cdx_hy", "cdx_ig"], key="c_risk_y", format_func=lambda k: CATALOG[k].label)
        fig, stats = scatter_changes(df, x, y, ref, asof, height=430)
        render(fig, "c_risk_sc")
        st.markdown(f'<div class="src-note">{stats_caption(stats, x, y)}</div>', unsafe_allow_html=True)


def _capex(data, df, asof, ref):
    capex = data["capex"].copy()
    capex.columns = [c.strip() for c in capex.columns]
    section("Hyperscaler capex projections (Goldman Sachs)")
    left, right = st.columns([1.5, 1])
    with left:
        question("How much will hyperscalers spend, and on what? (USD trillions)")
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
        question(f"Growth {int(first['Year'])}-{int(last['Year'])}")
        st.markdown(f"<table class='hm'><thead><tr><th class='left'>Component</th><th>{int(first['Year'])} (USD tn)</th>"
                    f"<th>{int(last['Year'])} (USD tn)</th><th>CAGR</th><th>Share {int(last['Year'])}</th></tr></thead>"
                    f"<tbody>{''.join(rows)}</tbody></table>", unsafe_allow_html=True)
        if st.session_state.get("show_sources", True):
            st.markdown('<div class="src-note">Source: Goldman Sachs projections, as entered in the workbook '
                        "(Cross-Assets sheet, side table). Annual, not market data.</div>", unsafe_allow_html=True)

    section("AI-exposed equity vs investment-grade credit")
    question("Has the AI equity rally been accompanied by tighter or wider IG spreads?")
    fig = panels(df, [["ndx"], ["cdx_ig"]], ref, asof, titles=["Nasdaq 100 (base 100)", "CDX IG 5Y (bp)"],
                 modes=["rebased", "level"], height_per_panel=200)
    render(fig, "c_ai_ndx")
    sources_note(["ndx", "cdx_ig"])
    method_note("Not available in this export: hyperscaler free cash flow, WACC and ROIC by issuer.")


def render_tab(data: dict, df: pd.DataFrame, asof: pd.Timestamp, ref: pd.Timestamp) -> None:
    render_tiles([series_tile(k, df, asof, ref) for k in ["cdx_ig", "cdx_hy", "cdx_ratio", "ig_ytw", "hy_ytw",
                                                         "ig_pickup", "hy_pickup", "vix"]])
    part = st.radio("Section", SECTIONS, horizontal=True, key="credit_section", label_visibility="collapsed")
    if part == "Spreads":
        _spreads(df, asof, ref)
    elif part == "Yields & carry":
        _yields(df, asof, ref)
    elif part == "Performance":
        _performance(df, asof, ref)
    elif part == "Risk appetite":
        _risk(df, asof, ref)
    else:
        _capex(data, df, asof, ref)
