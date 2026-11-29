"""
Curated chart helpers. Every chart answers one question and only puts comparable series together.

Guard rails (enforced here, not left to the caller):
  * one y-axis per plot; series sharing it must have the same axis family (catalog `axis`),
    otherwise ValueError: the tab must use separate panels or rebase to 100;
  * rebased charts start every series at 100 on the SAME date (the reference date);
  * the unit is always printed on the y-axis (%, bp, base 100, index points, thousands...);
  * step series (Fed target) are drawn as steps; monthly series are labelled as monthly;
  * tickers, formulas and methodology are documented in Methodology.xlsx, not on screen.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.subplots import make_subplots

from . import analytics as an
from .catalog import CATALOG
from .formatting import fmt_change, fmt_level
from .theme import CONTEXT, SERIES, style_figure

PLOT_CONFIG = {"displaylogo": False, "modeBarButtonsToRemove": ["lasso2d", "select2d"]}
AXIS_TITLE = {"pct": "%", "bp": "bp", "thousands": "thousands", "years": "years", "ratio": "x"}


# --------------------------------------------------------------------------- #
# Notes                                                                         #
# --------------------------------------------------------------------------- #
def section(title: str) -> None:
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)


def chart_title(text: str) -> None:
    """Centred dark-brown title placed directly above a chart."""
    st.markdown(f'<div class="chart-title">{text}</div>', unsafe_allow_html=True)


def render(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, use_container_width=True, config=PLOT_CONFIG, key=key)


# --------------------------------------------------------------------------- #
# Axis rules                                                                    #
# --------------------------------------------------------------------------- #
def axis_of(key: str, mode: str) -> str:
    if mode == "rebased":
        return "base100"
    if mode == "change":
        c = CATALOG[key].change
        return "bp" if c in ("bp", "bp_from_pct") else c
    return CATALOG[key].axis


def axis_title(key: str, mode: str) -> str:
    if mode == "rebased":
        return "base 100"
    if mode == "change":
        return {"bp": "bp", "bp_from_pct": "bp", "pct": "%", "pts": "points", "pp": "pp", "k": "thousands"}.get(
            CATALOG[key].change, CATALOG[key].unit)
    return AXIS_TITLE.get(CATALOG[key].axis, CATALOG[key].unit)


def check_comparable(keys: list[str], mode: str) -> None:
    axes = {axis_of(k, mode) for k in keys}
    if len(axes) > 1:
        raise ValueError(f"Series {keys} do not share one unit in mode '{mode}': {axes}")


# --------------------------------------------------------------------------- #
# Time charts                                                                   #
# --------------------------------------------------------------------------- #
def _values(df: pd.DataFrame, key: str, start, asof, mode: str) -> tuple[pd.Series, list[str]]:
    s = df.loc[start:asof, key].dropna()
    if mode == "rebased":
        s = an.rebase(df.loc[:asof, key], start)
        txt = [f"{v:.2f}" for v in s.values]
    elif mode == "change":
        if s.empty:
            return s, []
        base = s.iloc[0]
        s = pd.Series([an.to_change_units(key, v, base) for v in s.values], index=s.index)
        txt = [fmt_change(key, v) for v in s.values]
    else:
        txt = [fmt_level(key, v) for v in s.values]
    return s, txt


def add_lines(fig: go.Figure, df: pd.DataFrame, keys: list[str], start, asof, mode: str, colors=None,
              step_keys=(), row=None, names=None, width=2.6) -> None:
    colors = colors or SERIES
    for i, k in enumerate(keys):
        s, txt = _values(df, k, start, asof, mode)
        if s.empty:
            continue
        name = (names or {}).get(k, CATALOG[k].label)
        kw = dict(row=row, col=1) if row else {}
        fig.add_trace(go.Scatter(
            x=s.index, y=s.values, mode="lines", name=name, text=txt,
            line=dict(color=colors[i % len(colors)], width=width, shape="hv" if k in step_keys else "linear"),
            hovertemplate=f"{name}: %{{text}}<extra></extra>"), **kw)


def time_chart(df: pd.DataFrame, keys: list[str], start, asof, mode: str = "level", colors=None, step_keys=(),
               hlines=(), height: int = 380, title: str = "", names=None) -> go.Figure:
    check_comparable(keys, mode)
    fig = go.Figure()
    add_lines(fig, df, keys, start, asof, mode, colors, step_keys, names=names)
    style_figure(fig, height=height, title=title)
    fig.update_yaxes(title=dict(text=axis_title(keys[0], mode), font=dict(color="#000000", size=14)))
    for y, label in hlines:
        fig.add_hline(y=y, line=dict(color=CONTEXT, width=1), annotation_text=label,
                      annotation_font=dict(size=12, color="#000000"), annotation_position="top left")
    if mode == "rebased":
        fig.add_hline(y=100, line=dict(color=CONTEXT, width=1))
    if mode == "change":
        fig.add_hline(y=0, line=dict(color=CONTEXT, width=1))
    return fig


def panels(df: pd.DataFrame, groups: list[list[str]], start, asof, titles: list[str], mode: str = "level",
           heights=None, height_per_panel: int = 230, bar_keys=(), step_keys=(), hlines=None,
           colors=None, modes: list[str] | None = None, names: dict | None = None) -> go.Figure:
    """Stacked panels sharing the time axis; each panel has its own unit, y-axis and (optionally) mode."""
    modes = modes or [mode] * len(groups)
    n = len(groups)
    fig = make_subplots(rows=n, cols=1, shared_xaxes=True, vertical_spacing=0.14 if n > 1 else 0.08, subplot_titles=titles,
                        row_heights=heights)
    palette = colors or SERIES
    n_series = 0                              # one colour per series across all panels, never recycled
    for r, keys in enumerate(groups, start=1):
        mode = modes[r - 1]
        check_comparable(keys, mode)
        for k in keys:
            color = palette[n_series % len(palette)]
            n_series += 1
            s, txt = _values(df, k, start, asof, mode)
            if s.empty:
                continue
            label = (names or {}).get(k, CATALOG[k].label)
            if k in bar_keys:
                fig.add_trace(go.Bar(x=s.index, y=s.values, name=label, text=txt, textposition="none",
                                     marker=dict(color=color, line=dict(width=0)),
                                     hovertemplate=f"{label}: %{{text}}<extra></extra>"), row=r, col=1)
            else:
                fig.add_trace(go.Scatter(
                    x=s.index, y=s.values, mode="lines", name=label, text=txt,
                    line=dict(color=color, width=2.6, shape="hv" if k in step_keys else "linear"),
                    hovertemplate=f"{label}: %{{text}}<extra></extra>"), row=r, col=1)
        fig.update_yaxes(title=dict(text=axis_title(keys[0], mode), font=dict(color="#000000", size=14)),
                         row=r, col=1)
        if mode == "rebased":
            fig.add_hline(y=100, line=dict(color=CONTEXT, width=1), row=r, col=1)
        for y, label in (hlines or {}).get(r, []):
            fig.add_hline(y=y, line=dict(color=CONTEXT, width=1), row=r, col=1, annotation_text=label,
                          annotation_font=dict(size=12, color="#000000"), annotation_position="top left")
    style_figure(fig, height=height_per_panel * n + 110)
    fig.update_layout(showlegend=n_series > 1, margin=dict(t=95),
                      legend=dict(orientation="h", x=0, xanchor="left", y=0.995, yanchor="top", yref="container"))
    for ann in fig.layout.annotations:
        if ann.text in titles:
            ann.update(font=dict(family="Georgia, serif", size=15, color="#52321E"), x=0, xanchor="left", yshift=8)
    return fig


def mark_date(fig: go.Figure, date: pd.Timestamp, label: str = "Ref.") -> None:
    fig.add_vline(x=date, line=dict(color="#B5A792", width=1, dash="dot"))
    fig.add_annotation(x=date, y=1, yref="paper", text=label, showarrow=False, yanchor="bottom",
                       font=dict(size=12, color="#000000"))


# --------------------------------------------------------------------------- #
# Scatter of changes                                                            #
# --------------------------------------------------------------------------- #
def scatter_changes(df: pd.DataFrame, x: str, y: str, start, asof, height: int = 380,
                    title: str = "") -> tuple[go.Figure, dict]:
    """One point per observation: change in x vs change in y (display units), with OLS fit."""
    w = df.loc[start:asof, [x, y]].dropna()
    cx, cy = an.obs_changes(w[x], x), an.obs_changes(w[y], y)
    d = pd.concat([cx, cy], axis=1, keys=[x, y]).dropna()
    fig = go.Figure()
    stats = {"n": len(d)}
    if len(d) >= 10:
        beta, alpha = np.polyfit(d[x], d[y], 1)
        corr = float(np.corrcoef(d[x], d[y])[0, 1])
        stats.update(beta=float(beta), corr=corr)
    recent = d.index >= d.index.max() - pd.DateOffset(weeks=13) if len(d) else []
    for mask, name, color in ((~np.asarray(recent, dtype=bool), "Earlier weeks", SERIES[0]),
                              (np.asarray(recent, dtype=bool), "Last 13 weeks", SERIES[1])):
        part = d[mask] if len(d) else d
        fig.add_trace(go.Scatter(
            x=part[x], y=part[y], mode="markers", name=name,
            marker=dict(size=9, color=color, opacity=0.85, line=dict(color="#F6F1E7", width=1)),
            customdata=[f"{t:%d %b %Y}" for t in part.index],
            hovertemplate="%{customdata}<br>" + CATALOG[x].label + ": %{x:.2f}<br>" + CATALOG[y].label
                          + ": %{y:.2f}<extra></extra>"))
    if "beta" in stats:
        xs = np.linspace(d[x].min(), d[x].max(), 20)
        fig.add_trace(go.Scatter(x=xs, y=alpha + stats["beta"] * xs, mode="lines", name="OLS fit",
                                 line=dict(color=CONTEXT, width=2), hoverinfo="skip"))
    style_figure(fig, height=height, title=title)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(title=dict(text=f"{CATALOG[x].label}, change ({axis_title(x, 'change')})",
                                font=dict(color="#000000", size=14)), showgrid=True, gridcolor="#E6DDCD",
                     zeroline=True, zerolinecolor=CONTEXT)
    fig.update_yaxes(title=dict(text=f"{CATALOG[y].label}, change ({axis_title(y, 'change')})",
                                font=dict(color="#000000", size=14)), zeroline=True, zerolinecolor=CONTEXT)
    return fig, stats


def stats_caption(stats: dict, x: str, y: str) -> str:
    if "beta" not in stats:
        return f"Fewer than 10 observations in the window ({stats['n']}): no fit shown."
    return (f"Beta {stats['beta']:.2f} ({axis_title(y, 'change')} of {CATALOG[y].label} per "
            f"{axis_title(x, 'change')} of {CATALOG[x].label}) &middot; correlation {stats['corr']:.2f} "
            f"&middot; {stats['n']} observations. Orange = last 13 weeks.")
