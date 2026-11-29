"""
Tab 3 - Rates: US Treasury curve, key yields and slopes, Fed and OIS pricing, inflation
(breakevens, inflation swaps, realised inflation, real and nominal yields, energy), carry vs duration.

Every chart compares series of one nature and one unit. Different units go to separate panels.
Every window runs from the start date to the end date chosen in the header.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from . import analytics as an
from .catalog import CATALOG, CURVE_H15, CURVE_REAL, UST_BUCKETS
from .charts import chart_title, mark_date, panels, render, section, time_chart
from .components import family_picker, render_tiles, series_tile
from .theme import CONTEXT, RAMP, SERIES, style_figure

SECTIONS = ["Curve & Fed", "Inflation", "Carry & duration"]
TENOR_TICKS = [1, 2, 5, 7, 10, 20, 30]
TILES = ["fdtr_upper", "fed12m", "ust2y", "ust10y", "ust30y", "s2s10s", "s5s30s", "real10y", "be10y", "move"]
MAX_LINES = 6       # one colour per series, never recycled

KEY_YIELDS = {
    "US Treasuries": [k for _, _, k in CURVE_H15],
    "TIPS": [k for _, _, k in CURVE_REAL],
    "Global": ["de2y", "de10y", "uk2y", "uk10y", "jp2y", "jp10y"],
}
SLOPES = ["s2s5s", "s2s10s", "s5s30s", "s10s30s", "s3m10y", "real5s10s", "real10s20s"]
OIS = ["ois1m", "ois3m", "ois6m", "ois1y"]
INFLATION = {
    "Inflation": ["swap2y", "be5y", "be10y", "infl5y5y", "cpi", "core_cpi", "pce", "core_pce"],
    "TIPS": ["real5y", "real10y", "real20y"],
    "Nominal": ["ust5y", "ust10y", "ust20y"],
    "Energy": ["brent", "wti", "natgas"],
}
MONTHLY_NAMES = {k: f"{CATALOG[k].label} (monthly)" for k in ["cpi", "core_cpi", "pce", "core_pce"]}


def _cap(keys: list[str]) -> list[str]:
    if len(keys) > MAX_LINES:
        st.caption(f"Up to {MAX_LINES} series per chart: showing the first {MAX_LINES} selected.")
    return keys[:MAX_LINES]


# --------------------------------------------------------------------------- #
# Curve & Fed                                                                   #
# --------------------------------------------------------------------------- #
def _curve_points(df, grid, date):
    return [(lab, yrs, df[k].get(date)) for lab, yrs, k in grid if pd.notna(df[k].get(date))]


def _curve_chart(df: pd.DataFrame, asof, ref, extra, show_real: bool) -> tuple[go.Figure, str]:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.66, 0.34], vertical_spacing=0.15,
                        subplot_titles=("Yield (%)", f"Change {ref:%d %b %Y} to {asof:%d %b %Y} (bp)"))
    dates = [(asof, "solid", 1.0), (ref, "dash", 0.8)] + ([(extra, "dot", 0.7)] if extra is not None else [])
    layers = [("Nominal (H.15)", CURVE_H15, SERIES[0])] + ([("Real (TIPS)", CURVE_REAL, SERIES[1])] if show_real else [])
    for name, grid, color in layers:
        for d, dash, op in dates:
            pts = _curve_points(df, grid, d)
            fig.add_trace(go.Scatter(x=[p[1] for p in pts], y=[p[2] for p in pts], mode="lines+markers",
                                     name=f"{name} {d:%d %b %Y}", opacity=op, text=[p[0] for p in pts],
                                     line=dict(color=color, width=2, dash=dash), marker=dict(size=7),
                                     hovertemplate="%{text}: %{y:.2f}%<extra>" + f"{name} {d:%d %b %Y}</extra>"),
                          row=1, col=1)
        now, then = {p[0]: p for p in _curve_points(df, grid, asof)}, {p[0]: p for p in _curve_points(df, grid, ref)}
        common = [t for t in now if t in then]
        deltas = [round((now[t][2] - then[t][2]) * 100) for t in common]
        # Proportional maturity axis: bars are narrow at the short end so 1M-1Y stay readable;
        # value labels only from 2Y (short-end values are in the hover).
        offset = 0 if name.startswith("Nominal") else 0.6
        widths = [0.12 if now[t][1] < 2 else 0.55 for t in common]
        fig.add_trace(go.Bar(x=[now[t][1] + (offset if now[t][1] >= 2 else 0.14 * bool(offset)) for t in common],
                             y=deltas, width=widths, name=f"{name} change",
                             marker=dict(color=color, line=dict(width=0)), showlegend=False,
                             text=[f"{d:+d}" if now[t][1] >= 2 else "" for t, d in zip(common, deltas)],
                             textposition="outside", cliponaxis=False,
                             customdata=common, hovertemplate="%{customdata}: %{y:+d} bp<extra>" + name + "</extra>"),
                      row=2, col=1)
    n_now, n_ref = dict((p[0], p[2]) for p in _curve_points(df, CURVE_H15, asof)), \
        dict((p[0], p[2]) for p in _curve_points(df, CURVE_H15, ref))
    d2, d10 = (n_now["2Y"] - n_ref["2Y"]) * 100, (n_now["10Y"] - n_ref["10Y"]) * 100
    label = (f"Nominal curve: {an.classify_curve_move(d2, d10)}  |  2Y {d2:+.0f} bp, 10Y {d10:+.0f} bp, "
             f"2s10s {d10 - d2:+.0f} bp")
    style_figure(fig, height=640, title=label)
    fig.update_layout(hovermode="closest", legend=dict(y=-0.1, yanchor="top"), margin=dict(t=80))
    fig.update_xaxes(tickvals=TENOR_TICKS, ticktext=[f"{t}Y" for t in TENOR_TICKS], range=[-0.5, 31.5])
    fig.update_xaxes(title=dict(text="maturity (years, proportional scale)", font=dict(color="#000000", size=14)),
                     row=2, col=1)
    fig.update_yaxes(title=dict(text="%", font=dict(color="#000000", size=14)), row=1, col=1)
    fig.update_yaxes(title=dict(text="bp", font=dict(color="#000000", size=14)), zeroline=True,
                     zerolinecolor=CONTEXT, row=2, col=1)
    for ann in fig.layout.annotations:
        ann.update(font=dict(family="Georgia, serif", size=14, color="#52321E"), x=0, xanchor="left", yshift=6)
    return fig, label


def _curve_and_fed(df, asof, ref):
    section("US Treasury curve")
    c1, c2 = st.columns([1, 1])
    with c1:
        others = [d for d in df.index if d < asof and d != ref]
        extra = st.selectbox("Add a third date (optional)", [None] + others[::-1], key="r_curve_extra",
                             format_func=lambda d: "None" if d is None else f"{d:%d %b %Y}")
    with c2:
        st.markdown('<div style="height:1.9rem"></div>', unsafe_allow_html=True)
        show_real = st.checkbox("Show TIPS real yields (5Y, 10Y, 20Y)", value=False, key="r_curve_real")
    fig, _ = _curve_chart(df, asof, ref, extra, show_real)
    render(fig, "r_curve")

    left, right = st.columns(2)
    with left:
        section("Key yields")
        keys = _cap(family_picker(KEY_YIELDS, ["ust2y", "ust10y"], "r_ky")) or ["ust10y"]
        render(time_chart(df, keys, ref, asof, height=420), "r_yields_chart")
    with right:
        section("Curve slopes")
        pick = st.pills("Slopes (bp)", SLOPES, selection_mode="multi", default=["s2s10s", "s3m10y"], key="r_slopes",
                        format_func=lambda k: CATALOG[k].label, label_visibility="collapsed")
        keys = _cap([k for k in SLOPES if k in (pick or [])]) or ["s2s10s"]
        render(time_chart(df, keys, ref, asof, hlines=[(0, "inverted below 0")], height=420), "r_slopes_chart")

    section("Fed policy and market pricing")
    left, right = st.columns(2)
    with left:
        chart_title("Fed funds target (upper bound) and SOFR")
        st.markdown('<div style="height:2.75rem"></div>', unsafe_allow_html=True)
        keys = ["fdtr_upper", "sofr"]
        render(time_chart(df, keys, ref, asof, step_keys=("fdtr_upper",), height=420), "r_policy")
    with right:
        chart_title("SOFR OIS rates")
        pick = st.pills("OIS tenors", OIS, selection_mode="multi", default=["ois3m", "ois1y"], key="r_ois_pick",
                        format_func=lambda k: CATALOG[k].label.replace("SOFR OIS ", ""), label_visibility="collapsed")
        keys = list(pick) or ["ois1y"]
        render(time_chart(df, keys, ref, asof, height=420), "r_ois")


# --------------------------------------------------------------------------- #
# Inflation                                                                     #
# --------------------------------------------------------------------------- #
def _inflation(df, macro, asof, ref):
    section("Inflation, real and nominal yields, energy")
    keys = _cap(family_picker(INFLATION, ["be5y", "be10y", "infl5y5y", "cpi"], "r_inf"))
    combo = df.join(macro, how="outer")
    rates = [k for k in keys if CATALOG[k].level_fmt == "pct"]
    oil = [k for k in keys if k in ("brent", "wti")]
    gas = [k for k in keys if k == "natgas"]
    groups, titles = [], []
    for g, t in ((rates, "Yields, breakevens, inflation swaps and realised inflation (%)"),
                 (oil, "Crude oil (USD/bbl)"), (gas, "Henry Hub natural gas (USD/MMBtu)")):
        if g:
            groups.append(g)
            titles.append(t)
    if not groups:
        st.info("Select at least one series in the menus above.")
        return
    heights = [0.62] + [0.38 / (len(groups) - 1)] * (len(groups) - 1) if len(groups) > 1 else None
    fig = panels(combo, groups, ref, asof, titles=titles, heights=heights,
                 height_per_panel=520 if len(groups) == 1 else 260, names=MONTHLY_NAMES,
                 hlines={1: [(2, "2% Fed target")]} if any(k in macro.columns for k in rates) else None)
    render(fig, "r_inflation")


def _carry_duration(df, asof, ref):
    section("Treasury total return by maturity bucket")
    options = UST_BUCKETS + ["tsy_tr"]
    palette = dict(zip(options, RAMP + [SERIES[0]]))
    pick = st.pills("Buckets", options, selection_mode="multi", default=options, key="r_bucket_pick",
                    format_func=lambda k: CATALOG[k].label, label_visibility="collapsed")
    keys = [k for k in options if k in (pick or [])] or ["tsy_tr"]
    colors = [palette[k] for k in keys]
    fig = time_chart(df, keys, ref, asof, mode="rebased", colors=colors, height=460)
    mark_date(fig, ref, "Start = 100")
    render(fig, "r_buckets")

    left, right = st.columns(2)
    window = df.loc[ref:asof]
    with left:
        chart_title("Return vs volatility over the period")
        fig = go.Figure()
        for i, k in enumerate(keys):
            s = window[k].dropna()
            if len(s) < 5:
                continue
            ret, vol = (s.iloc[-1] / s.iloc[0] - 1) * 100, an.ann_vol(s)
            fig.add_trace(go.Scatter(x=[vol], y=[ret], mode="markers+text", name=CATALOG[k].label,
                                     text=[CATALOG[k].label], textposition="top center",
                                     textfont=dict(size=12, color="#000000"),
                                     marker=dict(size=13, color=colors[i], line=dict(color="#F6F1E7", width=2)),
                                     hovertemplate=f"{CATALOG[k].label}: return %{{y:+.2f}}%, vol %{{x:.2f}}%"
                                                   "<extra></extra>", showlegend=False))
        style_figure(fig, height=400)
        fig.update_layout(hovermode="closest")
        fig.update_xaxes(title=dict(text="annualised volatility (%)", font=dict(color="#000000", size=14)),
                         showgrid=True, gridcolor="#E6DDCD")
        fig.update_yaxes(title=dict(text="total return over the period (%)", font=dict(color="#000000", size=14)),
                         zeroline=True, zerolinecolor=CONTEXT)
        render(fig, "r_ret_vol")
    with right:
        chart_title("Drawdown from the running peak (%)")
        fig = go.Figure()
        for i, k in enumerate(keys):
            dd = an.drawdown(window[k])
            fig.add_trace(go.Scatter(x=dd.index, y=dd.values, mode="lines", name=CATALOG[k].label,
                                     line=dict(color=colors[i], width=2.2),
                                     hovertemplate=CATALOG[k].label + ": %{y:.2f}%<extra></extra>"))
        style_figure(fig, height=400)
        fig.update_yaxes(title=dict(text="% below peak (within the window)", font=dict(color="#000000", size=14)))
        render(fig, "r_dd")


def render_tab(data: dict, df: pd.DataFrame, end: pd.Timestamp, start: pd.Timestamp) -> None:
    render_tiles([series_tile(k, df, end, start) for k in TILES])
    part = st.radio("Section", SECTIONS, horizontal=True, key="rates_section", label_visibility="collapsed")
    if part == "Curve & Fed":
        _curve_and_fed(df, end, start)
    elif part == "Inflation":
        _inflation(df, data["macro"], end, start)
    else:
        _carry_duration(df, end, start)
