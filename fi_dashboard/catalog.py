"""
Series catalog: every series the dashboard can show, with its display rules.

Names, families, units, frequency and confirmation status come from input/series_dictionary.csv
(the same file that writes row 1 of the Bloomberg workbook). This module adds what the screen
needs on top: a short key, a short label, the number format, the unit of a change and the colour
rule. Derived metrics are declared here with their formula; data.py computes them.

Comparability: two series may share one y-axis only if they have the same `axis`
(e.g. "pct", "bp", "thousands"). charts.py enforces it.

Formats
  level_fmt  pct 4.95% | bp 386 bp | num2 6,910.39 | num4 1.0968 | num1 54.9 | k 165k | yrs 6.42 yrs | ratio 5.92x
  change     bp_from_pct (+19 bp) | bp (+30 bp) | pct (-8.84%) | pts (+1.25 pts) | pp (+0.30 pp) | k (+12k) | abs (+0.04)
  sign       +1 a rise is adverse for a long bond / long credit holder (red), -1 a fall is adverse, 0 neutral
"""

from __future__ import annotations

import csv
from dataclasses import dataclass, field
from pathlib import Path

DICTIONARY = Path(__file__).resolve().parents[1] / "input" / "series_dictionary.csv"


@dataclass(frozen=True)
class Series:
    key: str
    label: str
    ticker: str            # Bloomberg ticker | field, "" for derived metrics
    level_fmt: str
    change: str
    sign: int
    freq: str = "W"        # W = weekly grid (Friday + month-end), M = monthly macro
    formula: str = ""      # derived metrics only
    family: str = ""
    unit: str = ""
    name: str = ""
    status: str = "confirmed"
    note: str = ""
    inputs: tuple = field(default_factory=tuple)

    @property
    def axis(self) -> str:
        """Axis family used to decide what can share a y-axis."""
        return {"pct": "pct", "bp": "bp", "k": "thousands", "yrs": "years", "ratio": "ratio"}.get(
            self.level_fmt, f"{self.family}|{self.unit}")

    @property
    def source(self) -> str:
        return self.ticker if self.ticker else f"{self.formula} (derived)"


def _load_dictionary() -> dict[str, dict]:
    with open(DICTIONARY, newline="", encoding="utf-8") as f:
        return {r["ticker"]: r for r in csv.DictReader(f)}


