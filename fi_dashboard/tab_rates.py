"""Tab 2 - Rates & Fed: curve comparison, Fed vs market pricing, curve slopes, time series."""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from . import analytics as an
from .catalog import CURVE_LEGS, CURVES, SLOPES, TIMESERIES_GROUPS, TIMESERIES_PRESETS
from .charts import compare_block, level_bars, method_note, sources_note
from .components import render_tiles, series_tile, tile_html
from .formatting import change_rgb, fmt_change, rgb_hex
from .theme import SERIES, style_figure

TENOR_ORDER = ["1M", "3M", "6M", "1Y", "2Y", "5Y", "7Y", "10Y", "20Y", "30Y"]
LAYER_COLOR = {"Nominal": SERIES[0], "Real (TIPS)": SERIES[1], "Breakeven": SERIES[2]}
DASHES = ["solid", "dash", "dot", "dashdot"]
FFZ6_MONTH = pd.Timestamp("2026-12-15")   # mid-point of the December 2026 contract month


def _fed_range_tile(ts: pd.DataFrame, asof: pd.Timestamp) -> str:
    lo, hi = ts["fdtr_lower"].get(asof), ts["fdtr_upper"].get(asof)
    level = "N/A" if pd.isna(lo) or pd.isna(hi) else f"{lo:.2f}% - {hi:.2f}%"
    chg = an.change(ts["fdtr_upper"], asof, "prev", "fdtr_upper")
    rgb = change_rgb("fdtr_upper", chg.value)
    txt = fmt_change("fdtr_upper", chg.value) + (f"  vs {chg.base_date:%d %b}" if chg.base_date is not None else "")
    return tile_html("Fed funds target range", level, txt, rgb_hex(rgb) if rgb else None,
                     "FDTRFTRL Index / FDTR Index", "FOMC target range, lower and upper bounds")


def _curve_points(ts: pd.DataFrame, layer: str, date: pd.Timestamp) -> list[tuple[str, float]]:
    return [(lab, ts[key].get(date)) for lab, _, key in CURVES[layer] if pd.notna(ts[key].get(date))]


# --------------------------------------------------------------------------- #
# Chart 1 - yield-curve comparison                                             #
# --------------------------------------------------------------------------- #
def _curve_chart(ts: pd.DataFrame, asof: pd.Timestamp, dates: list[pd.Timestamp], compare: pd.Timestamp,
                 layers: list[str]) -> tuple[go.Figure, list[str]]:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.66, 0.34], vertical_spacing=0.07,
                        subplot_titles=("Yield curves (%)", f"Change {compare:%d %b} -> {asof:%d %b} (bp)"))
    diagnostics = []
    for layer in layers:
        family = "Nominal" if layer.startswith("Nominal") else layer
        color = LAYER_COLOR[family]
        for i, d in enumerate(sorted(dates, reverse=True)):
            pts = _curve_points(ts, layer, d)
            if not pts:
                continue
            fig.add_trace(go.Scatter(
                x=[p[0] for p in pts], y=[p[1] for p in pts], mode="lines+markers",
                name=f"{family} {d:%d %b %Y}", legendgroup=family,
                line=dict(color=color, width=2, dash=DASHES[min(i, 3)]),
                marker=dict(size=8 if i == 0 else 6, color=color, opacity=1 if i == 0 else 0.7),
                opacity=1 if i == 0 else 0.75,
                hovertemplate="%{x}: %{y:.2f}%<extra>" + f"{family} {d:%d %b}" + "</extra>",
            ), row=1, col=1)

        now = dict(_curve_points(ts, layer, asof))
        then = dict(_curve_points(ts, layer, compare))
        tenors = [t for t in TENOR_ORDER if t in now and t in then]
        deltas = [round((now[t] - then[t]) * 100) for t in tenors]
        fig.add_trace(go.Bar(
            x=tenors, y=deltas, name=f"{family} change", legendgroup=family, showlegend=False,
            marker=dict(color=color, line=dict(width=0)), text=[f"{d:+d}" if d else "0" for d in deltas],
            textposition="outside", textfont=dict(size=10), cliponaxis=False,
            hovertemplate="%{x}: %{y:+d} bp<extra>" + family + "</extra>",
        ), row=2, col=1)

        front, back = CURVE_LEGS[layer]
        if front in now and front in then and back in now and back in then:
            d_f, d_b = (now[front] - then[front]) * 100, (now[back] - then[back]) * 100
            diagnostics.append(
                f"<b>{family}</b>: {an.classify_curve_move(d_f, d_b)} &nbsp;|&nbsp; {front} {d_f:+.0f} bp, "
                f"{back} {d_b:+.0f} bp, {front}/{back} slope {d_b - d_f:+.0f} bp")

    fig.update_xaxes(categoryorder="array", categoryarray=TENOR_ORDER, type="category")
    fig.update_layout(barmode="group", bargap=0.35, bargroupgap=0.08)
    style_figure(fig, height=600)
    fig.update_layout(hovermode="closest", margin=dict(t=30, b=10),
                      legend=dict(orientation="h", y=-0.08, yanchor="top", x=0))
    fig.update_yaxes(ticksuffix="%", row=1, col=1)
    fig.update_yaxes(ticksuffix=" bp", zeroline=True, zerolinecolor="#B5A792", row=2, col=1)
    for ann in fig.layout.annotations:
        ann.update(font=dict(family="Georgia, serif", size=13, color="#6E4B2E"), x=0, xanchor="left")
    return fig, diagnostics


