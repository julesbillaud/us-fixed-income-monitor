"""KPI tiles, the change heatmap (HTML, so every cell keeps its own unit) and the input widgets
shared by every tab (start / end date pickers, series pickers grouped by family)."""

from __future__ import annotations

import calendar
import html

import pandas as pd
import streamlit as st

from . import analytics as an
from .catalog import CATALOG
from .data import month_obs
from .formatting import NA, change_rgb, fmt_change, fmt_level, rgb_hex

TILES_PER_ROW = 5          # identical tile width on every tab


# --------------------------------------------------------------------------- #
# Tiles                                                                         #
# --------------------------------------------------------------------------- #
def tile_html(label: str, level: str, chg: str, chg_color: str | None, since: str, source: str,
              help_text: str = "") -> str:
    return (f'<div class="tile" title="{html.escape(help_text)}">'
            f'<div class="tile-label">{html.escape(label)}</div>'
            f'<div class="tile-level">{html.escape(level)}</div>'
            f'<div class="tile-change" style="color:{chg_color or "#555555"}">{html.escape(chg)}</div>'
            f'<div class="tile-since">{html.escape(since)}</div></div>')


def series_tile(key: str, df: pd.DataFrame, end: pd.Timestamp, start: pd.Timestamp) -> str:
    """Level on the end date and change between the start and end dates.

    Monthly series: level and change use the last release dated on or before each date."""
    s = CATALOG[key]
    series = df[key].dropna()
    if s.freq == "M":           # monthly: release of the calendar month of each date, else the latest before
        e_d, s_d = month_obs(series, end), month_obs(series, start)
    else:
        e_d = series.index[series.index <= end].max() if (series.index <= end).any() else None
        s_d = series.index[series.index <= start].max() if (series.index <= start).any() else None
    level = NA if e_d is None or pd.isna(e_d) else fmt_level(key, series.loc[e_d])
    if e_d is not None and s_d is not None and s_d == e_d:
        chg = an.Change(0.0, s_d, 0)
    else:
        chg = an.change_since(series, e_d, s_d, key) if e_d is not None and s_d is not None else an.NA_CHANGE
    rgb = change_rgb(key, chg.value)
    if s.freq == "M" and chg.value is not None:
        since = f"since {s_d:%b %Y} release"
    else:
        since = f"since {start:%d %b %Y}"
    return tile_html(s.label, level, fmt_change(key, chg.value), rgb_hex(rgb) if rgb else None, since, s.source,
                     s.name)


def render_tiles(tiles: list[str]) -> None:
    for i in range(0, len(tiles), TILES_PER_ROW):
        row = tiles[i:i + TILES_PER_ROW]
        for col, t in zip(st.columns(TILES_PER_ROW), row):
            col.markdown(t, unsafe_allow_html=True)


# --------------------------------------------------------------------------- #
# Heatmap (horizons measured back from the end date only)                       #
# --------------------------------------------------------------------------- #
def _cell_style(key: str, value, score) -> str:
    rgb = change_rgb(key, value)
    if rgb is None or score is None:
        return ""
    alpha = min(abs(score) / an.SCORE_CAP, 1.0) * 0.85 + 0.08
    text = "#FFFFFF" if alpha > 0.55 else "#2B2118"
    return f"background: rgba({rgb[0]},{rgb[1]},{rgb[2]},{alpha:.2f}); color:{text};"