# (key, short label, ticker, level_fmt, change, sign, freq)
_RAW = [
    # ---- UST yields, Fed H.15 constant maturity ----------------------------------
    ("ust1m", "UST 1M", "H15T1M Index", "pct", "bp_from_pct", 1, "W"),
    ("ust3m", "UST 3M", "H15T3M Index", "pct", "bp_from_pct", 1, "W"),
    ("ust6m", "UST 6M", "H15T6M Index", "pct", "bp_from_pct", 1, "W"),
    ("ust1y", "UST 1Y", "H15T1Y Index", "pct", "bp_from_pct", 1, "W"),
    ("ust2y", "UST 2Y", "H15T2Y Index", "pct", "bp_from_pct", 1, "W"),
    ("ust5y", "UST 5Y", "H15T5Y Index", "pct", "bp_from_pct", 1, "W"),
    ("ust7y", "UST 7Y", "H15T7Y Index", "pct", "bp_from_pct", 1, "W"),
    ("ust10y", "UST 10Y", "H15T10Y Index", "pct", "bp_from_pct", 1, "W"),
    ("ust20y", "UST 20Y", "H15T20Y Index", "pct", "bp_from_pct", 1, "W"),
    ("ust30y", "UST 30Y", "H15T30Y Index", "pct", "bp_from_pct", 1, "W"),
    # ---- Real yields, breakevens, inflation swaps ----------------------------------
    ("real5y", "5Y real (TIPS)", "GTII5 Govt | YLD_YTM_MID", "pct", "bp_from_pct", 1, "W"),
    ("real10y", "10Y real (TIPS)", "GTII10 Govt | YLD_YTM_MID", "pct", "bp_from_pct", 1, "W"),
    ("real20y", "20Y real (TIPS)", "CTII20 Govt | YLD_YTM_MID", "pct", "bp_from_pct", 1, "W"),
    ("be5y", "5Y breakeven", "USGGBE05 Index", "pct", "bp_from_pct", 1, "W"),
    ("be10y", "10Y breakeven", "USGGBE10 Index", "pct", "bp_from_pct", 1, "W"),
    ("swap2y", "2Y inflation swap", "USSWIT2 Curncy", "pct", "bp_from_pct", 1, "W"),
    ("infl5y5y", "5Y5Y inflation swap", "FWISUS55 Index", "pct", "bp_from_pct", 1, "W"),
    # ---- Fed & money markets ---------------------------------------------------------
    ("fdtr_upper", "Fed funds target (upper)", "FDTR Index", "pct", "bp_from_pct", 1, "W"),
    ("fdtr_lower", "Fed funds target (lower)", "FDTRFTRL Index", "pct", "bp_from_pct", 1, "W"),
    ("effr", "EFFR", "FEDL01 Index", "pct", "bp_from_pct", 1, "W"),
    ("sofr", "SOFR", "SOFRRATE Index", "pct", "bp_from_pct", 1, "W"),
    ("iorb", "IORB", "IRRBIOER Index", "pct", "bp_from_pct", 1, "W"),
    ("ois1m", "SOFR OIS 1M", "USOSFRA Curncy", "pct", "bp_from_pct", 1, "W"),
    ("ois3m", "SOFR OIS 3M", "USOSFRC Curncy", "pct", "bp_from_pct", 1, "W"),
    ("ois6m", "SOFR OIS 6M", "USOSFRF Curncy", "pct", "bp_from_pct", 1, "W"),
    ("ois1y", "SOFR OIS 1Y", "USOSFR1 Curncy", "pct", "bp_from_pct", 1, "W"),
    # ---- UST total return indices (maturity buckets) ------------------------------------
    ("tr_1_3", "UST 1-3Y", "LT01TRUU Index", "num2", "pct", -1, "W"),
    ("tr_3_5", "UST 3-5Y", "LT02TRUU Index", "num2", "pct", -1, "W"),
    ("tr_5_7", "UST 5-7Y", "LT03TRUU Index", "num2", "pct", -1, "W"),
    ("tr_7_10", "UST 7-10Y", "LT09TRUU Index", "num2", "pct", -1, "W"),
    ("tr_10_20", "UST 10-20Y", "LT10TRUU Index", "num2", "pct", -1, "W"),
    ("tr_20p", "UST 20Y+", "LT11TRUU Index", "num2", "pct", -1, "W"),
    ("tsy_tr", "US Treasury", "LUATTRUU Index", "num2", "pct", -1, "W"),
    # ---- Credit total return indices ---------------------------------------------------
    ("agg_tr", "US Aggregate", "LBUSTRUU Index", "num2", "pct", -1, "W"),
    ("ig_tr", "US Corporate IG", "LUACTRUU Index", "num2", "pct", -1, "W"),
    ("hy_tr", "US High Yield", "LF98TRUU Index", "num2", "pct", -1, "W"),
    ("mbs_tr", "US MBS", "LUMSTRUU Index", "num2", "pct", -1, "W"),
    ("cmbs_tr", "US CMBS", "LUCMTRUU Index", "num2", "pct", -1, "W"),
    # ---- Credit analytics and CDS indices -------------------------------------------------
    ("ig_ytw", "IG yield to worst", "LUACTRUU Index | YIELD_TO_WORST", "pct", "bp_from_pct", 1, "W"),
    ("hy_ytw", "HY yield to worst", "LF98TRUU Index | YIELD_TO_WORST", "pct", "bp_from_pct", 1, "W"),
    ("ig_sdur", "IG spread duration", "LUACTRUU Index | INDEX_BLENDED_SPREAD_DUR", "yrs", "abs", 0, "W"),
    ("cdx_ig", "CDX IG 5Y", "IBOXUMAE Curncy", "bp", "bp", 1, "W"),
    ("cdx_hy", "CDX HY 5Y", "IBOXHYSE Curncy", "bp", "bp", 1, "W"),
    # ---- Cross-asset ---------------------------------------------------------------------
    ("move", "MOVE", "MOVE Index", "num2", "pts", 1, "W"),
    ("vix", "VIX", "VIX Index", "num2", "pts", 1, "W"),
    ("dxy", "DXY", "DXY Curncy", "num2", "pct", 0, "W"),
    ("eurusd", "EURUSD", "EURUSD Curncy", "num4", "pct", 0, "W"),
    ("usdjpy", "USDJPY", "USDJPY Curncy", "num2", "pct", 0, "W"),
    ("gbpusd", "GBPUSD", "GBPUSD Curncy", "num4", "pct", 0, "W"),
    ("brent", "Brent", "CO1 Comdty", "num2", "pct", 0, "W"),
    ("wti", "WTI", "CL1 Comdty", "num2", "pct", 0, "W"),
    ("natgas", "Henry Hub gas", "NG1 Comdty", "num2", "pct", 0, "W"),
    ("spx", "S&P 500", "SPX Index", "num2", "pct", -1, "W"),
    ("ndx", "Nasdaq 100", "NDX Index", "num2", "pct", -1, "W"),
    ("ccmp", "Nasdaq Composite", "CCMP Index", "num2", "pct", -1, "W"),
    ("gold", "Gold", "XAU Curncy", "num2", "pct", 0, "W"),
    ("copper", "Copper", "HG1 Comdty", "num2", "pct", 0, "W"),
    ("fci_us", "GS US FCI", "GSUSFCI Index", "num2", "pts", 1, "W"),
    ("de10y", "Germany 10Y", "GTDEM10Y Govt | YLD_YTM_MID", "pct", "bp_from_pct", 1, "W"),
    ("jp10y", "Japan 10Y", "GTJPY10Y Govt | YLD_YTM_MID", "pct", "bp_from_pct", 1, "W"),
    ("uk10y", "UK 10Y", "GTGBP10Y Govt | YLD_YTM_MID", "pct", "bp_from_pct", 1, "W"),
    ("de2y", "Germany 2Y", "GTDEM2Y Govt | YLD_YTM_MID", "pct", "bp_from_pct", 1, "W"),
    ("jp2y", "Japan 2Y", "GTJPY2Y Govt | YLD_YTM_MID", "pct", "bp_from_pct", 1, "W"),
    ("uk2y", "UK 2Y", "GTGBP2Y Govt | YLD_YTM_MID", "pct", "bp_from_pct", 1, "W"),
    # ---- Macro (monthly, dated at the end of the reference month) --------------------------
    ("cpi", "CPI YoY", "CPI YOY Index", "pct", "pp", 1, "M"),
    ("core_cpi", "Core CPI YoY", "CPI XYOY Index", "pct", "pp", 1, "M"),
    ("pce", "PCE YoY", "PCE DEFY Index", "pct", "pp", 1, "M"),
    ("core_pce", "Core PCE YoY", "PCE CYOY Index", "pct", "pp", 1, "M"),
    ("pmi_mfg_spg", "S&P Global mfg PMI", "MPMIUSMA Index", "num1", "pts", 0, "M"),
    ("pmi_svc_spg", "S&P Global services PMI", "MPMIUSSA Index", "num1", "pts", 0, "M"),
    ("ism_mfg", "ISM manufacturing", "NAPMPMI Index", "num1", "pts", 0, "M"),
    ("ism_svc", "ISM services", "NAPMNMI Index", "num1", "pts", 0, "M"),
    ("gdp", "GDP QoQ annualised", "GDP CQOQ Index", "pct", "pp", 0, "M"),
    ("nfp", "Nonfarm payrolls", "NFP TCH Index", "k", "k", 0, "M"),
    ("unemp", "Unemployment rate", "USURTOT Index", "pct", "pp", 0, "M"),
    ("ahe", "Avg hourly earnings YoY", "AHE YOY% Index", "pct", "pp", 1, "M"),
    ("claims_init", "Initial claims", "INJCJC Index", "k", "k", 0, "M"),
    ("claims_cont", "Continuing claims", "INJCSP Index", "k", "k", 0, "M"),
    ("jolts", "JOLTS job openings", "JOLTTOTL Index", "k", "k", 0, "M"),
]