# --------------------------------------------------------------------------- #
# Chart 2 - Fed vs market                                                       #
# --------------------------------------------------------------------------- #
def _fed_vs_market(ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp) -> go.Figure:
    hist = ts.loc[start:asof]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=hist.index, y=hist["fdtr_upper"], mode="lines", line=dict(width=0, shape="hv"),
                             showlegend=False, hoverinfo="skip"))
    fig.add_trace(go.Scatter(x=hist.index, y=hist["fdtr_lower"], mode="lines", line=dict(width=0, shape="hv"),
                             fill="tonexty", fillcolor="rgba(181,167,146,0.35)", name="Fed target range",
                             hovertemplate="Target range lower bound %{y:.2f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=hist.index, y=hist["effr"], mode="lines+markers", name="EFFR",
                             line=dict(color=SERIES[0], width=2), marker=dict(size=7),
                             hovertemplate="EFFR %{y:.2f}%<extra></extra>"))
    fig.add_trace(go.Scatter(x=hist.index, y=hist["sofr"], mode="lines+markers", name="SOFR",
                             line=dict(color=SERIES[1], width=2), marker=dict(size=7),
                             hovertemplate="SOFR %{y:.2f}%<extra></extra>"))

    horizons = [("Spot SOFR", 0, "sofr"), ("OIS 1M", 1, "ois1m"), ("OIS 3M", 3, "ois3m"),
                ("OIS 6M", 6, "ois6m"), ("OIS 1Y", 12, "ois1y")]
    xs, ys, names = [], [], []
    for name, months, key in horizons:
        v = ts[key].get(asof)
        if pd.notna(v):
            xs.append(asof + pd.DateOffset(months=months))
            ys.append(v)
            names.append(name)
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines+markers", name="SOFR OIS (term rate)",
                             line=dict(color=SERIES[2], width=2, dash="dash"), marker=dict(size=8),
                             text=names, hovertemplate="%{text}: %{y:.2f}%<extra></extra>"))
    ff = ts["ffz6"].get(asof)
    if pd.notna(ff) and FFZ6_MONTH > asof:
        fig.add_trace(go.Scatter(x=[FFZ6_MONTH], y=[ff], mode="markers", name="FFZ6 implied (Dec-26 avg EFFR)",
                                 marker=dict(color=SERIES[3], size=11, symbol="diamond"),
                                 hovertemplate="FFZ6 implied %{y:.2f}%<extra></extra>"))
    fig.add_vline(x=asof, line=dict(color="#B5A792", width=1))
    style_figure(fig, height=400, title="Fed vs market pricing (%)")
    fig.update_layout(hovermode="closest", legend=dict(y=-0.25, yanchor="top"))
    fig.update_yaxes(ticksuffix="%")
    return fig


