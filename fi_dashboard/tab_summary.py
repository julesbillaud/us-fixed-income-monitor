"""Tab 1 - Summary: key levels, change heatmap, biggest moves, macro snapshot, data dictionary."""

from __future__ import annotations

import html

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from . import analytics as an
from .catalog import CATALOG
from .charts import method_note, question, render, section
from .components import heatmap_html, render_tiles, series_tile
from .formatting import NA, change_rgb, fmt_change, fmt_level, rgb_hex
from .theme import CONTEXT, style_figure

TILES = ["fed12m", "ust2y", "ust10y", "s2s10s", "cdx_ig", "cdx_hy", "ig_ytw", "hy_ytw"]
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
    "Free cash flow, WACC and ROIC by issuer for the AI theme.",
    "Unconfirmed indices excluded from comparisons: LT08, LT12, LD08, I28804, G0Q1-G0Q4.",
]


def _biggest_moves(df: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp, n: int = 12) -> go.Figure | None:
    rows = []
    for k in [k for keys in HEATMAP.values() for k in keys]:
        chg = an.change_since(df[k], asof, start, k)
        score = an.move_score(chg, df[k], asof, k)
        if score is not None:
            rows.append((k, score, chg.value))
    if not rows:
        return None
    rows = sorted(rows, key=lambda r: abs(r[1]), reverse=True)[:n][::-1]
    fig = go.Figure(go.Bar(
        y=[CATALOG[k].label for k, _, _ in rows], x=[s for _, s, _ in rows], orientation="h",
        marker=dict(color=[rgb_hex(change_rgb(k, v) or (181, 167, 146)) for k, _, v in rows], line=dict(width=0)),
        text=[fmt_change(k, v) for k, _, v in rows], textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{text} = %{x:+.1f} sd<extra></extra>"))
    lim = max(abs(s) for _, s, _ in rows) * 1.35
    style_figure(fig, height=34 * len(rows) + 80)
    fig.update_layout(hovermode="closest", bargap=0.35)
    fig.update_xaxes(range=[-lim, lim], title=dict(text="standard deviations (1Y realised vol, scaled to the period)",
                                                   font=dict(color="#7A6A58", size=11)),
                     zeroline=True, zerolinecolor=CONTEXT, showgrid=True, gridcolor="#E6DDCD")
    return fig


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


def render_tab(data: dict, df: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp) -> None:
    section("Key levels")
    method_note("Level on the as-of date, change versus the previous observation and since the reference date. "
                "Red = adverse for a long-duration / long-credit investor (higher yields, wider spreads, more "
                "tightening priced).")
    render_tiles([series_tile(k, df, asof, start) for k in TILES])

    section("Market moves")
    method_note("Each row keeps its own unit (bp for yields and spreads, % for prices and total-return indices, "
                "points for volatility). Colour intensity = move divided by the series' own 1Y realised volatility "
                "over the same horizon, saturated at 2.5 sd. 3Y pctile = where today's level sits in its 3-year "
                "range. Hover a cell for the score.")
    st.markdown(heatmap_html(HEATMAP, df, asof, start), unsafe_allow_html=True)

    left, right = st.columns([1.1, 1])
    with left:
        section(f"Biggest moves since {start:%d %b %Y}")
        question("Which markets moved most relative to their usual volatility?")
        fig = _biggest_moves(df, asof, start)
        if fig is None:
            st.info("Not enough history to measure volatility.")
        else:
            render(fig, "sum_moves")
            method_note("Moves are made comparable by dividing each change by that series' own volatility "
                        "(unitless). Labels show the actual move in the series' unit.")
    with right:
        section("US macro snapshot")
        question("Where do inflation, labour and activity stand?")
        st.markdown(_macro_table(data["macro"], asof), unsafe_allow_html=True)
        method_note("Monthly data dated at the end of the reference month (released in the following weeks); "
                    "GDP is quarterly. Change = latest minus previous release, in percentage points (pp) or "
                    "thousands (k).")

    with st.expander("Data dictionary, series to confirm and data not available"):
        cat = data["catalog_csv"][["bloomberg_ticker", "name", "family", "unit", "frequency", "sector", "status",
                                   "first_date", "last_date", "observations", "note"]]
        only = st.toggle("Show only series to confirm", value=False, key="sum_dict_only")
        st.dataframe(cat[cat.status == "to confirm"] if only else cat, use_container_width=True, hide_index=True)
        st.markdown("**Not compared for lack of data**")
        st.markdown("\n".join(f"- {t}" for t in NOT_AVAILABLE))
