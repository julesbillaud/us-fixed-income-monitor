"""Visual identity: warm beige surface, dark-brown headings, restrained chart palette."""

from __future__ import annotations

import plotly.graph_objects as go

BG = "#F6F1E7"          # page surface (very light beige)
CARD = "#FBF8F2"        # tiles / panels
BORDER = "#E3D8C6"
TITLE = "#52321E"       # J.P. Morgan dark brown: page and section titles
SUBTITLE = "#52321E"    # sub-headings (same dark brown)
SUBTITLE_2 = "#C29D85"  # J.P. Morgan light brown
TEXT = "#000000"
MUTED = "#3A3A3A"
GRID = "#E6DDCD"

# Categorical chart palette, fixed order, built on the J.P. Morgan colours (dark brown #52321E, light blue
# #95C3DC, light brown #C29D85). Adjacent pairs pass the CVD and normal-vision separation checks; the light
# blue and light brown are below 3:1 contrast on beige, so lines are drawn thicker.
SERIES = ["#52321E", "#95C3DC", "#A0522D", "#2F6F96", "#C29D85", "#1F3F5A"]
# Ordinal blue ramp for ordered categories (e.g. Treasury maturity buckets, short -> long); validated
RAMP = ["#95C3DC", "#74A9C9", "#5490B5", "#3B779F", "#295E84", "#1B4566"]
CONTEXT = "#A89A86"     # earlier / comparison observations

FONT_BODY = "Helvetica Neue, Helvetica, Arial, sans-serif"
FONT_TITLE = "Georgia, 'Times New Roman', serif"

CSS = f"""
<style>
.stApp {{ background-color: {BG}; }}
html, body, [class*="css"] {{ font-family: {FONT_BODY}; color: {TEXT}; font-size: 17px; }}
.stMarkdown, .stMarkdown p, label, .stRadio, .stSelectbox, .stMultiSelect {{ font-size: 1.02rem; }}
h1, h2, h3 {{ font-family: {FONT_TITLE} !important; color: {TITLE} !important; font-weight: 600 !important; }}
h1 {{ font-size: 2.2rem !important; letter-spacing: 0.2px; }}
h2 {{ font-size: 1.45rem !important; margin-top: 0.6rem !important; }}
h3 {{ font-size: 1.2rem !important; color: {SUBTITLE} !important; }}
.block-container {{ padding-top: 3.6rem; max-width: 1440px; }}
section[data-testid="stSidebar"] {{ background-color: #EFE6D7; }}
.stTabs [data-baseweb="tab-list"] {{ gap: 28px; border-bottom: 1px solid {BORDER}; }}
.stTabs [data-baseweb="tab"] {{ height: 3.1rem; }}
.stTabs [data-baseweb="tab"] p {{ font-family: {FONT_TITLE}; font-size: 1.45rem !important; color: {SUBTITLE_2}; }}
.stTabs [aria-selected="true"] p {{ color: {TITLE} !important; font-weight: 700; }}
.stTabs [data-baseweb="tab-highlight"] {{ background-color: {TITLE} !important; }}

.hdr-sub {{ color: {SUBTITLE}; font-size: 1.02rem; margin-top: -0.6rem; }}
.hdr-label {{ color: {SUBTITLE}; font-size: 0.86rem; font-weight: 600; text-transform: uppercase;
             letter-spacing: 0.4px; margin-bottom: 2px; }}
.section-note {{ color: {SUBTITLE_2}; font-size: 0.88rem; margin: -0.3rem 0 0.6rem 0; }}

.tile {{ background: {CARD}; border: 1px solid {BORDER}; border-radius: 6px; padding: 12px 14px 10px 14px;
        height: 136px; box-sizing: border-box; overflow: hidden; margin-bottom: 12px; }}
.tile-label {{ color: {SUBTITLE}; font-size: 0.86rem; font-weight: 600; text-transform: uppercase; letter-spacing: 0.4px;
              white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }}
.tile-level {{ color: {TEXT}; font-size: 1.7rem; font-weight: 600; margin-top: 4px; font-variant-numeric: tabular-nums; }}
.tile-change {{ font-size: 1.02rem; font-weight: 600; font-variant-numeric: tabular-nums; }}
.tile-since {{ color: {MUTED}; font-size: 0.80rem; margin-top: 1px; }}
.tile-ticker {{ color: {MUTED}; font-size: 0.74rem; margin-top: 6px; white-space: nowrap; overflow: hidden;
               text-overflow: ellipsis; }}

table.hm {{ border-collapse: separate !important; border-spacing: 2px; width: 100%; font-size: 0.93rem;
           font-variant-numeric: tabular-nums; border: none !important; background: transparent !important; }}
table.hm tr {{ background: transparent !important; border: none !important; }}
table.hm th, table.hm td {{ border: none !important; }}
table.hm th {{ color: {SUBTITLE}; font-weight: 600; text-align: center; padding: 6px 8px;
              border-bottom: 1px solid {BORDER} !important; background: transparent !important; }}
table.hm th.left, table.hm td.left {{ text-align: left; }}
table.hm td {{ padding: 5px 8px; text-align: center; border-radius: 3px; color: {TEXT}; background: transparent; }}
table.hm td.cat {{ font-family: {FONT_TITLE}; color: {TITLE}; font-weight: 600; font-size: 1.05rem;
                  text-align: left; padding: 14px 8px 4px 8px; border-bottom: 1px solid {BORDER} !important; }}
table.hm td.name {{ color: {TEXT}; }}
table.hm td.ticker {{ color: {MUTED}; font-size: 0.78rem; text-align: left; }}
table.hm td.level {{ color: {TEXT}; background: {CARD}; font-weight: 600; }}
table.hm td.na {{ color: {MUTED}; background: #EEE7DA; }}
table.hm td.flat {{ background: {CARD}; }}
.src-note {{ color: #9A8C7A; font-size: 0.78rem; line-height: 1.35; margin: -0.4rem 0 1.0rem 0; }}
.section-title {{ font-family: {FONT_TITLE}; color: {TITLE}; font-size: 1.48rem; font-weight: 600; margin: 1.2rem 0 0.3rem 0; }}
.chart-title {{ font-family: {FONT_TITLE}; color: {TITLE}; font-size: 1.18rem; font-weight: 600; text-align: center;
               margin: 0.2rem 0 0.1rem 0; }}
.footer {{ color: {MUTED}; font-size: 0.82rem; border-top: 1px solid {BORDER}; margin-top: 2rem; padding-top: 0.6rem; }}
</style>
"""


def style_figure(fig: go.Figure, height: int = 420, title: str | None = None) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor=BG,
        plot_bgcolor=BG,
        font=dict(family=FONT_BODY, color=TEXT, size=14),
        title=dict(text=title or "", font=dict(family=FONT_TITLE, color=TITLE, size=18), x=0.5, xanchor="center",
                   y=0.985, yanchor="top", yref="container"),
        margin=dict(l=78, r=24, t=88 if title else 48, b=40),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=13, color=TEXT)),
        hoverlabel=dict(bgcolor=CARD, bordercolor=BORDER, font=dict(family=FONT_BODY, color=TEXT)),
        hovermode="x unified",
    )
    fig.update_xaxes(showgrid=False, linecolor=BORDER, tickfont=dict(color=TEXT, size=14), zeroline=False)
    fig.update_yaxes(gridcolor=GRID, gridwidth=1, linecolor=BORDER, tickfont=dict(color=TEXT, size=14),
                     zeroline=False)
    fig.update_annotations(font=dict(color=TEXT))
    return fig