def render(ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp) -> None:
    st.markdown("## Policy rates and money markets")
    method_note("Level on the as-of date, change versus the previous observation and since the start of the "
                "period. Fed priced, next 12M = "
                "1Y SOFR OIS minus SOFR: the average change in the overnight rate priced over the coming year.")
    tiles = [_fed_range_tile(ts, asof)] + [series_tile(k, ts, asof, start) for k in ["effr", "sofr", "ois1y", "ffz6", "fed12m"]]
    render_tiles(tiles)

    dates = [d for d in ts.index if d <= asof]

    # ---- Chart 1 -------------------------------------------------------------
    st.markdown("## US Treasury curve")
    c1, c2, c3 = st.columns([1.3, 2.2, 1.2])
    with c1:
        nominal_src = st.radio("Nominal source", ["On-the-run generics", "H.15 constant maturity"],
                               help="H.15: Fed constant-maturity yields, 1M-30Y. On-the-run: Bloomberg "
                                    "generic tradable benchmarks (GTx Govt), 2Y-30Y. The two are never mixed.")
        show_real = st.checkbox("Real (TIPS)", value=False)
        show_be = st.checkbox("Breakeven", value=False)
    with c2:
        # Default curves: as-of date, previous observation and the start of the period (From).
        default = list(dict.fromkeys([dates[-1]] + ([dates[-2]] if len(dates) > 1 else [])
                                     + ([start] if start < asof else [])))
        picked = st.multiselect("Curves to display (max 4)", dates, default=default, max_selections=4,
                                format_func=lambda d: f"{d:%d %b %Y}", key=f"rates_curves_{asof:%Y%m%d}_{start:%Y%m%d}")
    with c3:
        older = [d for d in dates if d < asof]
        compare = st.selectbox("Change vs", older, index=older.index(start) if start in older else 0,
                               format_func=lambda d: f"{d:%d %b %Y}",
                               key=f"rates_cmp_{asof:%Y%m%d}_{start:%Y%m%d}") if older else None
    layers = ["Nominal (H.15 CMT)" if nominal_src.startswith("H.15") else "Nominal (on-the-run)"]
    if show_real:
        layers.append("Real (TIPS)")
    if show_be:
        layers.append("Breakeven")

    if compare is None or not picked:
        st.info("At least two observation dates are needed to compare curves.")
    else:
        fig, diags = _curve_chart(ts, asof, picked, compare, layers)
        for d in diags:
            st.markdown(f'<div class="diag">{d}</div>', unsafe_allow_html=True)
        st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False})
        sources_note([key for layer in layers for _, _, key in CURVES[layer]],
                     "Breakevens are Bloomberg market tickers, not recomputed as nominal minus real. Move labels: "
                     "bull/bear = yields down/up on average; steepening/flattening = back-end leg minus front-end "
                     "leg, threshold 3 bp.")

    # ---- Charts 2 & 3 --------------------------------------------------------
    left, right = st.columns(2)
    with left:
        st.plotly_chart(_fed_vs_market(ts, asof, start), use_container_width=True, config={"displaylogo": False})
        sources_note(["fdtr_lower", "fdtr_upper", "effr", "sofr", "ois1m", "ois3m", "ois6m", "ois1y", "ffz6"],
                     "OIS points are plotted at the end of their tenor. An OIS rate is the average expected SOFR "
                     "over the whole tenor, so the dashed line is a smoothed path, not a forward curve. FFZ6 is "
                     "EFFR-based, SOFR OIS is SOFR-based.")
    with right:
        if compare is not None:
            st.plotly_chart(level_bars(ts, asof, compare, SLOPES, "Curve slopes (bp), label = change"),
                            use_container_width=True, config={"displaylogo": False})
            sources_note(SLOPES, "Fly positive = 5Y belly cheap versus the wings.")

    # ---- Chart 4 -------------------------------------------------------------
    st.markdown("## Compare series over time")
    universe = [k for group in TIMESERIES_GROUPS.values() for k in group]
    presets = {name: keys for name, (keys, _) in TIMESERIES_PRESETS.items()}
    compare_block(ts, asof, start, universe, presets, key="rates_ts", default_mode="Change")
