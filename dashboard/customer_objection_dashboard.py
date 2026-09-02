"""
dashboard/customer_objection_dashboard.py
Objection Analysis page — charts and tables.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import theme

# ── Explorer by SL brand palette (pixel-sampled from logo) ────────────
GOLD_1 = "#FFD920"   # brightest gold  (logo highlight)
GOLD_2 = "#F5C400"   # mid gold
GOLD_3 = "#D4A000"   # warm gold
GOLD_4 = "#B8860B"   # dark gold / shadow
GOLD_5 = "#8B6508"   # deep brown-gold
CREAM  = "#FFF6D9"   # pale cream background
GRAY   = "#9CA3AF"   # neutral for avg lines / axes

# 10-shade gold ramp — used for any chart needing per-category colors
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

# dict form of GOLD_10 keyed by objection type — used for px.bar color_discrete_map
def _type_color_map(types: list[str]) -> dict:
    """Map a list of category names to GOLD_10 shades by index."""
    return {t: GOLD_10[i % len(GOLD_10)] for i, t in enumerate(types)}


_BASE = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(
        family="Inter, sans-serif",
        color="#374151"
    ),
    height=360,
    margin=dict(l=0, r=0, t=40, b=0),
    xaxis=dict(
        gridcolor="#F5F0E0",
        linecolor="#E8DFB8",
        zeroline=False
    ),
    yaxis=dict(
        gridcolor="#F5F0E0",
        linecolor="#E8DFB8",
        zeroline=False
    ),
)

def _styled_fig(fig):
    fig.update_layout(**_BASE)
    return fig

def _empty_chart(msg: str, height: int = 280) -> go.Figure:
    fig = go.Figure()
    fig.add_annotation(
        text=msg,
        xref="paper",
        yref="paper",
        x=0.5,
        y=0.5,
        showarrow=False,
        font=dict(size=13, color=GRAY),
    )
    fig.update_layout(
        height=height,
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        margin=dict(l=0, r=0, t=36, b=0),
    )
    return fig


# ══════════════════════════════════════════════════════════════════════
# CHART 1 — Objection Type Distribution
# ══════════════════════════════════════════════════════════════════════

def _chart_type_distribution(df: pd.DataFrame) -> go.Figure:
    """
    Horizontal bar chart — count + % per objection type.
    Sorted by count ascending (highest at top).
    """
    if "objection_type" not in df.columns or len(df) == 0:
        return _empty_chart("No objection type data")

    counts = df["objection_type"].value_counts().reset_index()
    counts.columns = ["type", "count"]
    counts["pct"] = (counts["count"] / len(df) * 100).round(1)
    counts = counts.sort_values("count", ascending=True)

    colors = [GOLD_10[i % len(GOLD_10)] for i in range(len(counts))]
    max_count = counts["count"].max()

    fig = go.Figure(
        go.Bar(
            x=counts["count"],
            y=counts["type"],
            orientation="h",
            marker_color=colors,
            text=[
                f"{c:,} ({p:.1f}%)"
                for c, p in zip(counts["count"], counts["pct"])
            ],
            textposition="outside",
            hovertemplate="%{y}<br>Count: <b>%{x:,}</b><extra></extra>",
        )
    )

    fig.update_layout(
        title="Objection Type Distribution",
        xaxis_title="Count",
        xaxis=dict(range=[0, max_count * 1.55]),  # room for outside labels
        yaxis_title=None,
        margin=dict(l=0, r=20, t=40, b=0),
        height=360,
        showlegend=False,
    )
    fig = _styled_fig(fig)
    return fig


# ══════════════════════════════════════════════════════════════════════
# CHART 2 — Solve Rate per Objection Type
# ══════════════════════════════════════════════════════════════════════

def _chart_solve_rate_by_type(df: pd.DataFrame) -> go.Figure:
    """
    Horizontal bar chart — solve rate % per objection type.
    Sorted from lowest to highest solve rate.
    """
    if (
        "objection_type" not in df.columns
        or "solved" not in df.columns
        or len(df) == 0
    ):
        return _empty_chart("No solve rate data")

    stats = (
        df.groupby("objection_type")
        .agg(
            total=("solved", "count"),
            solved=("solved", "sum"),
        )
        .reset_index()
    )

    stats["solve_rate"] = (
        stats["solved"] / stats["total"] * 100
    ).round(1)

    stats = stats.sort_values("solve_rate", ascending=True)

    colors = [GOLD_10[i % len(GOLD_10)] for i in range(len(stats))]

    fig = go.Figure(
        go.Bar(
            x=stats["solve_rate"],
            y=stats["objection_type"],
            orientation="h",
            marker_color=colors,
            text=[
                f"{r:.1f}% ({s}/{t})"
                for r, s, t in zip(
                    stats["solve_rate"],
                    stats["solved"],
                    stats["total"],
                )
            ],
            textposition="outside",
            hovertemplate="%{y}<br>Solve rate: <b>%{x:.1f}%</b><extra></extra>",
        )
    )

    fig.update_layout(
        title="Solve Rate by Objection Type",
        xaxis_title="Solve rate (%)",
        xaxis=dict(range=[0, 105]),
        yaxis_title=None,
        margin=dict(l=0, r=20, t=40, b=0),
        height=360,
        showlegend=False,
    )
    fig = _styled_fig(fig)
    return fig


# ══════════════════════════════════════════════════════════════════════
# CHART 3 — Objection Type by Nationality
# ══════════════════════════════════════════════════════════════════════

def _chart_type_by_nationality(df: pd.DataFrame) -> go.Figure:
    """
    Grouped bar chart — KHM vs FOR count per objection type.
    """
    if (
        "objection_type" not in df.columns
        or "nationality" not in df.columns
        or len(df) == 0
    ):
        return _empty_chart("No nationality data")

    cross = (
        df.groupby(["objection_type", "nationality"])
        .size()
        .reset_index(name="count")
    )

    cross = cross[cross["nationality"].isin(["KHM", "FOR"])]

    order = df["objection_type"].value_counts().index.tolist()

    cross["objection_type"] = pd.Categorical(
        cross["objection_type"],
        categories=order,
        ordered=True,
    )

    cross = cross.sort_values("objection_type")

    fig = px.bar(
        cross,
        x="count",
        y="objection_type",
        color="nationality",
        orientation="h",
        barmode="group",
        color_discrete_map={
            "KHM": GOLD_2,
            "FOR": GOLD_4,
        },
        title="Objection Type by Nationality (KHM vs FOR)",
        labels={
            "count": "Count",
            "objection_type": "",
            "nationality": "Nationality",
        },
    )

    fig.update_layout(
        margin=dict(l=0, r=0, t=40, b=0),
        height=360,
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1,
        ),
    )

    fig = _styled_fig(fig)
    return fig


# ══════════════════════════════════════════════════════════════════════
# CHART 4 — Objection Type by Destination (Heatmap)
# ══════════════════════════════════════════════════════════════════════

def _chart_type_by_destination(df: pd.DataFrame) -> go.Figure:
    """
    Heatmap — objection type vs destination country.
    """
    if (
        "objection_type" not in df.columns
        or "destination_country" not in df.columns
        or len(df) == 0
    ):
        return _empty_chart("No destination data")

    pivot = (
        df.groupby(["objection_type", "destination_country"])
        .size()
        .unstack(fill_value=0)
    )

    top_dest = (
        df["destination_country"]
        .value_counts()
        .head(8)
        .index
        .tolist()
    )

    pivot = pivot.reindex(columns=top_dest, fill_value=0)

    pivot = pivot.loc[
        pivot.sum(axis=1)
        .sort_values(ascending=False)
        .index
    ]

    fig = go.Figure(
        go.Heatmap(
            z=pivot.values,
            x=pivot.columns.tolist(),
            y=pivot.index.tolist(),
            colorscale=[
                [0.0, CREAM],
                [0.4, GOLD_1],
                [0.7, GOLD_4],
                [1.0, GOLD_5],
            ],
            text=pivot.values,
            texttemplate="%{text}",
            textfont=dict(size=11),
            hovertemplate=(
                "Destination: <b>%{x}</b><br>"
                "Type: <b>%{y}</b><br>"
                "Count: <b>%{z}</b><extra></extra>"
            ),
            colorbar=dict(title="Count", thickness=12),
        )
    )

    fig.update_layout(
        title="Objection Type by Destination Country",
        xaxis_title="Destination",
        yaxis_title=None,
        margin=dict(l=0, r=0, t=40, b=0),
        height=380,
    )
    fig = _styled_fig(fig)
    return fig


# ══════════════════════════════════════════════════════════════════════
# CHART 5 — Objection Type per Platform (Stacked)
# ══════════════════════════════════════════════════════════════════════

def _chart_platform_type_mix(df: pd.DataFrame) -> go.Figure:
 
    if (
        "platform" not in df.columns
        or "objection_type" not in df.columns
        or len(df) == 0
    ):
        return _empty_chart("No platform / type data")
 
    cross = (
        df.groupby(["platform", "objection_type"])
        .size()
        .reset_index(name="count")
    )
 
    # Build a stable type order and map to GOLD_10 shades
    type_order = (
        df["objection_type"].value_counts().index.tolist()
    )
    color_map = _type_color_map(type_order)
 
    fig = px.bar(
        cross,
        x="platform",
        y="count",
        color="objection_type",
        barmode="stack",
        color_discrete_map=color_map,
        category_orders={"objection_type": type_order},
        title="Objection Type Mix by Platform",
        labels={
            "platform": "Platform",
            "count": "Count",
            "objection_type": "Objection Type",
        },
    )
 
    fig.update_layout(
        xaxis_tickangle=-20,
        legend=dict(
            orientation="v",
            y=1,
            x=1.02,
            yanchor="top",
            xanchor="left",
            font=dict(size=10),
            title_text="",
        ),
        margin=dict(l=0, r=220, t=40, b=0),
        height=360,
    )
 
    fig = _styled_fig(fig)
    return fig

# ══════════════════════════════════════════════════════════════════════
# MAIN RENDER
# ══════════════════════════════════════════════════════════════════════

def render_customer_objection_dashboard(df: pd.DataFrame) -> None:
    theme.section_heading("Objection Analysis", icon_key="alert_octagon")

    if len(df) == 0:
        st.warning("No data matches the current filters.")
        return

    col1, col2 = st.columns(2)

    with col1:
        st.plotly_chart(
            _chart_type_distribution(df),
            use_container_width=True,
            key="chart_type_dist",
        )

    with col2:
        st.plotly_chart(
            _chart_solve_rate_by_type(df),
            use_container_width=True,
            key="chart_solve_by_type",
        )

    st.plotly_chart(
        _chart_type_by_nationality(df),
        use_container_width=True,
        key="chart_type_nationality",
    )

    st.plotly_chart(
        _chart_type_by_destination(df),
        use_container_width=True,
        key="chart_type_destination",
    )

    st.plotly_chart(
        _chart_platform_type_mix(df),
        use_container_width=True,
        key="chart_platform_type_mix",
    )

    st.divider()

    st.markdown(
        '<div style="height:8px;"></div>',
        unsafe_allow_html=True,
    )