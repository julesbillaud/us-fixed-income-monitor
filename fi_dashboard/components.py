"""KPI tiles and the change heatmap (HTML, so every cell keeps its own unit)."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from . import analytics as an
from .catalog import CATALOG
from .charts import show_sources
from .formatting import NA, change_rgb, fmt_change, fmt_level, rgb_hex


def tile_html(label: str, level: str, chg: str, chg_color: str | None, source: str, help_text: str = "",
              chg2: str = "", chg2_color: str | None = None, warn: bool = False) -> str:
    src = f'<div class="tile-ticker">{html.escape(source)}</div>' if show_sources() else ""
    warn_html = '<div class="tile-ticker" style="color:#8C5A2B">to confirm</div>' if warn else ""
    chg2_html = (f'<div class="tile-change2" style="color:{chg2_color or "#7A6A58"}">{html.escape(chg2)}</div>'
                 if chg2 else "")
    return (f'<div class="tile" title="{html.escape(help_text)}">'
            f'<div class="tile-label">{html.escape(label)}</div>'
            f'<div class="tile-level">{html.escape(level)}</div>'
            f'<div class="tile-change" style="color:{chg_color or "#7A6A58"}">{html.escape(chg)}</div>'
            f"{chg2_html}{src}{warn_html}</div>")


def series_tile(key: str, df: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp | None) -> str:
    """Level, change vs the previous observation and change since the reference date."""
    s = CATALOG[key]
    prev = an.change(df[key], asof, "prev", key)
    rgb = change_rgb(key, prev.value)
    txt = fmt_change(key, prev.value) + (f"  vs {prev.base_date:%d %b}" if prev.base_date is not None else "")
    chg2, rgb2 = "", None
    if start is not None and start < asof:
        since = an.change_since(df[key], asof, start, key)
        chg2, rgb2 = f"{fmt_change(key, since.value)}  since {start:%d %b %y}", change_rgb(key, since.value)
    return tile_html(s.label, fmt_level(key, df[key].get(asof)), txt, rgb_hex(rgb) if rgb else None, s.source,
                     s.name, chg2, rgb_hex(rgb2) if rgb2 else None, warn=s.status == "to confirm")


def render_tiles(tiles: list[str]) -> None:
    for col, t in zip(st.columns(len(tiles)), tiles):
        col.markdown(t, unsafe_allow_html=True)


def _cell_style(key: str, value, score) -> str:
    rgb = change_rgb(key, value)
    if rgb is None or score is None:
        return ""
    alpha = min(abs(score) / an.SCORE_CAP, 1.0) * 0.85 + 0.08
    text = "#FFFFFF" if alpha > 0.55 else "#2B2118"
    return f"background: rgba({rgb[0]},{rgb[1]},{rgb[2]},{alpha:.2f}); color:{text};"


def heatmap_html(rows: dict[str, list[str]], df: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp) -> str:
    src = show_sources()
    cols = [f"Since {start:%d %b %y}"] + an.HORIZONS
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
                chg = an.change_since(series, asof, start, key) if h.startswith("Since") else an.change(series, asof, h, key)
                if chg.value is None:
                    cells.append(f'<td class="na">{NA}</td>')
                    continue
                score = an.move_score(chg, series, asof, key)
                tip = (f"{s.label} {h}: {fmt_change(key, chg.value)} since {chg.base_date:%d %b %Y}"
                       + (f" | {score:+.1f} sd move vs 1Y realised vol" if score is not None else ""))
                style = _cell_style(key, chg.value, score)
                cls = "" if style else ' class="flat"'
                cells.append(f'<td{cls} style="{style}" title="{html.escape(tip)}">'
                             f"{fmt_change(key, chg.value)}</td>")
            pct = an.percentile(series, asof)
            pct_txt = NA if pct is None else f"{pct:.0f}%"
            warn = ' <span style="color:#8C5A2B" title="to confirm on Bloomberg">&#9888;</span>' \
                if s.status == "to confirm" else ""
            out.append(f'<tr><td class="name left" title="{html.escape(s.name)}">{html.escape(s.label)}{warn}</td>'
                       + (f'<td class="ticker">{html.escape(s.source)}</td>' if src else "")
                       + f'<td class="level">{fmt_level(key, series.get(asof))}</td>'
                       + f'<td class="flat">{pct_txt}</td>{"".join(cells)}</tr>')
    out.append("</tbody></table>")
    return "".join(out)
