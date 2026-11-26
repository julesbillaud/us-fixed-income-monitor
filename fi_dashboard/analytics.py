"""
Step 3: analytics used by the dashboard.

1. Changes over a horizon (prev. observation, 1W, MTD, 6M, YTD)
   - The base observation is the last valid value ON OR BEFORE the target date,
     and it must lie within a tolerance window of that date. Otherwise the
     change is N/A. We never use a later observation as a proxy, and a missing
     value on the as-of date is never replaced by an older one (no stale data).
2. Move size relative to the series' own volatility (heatmap colour intensity)
   - score = change / (daily vol x sqrt(business days in the horizon))
   - daily vol = realised volatility over the past year when enough history
     exists, otherwise the provisional calibration from the catalog.
3. Curve-move classification (parallel shift, bull/bear steepening/flattening, twist).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd

from .catalog import CATALOG

TOLERANCE_DAYS = {"prev": None, "1W": 4, "MTD": 7, "6M": 7, "YTD": 7}
SCORE_CAP = 2.5          # |score| at which the heatmap colour is fully saturated
MIN_DAILY_OBS_1Y = 200   # realised vol from daily data needs at least this many obs in 1Y
MIN_WEEKLY_OBS_1Y = 45   # ... or this many weekly obs


# --------------------------------------------------------------------------- #
# 1. Changes                                                                    #
# --------------------------------------------------------------------------- #
def to_change_units(key: str, new: float, old: float) -> float:
    """Change between two levels, expressed in the series' display unit."""
    kind = CATALOG[key].change
    if kind == "bp_from_pct":
        return (new - old) * 100.0
    if kind in ("bp", "pts", "abs"):
        return new - old
    if kind == "pct":
        return (new / old - 1.0) * 100.0
    raise ValueError(kind)


def horizon_target(asof: pd.Timestamp, horizon: str) -> pd.Timestamp | None:
    if horizon == "1W":
        return asof - pd.Timedelta(days=7)
    if horizon == "MTD":
        return asof.replace(day=1) - pd.Timedelta(days=1)          # last calendar day of prior month
    if horizon == "6M":
        return asof - pd.DateOffset(months=6)
    if horizon == "YTD":
        return pd.Timestamp(year=asof.year - 1, month=12, day=31)  # prior year-end
    return None


@dataclass
class Change:
    value: float | None        # change in display units, None if N/A
    base_date: pd.Timestamp | None
    business_days: int | None


def change(series: pd.Series, asof: pd.Timestamp, horizon: str, key: str) -> Change:
    if asof not in series.index or pd.isna(series.loc[asof]):
        return Change(None, None, None)
    hist = series.loc[: asof - pd.Timedelta(days=1)].dropna()

    if horizon == "prev":
        if hist.empty:
            return Change(None, None, None)
        base_date = hist.index[-1]
    else:
        target = horizon_target(asof, horizon)
        window = hist.loc[: target]
        if window.empty:
            return Change(None, None, None)
        base_date = window.index[-1]
        if (target - base_date).days > TOLERANCE_DAYS[horizon]:
            return Change(None, None, None)

    value = to_change_units(key, series.loc[asof], series.loc[base_date])
    bdays = int(np.busday_count(base_date.date(), asof.date()))
    return Change(value, base_date, bdays)


def change_since(series: pd.Series, asof: pd.Timestamp, base_date: pd.Timestamp, key: str) -> Change:
    """Change between two explicit observation dates (N/A if either value is missing)."""
    if asof not in series.index or base_date not in series.index:
        return Change(None, None, None)
    new, old = series.loc[asof], series.loc[base_date]
    if pd.isna(new) or pd.isna(old):
        return Change(None, None, None)
    return Change(to_change_units(key, new, old), base_date,
                  int(np.busday_count(base_date.date(), asof.date())))


def period_change(series: pd.Series, asof: pd.Timestamp, period: str, key: str,
                  since: pd.Timestamp | None = None) -> Change:
    """period in {"Since start", "Prev. obs", "1W", "MTD", "6M", "YTD"}."""
    if period == "Since start":
        return change_since(series, asof, since, key) if since is not None else Change(None, None, None)
    return change(series, asof, "prev" if period == "Prev. obs" else period, key)


def changes_between_obs(df: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Observation-to-observation changes in display units (bp, %, pts), one column per key.
    Used for correlations and scatter plots: correlating changes, not levels, avoids the
    spurious correlation of trending series."""
    out = {}
    for k in keys:
        s = df[k]
        prev = s.shift(1)
        out[k] = [to_change_units(k, n, o) if pd.notna(n) and pd.notna(o) else np.nan
                  for n, o in zip(s.values, prev.values)]
    return pd.DataFrame(out, index=df.index)


# --------------------------------------------------------------------------- #
# 2. Relative move size                                                         #
# --------------------------------------------------------------------------- #
def realised_daily_vol(series: pd.Series, asof: pd.Timestamp, key: str) -> tuple[float, str]:
    """Daily volatility in display units, plus a label of how it was obtained."""
    window = series.loc[asof - pd.Timedelta(days=365): asof].dropna()
    if len(window) >= 2:
        gaps = np.diff(window.index.values).astype("timedelta64[D]").astype(int)
        median_gap = float(np.median(gaps))
        steps = pd.Series(
            [to_change_units(key, b, a) for a, b in zip(window.values[:-1], window.values[1:])]
        )
        if median_gap <= 3 and len(window) >= MIN_DAILY_OBS_1Y:
            return float(steps.std(ddof=1)), "1Y realised vol (daily data)"
        if 5 <= median_gap <= 9 and len(window) >= MIN_WEEKLY_OBS_1Y:
            return float(steps.std(ddof=1) / np.sqrt(5)), "1Y realised vol (weekly data)"
    return CATALOG[key].sigma_daily, "provisional calibration (insufficient history)"


def move_score(chg: Change, series: pd.Series, asof: pd.Timestamp, key: str) -> tuple[float | None, str]:
    if chg.value is None or not chg.business_days:
        return None, ""
    vol, method = realised_daily_vol(series, asof, key)
    if not vol or np.isnan(vol):
        return None, ""
    return chg.value / (vol * np.sqrt(chg.business_days)), method


# --------------------------------------------------------------------------- #
# 3. Curve-move classification                                                  #
# --------------------------------------------------------------------------- #
SLOPE_THRESHOLD_BP = 3.0   # below this, the slope is considered unchanged
LEVEL_THRESHOLD_BP = 3.0   # below this, the level is considered unchanged


def classify_curve_move(d_front: float, d_back: float) -> str:
    """Standard desk vocabulary. Bull = yields down, bear = yields up;
    steepening = back end rises relative to front end."""
    d_slope = d_back - d_front
    d_level = (d_front + d_back) / 2
    if abs(d_slope) < SLOPE_THRESHOLD_BP:
        if abs(d_level) < LEVEL_THRESHOLD_BP:
            return "Little changed"
        return "Parallel shift up" if d_level > 0 else "Parallel shift down"
    if (abs(d_front) >= LEVEL_THRESHOLD_BP and abs(d_back) >= LEVEL_THRESHOLD_BP
            and np.sign(d_front) != np.sign(d_back)):
        return "Twist steepening" if d_slope > 0 else "Twist flattening"
    direction = "Bull" if d_level < 0 else "Bear"
    return f"{direction} {'steepening' if d_slope > 0 else 'flattening'}"
