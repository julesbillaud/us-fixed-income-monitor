"""Tab 1 - Summary: key levels, macro snapshot, change heatmap, data dictionary."""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from . import analytics as an
from .catalog import CATALOG
from .charts import method_note, section
from .components import heatmap_html, render_tiles, series_tile
from .formatting import NA, change_rgb, fmt_change, fmt_level, rgb_hex

TILES = ["fed12m", "ust2y", "ust10y", "s2s10s", "cdx_ig", "cdx_hy", "ig_pickup", "hy_pickup", "ig_ytw", "hy_ytw"]
HEATMAP = {
    "Rates": ["ust2y", "ust5y", "ust10y", "ust30y", "s2s10s", "s5s30s", "real10y", "be10y", "infl5y5y"],
    "Fed & money markets": ["fed12m", "ois1y", "sofr", "effr"],
    "Credit": ["cdx_ig", "cdx_hy", "ig_ytw", "hy_ytw", "ig_pickup", "hy_pickup"],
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
    "Credit index OAS: the spread to UST 10Y uses index yield to worst vs the H.15 10Y (maturities not matched).",
    "Free cash flow, WACC and ROIC by issuer for the AI theme.",
]


def _macro_table(macro: pd.DataFrame, asof: pd.Timestamp) -> str:
    m = macro.loc[:asof]
    out = ['<table class="hm"><thead><tr><th class="left">Indicator</th><th>Reference month</th><th>Latest</th>'
           "<th>Previous</th><th>Change</th><th>3Y pctile</th></tr></thead><tbody>"]
    for k in MACRO:
        s = m[k].dropna()
        if len(s) < 2:
            continue
        last_d, last, prev = s.index[-1], s.iloc[-1], s.iloc[-2]
        d = an.to_change_units(k, last, prev)
        rgb = change_rgb(k, d)
        color = f' style="color:{rgb_hex(rgb)}"' if rgb else ""
        pct = an.percentile(s, last_d)
        freq = "quarter to" if k == "gdp" else ""
        out.append(f'<tr><td class="name left" title="{html.escape(CATALOG[k].name)}">{CATALOG[k].label}</td>'
                   f'<td class="flat">{freq} {last_d:%b %Y}</td><td class="level">{fmt_level(k, last)}</td>'
                   f'<td class="flat">{fmt_level(k, prev)}</td><td class="flat"{color}>{fmt_change(k, d)}</td>'
                   f'<td class="flat">{NA if pct is None else f"{pct:.0f}%"}</td></tr>')
    out.append("</tbody></table>")
    return "".join(out)


def render_tab(data: dict, df: pd.DataFrame, end: pd.Timestamp, start: pd.Timestamp) -> None:
    section("Key levels")
    method_note(f"Level on {end:%d %b %Y}; change from {start:%d %b %Y} to {end:%d %b %Y}. Red = adverse for a "
                "long-duration / long-credit investor (higher yields, wider spreads, more tightening priced). "
                "Spread to UST 10Y = index yield to worst minus the H.15 10Y yield: not an OAS.")
    render_tiles([series_tile(k, df, end, start) for k in TILES])

    section("US macro snapshot")
    st.markdown(_macro_table(data["macro"], end), unsafe_allow_html=True)
    method_note("Monthly data dated at the end of the reference month (released in the following weeks); "
                "GDP is quarterly. Change = latest minus previous release, in percentage points (pp) or "
                "thousands (k).")

    section(f"Market moves to {end:%d %b %Y}")
    method_note("Horizons measured back from the end date. Each row keeps its own unit (bp for yields and spreads, "
                "% for prices and total-return indices, points for volatility). Colour intensity = move divided by "
                "the series' own 1Y realised volatility over the same horizon, saturated at 2.5 sd. 3Y pctile = "
                "share of the weekly observations of the past 3 years at or below today's level.")
    st.markdown(heatmap_html(HEATMAP, df, end), unsafe_allow_html=True)

    with st.expander("Data dictionary and data not available"):
        cat = data["catalog_csv"][["bloomberg_ticker", "name", "family", "unit", "frequency", "sector",
                                   "first_date", "last_date", "observations", "note"]]
        st.dataframe(cat, use_container_width=True, hide_index=True)
        st.markdown("**Not compared for lack of data**")
        st.markdown("\n".join(f"- {t}" for t in NOT_AVAILABLE))
