"""
Input CSVs (Python/input/)  ->  analysis tables.

  weekly  : rates.csv + credit.csv + cross_assets.csv, one row per date (Fridays and month-ends),
            one column per catalog key, plus the derived metrics.
  macro   : macro.csv, one row per reference month-end.
  capex   : hyperscaler_capex_gs.csv (annual GS projections).

Observation grids (the user picks one in the header):
  "Weekly (Friday close)" : Friday rows only. A Friday whose values are all identical to the previous
                            Friday (exchange holiday, e.g. 1 Jan 2021) is removed so it is not counted
                            as a zero change.
  "Month-end"             : last calendar day of each month (weekend month-ends carry the Friday close).
Nothing is interpolated or filled.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

from .catalog import CATALOG

INPUT = Path(__file__).resolve().parents[1] / "input"
WEEKLY_FILES = ["rates.csv", "credit.csv", "cross_assets.csv"]
GRIDS = ["Weekly (Friday close)", "Month-end"]


def _read(name: str) -> pd.DataFrame:
    """Data block of an input CSV (row 1 = descriptions, row 2 = tickers, data from row 3)."""
    return pd.read_csv(INPUT / name, header=1, parse_dates=["date"]).set_index("date").sort_index()


def _to_keys(raw: pd.DataFrame, freq: str) -> pd.DataFrame:
    cols = {s.ticker: k for k, s in CATALOG.items() if s.ticker and s.freq == freq and s.ticker in raw.columns}
    return raw[list(cols)].rename(columns=cols)


def _add_derived(df: pd.DataFrame) -> pd.DataFrame:
    """Each line mirrors the `formula` of the catalog entry."""
    out = df.copy()
    f = {
        "s2s10s": lambda d: (d.ust10y - d.ust2y) * 100,
        "s5s30s": lambda d: (d.ust30y - d.ust5y) * 100,
        "s10s30s": lambda d: (d.ust30y - d.ust10y) * 100,
        "s2s5s": lambda d: (d.ust5y - d.ust2y) * 100,
        "real5s10s": lambda d: (d.real10y - d.real5y) * 100,
        "real10s20s": lambda d: (d.real20y - d.real10y) * 100,
        "s3m10y": lambda d: (d.ust10y - d.ust3m) * 100,
        "fed12m": lambda d: (d.ois1y - d.sofr) * 100,
        "be10y_synth": lambda d: d.ust10y - d.real10y,
        "be5y_synth": lambda d: d.ust5y - d.real5y,
        "be10y_gap": lambda d: (d.ust10y - d.real10y - d.be10y) * 100,
        "be5y_gap": lambda d: (d.ust5y - d.real5y - d.be5y) * 100,
        "ig_pickup": lambda d: (d.ig_ytw - d.ust10y) * 100,
        "hy_pickup": lambda d: (d.hy_ytw - d.ust10y) * 100,
        "hy_ig_gap": lambda d: (d.hy_ytw - d.ig_ytw) * 100,
        "cdx_ratio": lambda d: d.cdx_hy / d.cdx_ig,
        "ig_vs_tsy": lambda d: 100 * d.ig_tr / d.tsy_tr,
        "hy_vs_tsy35": lambda d: 100 * d.hy_tr / d.tr_3_5,
        "ust_bund": lambda d: (d.ust10y - d.de10y) * 100,
        "brent_wti": lambda d: d.brent - d.wti,
    }
    for k, fn in f.items():
        out[k] = fn(out)
    return out


def load() -> dict:
    raw_w = pd.concat([_read(f) for f in WEEKLY_FILES], axis=1)
    weekly = _add_derived(_to_keys(raw_w, "W"))
    macro = _to_keys(_read("macro.csv"), "M")
    macro["real_wage"] = macro["ahe"] - macro["cpi"]
    capex = pd.read_csv(INPUT / "hyperscaler_capex_gs.csv", header=1)
    return {"weekly": weekly, "macro": macro, "capex": capex,
            "catalog_csv": pd.read_csv(INPUT / "series_catalog.csv")}


def on_grid(weekly: pd.DataFrame, grid: str) -> pd.DataFrame:
    idx = weekly.index
    if grid.startswith("Month-end"):
        return weekly[idx.is_month_end]
    fri = weekly[idx.weekday == 4]
    raw_cols = [k for k in fri.columns if CATALOG[k].ticker]
    same_as_prev = (fri[raw_cols].diff().abs().sum(axis=1, min_count=1) == 0)
    return fri[~same_as_prev]


def holiday_rows(weekly: pd.DataFrame) -> list[pd.Timestamp]:
    fri = weekly[weekly.index.weekday == 4]
    raw_cols = [k for k in fri.columns if CATALOG[k].ticker]
    mask = fri[raw_cols].diff().abs().sum(axis=1, min_count=1) == 0
    return list(fri.index[mask])


def nearest_on_or_before(index: pd.DatetimeIndex, target: pd.Timestamp) -> pd.Timestamp | None:
    pos = index.searchsorted(target, side="right") - 1
    return index[pos] if pos >= 0 else None


def macro_asof(macro: pd.DataFrame, asof: pd.Timestamp) -> pd.DataFrame:
    """Macro rows whose reference month ends on or before the as-of date (no look-ahead on dates)."""
    return macro.loc[:asof]

