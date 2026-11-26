"""
Step 2 of the pipeline: CSV files  ->  one time-series table keyed by dashboard series.

The output is a DataFrame indexed by observation date with one column per
catalog key (e.g. "ust10y", "s2s10s"). Raw series are read verbatim from their
Bloomberg column. Derived metrics are computed here, in one place, from their
documented formula. Missing inputs give a missing output: nothing is filled.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

from .catalog import CATALOG

DATA_DIR = Path(__file__).resolve().parents[1] / "data" / "processed"
MARKET_FILES = ["rates.csv", "credit.csv", "markets.csv"]


def load_raw(data_dir: Path = DATA_DIR) -> pd.DataFrame:
    """Join the market CSVs on date (outer join: no observation is dropped)."""
    frames = [pd.read_csv(data_dir / f, parse_dates=["date"]).set_index("date") for f in MARKET_FILES]
    raw = pd.concat(frames, axis=1, join="outer").sort_index()
    return raw.loc[:, ~raw.columns.duplicated()]


def _col(raw: pd.DataFrame, name: str) -> pd.Series:
    """Bloomberg column, or an all-NaN series if the ticker is not in the export."""
    return raw[name] if name in raw.columns else pd.Series(np.nan, index=raw.index)


def build_series(raw: pd.DataFrame) -> pd.DataFrame:
    out = pd.DataFrame(index=raw.index)
    for key, s in CATALOG.items():
        if s.source != "derived":
            out[key] = _col(raw, s.source)

    # Derived metrics. Each line mirrors the "formula" field of the catalog.
    out["fed12m"] = (out["ois1y"] - out["sofr"]) * 100
    out["ffz6"] = 100 - _col(raw, "FFZ6 Comdty")
    out["s2s10s"] = (out["ust10y"] - out["ust2y"]) * 100
    out["s5s30s"] = (out["ust30y"] - out["ust5y"]) * 100
    out["s10s30s"] = (out["ust30y"] - out["ust10y"]) * 100
    out["s3m10y"] = (out["h15_10y"] - out["h15_3m"]) * 100
    out["fly2s5s10s"] = (2 * out["ust5y"] - out["ust2y"] - out["ust10y"]) * 100
    out["real5s30s"] = (out["real30y"] - out["real5y"]) * 100
    out["hy_ig_gap"] = (out["hy_ytw"] - out["ig_ytw"]) * 100
    out["cdx_ratio"] = out["cdx_hy"] / out["cdx_ig"]
    out["ig_cushion"] = out["ig_oas"] / out["ig_sdur"]
    out["ust_bund"] = (out["ust10y"] - out["bund10y"]) * 100

    # If a future export contains the official Bloomberg ticker for a derived
    # metric (e.g. USYC2Y10 Index), the ticker replaces the formula for the whole
    # history. The two are never mixed date by date (that would splice two sources).
    for key, s in CATALOG.items():
        if s.preferred_ticker and s.preferred_ticker in raw.columns and raw[s.preferred_ticker].notna().any():
            out[key] = raw[s.preferred_ticker]
    return out


def load_dashboard_data(data_dir: Path = DATA_DIR) -> tuple[pd.DataFrame, pd.DataFrame]:
    raw = load_raw(data_dir)
    return raw, build_series(raw)
