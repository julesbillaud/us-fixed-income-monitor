"""
Analytics shared by every tab. Pure functions on pandas series, independent of the display.

Changes
  * change(series, asof, horizon): base = last valid observation ON OR BEFORE the horizon target,
    accepted only within a tolerance window; otherwise N/A. A missing as-of value is never
    replaced by an older one, and a later observation is never used as a proxy.
  * Units: yields in % -> bp; spreads in bp -> bp; prices and indices -> %; vol indices -> points;
    macro rates -> percentage points; payrolls / claims -> thousands.

Move size (heatmap colour, "biggest moves")
  * score = change / (daily vol x sqrt(business days of the horizon)),
    daily vol = std of observation-to-observation changes over the trailing year divided by
    sqrt(median business days between observations). Works on weekly or month-end grids.

Other tools: percentile of the level over a lookback, rebasing to 100, drawdown, annualised
volatility, rolling beta / correlation of changes, curve-move classification.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .catalog import CATALOG

HORIZONS = ["1W", "1M", "3M", "YTD", "1Y"]
TOLERANCE_DAYS = {"1W": 4, "1M": 7, "3M": 7, "6M": 7, "YTD": 7, "1Y": 7}
SCORE_CAP = 2.5
MIN_CHANGES_FOR_VOL = {"W": 26, "M": 10}


# --------------------------------------------------------------------------- #
# Changes                                                                       #
# --------------------------------------------------------------------------- #
def to_change_units(key: str, new: float, old: float) -> float:
    kind = CATALOG[key].change
    if kind == "bp_from_pct":
        return (new - old) * 100.0
    if kind == "pct":
        return (new / old - 1.0) * 100.0
    return new - old            # bp, pts, pp, k, abs


def horizon_target(asof: pd.Timestamp, horizon: str) -> pd.Timestamp:
    return {
        "1W": asof - pd.Timedelta(days=7),
        "1M": asof - pd.DateOffset(months=1),
        "3M": asof - pd.DateOffset(months=3),
        "6M": asof - pd.DateOffset(months=6),
        "1Y": asof - pd.DateOffset(years=1),
        "YTD": pd.Timestamp(year=asof.year - 1, month=12, day=31),
    }[horizon]


@dataclass
class Change:
    value: float | None
    base_date: pd.Timestamp | None
    business_days: int | None


NA_CHANGE = Change(None, None, None)


def _build(series: pd.Series, asof: pd.Timestamp, base: pd.Timestamp, key: str) -> Change:
    value = to_change_units(key, series.loc[asof], series.loc[base])
    return Change(value, base, int(np.busday_count(base.date(), asof.date())))


def change(series: pd.Series, asof: pd.Timestamp, horizon: str, key: str) -> Change:
    if asof not in series.index or pd.isna(series.loc[asof]):
        return NA_CHANGE
    hist = series.loc[: asof - pd.Timedelta(days=1)].dropna()
    if hist.empty:
        return NA_CHANGE
    if horizon == "prev":
        return _build(series, asof, hist.index[-1], key)
    target = horizon_target(asof, horizon)
    window = hist.loc[:target]
    if window.empty or (target - window.index[-1]).days > TOLERANCE_DAYS[horizon]:
        return NA_CHANGE
    return _build(series, asof, window.index[-1], key)


def change_since(series: pd.Series, asof: pd.Timestamp, base: pd.Timestamp, key: str) -> Change:
    if base not in series.index or asof not in series.index or base >= asof:
        return NA_CHANGE
    if pd.isna(series.loc[asof]) or pd.isna(series.loc[base]):
        return NA_CHANGE
    return _build(series, asof, base, key)


def obs_changes(series: pd.Series, key: str) -> pd.Series:
    """Observation-to-observation changes in display units."""
    s = series.dropna()
    vals = [to_change_units(key, b, a) for a, b in zip(s.values[:-1], s.values[1:])]
    return pd.Series(vals, index=s.index[1:], dtype=float)


# --------------------------------------------------------------------------- #
# Move size relative to volatility                                              #
# --------------------------------------------------------------------------- #
def daily_vol(series: pd.Series, asof: pd.Timestamp, key: str) -> float | None:
    window = series.loc[asof - pd.DateOffset(years=1): asof].dropna()
    chg = obs_changes(window, key)
    if len(chg) < MIN_CHANGES_FOR_VOL[CATALOG[key].freq]:
        return None
    gaps = [np.busday_count(a.date(), b.date()) for a, b in zip(window.index[:-1], window.index[1:])]
    step = max(float(np.median(gaps)), 1.0)
    sd = float(chg.std(ddof=1))
    return sd / np.sqrt(step) if sd > 0 else None


def move_score(chg: Change, series: pd.Series, asof: pd.Timestamp, key: str) -> float | None:
    if chg.value is None or not chg.business_days:
        return None
    vol = daily_vol(series, asof, key)
    return None if vol is None else chg.value / (vol * np.sqrt(chg.business_days))


def percentile(series: pd.Series, asof: pd.Timestamp, years: int = 3) -> float | None:
    """Share of observations over the lookback at or below the as-of level (0-100)."""
    window = series.loc[asof - pd.DateOffset(years=years): asof].dropna()
    if asof not in window.index or len(window) < 20:
        return None
    return float((window <= window.loc[asof]).mean() * 100)


# --------------------------------------------------------------------------- #
# Performance tools                                                             #
# --------------------------------------------------------------------------- #
def rebase(series: pd.Series, start: pd.Timestamp) -> pd.Series:
    """100 x level / level on the start date. Empty if the start value is missing."""
    s = series.loc[start:].dropna()
    if s.empty or s.index[0] != start:
        return pd.Series(dtype=float)
    return 100 * s / s.iloc[0]


def drawdown(series: pd.Series) -> pd.Series:
    s = series.dropna()
    return (s / s.cummax() - 1) * 100


def ann_vol(series: pd.Series) -> float | None:
    """Annualised volatility (%) of simple returns between observations."""
    s = series.dropna()
    if len(s) < 5:
        return None
    r = s.pct_change().dropna()
    gaps = [np.busday_count(a.date(), b.date()) for a, b in zip(s.index[:-1], s.index[1:])]
    per_year = 252 / max(float(np.median(gaps)), 1.0)
    return float(r.std(ddof=1) * np.sqrt(per_year) * 100)


def rolling_beta(y: pd.Series, x: pd.Series, window: int) -> pd.Series:
    df = pd.concat([y, x], axis=1).dropna()
    return df.iloc[:, 0].rolling(window).cov(df.iloc[:, 1]) / df.iloc[:, 1].rolling(window).var()


def rolling_corr(a: pd.Series, b: pd.Series, window: int) -> pd.Series:
    df = pd.concat([a, b], axis=1).dropna()
    return df.iloc[:, 0].rolling(window).corr(df.iloc[:, 1])


def rolling_vol_bp(series: pd.Series, key: str, window: int) -> pd.Series:
    """Rolling standard deviation of observation-to-observation changes (display units)."""
    return obs_changes(series, key).rolling(window).std()


# --------------------------------------------------------------------------- #
# Curve-move classification                                                     #
# --------------------------------------------------------------------------- #
SLOPE_THRESHOLD_BP = 3.0
LEVEL_THRESHOLD_BP = 3.0


def classify_curve_move(d_front: float, d_back: float) -> str:
    """Bull = yields down, bear = yields up; steepening = back end rises relative to front end."""
    d_slope = d_back - d_front
    d_level = (d_front + d_back) / 2
    if abs(d_slope) < SLOPE_THRESHOLD_BP:
        if abs(d_level) < LEVEL_THRESHOLD_BP:
            return "Little changed"
        return "Parallel shift up" if d_level > 0 else "Parallel shift down"
    if (abs(d_front) >= LEVEL_THRESHOLD_BP and abs(d_back) >= LEVEL_THRESHOLD_BP
            and np.sign(d_front) != np.sign(d_back)):
        return "Twist steepening" if d_slope > 0 else "Twist flattening"
    return f"{'Bull' if d_level < 0 else 'Bear'} {'steepening' if d_slope > 0 else 'flattening'}"
