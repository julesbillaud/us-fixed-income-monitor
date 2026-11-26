"""Tab 1 - Summary: key fixed-income levels and a cross-asset change heatmap."""

from __future__ import annotations

import pandas as pd
import streamlit as st

from .catalog import HEATMAP_ROWS, SUMMARY_TILES
from .charts import method_note
from .components import heatmap_html, render_tiles, series_tile


def render(ts: pd.DataFrame, asof: pd.Timestamp, start: pd.Timestamp) -> None:
    st.markdown("## Key levels")
    method_note("Level on the as-of date, change versus the previous observation and change since the start "
                "of the period (From). Red = adverse for a "
                "long-duration / long-credit investor (higher yields, wider spreads, more Fed hikes priced).")
    render_tiles([series_tile(k, ts, asof, start) for k in SUMMARY_TILES])

    st.markdown("## Market moves")
    method_note("First column = change since the start of the period (From); then fixed horizons. Colour intensity = size of the move relative to the series' own volatility over the same "
                "horizon (change / (daily vol x &radic;business days)), saturated at 2.5 standard deviations. "
                "Hover a cell for the score and the vol source. N/A = no observation at the horizon's base date; "
                "nothing is estimated.")
    st.markdown(heatmap_html(HEATMAP_ROWS, ts, asof, start), unsafe_allow_html=True)
