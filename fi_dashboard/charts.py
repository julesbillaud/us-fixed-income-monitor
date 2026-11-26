"""
Reusable, modular chart blocks shared by every tab.

  compare_block   any series on one time chart (Level / Change / Rebased, single chart or
                  one panel per series), with presets and free selection
  scatter_block   any series against any other (levels or observation-to-observation changes),
                  OLS beta shown only once enough observations exist
  corr_block      correlation matrix of observation-to-observation changes
  perf_bars       horizontal ranking of changes over a chosen period
  level_bars      levels on the as-of date versus a comparison date, labelled with the change

Rules shared by all blocks
  * one y-axis per plot (never a dual axis): incompatible units go to separate panels;
  * colours follow the series in a fixed order (validated palette, max 4 series per chart);
  * every chart ends with a light-grey "Sources" line listing the ticker | field or formula
    of every series it plots (hidden with the "Show tickers & methodology" toggle);
  * a series with no data in the window is listed, never estimated.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from . import analytics as an
from .catalog import CATALOG
from .formatting import NA, change_rgb, fmt_change, fmt_level, rgb_hex
from .theme import CONTEXT, SERIES, style_figure

MAX_SERIES = 4
PLOT_CONFIG = {"displaylogo": False}
PERIODS = ["Since start", "Prev. obs", "1W", "MTD", "6M", "YTD"]


# --------------------------------------------------------------------------- #
# Sources / methodology notes (light grey, can be switched off)                #
# --------------------------------------------------------------------------- #
def show_sources() -> bool:
    return st.session_state.get("show_sources", True)


def source_of(key: str) -> str:
    s = CATALOG[key]
    return s.source if s.source != "derived" else f"{s.formula} (derived)"


def method_note(text: str) -> None:
    if show_sources():
        st.markdown(f'<div class="section-note">{text}</div>', unsafe_allow_html=True)


def sources_note(keys: list[str], extra: str = "") -> None:
    if not show_sources():
        return
    parts = [f"{CATALOG[k].label} = {source_of(k)}" for k in dict.fromkeys(keys)]
    txt = "Sources: " + " &middot; ".join(parts)
    if extra:
        txt += f"<br>{extra}"
    st.markdown(f'<div class="src-note">{txt}</div>', unsafe_allow_html=True)


def _missing_note(ts: pd.DataFrame, keys: list[str]) -> None:
    empty = [k for k in keys if ts[k].dropna().empty]
    if empty:
        st.markdown('<div class="src-note">No data in the current export: '
                    + "; ".join(f"{CATALOG[k].label} ({source_of(k)})" for k in empty)
                    + ". Shown as soon as the series is exported.</div>", unsafe_allow_html=True)


def _date_ticks(fig: go.Figure, index: pd.Index) -> None:
    if 0 < len(index) <= 26:   # few observations: one tick per observation date
        fig.update_xaxes(tickvals=list(index), tickformat="%d %b %Y")


def _axis_suffix(key: str, mode: str) -> str:
    s = CATALOG[key]
    if mode == "Rebased (=100)":
        return ""
    if mode == "Change":
        return {"bp_from_pct": " bp", "bp": " bp", "pct": "%", "pts": " pts"}.get(
            s.change, {"ratio": "x", "yrs": " yrs"}.get(s.level_fmt, ""))
    return {"pct": "%", "bp": " bp", "ratio": "x", "yrs": " yrs"}.get(s.level_fmt, "")


def _unit_family(key: str, mode: str) -> str:
    """Two series can share one axis only if their family is identical."""
    s = CATALOG[key]
    if mode == "Rebased (=100)":
        return "index"
    if mode == "Change":
        return "bp" if s.change in ("bp_from_pct", "bp") else f"{s.change}:{s.level_fmt if s.change == 'abs' else ''}"
    return s.level_fmt


# --------------------------------------------------------------------------- #
# 1. Compare over time                                                         #
# --------------------------------------------------------------------------- #
def _transform(key: str, s: pd.Series, mode: str) -> tuple[list, list[str]]:
    if mode == "Level":
        return list(s.values), [fmt_level(key, v) for v in s.values]
    base = s.iloc[0]
    if mode == "Change":
        y = [an.to_change_units(key, v, base) for v in s.values]
        return y, [fmt_change(key, v) for v in y]
    y = [100 * v / base for v in s.values]
    return y, [f"{v:.2f} ({fmt_level(key, lv)})" for v, lv in zip(y, s.values)]


def compare_figure(ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp, keys: list[str], mode: str,
                   panels: bool) -> go.Figure:
    window = ts.loc[start:asof]
    keys = [k for k in keys if not window[k].dropna().empty]
    rows = len(keys) if panels else 1
    fig = make_subplots(rows=max(rows, 1), cols=1, shared_xaxes=True, vertical_spacing=0.06 if panels else 0,
                        subplot_titles=[f"{CATALOG[k].label} ({_axis_suffix(k, mode).strip() or 'level'})"
                                        for k in keys] if panels else None)
    for i, k in enumerate(keys):
        s = window[k].dropna()
        y, txt = _transform(k, s, mode)
        fig.add_trace(go.Scatter(
            x=s.index, y=y, mode="lines+markers", name=CATALOG[k].label, text=txt,
            line=dict(color=SERIES[i], width=2), marker=dict(size=7),
            hovertemplate=CATALOG[k].label + ": %{text}<extra></extra>"),
            row=i + 1 if panels else 1, col=1)
        if panels:
            fig.update_yaxes(ticksuffix=_axis_suffix(k, mode), row=i + 1, col=1)
    height = 200 * rows + 80 if panels else 430
    style_figure(fig, height=height)
    if not panels and keys:
        fig.update_yaxes(ticksuffix=_axis_suffix(keys[0], mode))
    if mode == "Change":
        fig.update_yaxes(zeroline=True, zerolinecolor=CONTEXT)
    if mode == "Rebased (=100)":
        for r in range(1, rows + 1):
            fig.add_hline(y=100, line=dict(color=CONTEXT, width=1), row=r, col=1)
    if panels:
        fig.update_layout(showlegend=False)
        for ann in fig.layout.annotations:
            ann.update(font=dict(family="Georgia, serif", size=12, color="#6E4B2E"), x=0, xanchor="left")
    _date_ticks(fig, window.index)
    return fig


def compare_block(ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp, universe: list[str],
                  presets: dict[str, list[str]], key: str, default_mode: str = "Level") -> None:
    """Window = the global analysis period [From, As of] chosen in the header."""
    c1, c2, c3, c4 = st.columns([1.4, 3.6, 1.3, 1.5])
    with c1:
        preset = st.selectbox("Preset", list(presets), key=f"{key}_preset",
                              help="Loads a set of series; you can then add or remove any series.")
    options = list(dict.fromkeys(universe + presets[preset]))
    with c2:
        keys = st.multiselect(f"Series (max {MAX_SERIES})", options, default=presets[preset][:MAX_SERIES],
                              max_selections=MAX_SERIES, key=f"{key}_series_{preset}",
                              format_func=lambda k: f"{CATALOG[k].label}  [{CATALOG[k].category}]")
    with c3:
        mode = st.radio("Mode", ["Level", "Change", "Rebased (=100)"], key=f"{key}_mode",
                        index=["Level", "Change", "Rebased (=100)"].index(default_mode),
                        help="Change: cumulative change since the first date shown, in bp for rates and "
                             "spreads, % for prices. Rebased: first date = 100, compares relative moves.")
    with c4:
        layout = st.radio("Layout", ["Single chart", "One panel per series"], key=f"{key}_layout")
    if not keys:
        st.info("Select at least one series.")
        return

    if all(ts.loc[start:asof, k].dropna().empty for k in keys):
        st.info("None of the selected series has data in the current export.")
        _missing_note(ts, keys)
        sources_note(keys)
        return
    panels = layout.startswith("One panel")
    if not panels and len({_unit_family(k, mode) for k in keys}) > 1:
        panels = True
        st.caption("The selected series are in different units: shown one panel per series "
                   "(a shared axis would be misleading). Use Rebased to put them on one chart.")
    if mode == "Rebased (=100)":
        bad = [k for k in keys if (ts.loc[start:asof, k].dropna() <= 0).any()]
        if bad:
            st.caption("Rebasing needs strictly positive levels: "
                       + ", ".join(CATALOG[k].label for k in bad) + " shown as change instead.")
            mode = "Change"
            panels = panels or len({_unit_family(k, mode) for k in keys}) > 1
    st.plotly_chart(compare_figure(ts, asof, start, keys, mode, panels),
                    use_container_width=True, config=PLOT_CONFIG, key=f"{key}_chart")
    _missing_note(ts, keys)
    sources_note(keys, f"Window {start:%d %b %Y} to {asof:%d %b %Y}. Change = level minus the first valid level "
                       "in the window; Rebased = 100 x level / first valid level. No value is interpolated.")


# --------------------------------------------------------------------------- #
# 2. Scatter                                                                    #
# --------------------------------------------------------------------------- #
MIN_REG_OBS = 10
RAMP = ["#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#104281"]   # sequential blue, old -> new


def scatter_block(ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp, universe: list[str],
                  default_x: str, default_y: str, key: str, title: str) -> None:
    c1, c2, c3 = st.columns([1, 1, 1.1])
    fmt = lambda k: f"{CATALOG[k].label}  [{CATALOG[k].category}]"
    with c1:
        x = st.selectbox("X axis", universe, index=universe.index(default_x), format_func=fmt, key=f"{key}_x")
    with c2:
        y = st.selectbox("Y axis", universe, index=universe.index(default_y), format_func=fmt, key=f"{key}_y")
    with c3:
        mode = st.radio("Points", ["Levels", "Changes between obs."], key=f"{key}_mode",
                        help="Changes are what matters for hedge ratios and betas; levels show the regime.")
    df = ts.loc[start:asof, [x, y]]
    if mode.startswith("Changes"):
        df = an.changes_between_obs(df, [x, y])
    df = df.dropna()

    fig = go.Figure()
    if df.empty:
        st.info("No common observations for these two series in the current export.")
        _missing_note(ts, [x, y])
        return
    n = len(df)
    colors = [RAMP[min(int(i * len(RAMP) / max(n, 1)), len(RAMP) - 1)] for i in range(n)]
    fig.add_trace(go.Scatter(x=df[x], y=df[y], mode="lines", line=dict(color=CONTEXT, width=1),
                             hoverinfo="skip", showlegend=False))
    fig.add_trace(go.Scatter(
        x=df[x], y=df[y], mode="markers+text" if n <= 12 else "markers",
        text=[f"{d:%d %b}" for d in df.index], textposition="top center", textfont=dict(size=10, color="#7A6A58"),
        marker=dict(size=11, color=colors, line=dict(color="#F6F1E7", width=2)), showlegend=False,
        customdata=[f"{d:%d %b %Y}" for d in df.index],
        hovertemplate="%{customdata}<br>" + CATALOG[x].label + ": %{x:.2f}<br>" + CATALOG[y].label
                      + ": %{y:.2f}<extra></extra>"))
    reg_txt = f"Regression shown from {MIN_REG_OBS} observations (currently {n})."
    if n >= MIN_REG_OBS:
        beta, alpha = np.polyfit(df[x], df[y], 1)
        r2 = np.corrcoef(df[x], df[y])[0, 1] ** 2
        xs = np.linspace(df[x].min(), df[x].max(), 20)
        fig.add_trace(go.Scatter(x=xs, y=alpha + beta * xs, mode="lines", line=dict(color=SERIES[1], width=2),
                                 name="OLS fit", hoverinfo="skip"))
        reg_txt = f"OLS: beta = {beta:.2f}, R² = {r2:.2f}, n = {n}."
    unit = (lambda k: _axis_suffix(k, "Change" if mode.startswith("Changes") else "Level").strip())
    style_figure(fig, height=420, title=title)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(title=dict(text=f"{CATALOG[x].label} ({unit(x) or 'level'})", font=dict(color="#7A6A58")),
                     showgrid=True, gridcolor="#E6DDCD")
    fig.update_yaxes(title=dict(text=f"{CATALOG[y].label} ({unit(y) or 'level'})", font=dict(color="#7A6A58")))
    st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG, key=f"{key}_chart")
    sources_note([x, y], "Darker points = more recent. " + reg_txt)


# --------------------------------------------------------------------------- #
# 3. Correlation matrix                                                         #
# --------------------------------------------------------------------------- #
MIN_CORR_OBS = 20


def corr_block(ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp, keys: list[str], key: str,
               title: str) -> None:
    window = ts.loc[start:asof, keys]
    chg = an.changes_between_obs(window, keys).iloc[1:]
    n = int(chg.dropna(how="all").shape[0])
    labels = [CATALOG[k].label for k in keys]
    if n < MIN_CORR_OBS:
        st.markdown(f"### {title}")
        st.info(f"Needs at least {MIN_CORR_OBS} observation-to-observation changes in the selected period; "
                f"it currently contains {n}. Choose an earlier 'From' date once the longer history is loaded.")
        sources_note(keys)
        return
    corr = chg.corr(min_periods=MIN_CORR_OBS)
    fig = go.Figure(go.Heatmap(
        z=corr.values, x=labels, y=labels, zmin=-1, zmax=1,
        colorscale=[[0, "#1f5aa6"], [0.5, "#EFE9DF"], [1, "#b23a3a"]],
        text=[[NA if pd.isna(v) else f"{v:.2f}" for v in row] for row in corr.values],
        texttemplate="%{text}", textfont=dict(size=10), hovertemplate="%{y} / %{x}: %{text}<extra></extra>",
        xgap=2, ygap=2, colorbar=dict(thickness=10)))
    style_figure(fig, height=480, title=title)
    fig.update_layout(hovermode="closest")
    fig.update_yaxes(autorange="reversed", gridcolor="rgba(0,0,0,0)")
    st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG, key=f"{key}_chart")
    sources_note(keys, f"Pearson correlation of observation-to-observation changes (bp, % or pts), "
                       f"{start:%d %b %Y} to {asof:%d %b %Y}, {n} changes. Changes, not levels, to avoid spurious correlation between trends.")


# --------------------------------------------------------------------------- #
# 4. Bars                                                                       #
# --------------------------------------------------------------------------- #
def period_controls(key: str, start: pd.Timestamp, default: str = "Since start") -> str:
    labels = {p: (f"Since start ({start:%d %b %Y})" if p == "Since start" else p) for p in PERIODS}
    c1, _ = st.columns([1, 1])
    with c1:
        return st.selectbox("Period", PERIODS, index=PERIODS.index(default), key=f"{key}_period",
                            format_func=lambda p: labels[p])


def perf_bars(ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp, keys: list[str], period: str,
              title: str) -> go.Figure:
    rows = []
    for k in keys:
        c = an.period_change(ts[k], asof, period, k, start)
        rows.append((k, c.value, c.base_date))
    valid = sorted([r for r in rows if r[1] is not None], key=lambda r: r[1])
    fig = go.Figure(go.Bar(
        y=[CATALOG[k].label for k, _, _ in valid], x=[v for _, v, _ in valid], orientation="h",
        marker=dict(color=[rgb_hex(change_rgb(k, v) or (181, 167, 146)) for k, v, _ in valid], line=dict(width=0)),
        text=[fmt_change(k, v) for k, v, _ in valid], textposition="outside", cliponaxis=False,
        customdata=[f"since {b:%d %b %Y}" for _, _, b in valid],
        hovertemplate="%{y}: %{text} %{customdata}<extra></extra>"))
    style_figure(fig, height=max(260, 34 * len(valid) + 90), title=title)
    fig.update_layout(hovermode="closest", bargap=0.35)
    vals = [v for _, v, _ in valid] or [0.0]
    lo, hi = min(min(vals), 0.0), max(max(vals), 0.0)
    pad = 0.35 * (hi - lo or 1.0)          # room for the outside labels on both sides
    suffix = _axis_suffix(valid[0][0], "Change") if valid else ""
    fig.update_xaxes(range=[lo - pad, hi + pad], ticksuffix=suffix, zeroline=True, zerolinecolor=CONTEXT,
                     showgrid=True, gridcolor="#E6DDCD")
    fig.update_yaxes(showgrid=False)
    return fig


def level_bars(ts: pd.DataFrame, asof: pd.Timestamp, compare: pd.Timestamp | None, keys: list[str], title: str,
               labels: list[str] | None = None, horizontal: bool = False) -> go.Figure:
    labels = labels or [CATALOG[k].label for k in keys]
    now = [ts[k].get(asof) for k in keys]
    fig = go.Figure()
    if compare is not None:
        then = [ts[k].get(compare) for k in keys]
        fig.add_trace(go.Bar(**({"y": labels, "x": then, "orientation": "h"} if horizontal else {"x": labels, "y": then}),
                             name=f"{compare:%d %b %Y}", marker=dict(color=CONTEXT, line=dict(width=0)),
                             text=[fmt_level(k, v) for k, v in zip(keys, then)], textposition="none",
                             hovertemplate="%{text}<extra>" + f"{compare:%d %b}" + "</extra>"))
        delta = [fmt_change(k, an.to_change_units(k, n, t)) if pd.notna(n) and pd.notna(t) else NA
                 for k, n, t in zip(keys, now, then)]
    else:
        delta = [fmt_level(k, v) for k, v in zip(keys, now)]
    fig.add_trace(go.Bar(**({"y": labels, "x": now, "orientation": "h"} if horizontal else {"x": labels, "y": now}),
                         name=f"{asof:%d %b %Y}", marker=dict(color=SERIES[0], line=dict(width=0)),
                         text=delta, textposition="outside", cliponaxis=False, textfont=dict(size=11),
                         customdata=[fmt_level(k, v) for k, v in zip(keys, now)],
                         hovertemplate="%{customdata}<extra>" + f"{asof:%d %b}" + "</extra>"))
    style_figure(fig, height=max(400, 34 * len(keys) + 120) if horizontal else 400, title=title)
    fig.update_layout(barmode="group", bargap=0.3, bargroupgap=0.06, hovermode="closest",
                      legend=dict(y=-0.12, yanchor="top"))
    axis = fig.update_xaxes if horizontal else fig.update_yaxes
    axis(ticksuffix=_axis_suffix(keys[0], "Level"), zeroline=True, zerolinecolor=CONTEXT,
         showgrid=True, gridcolor="#E6DDCD")
    if horizontal:
        fig.update_yaxes(showgrid=False, autorange="reversed")
    return fig
