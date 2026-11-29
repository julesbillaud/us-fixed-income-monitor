"""
Number formatting and colour rules, applied identically everywhere.

  Yields / rates       4.95%        change  +19 bp     (bp: never any decimal)
  Spreads / slopes     386 bp       change  +30 bp
  Indices, FX, cmdty   6,910.39     change  -8.84%     (2 decimals)
  EURUSD-type FX       1.0968       change  -0.49%
  Vol indices          35.89        change  +16.59 pts
  Macro rates (CPI)    3.73%        change  +0.30 pp   (percentage points)
  Payrolls, claims     165k         change  +12k
  PMIs                 54.9         change  +1.00 pts
"""

from __future__ import annotations

import math

from .catalog import CATALOG

NA = "N/A"

# Colour tokens (validated with the dataviz palette checker against the beige surface)
RED = (178, 58, 58)       # adverse move for a long-duration / long-credit holder
GREEN = (46, 125, 79)     # favourable move
NEUTRAL = (128, 128, 128)  # grey: direction carries no PnL sign for a bond investor (slopes, FX, commodities)


def _missing(v) -> bool:
    return v is None or (isinstance(v, float) and math.isnan(v))


def fmt_level(key: str, v) -> str:
    if _missing(v):
        return NA
    f = CATALOG[key].level_fmt
    if f == "pct":
        return f"{v:.2f}%"
    if f == "bp":
        return f"{v:,.0f} bp"
    if f == "num4":
        return f"{v:,.4f}"
    if f == "ratio":
        return f"{v:,.2f}x"
    if f == "yrs":
        return f"{v:,.2f} yrs"
    if f == "num1":
        return f"{v:,.1f}"
    if f == "k":
        return f"{v:,.0f}k"
    return f"{v:,.2f}"


def fmt_change(key: str, d) -> str:
    if _missing(d):
        return NA
    kind = CATALOG[key].change
    if kind in ("bp_from_pct", "bp"):
        r = round(d)
        return f"{r:+.0f} bp" if r != 0 else "0 bp"
    if kind == "pct":
        return f"{d:+.2f}%"
    if kind == "abs":
        suffix = {"ratio": "x", "yrs": " yrs"}.get(CATALOG[key].level_fmt, "")
        return f"{d:+.2f}{suffix}"
    if kind == "pp":
        return f"{d:+.2f} pp"
    if kind == "k":
        return f"{d:+,.0f}k"
    return f"{d:+.2f} pts"


def change_rgb(key: str, d) -> tuple[int, int, int] | None:
    """Red if the move is adverse, green if favourable, blue if neutral."""
    if _missing(d) or d == 0:
        return None
    # A move that displays as "0 bp" is not coloured.
    if CATALOG[key].change in ("bp_from_pct", "bp") and round(d) == 0:
        return None
    sign = CATALOG[key].sign
    if sign == 0:
        return NEUTRAL
    return RED if d * sign > 0 else GREEN


def rgb_hex(rgb) -> str:
    return "#%02x%02x%02x" % rgb
