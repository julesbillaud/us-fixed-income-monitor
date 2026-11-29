"""Tab 1 - Summary: key levels, macro snapshot, change heatmap, data dictionary."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from . import analytics as an
from .catalog import CATALOG
from .charts import section
from .data import month_obs
from .components import heatmap_html, render_tiles, series_tile
from .formatting import NA, change_rgb, fmt_change, fmt_level, rgb_hex

TILES = ["fed12m", "ust2y", "ust10y", "ust30y", "s2s10s", "cdx_ig", "cdx_hy", "cdx_ratio", "ig_ytw", "hy_ytw"]
HEATMAP = {
    "Rates": ["ust2y", "ust5y", "ust10y", "ust30y", "s2s10s", "s5s30s", "real10y", "be10y", "infl5y5y"],
    "Fed & money markets": ["fed12m", "ois1y", "sofr", "effr"],
    "Credit": ["cdx_ig", "cdx_hy", "cdx_ratio", "ig_ytw", "hy_ytw"],
    "Fixed income performance (total return)": ["tsy_tr", "agg_tr", "ig_tr", "hy_tr", "mbs_tr"],
    "Cross-asset": ["vix", "move", "fci_us", "spx", "ndx", "dxy", "eurusd", "usdjpy", "brent", "natgas", "gold",
                    "copper", "de10y", "uk10y", "jp10y"],
}
MACRO = ["cpi", "core_cpi", "core_pce", "ahe", "unemp", "nfp", "claims_init", "ism_mfg", "ism_svc", "gdp"]

NOT_AVAILABLE = [
    "Bloomberg generic on-the-run yields (GT2-GT30): curve and decomposition use Fed H.15 constant maturity only.",
    "Real-yield curve beyond 20Y (no 30Y TIPS); 20Y TIPS ticker to confirm.",
    "Cash credit OAS and official excess returns: IG/HY relative performance is synthetic (index ratio).",
    "OIS beyond 1Y and fed funds futures: no market-implied path for 2027-2028.",
    "ABS index, S&P sector P/E, GS financial conditions outside the US (not in this export).",
    "Release dates and consensus for macro data: no surprise index; macro is dated at the reference month.",
    "Issuer ratings: single-name CDS can be grouped by sector only (CDS tab to come).",
    "Credit index OAS (maturity-matched cash spread): not in the export, so credit spreads are CDX only.",
    "Free cash flow, WACC and ROIC by issuer for the AI theme.",
]


def _macro_table(macro: pd.DataFrame, end: pd.Timestamp, start: pd.Timestamp) -> str:
    """Latest = release of the end date's month (else the latest before); Previous = the release before it;
    At start = release of the start date's month (else the latest before). Never N/A while a series has data."""
    out = ['<table class="hm"><thead><tr><th class="left">Indicator</th><th>Reference month</th><th>Latest</th>'
           f"<th>Previous</th><th>Change</th><th>At start ({start:%b %Y})</th><th>Change since start</th>"
           "<th>3Y pctile</th></tr></thead><tbody>"]
    for k in MACRO:
        s = macro[k].dropna()
        e_d, s_d = month_obs(s, end), month_obs(s, start)
        if e_d is None:
            continue
        hist = s.loc[:e_d]
        last = hist.iloc[-1]
        prev = hist.iloc[-2] if len(hist) > 1 else None

        def chg_cell(base):
            if base is None:
                return '<td class="flat">-</td>'
            d = an.to_change_units(k, last, base)
            rgb = change_rgb(k, d)
            color = f' style="color:{rgb_hex(rgb)}"' if rgb else ""
            return f'<td class="flat"{color}>{fmt_change(k, d)}</td>'

        at_start = s.loc[s_d] if s_d is not None else None
        start_lab = "" if s_d is None or (s_d.year, s_d.month) == (start.year, start.month) else f" ({s_d:%b %y})"
        pct = an.percentile(s, e_d)
        freq = "quarter to " if k == "gdp" else ""
        out.append(f'<tr><td class="name left" title="{html.escape(CATALOG[k].name)}">{CATALOG[k].label}</td>'
                   f'<td class="flat">{freq}{e_d:%b %Y}</td><td class="level">{fmt_level(k, last)}</td>'
                   f'<td class="flat">{"-" if prev is None else fmt_level(k, prev)}</td>{chg_cell(prev)}'
                   f'<td class="flat">{"-" if at_start is None else fmt_level(k, at_start)}{start_lab}</td>'
                   f'{chg_cell(at_start)}<td class="flat">{NA if pct is None else f"{pct:.0f}%"}</td></tr>')
    out.append("</tbody></table>")
    return "".join(out)


def render_tab(data: dict, df: pd.DataFrame, end: pd.Timestamp, start: pd.Timestamp) -> None:
    section("Key levels")
    render_tiles([series_tile(k, df, end, start) for k in TILES])

    section("US macro snapshot")
    st.markdown(_macro_table(data["macro"], end, start), unsafe_allow_html=True)

    section(f"Market moves to {end:%d %b %Y}")
    st.markdown(heatmap_html(HEATMAP, df, end), unsafe_allow_html=True)