# (key, label, level_fmt, change, sign, formula, inputs)
_DERIVED = [
    ("s2s10s", "2s10s", "bp", "bp", 0, "(H15T10Y - H15T2Y) x 100", ("ust10y", "ust2y")),
    ("s5s30s", "5s30s", "bp", "bp", 0, "(H15T30Y - H15T5Y) x 100", ("ust30y", "ust5y")),
    ("s10s30s", "10s30s", "bp", "bp", 0, "(H15T30Y - H15T10Y) x 100", ("ust30y", "ust10y")),
    ("s2s5s", "2s5s", "bp", "bp", 0, "(H15T5Y - H15T2Y) x 100", ("ust5y", "ust2y")),
    ("real5s10s", "TIPS 5s10s", "bp", "bp", 0, "(GTII10 - GTII5) x 100", ("real10y", "real5y")),
    ("real10s20s", "TIPS 10s20s", "bp", "bp", 0, "(CTII20 - GTII10) x 100", ("real20y", "real10y")),
    ("s3m10y", "3M10Y", "bp", "bp", 0, "(H15T10Y - H15T3M) x 100", ("ust10y", "ust3m")),
    ("fed12m", "Fed priced, next 12M", "bp", "bp", 1, "(USOSFR1 - SOFRRATE) x 100", ("ois1y", "sofr")),
    ("be10y_synth", "10Y breakeven (synthetic)", "pct", "bp_from_pct", 1, "H15T10Y - GTII10", ("ust10y", "real10y")),
    ("be5y_synth", "5Y breakeven (synthetic)", "pct", "bp_from_pct", 1, "H15T5Y - GTII5", ("ust5y", "real5y")),
    ("be10y_gap", "Synthetic minus market 10Y BE", "bp", "bp", 0, "(H15T10Y - GTII10 - USGGBE10) x 100",
     ("ust10y", "real10y", "be10y")),
    ("be5y_gap", "Synthetic minus market 5Y BE", "bp", "bp", 0, "(H15T5Y - GTII5 - USGGBE05) x 100",
     ("ust5y", "real5y", "be5y")),
    ("ig_pickup", "IG spread to UST 10Y", "bp", "bp", 1, "(LUACTRUU YTW - H15T10Y) x 100", ("ig_ytw", "ust10y")),
    ("hy_pickup", "HY spread to UST 10Y", "bp", "bp", 1, "(LF98TRUU YTW - H15T10Y) x 100", ("hy_ytw", "ust10y")),
    ("hy_ig_gap", "HY YTW - IG YTW", "bp", "bp", 1, "(LF98TRUU YTW - LUACTRUU YTW) x 100", ("hy_ytw", "ig_ytw")),
    ("cdx_ratio", "CDX HY / IG ratio", "ratio", "abs", 1, "IBOXHYSE / IBOXUMAE", ("cdx_hy", "cdx_ig")),
    ("ig_vs_tsy", "IG vs Treasuries (relative)", "num2", "pct", -1, "100 x LUACTRUU / LUATTRUU",
     ("ig_tr", "tsy_tr")),
    ("hy_vs_tsy35", "HY vs UST 3-5Y (relative)", "num2", "pct", -1, "100 x LF98TRUU / LT02TRUU",
     ("hy_tr", "tr_3_5")),
    ("ust_bund", "UST - Bund 10Y", "bp", "bp", 0, "(H15T10Y - GTDEM10Y) x 100", ("ust10y", "de10y")),
    ("brent_wti", "Brent - WTI", "num2", "abs", 0, "CO1 - CL1 (USD/bbl)", ("brent", "wti")),
    ("real_wage", "Real wage growth", "pct", "pp", 0, "AHE YoY - CPI YoY", ("ahe", "cpi")),
]


