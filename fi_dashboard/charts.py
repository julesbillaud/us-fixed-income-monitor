"""
Curated chart helpers. Every chart answers one question and only puts comparable series together.

Guard rails (enforced here, not left to the caller):
  * one y-axis per plot; series sharing it must have the same axis family (catalog `axis`),
    otherwise ValueError: the tab must use separate panels or rebase to 100;
  * rebased charts start every series at 100 on the SAME date (the reference date);
  * the unit is always printed on the y-axis (%, bp, base 100, index points, thousands...);
  * step series (Fed target) are drawn as steps; monthly series are labelled as monthly;
  * each chart can carry a light-grey source line (ticker | field or formula) and a warning
    when a series is still "to confirm" (toggle "Show tickers & methodology").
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
def show_sources() -> bool:
    return st.session_state.get("show_sources", True)


def section(title: str) -> None:
    st.markdown(f'<div class="section-title">{title}</div>', unsafe_allow_html=True)


def question(text: str) -> None:
    st.markdown(f'<div class="chart-q">{text}</div>', unsafe_allow_html=True)


def method_note(text: str) -> None:
    if show_sources():
        st.markdown(f'<div class="section-note">{text}</div>', unsafe_allow_html=True)


def sources_note(keys: list[str], extra: str = "") -> None:
    """Grey source line + an always-visible warning for series still to be confirmed on Bloomberg."""
    keys = list(dict.fromkeys(keys))
    pending = [k for k in keys if CATALOG[k].status == "to confirm"]
    if pending:
        st.markdown('<div class="warn-note">To confirm on Bloomberg: '
                    + "; ".join(f"{CATALOG[k].label} ({CATALOG[k].source})" for k in pending) + "</div>",
                    unsafe_allow_html=True)
    if show_sources():
        txt = "Sources: " + " &middot; ".join(f"{CATALOG[k].label} = {CATALOG[k].source}" for k in keys)
        st.markdown(f'<div class="src-note">{txt}{"<br>" + extra if extra else ""}</div>', unsafe_allow_html=True)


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
              step_keys=(), row=None, names=None, width=2) -> None:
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
    fig.update_yaxes(title=dict(text=axis_title(keys[0], mode), font=dict(color="#7A6A58", size=11)))
    for y, label in hlines:
        fig.add_hline(y=y, line=dict(color=CONTEXT, width=1), annotation_text=label,
                      annotation_font=dict(size=10, color="#7A6A58"), annotation_position="top left")
    if mode == "rebased":
        fig.add_hline(y=100, line=dict(color=CONTEXT, width=1))
    if mode == "change":
        fig.add_hline(y=0, line=dict(color=CONTEXT, width=1))
    return fig


def panels(df: pd.DataFrame, groups: list[list[str]], start, asof, titles: list[str], mode: str = "level",
           heights=None, height_per_panel: int = 230, bar_keys=(), step_keys=(), hlines=None,
           colors=None, modes: list[str] | None = None) -> go.Figure:
    """Stacked panels sharing the time axis; each panel has its own unit, y-axis and (optionally) mode."""
    modes = modes or [mode] * len(groups)
    n = len(groups)
    fig = make_subplots(rows=n, cols=1, shared_xaxes=True, vertical_spacing=0.08, subplot_titles=titles,
                        row_heights=heights)
    labelled = False
    for r, keys in enumerate(groups, start=1):
        mode = modes[r - 1]
        check_comparable(keys, mode)
        palette = colors or SERIES
        for i, k in enumerate(keys):             # colours restart in every panel
            color = palette[i % len(palette)]
            s, txt = _values(df, k, start, asof, mode)
            if s.empty:
                continue
            if k in bar_keys:
                fig.add_trace(go.Bar(x=s.index, y=s.values, name=CATALOG[k].label, text=txt, textposition="none",
                                     marker=dict(color=color, line=dict(width=0)), showlegend=False,
                                     hovertemplate=f"{CATALOG[k].label}: %{{text}}<extra></extra>"), row=r, col=1)
            else:
                fig.add_trace(go.Scatter(
                    x=s.index, y=s.values, mode="lines", name=CATALOG[k].label, text=txt, showlegend=False,
                    line=dict(color=color, width=2, shape="hv" if k in step_keys else "linear"),
                    hovertemplate=f"{CATALOG[k].label}: %{{text}}<extra></extra>"), row=r, col=1)
            if len(keys) > 1:                    # direct label at the end of each line, in text ink
                labelled = True
                fig.add_annotation(x=s.index[-1], y=s.values[-1], text=f"<b style='color:{color}'>&#9632;</b> "
                                   + CATALOG[k].label, showarrow=False, xanchor="left", xshift=6,
                                   font=dict(size=10, color="#4A3B2E"), row=r, col=1)
        fig.update_yaxes(title=dict(text=axis_title(keys[0], mode), font=dict(color="#7A6A58", size=11)),
                         row=r, col=1)
        if mode == "rebased":
            fig.add_hline(y=100, line=dict(color=CONTEXT, width=1), row=r, col=1)
        for y, label in (hlines or {}).get(r, []):
            fig.add_hline(y=y, line=dict(color=CONTEXT, width=1), row=r, col=1, annotation_text=label,
                          annotation_font=dict(size=10, color="#7A6A58"), annotation_position="top left")
    style_figure(fig, height=height_per_panel * n + 60)
    fig.update_layout(showlegend=False, margin=dict(r=150 if labelled else 10))
    for ann in fig.layout.annotations:
        if ann.text in titles:
            ann.update(font=dict(family="Georgia, serif", size=12, color="#6E4B2E"), x=0, xanchor="left")
    return fig


def mark_date(fig: go.Figure, date: pd.Timestamp, label: str = "Ref.") -> None:
    fig.add_vline(x=date, line=dict(color="#B5A792", width=1, dash="dot"))
    fig.add_annotation(x=date, y=1, yref="paper", text=label, showarrow=False, yanchor="bottom",
                       font=dict(size=10, color="#7A6A58"))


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
    fig.add_trace(go.Scatter(
        x=d[x], y=d[y], mode="markers", name="Observations",
        marker=dict(size=8, color=np.where(recent, SERIES[1], SERIES[0]), opacity=0.75,
                    line=dict(color="#F6F1E7", width=1)),
        customdata=[f"{t:%d %b %Y}" for t in d.index],
        hovertemplate="%{customdata}<br>" + CATALOG[x].label + ": %{x:.2f}<br>" + CATALOG[y].label
                      + ": %{y:.2f}<extra></extra>", showlegend=False))
    if "beta" in stats:
        xs = np.linspace(d[x].min(), d[x].max(), 20)
        fig.add_trace(go.Scatter(x=xs, y=alpha + stats["beta"] * xs, mode="lines", name="OLS fit",
                                 line=dict(color=CONTEXT, width=2), hoverinfo="skip", showlegend=False))
    style_figure(fig, height=height, title=title)
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(title=dict(text=f"{CATALOG[x].label}, change ({axis_title(x, 'change')})",
                                font=dict(color="#7A6A58", size=11)), showgrid=True, gridcolor="#E6DDCD",
                     zeroline=True, zerolinecolor=CONTEXT)
    fig.update_yaxes(title=dict(text=f"{CATALOG[y].label}, change ({axis_title(y, 'change')})",
                                font=dict(color="#7A6A58", size=11)), zeroline=True, zerolinecolor=CONTEXT)
    return fig, stats


def stats_caption(stats: dict, x: str, y: str) -> str:
    if "beta" not in stats:
        return f"Fewer than 10 observations in the window ({stats['n']}): no fit shown."
    return (f"Beta {stats['beta']:.2f} ({axis_title(y, 'change')} of {CATALOG[y].label} per "
            f"{axis_title(x, 'change')} of {CATALOG[x].label}) &middot; correlation {stats['corr']:.2f} "
            f"&middot; {stats['n']} observations. Orange = last 13 weeks.")