def heatmap_html(rows: dict[str, list[str]], df: pd.DataFrame, end: pd.Timestamp) -> str:
    src = False
    cols = an.HORIZONS
    head = "".join(f"<th>{h}</th>" for h in cols)
    out = ['<table class="hm"><thead><tr><th class="left">Indicator</th>'
           + ('<th class="left">Bloomberg source</th>' if src else "")
           + f'<th>Level</th><th title="Share of the past 3 years with a level at or below today">3Y pctile</th>'
           + f"{head}</tr></thead><tbody>"]
    span = (4 if src else 3) + len(cols)
    for category, keys in rows.items():
        out.append(f'<tr><td class="cat" colspan="{span}">{html.escape(category)}</td></tr>')
        for key in keys:
            s, series = CATALOG[key], df[key]
            cells = []
            for h in cols:
                chg = an.change(series, end, h, key)
                if chg.value is None:
                    cells.append(f'<td class="na">{NA}</td>')
                    continue
                score = an.move_score(chg, series, end, key)
                tip = (f"{s.label} {h}: {fmt_change(key, chg.value)} since {chg.base_date:%d %b %Y}"
                       + (f" | {score:+.1f} sd move vs 1Y realised vol" if score is not None else ""))
                style = _cell_style(key, chg.value, score)
                cls = "" if style else ' class="flat"'
                cells.append(f'<td{cls} style="{style}" title="{html.escape(tip)}">'
                             f"{fmt_change(key, chg.value)}</td>")
            pct = an.percentile(series, end)
            pct_txt = NA if pct is None else f"{pct:.0f}%"
            out.append(f'<tr><td class="name left" title="{html.escape(s.name)}">{html.escape(s.label)}</td>'
                       + (f'<td class="ticker">{html.escape(s.source)}</td>' if src else "")
                       + f'<td class="level">{fmt_level(key, series.get(end))}</td>'
                       + f'<td class="flat">{pct_txt}</td>{"".join(cells)}</tr>')
    out.append("</tbody></table>")
    return "".join(out)


# --------------------------------------------------------------------------- #
# Date picker: year -> month -> day                                             #
# --------------------------------------------------------------------------- #
def _closest(dates: list[pd.Timestamp], year: int, month: int | None, day: int, prefer_last: bool) -> pd.Timestamp:
    """Observation in the requested year (and month if it exists there) closest to the requested day."""
    in_year = [d for d in dates if d.year == year]
    months = sorted({d.month for d in in_year})
    m = month if month in months else (months[-1] if prefer_last else months[0])
    in_month = [d for d in in_year if d.month == m]
    return min(in_month, key=lambda d: abs(d.day - day))


def date_picker(label: str, dates: list[pd.Timestamp], default: pd.Timestamp, key: str,
                prefer_last: bool) -> pd.Timestamp:
    """Popover button showing the chosen date; inside, the years, then the months of that year,
    then the observation dates of that month. Only dates that exist in the data can be chosen.

    The chosen date lives in st.session_state[key]; the three radios only mirror it, so a change in
    the list of available dates (e.g. a new end date) never resets the choice."""
    ss = st.session_state
    ky, km, kd = f"{key}_y", f"{key}_m", f"{key}_d"
    if ss.get(key) not in dates:
        ss[key] = default if default in dates else dates[-1 if prefer_last else 0]
    chosen = ss[key]

    def on_year():
        ss[key] = _closest(dates, ss[ky], chosen.month, chosen.day, prefer_last)

    def on_month():
        ss[key] = _closest(dates, chosen.year, ss[km], chosen.day, prefer_last)

    def on_day():
        ss[key] = ss[kd]

    years = sorted({d.year for d in dates})
    months = sorted({d.month for d in dates if d.year == chosen.year})
    days = [d for d in dates if d.year == chosen.year and d.month == chosen.month]
    ss[ky], ss[km], ss[kd] = chosen.year, chosen.month, chosen

    st.markdown(f'<div class="hdr-label">{label}</div>', unsafe_allow_html=True)
    with st.popover(f"{chosen:%d %b %Y}", use_container_width=True):
        st.radio("Year", years, key=ky, horizontal=True, on_change=on_year)
        st.radio("Month", months, key=km, horizontal=True, on_change=on_month,
                 format_func=lambda m: calendar.month_abbr[m])
        st.radio("Day", days, key=kd, horizontal=True, on_change=on_day, format_func=lambda d: f"{d:%a %d}")
        st.caption("Friday closes (exchange-holiday repeats removed).")
    return chosen


# --------------------------------------------------------------------------- #
# Series picker grouped by family                                               #
# --------------------------------------------------------------------------- #
def family_picker(groups: dict[str, list[str]], default: list[str], key: str,
                  names: dict[str, str] | None = None) -> list[str]:
    """One drop-down button per family; each opens the list of its series as checkboxes."""
    names = names or {}
    chosen = []
    for col, (fam, keys) in zip(st.columns(len(groups)), groups.items()):
        n_on = sum(st.session_state.get(f"{key}_{k}", k in default) for k in keys)
        with col.popover(f"{fam} ({n_on})", use_container_width=True):
            for k in keys:
                if st.checkbox(names.get(k, CATALOG[k].label), value=k in default, key=f"{key}_{k}"):
                    chosen.append(k)
    return chosen