def _build() -> dict[str, Series]:
    d = _load_dictionary()
    out: dict[str, Series] = {}
    for key, label, ticker, fmt, chg, sign, freq in _RAW:
        m = d[ticker]
        out[key] = Series(key, label, ticker, fmt, chg, sign, freq, family=m["family"], unit=m["unit"],
                          name=m["name"], status=m["status"], note=m["note"])
    for key, label, fmt, chg, sign, formula, inputs in _DERIVED:
        freq = "M" if any(out[i].freq == "M" for i in inputs) else "W"
        to_confirm = any(out[i].status == "to confirm" for i in inputs)
        out[key] = Series(key, label, "", fmt, chg, sign, freq, formula=formula, family="Derived",
                          unit={"bp": "bp", "pct": "%", "ratio": "x"}.get(fmt, "index"), name=label,
                          status="to confirm" if to_confirm else "confirmed", inputs=inputs)
    return out


CATALOG: dict[str, Series] = _build()

# Maturity grid of the H.15 curve: (label, years, key)
CURVE_H15 = [("1M", 1 / 12, "ust1m"), ("3M", 0.25, "ust3m"), ("6M", 0.5, "ust6m"), ("1Y", 1, "ust1y"),
             ("2Y", 2, "ust2y"), ("5Y", 5, "ust5y"), ("7Y", 7, "ust7y"), ("10Y", 10, "ust10y"),
             ("20Y", 20, "ust20y"), ("30Y", 30, "ust30y")]
CURVE_REAL = [("5Y", 5, "real5y"), ("10Y", 10, "real10y"), ("20Y", 20, "real20y")]
UST_BUCKETS = ["tr_1_3", "tr_3_5", "tr_5_7", "tr_7_10", "tr_10_20", "tr_20p"]
FI_SEGMENTS = ["agg_tr", "tsy_tr", "ig_tr", "hy_tr", "mbs_tr", "cmbs_tr"]
