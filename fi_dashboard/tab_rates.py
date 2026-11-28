"""
Tab 2 - Rates: US Treasury curve, Fed and money markets, 10Y decomposition and inflation,
carry versus duration, rates volatility and global yields, macro drivers.

Every chart compares series of one nature and one unit. Different units go to separate panels.
The reference date chosen in the header is the comparison curve, the base-100 date and the start
of every time window.
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from . import analytics as an
from .catalog import CATALOG, CURVE_H15, CURVE_REAL, UST_BUCKETS
from .charts import (mark_date, method_note, panels, question, render, scatter_changes, section,
                     sources_note, stats_caption, time_chart)
from .components import render_tiles, series_tile
from .theme import CONTEXT, RAMP, SERIES, style_figure

SECTIONS = ["Curve & Fed", "10Y & inflation", "Carry & duration", "Volatility & global", "Macro drivers"]
TENOR_TICKS = [1, 2, 5, 7, 10, 20, 30]


# --------------------------------------------------------------------------- #
# Curve & Fed                                                                   #
# --------------------------------------------------------------------------- #
def _curve_points(df, grid, date):
    return [(lab, yrs, df[k].get(date)) for lab, yrs, k in grid if pd.notna(df[k].get(date))]


def _curve_chart(df: pd.DataFrame, asof, ref, extra, show_real: bool) -> tuple[go.Figure, str]:
    fig = make_subplots(rows=2, cols=1, shared_xaxes=True, row_heights=[0.66, 0.34], vertical_spacing=0.08,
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
    label = (f"<b>{an.classify_curve_move(d2, d10)}</b> &nbsp;|&nbsp; 2Y {d2:+.0f} bp, 10Y {d10:+.0f} bp, "
             f"2s10s {d10 - d2:+.0f} bp")
    style_figure(fig, height=560)
    fig.update_layout(hovermode="closest", legend=dict(y=-0.1, yanchor="top"))
    fig.update_xaxes(tickvals=TENOR_TICKS, ticktext=[f"{t}Y" for t in TENOR_TICKS], range=[-0.5, 31.5])
    fig.update_xaxes(title=dict(text="maturity (years, proportional scale)", font=dict(color="#7A6A58", size=11)),
                     row=2, col=1)
    fig.update_yaxes(title=dict(text="%", font=dict(color="#7A6A58", size=11)), row=1, col=1)
    fig.update_yaxes(title=dict(text="bp", font=dict(color="#7A6A58", size=11)), zeroline=True,
                     zerolinecolor=CONTEXT, row=2, col=1)
    for ann in fig.layout.annotations:
        ann.update(font=dict(family="Georgia, serif", size=12, color="#6E4B2E"), x=0, xanchor="left")
    return fig, label


def _ois_strip(df, asof, ref) -> go.Figure:
    tenors = [(0, "sofr", "SOFR"), (1, "ois1m", "1M"), (3, "ois3m", "3M"), (6, "ois6m", "6M"), (12, "ois1y", "1Y")]
    fig = go.Figure()
    for d, dash, color in [(asof, "solid", SERIES[0]), (ref, "dash", CONTEXT)]:
        pts = [(m, df[k].get(d), lab) for m, k, lab in tenors if pd.notna(df[k].get(d))]
        fig.add_trace(go.Scatter(x=[p[0] for p in pts], y=[p[1] for p in pts], mode="lines+markers",
                                 name=f"{d:%d %b %Y}", text=[p[2] for p in pts],
                                 line=dict(color=color, width=2, dash=dash), marker=dict(size=8),
                                 hovertemplate="%{text}: %{y:.2f}%<extra>" + f"{d:%d %b %Y}</extra>"))
    lo, hi = df["fdtr_lower"].get(asof), df["fdtr_upper"].get(asof)
    if pd.notna(lo) and pd.notna(hi):
        fig.add_hrect(y0=lo, y1=hi, fillcolor="rgba(181,167,146,0.25)", line_width=0,
                      annotation_text="Fed target range (as of)", annotation_position="bottom right",
                      annotation_font=dict(size=10, color="#7A6A58"))
    style_figure(fig, height=360)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(tickvals=[0, 1, 3, 6, 12], ticktext=["spot", "1M", "3M", "6M", "1Y"],
                     title=dict(text="tenor (months)", font=dict(color="#7A6A58", size=11)))
    fig.update_yaxes(title=dict(text="%", font=dict(color="#7A6A58", size=11)))
    return fig


def _curve_and_fed(df, asof, ref):
    section("US Treasury curve")
    question("Did the curve shift in parallel, steepen or flatten since the reference date?")
    c1, c2 = st.columns([1, 1])
    with c1:
        others = [d for d in df.index if d < asof and d != ref]
        extra = st.selectbox("Add a third date (optional)", [None] + others[::-1], key="r_curve_extra",
                             format_func=lambda d: "None" if d is None else f"{d:%d %b %Y}")
    with c2:
        show_real = st.checkbox("Show TIPS real yields (5Y, 10Y, 20Y)", value=False, key="r_curve_real")
    fig, label = _curve_chart(df, asof, ref, extra, show_real)
    st.markdown(f'<div class="diag">Nominal curve: {label}</div>', unsafe_allow_html=True)
    render(fig, "r_curve")
    sources_note([k for _, _, k in CURVE_H15] + ([k for _, _, k in CURVE_REAL] if show_real else []),
                 "Fed H.15 constant-maturity yields only (no on-the-run generics mixed in). Maturity axis "
                 "proportional to time. Bull/bear = yields down/up; steepening = 10Y minus 2Y rises; threshold 3 bp.")

    left, right = st.columns(2)
    tenors = {lab: k for lab, _, k in CURVE_H15}
    with left:
        section("Key yields")
        question("How have the front end and the long end moved?")
        pick = st.multiselect("Maturities (H.15, %)", list(tenors), default=["2Y", "10Y"], max_selections=4,
                              key="r_yields")
        keys = [tenors[p] for p in pick] or ["ust10y"]
        fig = time_chart(df, keys, ref, asof)
        render(fig, "r_yields_chart")
        sources_note(keys)
    with right:
        section("Curve slopes")
        question("Is the curve steepening? Negative = inverted.")
        slopes = ["s2s10s", "s5s30s", "s10s30s", "s3m10y"]
        pick = st.multiselect("Slopes (bp)", slopes, default=["s2s10s", "s3m10y"], key="r_slopes",
                              format_func=lambda k: CATALOG[k].label)
        keys = pick or ["s2s10s"]
        fig = time_chart(df, keys, ref, asof, hlines=[(0, "inverted below 0")])
        render(fig, "r_slopes_chart")
        sources_note(keys)

    section("Fed policy and market pricing")
    left, right = st.columns(2)
    with left:
        question("Where are policy and overnight rates? (target range drawn as steps)")
        keys = ["fdtr_upper", "fdtr_lower", "effr", "sofr", "iorb"]
        fig = time_chart(df, keys, ref, asof, step_keys=("fdtr_upper", "fdtr_lower"),
                         colors=[CONTEXT, CONTEXT, SERIES[0], SERIES[1], SERIES[2]])
        render(fig, "r_policy")
        sources_note(keys)
    with right:
        question("What does the OIS curve price for the next 12 months?")
        render(_ois_strip(df, asof, ref), "r_ois")
        sources_note(["sofr", "ois1m", "ois3m", "ois6m", "ois1y", "fdtr_lower", "fdtr_upper"],
                     "An OIS rate is the AVERAGE expected SOFR over its tenor, not the rate at the end of it.")
    question("Change in the overnight rate priced over the next year (positive = hikes, negative = cuts)")
    fig = time_chart(df, ["fed12m"], ref, asof, hlines=[(0, "no change priced")], height=300)
    render(fig, "r_fed12m")
    sources_note(["fed12m"], "1Y SOFR OIS minus spot SOFR: average change over the year; the end-of-year rate "
                             "move is larger when a trend is priced.")


# --------------------------------------------------------------------------- #
# 10Y & inflation                                                               #
# --------------------------------------------------------------------------- #
def _ten_year(df, macro, asof, ref):
    tenor = st.radio("Tenor", ["10Y", "5Y"], horizontal=True, key="r_dec_tenor")
    nom, real, be = ("ust10y", "real10y", "be10y") if tenor == "10Y" else ("ust5y", "real5y", "be5y")
    synth, gap = ("be10y_synth", "be10y_gap") if tenor == "10Y" else ("be5y_synth", "be5y_gap")

    section(f"{tenor} nominal = real yield + breakeven")
    left, right = st.columns([1.4, 1])
    with left:
        question("Levels: what drives the nominal yield?")
        render(time_chart(df, [nom, real, be], ref, asof), "r_dec_levels")
        sources_note([nom, real, be])
    with right:
        question(f"Change since {ref:%d %b %Y} (bp)")
        vals = {k: an.change_since(df[k], asof, ref, k).value for k in (nom, real, be)}
        if None in vals.values():
            st.info("Missing value at one of the two dates.")
        else:
            resid = vals[nom] - vals[real] - vals[be]
            labels = [f"{tenor} nominal", "Real (TIPS)", "Breakeven", "Residual"]
            ys = [vals[nom], vals[real], vals[be], resid]
            fig = go.Figure(go.Bar(x=labels, y=ys, marker=dict(color=[SERIES[0], SERIES[1], SERIES[2], CONTEXT],
                                                                line=dict(width=0)),
                                   text=[f"{v:+.0f} bp" for v in ys], textposition="outside", cliponaxis=False,
                                   hovertemplate="%{x}: %{text}<extra></extra>"))
            style_figure(fig, height=360)
            fig.update_layout(hovermode="closest", bargap=0.4)
            fig.update_yaxes(title=dict(text="bp", font=dict(color="#7A6A58", size=11)), zeroline=True,
                             zerolinecolor=CONTEXT)
            render(fig, "r_dec_bars")
            method_note("Residual = nominal change minus real minus breakeven: the H.15 constant-maturity yield "
                        "and the TIPS / breakeven tickers are not the same bonds.")

    left, right = st.columns(2)
    with left:
        question("Which component carries the volatility? Rolling 26-observation std of changes (bp)")
        win = 26
        fig = go.Figure()
        for i, k in enumerate((nom, real, be)):
            vol = an.rolling_vol_bp(df.loc[:asof, k], k, win).loc[ref:]
            fig.add_trace(go.Scatter(x=vol.index, y=vol.values, mode="lines", name=CATALOG[k].label,
                                     line=dict(color=SERIES[i], width=2),
                                     hovertemplate=CATALOG[k].label + ": %{y:.1f} bp<extra></extra>"))
        style_figure(fig, height=340)
        fig.update_yaxes(title=dict(text="bp per observation", font=dict(color="#7A6A58", size=11)))
        render(fig, "r_dec_vol")
        sources_note([nom, real, be], "Standard deviation of observation-to-observation changes over the last 26 "
                                      "observations (26 weeks on the weekly grid).")
    with right:
        question("Market breakeven vs synthetic (nominal minus real)")
        fig = panels(df, [[synth, be], [gap]], ref, asof, titles=["Breakeven (%)", "Synthetic minus market (bp)"],
                     heights=[0.65, 0.35], height_per_panel=170, hlines={2: [(0, "")]})
        render(fig, "r_dec_synth")
        sources_note([synth, be, gap], "Differences come from mixing H.15 constant maturity with TIPS generics "
                                       "and from Bloomberg's breakeven method; the market ticker is the reference.")

    section("Inflation expectations vs realised inflation")
    question("Are market inflation expectations consistent with realised inflation?")
    combo = df.join(macro, how="outer")
    fig = panels(combo, [["swap2y", "be5y", "be10y", "infl5y5y"], ["cpi", "core_cpi", "core_pce"]], ref, asof,
                 titles=["Market pricing, weekly (%)", "Realised inflation, monthly, YoY (%)"],
                 height_per_panel=230, hlines={2: [(2, "Fed target 2%")]})
    render(fig, "r_infl")
    sources_note(["swap2y", "be5y", "be10y", "infl5y5y", "cpi", "core_cpi", "core_pce"],
                 "Two frequencies, two panels: market pricing is weekly, inflation prints are monthly and dated at "
                 "the end of the reference month.")

    section("Oil and breakevens")
    left, right = st.columns(2)
    with left:
        question("Brent and the 5Y breakeven over time")
        fig = panels(df, [["brent"], ["be5y"]], ref, asof, titles=["Brent (USD/bbl)", "5Y breakeven (%)"],
                     height_per_panel=170)
        render(fig, "r_oil_be")
        sources_note(["brent", "be5y"])
    with right:
        question("Weekly co-movement: Brent % change vs 5Y breakeven change (bp)")
        fig, stats = scatter_changes(df, "brent", "be5y", ref, asof, height=400)
        render(fig, "r_oil_be_sc")
        st.markdown(f'<div class="src-note">{stats_caption(stats, "brent", "be5y")}</div>', unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Carry & duration                                                              #
# --------------------------------------------------------------------------- #
def _carry_duration(df, asof, ref):
    section("Treasury total return by maturity bucket")
    question("Did carry (short buckets) or duration (long buckets) pay since the reference date?")
    keys = UST_BUCKETS + ["tsy_tr"]
    colors = RAMP + [SERIES[1]]
    fig = time_chart(df, keys, ref, asof, mode="rebased", colors=colors, height=420)
    mark_date(fig, ref, "Ref. = 100")
    render(fig, "r_buckets")
    sources_note(keys, "All indices rebased to 100 on the reference date. Blue shades from short (light) to long "
                       "(dark) maturity; orange = whole Treasury index.")

    left, right = st.columns(2)
    window = df.loc[ref:asof]
    with left:
        question("Return vs volatility over the period")
        fig = go.Figure()
        for i, k in enumerate(keys):
            s = window[k].dropna()
            if len(s) < 5:
                continue
            ret, vol = (s.iloc[-1] / s.iloc[0] - 1) * 100, an.ann_vol(s)
            fig.add_trace(go.Scatter(x=[vol], y=[ret], mode="markers+text", name=CATALOG[k].label,
                                     text=[CATALOG[k].label], textposition="top center",
                                     textfont=dict(size=10, color="#7A6A58"),
                                     marker=dict(size=13, color=colors[i], line=dict(color="#F6F1E7", width=2)),
                                     hovertemplate=f"{CATALOG[k].label}: return %{{y:+.2f}}%, vol %{{x:.2f}}%"
                                                   "<extra></extra>", showlegend=False))
        style_figure(fig, height=400)
        fig.update_layout(hovermode="closest")
        fig.update_xaxes(title=dict(text="annualised volatility (%)", font=dict(color="#7A6A58", size=11)),
                         showgrid=True, gridcolor="#E6DDCD")
        fig.update_yaxes(title=dict(text="total return over the period (%)", font=dict(color="#7A6A58", size=11)),
                         zeroline=True, zerolinecolor=CONTEXT)
        render(fig, "r_ret_vol")
        method_note("Volatility = annualised standard deviation of returns between observations in the window.")
    with right:
        question("Drawdown from the running peak (%)")
        fig = go.Figure()
        for i, k in enumerate(keys):
            dd = an.drawdown(window[k])
            fig.add_trace(go.Scatter(x=dd.index, y=dd.values, mode="lines", name=CATALOG[k].label,
                                     line=dict(color=colors[i], width=1.6),
                                     hovertemplate=CATALOG[k].label + ": %{y:.2f}%<extra></extra>"))
        style_figure(fig, height=400)
        fig.update_yaxes(title=dict(text="% below peak (within the window)", font=dict(color="#7A6A58", size=11)))
        render(fig, "r_dd")
        sources_note(keys)


# --------------------------------------------------------------------------- #
# Volatility & global                                                           #
# --------------------------------------------------------------------------- #
def _vol_global(df, asof, ref):
    section("Rates volatility vs equity volatility")
    left, right = st.columns([1.3, 1])
    with left:
        question("Does a rates-vol spike (MOVE) come with equity stress (VIX)?")
        fig = panels(df, [["ust10y"], ["move"], ["vix"]], ref, asof,
                     titles=["UST 10Y (%)", "MOVE, Treasury implied vol (index points)", "VIX, S&P 500 implied vol (index points)"],
                     height_per_panel=170)
        render(fig, "r_vol_panels")
        sources_note(["ust10y", "move", "vix"])
    with right:
        question("Weekly changes: VIX vs MOVE")
        fig, stats = scatter_changes(df, "vix", "move", ref, asof, height=520)
        render(fig, "r_vol_sc")
        st.markdown(f'<div class="src-note">{stats_caption(stats, "vix", "move")}</div>', unsafe_allow_html=True)

    section("Global government yields")
    left, right = st.columns([1.3, 1])
    with left:
        tenor = st.radio("Tenor", ["10Y", "2Y"], horizontal=True, key="r_glob_tenor")
        keys = ["ust10y", "de10y", "uk10y", "jp10y"] if tenor == "10Y" else ["ust2y", "de2y", "uk2y", "jp2y"]
        question(f"{tenor} yields: US vs Germany, UK, Japan")
        render(time_chart(df, keys, ref, asof), "r_glob")
        sources_note(keys, "US = Fed H.15 constant maturity; others = Bloomberg generic benchmarks.")
    with right:
        question("US-Bund 10Y spread and the dollar")
        fig = panels(df, [["ust_bund"], ["dxy"]], ref, asof, titles=["UST - Bund 10Y (bp)", "DXY (index points)"],
                     height_per_panel=200)
        render(fig, "r_bund_dxy")
        sources_note(["ust_bund", "dxy"])


# --------------------------------------------------------------------------- #
# Macro drivers                                                                 #
# --------------------------------------------------------------------------- #
def _macro(macro, asof, ref):
    m_ref = macro.index[macro.index.searchsorted(ref)] if (macro.index >= ref).any() else macro.index[0]
    st.markdown(f'<div class="section-note">Monthly data, dated at the end of the reference month. Window starts '
                f"at the first month-end on or after the reference date ({m_ref:%b %Y}).</div>",
                unsafe_allow_html=True)
    section("Labour market")
    question("Is the labour market cooling?")
    fig = panels(macro, [["nfp"], ["unemp"], ["claims_init"], ["claims_cont"]], m_ref, asof,
                 titles=["Nonfarm payrolls, monthly change (thousands)", "Unemployment rate (%)",
                         "Initial jobless claims (thousands)", "Continuing jobless claims (thousands)"],
                 bar_keys=("nfp",), height_per_panel=170)
    render(fig, "r_labour")
    sources_note(["nfp", "unemp", "claims_init", "claims_cont"], "Claims are weekly releases sampled at month-end.")

    left, right = st.columns(2)
    with left:
        section("Activity surveys")
        question("Expansion (> 50) or contraction (< 50)?")
        keys = ["ism_mfg", "ism_svc", "pmi_mfg_spg", "pmi_svc_spg"]
        render(time_chart(macro, keys, m_ref, asof, hlines=[(50, "50 = no change")]), "r_pmi")
        sources_note(keys, "S&P Global PMIs start in Nov-2023 in this export.")
    with right:
        section("Wages vs inflation")
        question("Are real wages growing?")
        fig = panels(macro, [["ahe", "cpi", "core_pce"], ["real_wage"]], m_ref, asof,
                     titles=["YoY (%)", "Real wage growth = AHE - CPI (pp)"], heights=[0.65, 0.35],
                     bar_keys=("real_wage",), height_per_panel=200, hlines={2: [(0, "")]})
        render(fig, "r_wages")
        sources_note(["ahe", "cpi", "core_pce"])

    section("Growth")
    question("Real GDP, quarter on quarter annualised (%)")
    q = macro[["gdp"]].dropna()
    fig = panels(q, [["gdp"]], m_ref, asof, titles=["GDP QoQ annualised (%), quarterly"], bar_keys=("gdp",),
                 height_per_panel=260)
    render(fig, "r_gdp")
    sources_note(["gdp"])


def render_tab(data: dict, df: pd.DataFrame, asof: pd.Timestamp, ref: pd.Timestamp) -> None:
    render_tiles([series_tile(k, df, asof, ref) for k in ["ust2y", "ust10y", "s2s10s", "real10y", "be10y",
                                                         "fed12m", "move"]])
    part = st.radio("Section", SECTIONS, horizontal=True, key="rates_section", label_visibility="collapsed")
    if part == "Curve & Fed":
        _curve_and_fed(df, asof, ref)
    elif part == "10Y & inflation":
        _ten_year(df, data["macro"], asof, ref)
    elif part == "Carry & duration":
        _carry_duration(df, asof, ref)
    elif part == "Volatility & global":
        _vol_global(df, asof, ref)
    else:
        _macro(data["macro"], asof, ref)
