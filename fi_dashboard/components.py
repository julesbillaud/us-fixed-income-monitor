"""Reusable HTML components: KPI tiles and the change heatmap."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from . import analytics as an
from .catalog import CATALOG, HEATMAP_HORIZONS
from .formatting import NA, change_rgb, fmt_change, fmt_level, rgb_hex


def _source_label(key: str) -> str:
    s = CATALOG[key]
    return s.source if s.source != "derived" else s.formula


def _show_sources() -> bool:
    return st.session_state.get("show_sources", True)


def tile_html(label: str, level: str, chg: str, chg_color: str | None, ticker: str, help_text: str = "",
              chg2: str = "", chg2_color: str | None = None) -> str:
    color = chg_color or "#7A6A58"
    ticker_html = f'<div class="tile-ticker">{html.escape(ticker)}</div>' if _show_sources() else ""
    chg2_html = (f'<div class="tile-change2" style="color:{chg2_color or "#7A6A58"}">{html.escape(chg2)}</div>'
                 if chg2 else "")
    return (
        f'<div class="tile" title="{html.escape(help_text)}">'
        f'<div class="tile-label">{html.escape(label)}</div>'
        f'<div class="tile-level">{html.escape(level)}</div>'
        f'<div class="tile-change" style="color:{color}">{html.escape(chg)}</div>'
        f"{chg2_html}{ticker_html}</div>"
    )


def series_tile(key: str, ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp | None = None) -> str:
    """Level, change versus the previous observation and change since the start of the period."""
    s = CATALOG[key]
    level = ts[key].get(asof)
    chg = an.change(ts[key], asof, "prev", key)
    rgb = change_rgb(key, chg.value)
    change_txt = fmt_change(key, chg.value)
    if chg.base_date is not None:
        change_txt += f"  vs {chg.base_date:%d %b}"
    chg2_txt, rgb2 = "", None
    if start is not None and start < asof and start != chg.base_date:
        since = an.change_since(ts[key], asof, start, key)
        chg2_txt = f"{fmt_change(key, since.value)}  since {start:%d %b}"
        rgb2 = change_rgb(key, since.value)
    return tile_html(s.label, fmt_level(key, level), change_txt, rgb_hex(rgb) if rgb else None,
                     _source_label(key), s.description, chg2_txt, rgb_hex(rgb2) if rgb2 else None)


def render_tiles(tiles: list[str]) -> None:
    cols = st.columns(len(tiles))
    for col, t in zip(cols, tiles):
        col.markdown(t, unsafe_allow_html=True)


def _cell_style(key: str, value, score) -> str:
    rgb = change_rgb(key, value)
    if rgb is None or score is None:
        return ""
    alpha = min(abs(score) / an.SCORE_CAP, 1.0) * 0.85 + 0.08
    text = "#FFFFFF" if alpha > 0.55 else "#2B2118"
    return f"background: rgba({rgb[0]},{rgb[1]},{rgb[2]},{alpha:.2f}); color:{text};"


def heatmap_html(rows: dict[str, list[str]], ts: pd.DataFrame, asof: pd.Timestamp,
                 start: pd.Timestamp | None = None) -> str:
    """Change heatmap. First column = change since the start of the analysis period (if any),
    then the fixed horizons 1W, MTD, 6M, YTD."""
    src = _show_sources()
    horizons = ([f"Since {start:%d %b}"] if start is not None and start < asof else []) + HEATMAP_HORIZONS
    head = "".join(f"<th>{h}</th>" for h in horizons)
    src_head = '<th class="left">Bloomberg source</th>' if src else ""
    out = [
        '<table class="hm"><thead><tr>'
        f'<th class="left">Indicator</th>{src_head}<th>Level</th>'
        f"{head}</tr></thead><tbody>"
    ]
    for category, keys in rows.items():
        out.append(f'<tr><td class="cat" colspan="{(3 if src else 2) + len(horizons)}">{html.escape(category)}</td></tr>')
        for key in keys:
            s = CATALOG[key]
            series = ts[key]
            level = series.get(asof)
            cells = []
            for h in horizons:
                chg = (an.change_since(series, asof, start, key) if h.startswith("Since")
                       else an.change(series, asof, h, key))
                if chg.value is None:
                    cells.append(f'<td class="na" title="No observation at the {h} base date">{NA}</td>')
                    continue
                score, method = an.move_score(chg, series, asof, key)
                tip = (f"{s.label} {h}: {fmt_change(key, chg.value)} since {chg.base_date:%d %b %Y}"
                       f" | {score:+.1f} sd move ({method})" if score is not None else "")
                style = _cell_style(key, chg.value, score)
                cls = "" if style else ' class="flat"'
                cells.append(f'<td{cls} style="{style}" title="{html.escape(tip)}">'
                             f"{fmt_change(key, chg.value)}</td>")
            lvl_cls = "level" if fmt_level(key, level) != NA else "na"
            out.append(
                f'<tr><td class="name left" title="{html.escape(s.description)}">{html.escape(s.label)}</td>'
                + (f'<td class="ticker">{html.escape(_source_label(key))}</td>' if src else "")
                + f'<td class="{lvl_cls}">{fmt_level(key, level)}</td>{"".join(cells)}</tr>'
            )
    out.append("</tbody></table>")
    return "".join(out)
