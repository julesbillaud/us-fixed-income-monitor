"""
Series catalog: the single source of truth for every number shown on screen.

Each entry maps a dashboard key to:
  * the exact Bloomberg ticker | field (column name in the CSV export), or, for
    the few derived metrics, the formula and the tickers it uses;
  * the display convention (level format, change unit);
  * the colour rule ("sign"): +1 = a rise is adverse for a long-bond / long-credit
    holder (red), -1 = a fall is adverse (red), 0 = neutral (blue);
  * a provisional daily volatility used to scale heatmap colours until enough
    history is available to measure it (see analytics.realised_daily_vol).

Methodology.xlsx is generated from this file (scripts/build_methodology.py), so
the documentation can never drift away from the code.

Display formats
---------------
  level_fmt  "pct"   -> 4.95%         (yields, rates; 2 decimals)
             "bp"    -> 386 bp        (spreads, slopes; no decimals)
             "num2"  -> 6,910.39      (indices, vol, FX ex-EUR/GBP, commodities)
             "num4"  -> 1.0968        (EURUSD-type FX quotes)
  change     "bp_from_pct" -> level in %, change shown in bp  (+19 bp)
             "bp"          -> level in bp, change in bp       (+30 bp)
             "pct"         -> relative change in %            (-8.84%)
             "pts"         -> absolute change in points       (+16.59 pts)
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class Series:
    key: str
    label: str
    category: str
    level_fmt: str
    change: str
    sign: int
    sigma_daily: float            # provisional 1-day move, in change units
    source: str                   # Bloomberg column, or "derived"
    description: str
    formula: str = ""             # for derived metrics only
    inputs: tuple = field(default_factory=tuple)
    preferred_ticker: str = ""    # Bloomberg ticker to use instead of the formula when exported


# --------------------------------------------------------------------------- #
# Raw Bloomberg series                                                         #
# --------------------------------------------------------------------------- #
_RAW = [
    # ---- US Treasuries: Bloomberg generic on-the-run yields (tradable) -------
    Series("ust2y", "UST 2Y", "Rates", "pct", "bp_from_pct", +1, 6.0, "GT2 Govt | YLD_YTM_MID",
           "Generic on-the-run 2Y Treasury, mid yield to maturity"),
    Series("ust5y", "UST 5Y", "Rates", "pct", "bp_from_pct", +1, 6.5, "GT5 Govt | YLD_YTM_MID",
           "Generic on-the-run 5Y Treasury, mid yield to maturity"),
    Series("ust7y", "UST 7Y", "Rates", "pct", "bp_from_pct", +1, 6.3, "GT7 Govt | YLD_YTM_MID",
           "Generic on-the-run 7Y Treasury, mid yield to maturity"),
    Series("ust10y", "UST 10Y", "Rates", "pct", "bp_from_pct", +1, 6.0, "GT10 Govt | YLD_YTM_MID",
           "Generic on-the-run 10Y Treasury, mid yield to maturity"),
    Series("ust20y", "UST 20Y", "Rates", "pct", "bp_from_pct", +1, 5.8, "GT20 Govt | YLD_YTM_MID",
           "Generic on-the-run 20Y Treasury, mid yield to maturity"),
    Series("ust30y", "UST 30Y", "Rates", "pct", "bp_from_pct", +1, 5.5, "GT30 Govt | YLD_YTM_MID",
           "Generic on-the-run 30Y Treasury, mid yield to maturity"),
    # ---- US Treasuries: Fed H.15 constant-maturity yields -------------------
    Series("h15_1m", "UST 1M (H.15)", "Rates", "pct", "bp_from_pct", +1, 2.0, "H15T1M Index",
           "Fed H.15 constant-maturity Treasury yield, 1 month"),
    Series("h15_3m", "UST 3M (H.15)", "Rates", "pct", "bp_from_pct", +1, 2.0, "H15T3M Index",
           "Fed H.15 constant-maturity Treasury yield, 3 months"),
    Series("h15_6m", "UST 6M (H.15)", "Rates", "pct", "bp_from_pct", +1, 2.5, "H15T6M Index",
           "Fed H.15 constant-maturity Treasury yield, 6 months"),
    Series("h15_1y", "UST 1Y (H.15)", "Rates", "pct", "bp_from_pct", +1, 4.0, "H15T1Y Index",
           "Fed H.15 constant-maturity Treasury yield, 1 year"),
    Series("h15_2y", "UST 2Y (H.15)", "Rates", "pct", "bp_from_pct", +1, 6.0, "H15T2Y Index",
           "Fed H.15 constant-maturity Treasury yield, 2 years"),
    Series("h15_5y", "UST 5Y (H.15)", "Rates", "pct", "bp_from_pct", +1, 6.5, "H15T5Y Index",
           "Fed H.15 constant-maturity Treasury yield, 5 years"),
    Series("h15_7y", "UST 7Y (H.15)", "Rates", "pct", "bp_from_pct", +1, 6.3, "H15T7Y Index",
           "Fed H.15 constant-maturity Treasury yield, 7 years"),
    Series("h15_10y", "UST 10Y (H.15)", "Rates", "pct", "bp_from_pct", +1, 6.0, "H15T10Y Index",
           "Fed H.15 constant-maturity Treasury yield, 10 years"),
    Series("h15_20y", "UST 20Y (H.15)", "Rates", "pct", "bp_from_pct", +1, 5.8, "H15T20Y Index",
           "Fed H.15 constant-maturity Treasury yield, 20 years"),
    Series("h15_30y", "UST 30Y (H.15)", "Rates", "pct", "bp_from_pct", +1, 5.5, "H15T30Y Index",
           "Fed H.15 constant-maturity Treasury yield, 30 years"),
    # ---- TIPS real yields (current on-the-run) ------------------------------
    Series("real5y", "5Y real (TIPS)", "Rates", "pct", "bp_from_pct", +1, 6.0, "CTII5 Govt | YLD_YTM_MID",
           "Current on-the-run 5Y TIPS, mid real yield"),
    Series("real10y", "10Y real (TIPS)", "Rates", "pct", "bp_from_pct", +1, 5.5, "GTII10 Govt | YLD_YTM_MID",
           "Generic on-the-run 10Y TIPS, mid real yield"),
    Series("real10y_ct", "10Y real (TIPS)", "Rates", "pct", "bp_from_pct", +1, 5.5, "CTII10 Govt | YLD_YTM_MID",
           "Current on-the-run 10Y TIPS, mid real yield"),
    Series("real20y", "20Y real (TIPS)", "Rates", "pct", "bp_from_pct", +1, 5.0, "CTII20 Govt | YLD_YTM_MID",
           "Current on-the-run 20Y TIPS, mid real yield"),
    Series("real30y", "30Y real (TIPS)", "Rates", "pct", "bp_from_pct", +1, 4.8, "CTII30 Govt | YLD_YTM_MID",
           "Current on-the-run 30Y TIPS, mid real yield"),
    # ---- Inflation pricing (Bloomberg market tickers, NOT nominal - real) ---
    Series("be5y", "5Y breakeven", "Rates", "pct", "bp_from_pct", +1, 2.5, "USGGBE05 Index",
           "Bloomberg US 5Y breakeven inflation rate"),
    Series("be10y", "10Y breakeven", "Rates", "pct", "bp_from_pct", +1, 2.5, "USGGBE10 Index",
           "Bloomberg US 10Y breakeven inflation rate"),
    Series("cpi_swap2y", "2Y CPI swap", "Rates", "pct", "bp_from_pct", +1, 3.0, "USSWIT2 Curncy",
           "USD 2Y zero-coupon inflation swap (CPI-U)"),
    Series("infl_5y5y", "5y5y inflation swap", "Rates", "pct", "bp_from_pct", +1, 2.5, "FWISUS55 Index",
           "USD 5y5y forward inflation swap rate"),
    # ---- International -------------------------------------------------------
    Series("bund10y", "Bund 10Y", "Rates", "pct", "bp_from_pct", +1, 4.5, "GTDEM10Y Govt | YLD_YTM_MID",
           "Generic 10Y German government bond, mid yield"),
    # ---- Fed & money markets -------------------------------------------------
    Series("fdtr_upper", "Fed funds target (upper)", "Fed & Money Markets", "pct", "bp_from_pct", +1, 1.0,
           "FDTR Index", "FOMC fed funds target rate, upper bound"),
    Series("fdtr_lower", "Fed funds target (lower)", "Fed & Money Markets", "pct", "bp_from_pct", +1, 1.0,
           "FDTRFTRL Index", "FOMC fed funds target rate, lower bound"),
    Series("effr", "EFFR", "Fed & Money Markets", "pct", "bp_from_pct", +1, 1.0, "FEDL01 Index",
           "Effective fed funds rate (NY Fed)"),
    Series("sofr", "SOFR", "Fed & Money Markets", "pct", "bp_from_pct", +1, 2.0, "SOFRRATE Index",
           "Secured overnight financing rate (NY Fed)"),
    Series("iorb", "IORB", "Fed & Money Markets", "pct", "bp_from_pct", +1, 1.0, "IRRBIOER Index",
           "Interest rate on reserve balances"),
    Series("ois1m", "SOFR OIS 1M", "Fed & Money Markets", "pct", "bp_from_pct", +1, 1.5, "USOSFRA Curncy",
           "USD SOFR OIS swap rate, 1 month"),
    Series("ois3m", "SOFR OIS 3M", "Fed & Money Markets", "pct", "bp_from_pct", +1, 2.5, "USOSFRC Curncy",
           "USD SOFR OIS swap rate, 3 months"),
    Series("ois6m", "SOFR OIS 6M", "Fed & Money Markets", "pct", "bp_from_pct", +1, 3.5, "USOSFRF Curncy",
           "USD SOFR OIS swap rate, 6 months"),
    Series("ois1y", "SOFR OIS 1Y", "Fed & Money Markets", "pct", "bp_from_pct", +1, 5.0, "USOSFR1 Curncy",
           "USD SOFR OIS swap rate, 1 year"),
    # ---- Credit ----------------------------------------------------------------
    Series("ig_oas", "IG OAS", "Credit", "bp", "bp", +1, 1.5, "LUACTRUU Index | OAS_SPREAD_MID",
           "Bloomberg US Corporate (IG) index, option-adjusted spread"),
    Series("ig_ytw", "IG yield to worst", "Credit", "pct", "bp_from_pct", +1, 6.0, "LUACTRUU Index | YIELD_TO_WORST",
           "Bloomberg US Corporate (IG) index, yield to worst"),
    Series("hy_oas", "HY OAS", "Credit", "bp", "bp", +1, 8.0, "LF98TRUU Index | OAS_SPREAD_MID",
           "Bloomberg US Corporate High Yield index, option-adjusted spread"),
    Series("hy_ytw", "HY yield to worst", "Credit", "pct", "bp_from_pct", +1, 9.0, "LF98TRUU Index | YIELD_TO_WORST",
           "Bloomberg US Corporate High Yield index, yield to worst"),
    Series("cdx_ig", "CDX IG 5Y", "Credit", "bp", "bp", +1, 1.2, "IBOXUMAE Curncy",
           "Markit CDX North America Investment Grade 5Y, on-the-run spread"),
    Series("cdx_hy", "CDX HY 5Y", "Credit", "bp", "bp", +1, 7.0, "IBOXHYSE Curncy",
           "Markit CDX North America High Yield 5Y, on-the-run spread"),
    # ---- Cross-asset -----------------------------------------------------------
    Series("spx", "S&P 500", "Cross-asset", "num2", "pct", -1, 1.0, "SPX Index", "S&P 500 index level"),
    Series("brent", "Brent (USD/bbl)", "Cross-asset", "num2", "pct", 0, 2.0, "CO1 Comdty",
           "ICE Brent crude, 1st generic future"),
    Series("vix", "VIX", "Cross-asset", "num2", "pts", +1, 1.5, "VIX Index", "CBOE S&P 500 implied volatility"),
    Series("move", "MOVE", "Cross-asset", "num2", "pts", +1, 4.0, "MOVE Index",
           "ICE BofA MOVE index, Treasury implied volatility"),
    Series("dxy", "DXY", "Cross-asset", "num2", "pct", 0, 0.45, "DXY Curncy", "US dollar index"),
    Series("eurusd", "EURUSD", "Cross-asset", "num4", "pct", 0, 0.45, "EURUSD Curncy", "Euro / US dollar spot"),
    Series("usdjpy", "USDJPY", "Cross-asset", "num2", "pct", 0, 0.60, "USDJPY Curncy", "US dollar / Japanese yen spot"),
    Series("gold", "Gold (USD/oz)", "Cross-asset", "num2", "pct", 0, 1.1, "XAU Curncy", "Gold spot"),
    Series("ndx", "Nasdaq 100", "Cross-asset", "num2", "pct", -1, 1.3, "NDX Index", "Nasdaq 100 index level"),
    Series("ccmp", "Nasdaq Composite", "Cross-asset", "num2", "pct", -1, 1.3, "CCMP Index", "Nasdaq Composite index level"),
    Series("wti", "WTI (USD/bbl)", "Cross-asset", "num2", "pct", 0, 2.2, "CL1 Comdty", "NYMEX WTI crude, 1st generic future"),
    Series("natgas", "Nat. gas (USD/MMBtu)", "Cross-asset", "num2", "pct", 0, 3.5, "NG1 Comdty",
           "NYMEX Henry Hub natural gas, 1st generic future"),
    Series("copper", "Copper (USc/lb)", "Cross-asset", "num2", "pct", 0, 1.4, "HG1 Comdty", "COMEX copper, 1st generic future"),
    Series("gbpusd", "GBPUSD", "Cross-asset", "num4", "pct", 0, 0.50, "GBPUSD Curncy", "British pound / US dollar spot"),
    Series("fci_us", "GS FCI US", "Cross-asset", "num2", "pts", +1, 0.10, "GSUSFCI Index",
           "Goldman Sachs US financial conditions index (higher = tighter)"),
    Series("fci_global", "GS FCI Global", "Cross-asset", "num2", "pts", +1, 0.08, "GSGLFCI Index",
           "Goldman Sachs global financial conditions index (higher = tighter)"),
    Series("fci_ea", "GS FCI Euro area", "Cross-asset", "num2", "pts", +1, 0.08, "GSEAFCI Index",
           "Goldman Sachs euro-area financial conditions index (higher = tighter)"),
    Series("fci_cn", "GS FCI China", "Cross-asset", "num2", "pts", +1, 0.08, "GSCNFCI Index",
           "Goldman Sachs China financial conditions index (higher = tighter)"),
    Series("gilt10y", "Gilt 10Y", "Rates", "pct", "bp_from_pct", +1, 5.5, "GTGBP10Y Govt | YLD_YTM_MID",
           "Generic 10Y UK government bond, mid yield"),
    Series("jgb10y", "JGB 10Y", "Rates", "pct", "bp_from_pct", +1, 3.0, "GTJPY10Y Govt | YLD_YTM_MID",
           "Generic 10Y Japanese government bond, mid yield"),
    # ---- S&P 500 sector valuations ------------------------------------------
    *[Series(f"pe_{code.lower()}", f"P/E {name}", "Equity valuation", "ratio", "abs", 0, 0.25,
             f"{code} Index | pe_ratio", f"S&P 500 {name} sector, price / earnings ratio")
      for code, name in [("S5INFT", "Info Tech"), ("S5TELS", "Comm. Services"), ("S5COND", "Cons. Discretionary"),
                         ("S5CONS", "Cons. Staples"), ("S5FINL", "Financials"), ("S5HLTH", "Health Care"),
                         ("S5INDU", "Industrials"), ("S5ENRS", "Energy"), ("S5MATR", "Materials"),
                         ("S5RLST", "Real Estate"), ("S5UTIL", "Utilities")]],
    # ---- Credit: Bloomberg total-return index levels -------------------------
    Series("agg_tr", "US Aggregate TR", "Credit indices", "num2", "pct", -1, 0.30, "LBUSTRUU Index",
           "Bloomberg US Aggregate, total-return index (unhedged USD)"),
    Series("tsy_tr", "US Treasury TR", "Credit indices", "num2", "pct", -1, 0.30, "LUATTRUU Index",
           "Bloomberg US Treasury, total-return index"),
    Series("ig_tr", "US Corporate IG TR", "Credit indices", "num2", "pct", -1, 0.40, "LUACTRUU Index",
           "Bloomberg US Corporate (investment grade), total-return index"),
    Series("mbs_tr", "US MBS TR", "Credit indices", "num2", "pct", -1, 0.35, "LUMSTRUU Index",
           "Bloomberg US MBS, total-return index"),
    Series("abs_tr", "US ABS TR", "Credit indices", "num2", "pct", -1, 0.15, "LUABTRUU Index",
           "Bloomberg US ABS, total-return index"),
    Series("cmbs_tr", "US CMBS TR", "Credit indices", "num2", "pct", -1, 0.25, "LUCMTRUU Index",
           "Bloomberg US CMBS (ERISA eligible), total-return index"),
    Series("hy_tr", "US High Yield TR", "Credit indices", "num2", "pct", -1, 0.30, "LF98TRUU Index",
           "Bloomberg US Corporate High Yield, total-return index"),
    # ---- Credit: IG index analytics ------------------------------------------
    Series("ig_tr_mtd", "IG total return MTD", "Credit", "pct", "bp_from_pct", -1, 40.0,
           "LUACTRUU Index | INDEX_TOTAL_RETURN_MTD", "US Corporate IG, total return month-to-date (%)"),
    Series("ig_er_mtd", "IG excess return MTD", "Credit", "pct", "bp_from_pct", -1, 15.0,
           "LUACTRUU Index | INDEX_EXCESS_RETURN_MTD",
           "US Corporate IG, return in excess of duration-matched Treasuries, month-to-date (%)"),
    Series("ig_er_3m", "IG excess return 3M", "Credit", "pct", "bp_from_pct", -1, 15.0,
           "LUACTRUU Index | INDEX_EXCESS_RETURN_3M", "US Corporate IG, excess return over 3 months (%)"),
    Series("ig_er_6m", "IG excess return 6M", "Credit", "pct", "bp_from_pct", -1, 15.0,
           "LUACTRUU Index | INDEX_EXCESS_RETURN_6M", "US Corporate IG, excess return over 6 months (%)"),
    Series("ig_er_ytd", "IG excess return YTD", "Credit", "pct", "bp_from_pct", -1, 15.0,
           "LUACTRUU Index | INDEX_EXCESS_RETURN_YTD", "US Corporate IG, excess return year-to-date (%)"),
    Series("ig_er_12m", "IG excess return 12M", "Credit", "pct", "bp_from_pct", -1, 15.0,
           "LUACTRUU Index | INDEX_EXCESS_RETURN_12M", "US Corporate IG, excess return over 12 months (%)"),
    Series("ig_sdur", "IG spread duration", "Credit", "yrs", "abs", 0, 0.02,
           "LUACTRUU Index | INDEX_BLENDED_SPREAD_DUR", "US Corporate IG, index spread duration (years)"),
]

# --------------------------------------------------------------------------- #
# Derived metrics: simple, market-standard spreads between two tradable tickers #
# --------------------------------------------------------------------------- #
_DERIVED = [
    Series("fed12m", "Fed priced, next 12M", "Fed & Money Markets", "bp", "bp", +1, 5.0, "derived",
           "Change in the average overnight rate priced by the 1Y SOFR OIS versus today's SOFR fixing. "
           "It is an average over the year, not the rate in 12 months: when hikes are priced, the "
           "end-of-period rate is higher than this figure suggests.",
           formula="(USOSFR1 Curncy - SOFRRATE Index) x 100", inputs=("ois1y", "sofr")),
    Series("ffz6", "FFZ6 implied rate", "Fed & Money Markets", "pct", "bp_from_pct", +1, 2.5, "derived",
           "Average EFFR for December 2026 implied by the 30-day fed funds future "
           "(exchange quoting convention: rate = 100 - price).",
           formula="100 - FFZ6 Comdty", inputs=("FFZ6 Comdty",)),
    Series("s2s10s", "2s10s", "Rates", "bp", "bp", 0, 3.0, "derived",
           "UST 2s10s curve slope, on-the-run generics",
           formula="(GT10 - GT2) x 100", inputs=("ust10y", "ust2y"), preferred_ticker="USYC2Y10 Index"),
    Series("s5s30s", "5s30s", "Rates", "bp", "bp", 0, 3.0, "derived",
           "UST 5s30s curve slope, on-the-run generics",
           formula="(GT30 - GT5) x 100", inputs=("ust30y", "ust5y"), preferred_ticker="USYC5Y30 Index"),
    Series("s10s30s", "10s30s", "Rates", "bp", "bp", 0, 2.5, "derived",
           "UST 10s30s curve slope, on-the-run generics",
           formula="(GT30 - GT10) x 100", inputs=("ust30y", "ust10y")),
    Series("s3m10y", "3M10Y", "Rates", "bp", "bp", 0, 5.0, "derived",
           "UST 3M-10Y slope; both legs from Fed H.15 so the two points share one methodology",
           formula="(H15T10Y - H15T3M) x 100", inputs=("h15_10y", "h15_3m")),
    Series("fly2s5s10s", "2s5s10s fly", "Rates", "bp", "bp", 0, 2.0, "derived",
           "UST 2s5s10s butterfly; positive = 5Y belly cheap versus the wings",
           formula="(2 x GT5 - GT2 - GT10) x 100", inputs=("ust5y", "ust2y", "ust10y")),
    Series("real5s30s", "Real 5s30s", "Rates", "bp", "bp", 0, 3.0, "derived",
           "TIPS real-yield curve slope",
           formula="(CTII30 - CTII5) x 100", inputs=("real30y", "real5y")),
    Series("hy_ig_gap", "HY - IG yield gap", "Credit", "bp", "bp", +1, 6.0, "derived",
           "Extra all-in yield paid by high yield over investment grade (index yield to worst). "
           "Rises when HY underperforms IG (decompression).",
           formula="(LF98TRUU YIELD_TO_WORST - LUACTRUU YIELD_TO_WORST) x 100", inputs=("hy_ytw", "ig_ytw")),
    Series("cdx_ratio", "CDX HY / IG ratio", "Credit", "ratio", "abs", +1, 0.08, "derived",
           "Spread compression / decompression gauge: HY spread in multiples of IG spread. "
           "A rising ratio means HY widens more than IG in relative terms.",
           formula="IBOXHYSE Curncy / IBOXUMAE Curncy", inputs=("cdx_hy", "cdx_ig")),
    Series("ig_cushion", "IG breakeven widening (1Y)", "Credit", "bp", "bp", -1, 0.3, "derived",
           "Spread widening over one year that would wipe out the spread carry of the IG index "
           "(OAS / spread duration). Lower = less protection.",
           formula="LUACTRUU OAS / LUACTRUU INDEX_BLENDED_SPREAD_DUR", inputs=("ig_oas", "ig_sdur")),
    Series("ust_bund", "UST - Bund 10Y", "Rates", "bp", "bp", 0, 4.0, "derived",
           "10Y US Treasury yield minus 10Y German Bund yield (generic on-the-run)",
           formula="(GT10 - GTDEM10Y) x 100", inputs=("ust10y", "bund10y")),
]

CATALOG: dict[str, Series] = {s.key: s for s in _RAW + _DERIVED}

# --------------------------------------------------------------------------- #
# Screen layouts                                                               #
# --------------------------------------------------------------------------- #
SUMMARY_TILES = ["fed12m", "ust2y", "ust10y", "s2s10s", "ig_oas", "ig_ytw", "hy_oas", "hy_ytw"]

HEATMAP_ROWS = {
    "Rates": ["ust2y", "ust5y", "ust10y", "ust30y", "s2s10s", "s5s30s", "real10y", "be10y", "bund10y"],
    "Fed & Money Markets": ["fed12m", "ffz6", "ois1y", "sofr", "effr"],
    "Credit": ["ig_oas", "ig_ytw", "hy_oas", "hy_ytw", "cdx_ig", "cdx_hy"],
    "Cross-asset": ["spx", "brent", "vix", "move", "dxy", "eurusd", "usdjpy", "gold"],
}

HEATMAP_HORIZONS = ["1W", "MTD", "6M", "YTD"]

RATES_TILES = ["fed_range", "effr", "sofr", "ois1y", "ffz6", "fed12m"]

# Yield-curve layers: (tenor label, tenor in years, series key)
CURVES = {
    "Nominal (H.15 CMT)": [("1M", 1 / 12, "h15_1m"), ("3M", 0.25, "h15_3m"), ("6M", 0.5, "h15_6m"),
                           ("1Y", 1, "h15_1y"), ("2Y", 2, "h15_2y"), ("5Y", 5, "h15_5y"),
                           ("7Y", 7, "h15_7y"), ("10Y", 10, "h15_10y"), ("20Y", 20, "h15_20y"),
                           ("30Y", 30, "h15_30y")],
    "Nominal (on-the-run)": [("2Y", 2, "ust2y"), ("5Y", 5, "ust5y"), ("7Y", 7, "ust7y"),
                             ("10Y", 10, "ust10y"), ("20Y", 20, "ust20y"), ("30Y", 30, "ust30y")],
    "Real (TIPS)": [("5Y", 5, "real5y"), ("10Y", 10, "real10y_ct"), ("20Y", 20, "real20y"),
                    ("30Y", 30, "real30y")],
    "Breakeven": [("5Y", 5, "be5y"), ("10Y", 10, "be10y")],
}
# Front and back legs used to label the curve move (bull/bear, steepening/flattening)
CURVE_LEGS = {
    "Nominal (H.15 CMT)": ("2Y", "10Y"),
    "Nominal (on-the-run)": ("2Y", "10Y"),
    "Real (TIPS)": ("5Y", "30Y"),
    "Breakeven": ("5Y", "10Y"),
}

SLOPES = ["s2s10s", "s5s30s", "s10s30s", "s3m10y", "fly2s5s10s", "real5s30s"]

TIMESERIES_GROUPS = {
    "Nominal UST": ["h15_1m", "h15_3m", "h15_6m", "h15_1y", "ust2y", "ust5y", "ust7y", "ust10y",
                    "ust20y", "ust30y"],
    "Real yields": ["real5y", "real10y", "real20y", "real30y"],
    "Inflation": ["be5y", "be10y", "cpi_swap2y", "infl_5y5y"],
    "Fed & money markets": ["fdtr_upper", "fdtr_lower", "effr", "sofr", "iorb", "ois1m", "ois3m",
                            "ois6m", "ois1y", "ffz6", "fed12m"],
    "Curve": ["s2s10s", "s5s30s", "s10s30s", "s3m10y", "fly2s5s10s", "real5s30s"],
    "International": ["bund10y"],
}

TIMESERIES_PRESETS = {
    "10Y: nominal vs real vs breakeven": (["ust10y", "real10y", "be10y"], "Change"),
    "Front end: policy vs market": (["effr", "sofr", "ois1y", "ust2y"], "Level"),
    "Curve slopes": (["s2s10s", "s5s30s", "s3m10y"], "Level"),
    "Inflation pricing": (["be5y", "be10y", "cpi_swap2y", "infl_5y5y"], "Level"),
}

# ---- Credit tab ---------------------------------------------------------------
CREDIT_TILES_SPREADS = ["ig_oas", "hy_oas", "cdx_ig", "cdx_hy", "cdx_ratio"]
CREDIT_TILES_CARRY = ["ig_ytw", "hy_ytw", "hy_ig_gap", "ig_sdur", "ig_cushion"]
CREDIT_SECTORS = ["agg_tr", "tsy_tr", "ig_tr", "hy_tr", "mbs_tr", "abs_tr", "cmbs_tr"]
IG_EXCESS_RETURNS = ["ig_er_mtd", "ig_er_3m", "ig_er_6m", "ig_er_ytd", "ig_er_12m"]
CREDIT_UNIVERSE = ["ig_oas", "hy_oas", "cdx_ig", "cdx_hy", "cdx_ratio", "ig_ytw", "hy_ytw", "hy_ig_gap",
                   "ig_cushion", "ig_sdur", "ig_tr_mtd", "ig_er_mtd"] + CREDIT_SECTORS + \
                  ["ust5y", "ust10y", "vix", "move", "spx"]
CREDIT_PRESETS = {
    "IG vs HY: CDX": ["cdx_ig", "cdx_hy"],
    "IG vs HY: cash OAS": ["ig_oas", "hy_oas"],
    "IG vs HY: all-in yield": ["ig_ytw", "hy_ytw", "ust10y"],
    "Cash vs CDX": ["ig_oas", "cdx_ig", "hy_oas", "cdx_hy"],
    "Sector total returns": ["ig_tr", "hy_tr", "tsy_tr", "mbs_tr"],
    "Credit vs volatility": ["cdx_hy", "vix", "move"],
}

# ---- Multi-asset tab ------------------------------------------------------------
MULTI_TILES = ["spx", "vix", "move", "dxy", "brent", "gold", "fci_us", "ust_bund"]
MULTI_PERF = ["spx", "ndx", "ccmp", "brent", "wti", "natgas", "gold", "copper", "dxy", "eurusd", "usdjpy", "gbpusd"]
GLOBAL_10Y = ["ust10y", "bund10y", "gilt10y", "jgb10y"]
SECTOR_PE = [k for k in CATALOG if k.startswith("pe_")]
CORR_UNIVERSE = ["ust2y", "ust10y", "real10y", "be10y", "cdx_ig", "cdx_hy", "spx", "vix", "move", "dxy", "brent", "gold"]
MULTI_PRESETS = {
    "Risk-off gauges": ["vix", "move", "cdx_hy"],
    "Equities": ["spx", "ndx", "ccmp"],
    "Energy & inflation": ["brent", "wti", "be10y", "infl_5y5y"],
    "Dollar & FX": ["dxy", "eurusd", "usdjpy", "gbpusd"],
    "Financial conditions": ["fci_us", "fci_global", "fci_ea", "fci_cn"],
    "Global 10Y yields": GLOBAL_10Y,
    "Safe havens": ["gold", "ust10y", "usdjpy"],
}
