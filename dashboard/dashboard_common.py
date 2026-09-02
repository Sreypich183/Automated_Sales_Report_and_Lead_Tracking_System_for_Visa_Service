"""
dashboard/dashboard_common.py
Shared colors and chart helpers used by both lead_tracking_dashboard.py
and objection_analysis_dashboard.py, so the two pages stay visually consistent.
"""

import plotly.graph_objects as go

# ── Colors ────────────────────────────────────────────────────────────
GOLD_1 = "#FFD920"
GOLD_2 = "#F5C400"
GOLD_3 = "#D4A000"
GOLD_4 = "#B8860B"
GOLD_5 = "#8B6508"
CREAM  = "#FFF6D9"
GRAY   = "#9CA3AF"

# 10-shade gold ramp — single source of truth for per-category colors
GOLD_10 = [
    "#5C3D00",
    "#8B6508",
    "#A0750A",
    "#B8860B",
    "#C89A0C",
    "#D4A000",
    "#E0B000",
    "#F5C400",
    "#FFD920",
    "#FFE96A",
]


def type_color_map(types: list) -> dict:
    """Map a list of category names to GOLD_10 shades by index."""
    return {t: GOLD_10[i % len(GOLD_10)] for i, t in enumerate(types)}


SENTIMENT_COLORS = {
    "Positive": GOLD_10[8],  # lightest gold
    "Neutral":  GOLD_10[5],  # mid gold
    "Negative": GOLD_10[1],  # darkest gold
}

LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, sans-serif", color="#111827"),
)


def empty_chart(msg: str, height: int = 300) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(text=msg, xref="paper", yref="paper",
                       x=0.5, y=0.5, showarrow=False,
                       font=dict(size=13, color=GRAY))
    fig.update_layout(height=height,
                      xaxis=dict(visible=False),
                      yaxis=dict(visible=False),
                      margin=dict(l=0, r=0, t=36, b=0),
                      **LAYOUT)
    return fig