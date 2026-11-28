"""Visual identity: warm beige surface, dark-brown headings, restrained chart palette."""

from __future__ import annotations

import plotly.graph_objects as go

BG = "#F6F1E7"          # page surface (very light beige)
CARD = "#FBF8F2"        # tiles / panels
BORDER = "#E3D8C6"
TITLE = "#4A2E1B"       # dark brown: page and section titles
SUBTITLE = "#6E4B2E"    # mid brown: sub-headings
SUBTITLE_2 = "#8C6A48"  # light brown: captions, labels
TEXT = "#2B2118"
MUTED = "#7A6A58"
GRID = "#E6DDCD"

# Categorical chart palette, fixed order (6 slots validated: CVD-safe, contrast >= 3:1 on the beige surface)
SERIES = ["#1f5aa6", "#c0632b", "#1a9a74", "#7b5cc4", "#c9497e", "#a87a00"]
# Ordinal blue ramp for ordered categories (e.g. Treasury maturity buckets, short -> long); validated
RAMP = ["#74abec", "#4f92e3", "#2a72cc", "#1d58a3", "#16427c", "#0d2c56"]
CONTEXT = "#B5A792"     # earlier / comparison observations

FONT_BODY = "Helvetica Neue, Helvetica, Arial, sans-serif"
FONT_TITLE = "Georgia, 'Times New Roman', serif"

CSS = f"""
<style>
.stApp {{ background-color: {BG}; }}
html, body, [class*="css"] {{ font-family: {FONT_BODY}; color: {TEXT}; }}
h1, h2, h3 {{ font-family: {FONT_TITLE} !important; color: {TITLE} !important; font-weight: 600 !important; }}
h1 {{ font-size: 2.0rem !important; letter-spacing: 0.2px; }}
h2 {{ font-size: 1.35rem !important; margin-top: 0.6rem !important; }}
h3 {{ font-size: 1.1rem !important; color: {SUBTITLE} !important; }}
.block-container {{ padding-top: 2.2rem; max-width: 1400px; }}
section[data-testid="stSidebar"] {{ background-color: #EFE6D7; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 6px; border-bottom: 1px solid {BORDER}; }}
.stTabs [data-baseweb="tab"] {{ font-family: {FONT_TITLE}; font-size: 1.05rem; color: {SUBTITLE}; }}
.stTabs [aria-selected="true"] {{ color: {TITLE} !important; font-weight: 600; }}

.hdr-sub {{ color: {SUBTITLE}; font-size: 0.95rem; margin-top: -0.6rem; }}
.period-banner {{ position: fixed; top: 0.55rem; left: 50%; transform: translateX(-50%); z-index: 999991;
                  background: {CARD}; border: 1px solid {BORDER}; border-radius: 16px; padding: 4px 16px;
                  color: {TITLE}; font-size: 0.82rem; white-space: nowrap; box-shadow: 0 1px 3px rgba(74,46,27,0.08); }}
.pb-muted {{ color: {MUTED}; }}
.hdr-asof {{ color: {SUBTITLE_2}; font-size: 0.85rem; text-align: right; }}
.section-note {{ color: {SUBTITLE_2}; font-size: 0.82rem; margin: -0.3rem 0 0.6rem 0; }}

.tile {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 6px; padding: 12px 14px 10px 14px; height: 100%; }}
.tile-label {{ color: {SUBTITLE}; font-size: 0.80rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.4px; }}
.tile-level {{ color: {TEXT}; font-size: 1.55rem; font-weight: 600; margin-top: 4px; font-variant-numeric: tabular-nums; }}
.tile-change {{ font-size: 0.95rem; font-weight: 600; font-variant-numeric: tabular-nums; }}
.tile-change2 {{ font-size: 0.80rem; font-weight: 500; font-variant-numeric: tabular-nums; margin-top: 1px; }}
.tile-ticker {{ color: {MUTED}; font-size: 0.70rem; margin-top: 6px; }}

table.hm {{ border-collapse: separate !important; border-spacing: 2px; width: 100%; font-size: 0.86rem;
           font-variant-numeric: tabular-nums; border: none !important; background: transparent !important; }}
table.hm tr {{ background: transparent !important; border: none !important; }}
table.hm th, table.hm td {{ border: none !important; }}
table.hm th {{ color: {SUBTITLE}; font-weight: 600; text-align: center; padding: 6px 8px;
              border-bottom: 1px solid {BORDER} !important; background: transparent !important; }}
table.hm th.left, table.hm td.left {{ text-align: left; }}
table.hm td {{ padding: 5px 8px; text-align: center; border-radius: 3px; color: {TEXT}; background: transparent; }}
table.hm td.cat {{ font-family: {FONT_TITLE}; color: {TITLE}; font-weight: 600; font-size: 0.98rem;
                  text-align: left; padding: 14px 8px 4px 8px; border-bottom: 1px solid {BORDER} !important; }}
table.hm td.name {{ color: {TEXT}; }}
table.hm td.ticker {{ color: {MUTED}; font-size: 0.74rem; text-align: left; }}
table.hm td.level {{ color: {TEXT}; background: {CARD}; font-weight: 600; }}
table.hm td.na {{ color: {MUTED}; background: #EEE7DA; }}
table.hm td.flat {{ background: {CARD}; }}
.diag {{ background: {CARD}; border-left: 3px solid {SUBTITLE}; padding: 8px 12px; margin: 4px 0 8px 0; font-size: 0.9rem; }}
.src-note {{ color: #9A8C7A; font-size: 0.72rem; line-height: 1.35; margin: -0.4rem 0 1.0rem 0; }}
.section-title {{ font-family: {FONT_TITLE}; color: {TITLE}; font-size: 1.35rem; font-weight: 600; margin: 1.2rem 0 0.2rem 0; }}
.chart-q {{ color: {SUBTITLE}; font-size: 0.92rem; font-style: italic; margin: -0.2rem 0 0.4rem 0; }}
.warn-note {{ color: #8C5A2B; font-size: 0.78rem; margin: -0.3rem 0 0.8rem 0; }}
.footer {{ color: {MUTED}; font-size: 0.78rem; border-top: 1px solid {BORDER}; margin-top: 2rem; padding-top: 0.6rem; }}
</style>
"""


def style_figure(fig: go.Figure, height: int = 420, title: str | None = None) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor=BG,
        plot_bgcolor=BG,
        font=dict(family=FONT_BODY, color=TEXT, size=12),
        title=dict(text=title or "", font=dict(family=FONT_TITLE, color=SUBTITLE, size=15), x=0, xanchor="left"),
        margin=dict(l=10, r=10, t=40 if title else 10, b=10),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=11)),
        hoverlabel=dict(bgcolor=CARD, bordercolor=BORDER, font=dict(family=FONT_BODY, color=TEXT)),
        hovermode="x unified",
    )
    fig.update_xaxes(showgrid=False, linecolor=BORDER, tickfont=dict(color=MUTED), zeroline=False)
    fig.update_yaxes(gridcolor=GRID, gridwidth=1, linecolor=BORDER, tickfont=dict(color=MUTED),
                     zeroline=False)
    return fig
