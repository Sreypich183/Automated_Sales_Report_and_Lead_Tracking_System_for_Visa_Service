"""
dashboard/executive_dashboard.py
Executive Overview page — brand gold palette from Explorer by SL logo.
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

# Donut slice palette — gold spectrum + 2 neutrals for contrast
# Donut slice palette — gold spectrum + 2 neutrals for contrast
DONUT_COLORS = [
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

# Destination bar: light cream → mid gold → deep gold
GOLD_SCALE = ["#FFF6D9", "#FFD920", "#B8860B"]

# Shared base layout
_BASE = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="Inter, sans-serif", color="#374151"),
    height=320,
    margin=dict(l=0, r=0, t=40, b=0),
    xaxis=dict(gridcolor="#F5F0E0", linecolor="#E8DFB8", zeroline=False),
    yaxis=dict(gridcolor="#F5F0E0", linecolor="#E8DFB8", zeroline=False),
)


def _apply(fig, *, show_legend=True):
    fig.update_layout(
        **_BASE,
        legend=dict(bgcolor="rgba(0,0,0,0)", font=dict(size=9)),
    )
    if not show_legend:
        fig.update_layout(showlegend=False)
    return fig


# ══════════════════════════════════════════════════════════════════════
# KPI SECTION
# ══════════════════════════════════════════════════════════════════════

def render_kpis(df: pd.DataFrame) -> None:
    ORANGE = "#F59E0B"
    RED    = "#EF4444"

    total_leads    = len(df)
    solved         = int(df["solved"].sum())                             if "solved"            in df.columns else 0
    avg_recovery   = round(df["recovery_chance_%"].mean(), 1)            if "recovery_chance_%" in df.columns else 0
    negative_pct   = round(df["sentiment"].eq("Negative").mean()*100, 1) if "sentiment"         in df.columns else 0
    critical_cases = len(df[df["severity_label"] == "Critical"])         if "severity_label"    in df.columns else 0
    critical_pct   = round(critical_cases / total_leads * 100, 1)        if total_leads > 0 else 0
    needs_escalation = (
        int(df["recommended_action"].str.startswith("Escalate").sum())
        if "recommended_action" in df.columns else 0
    )
    avg_sev_confidence = round(df["severity_confidence"].mean(), 1) if "severity_confidence" in df.columns else 0

    c1, c2, c3 = st.columns(3)
    with c1:
        theme.kpi_card("Total Leads",      f"{total_leads:,}",  "users",         caption="Active in pipeline")
    with c2:
        theme.kpi_card("Solved Objection",  f"{solved:,}",       "target",        caption="Solved leads")
    with c3:
        theme.kpi_card("Recovery Rate",    f"{avg_recovery}%",  "users",         caption="Avg recovery chance")

    st.markdown('<div style="height:12px;"></div>', unsafe_allow_html=True)

    c4, c5, c6 = st.columns(3)
    with c4:
        theme.kpi_card("Avg Severity Confidence", f"{avg_sev_confidence}%","alert_triangle",
                       caption="Model's certainty in its calls", circle_bg="#FFF3E0", icon_color=ORANGE)
    with c5:
        theme.kpi_card("Negative Sentiment", f"{negative_pct}%",   "trending_up",
                       caption="Of all leads",    circle_bg=CREAM,    icon_color=GOLD_4)
    with c6:
        theme.kpi_card("% Critical Cases", f"{critical_pct}%",    "alert_octagon",
                       caption="Share classified Critical", circle_bg="#FEE2E2", icon_color=RED)


# ══════════════════════════════════════════════════════════════════════
# CHART 1 — Objection Type Split  (top-left)
# ══════════════════════════════════════════════════════════════════════

def objection_type_split_chart(df: pd.DataFrame) -> None:
    if "objection_type" not in df.columns or len(df) == 0:
        return

    counts = df["objection_type"].value_counts().reset_index()
    counts.columns = ["type", "count"]

    fig = px.pie(
        counts,
        names="type",
        values="count",
        hole=0.5,
        title="Objection Type Split",
        color_discrete_sequence=DONUT_COLORS,
    )
    fig.update_traces(
        textinfo="percent",
        textfont_size=11,
        marker=dict(line=dict(color="#FFFFFF", width=1.5)),
    )
    _apply(fig)
    fig.update_layout(legend=dict(font=dict(size=9)))
    st.plotly_chart(fig, use_container_width=True, key="exec_type_pie")


# ══════════════════════════════════════════════════════════════════════
# CHART 2 — Top Destinations  (top-right)
# ══════════════════════════════════════════════════════════════════════

def top_destinations_chart(df: pd.DataFrame) -> None:
    dest_col = next(
        (c for c in ["destination_country", "destination", "dest", "country", "visa_destination"]
         if c in df.columns),
        None,
    )
    if dest_col is None or len(df) == 0:
        return

    dest = df[dest_col].value_counts().head(8).reset_index()
    dest.columns = ["dest", "count"]

    fig = px.bar(
        dest,
        x="dest",
        y="count",
        title="Top Destinations",
        color="count",
        color_continuous_scale=GOLD_SCALE,
        text="count",
    )
    fig.update_traces(
        textposition="outside",
        marker_line_width=0,
        textfont=dict(size=11, color="#374151"),
    )
    _apply(fig, show_legend=False)
    fig.update_layout(
        coloraxis_showscale=False,
        xaxis_title=None,
        yaxis_title=None,
    )
    st.plotly_chart(fig, use_container_width=True, key="exec_dest_bar")


# ══════════════════════════════════════════════════════════════════════
# CHART 3 — Monthly Objection Volume  (bottom-left)
# ══════════════════════════════════════════════════════════════════════

def monthly_objection_volume_chart(df: pd.DataFrame) -> None:
    date_col = next(
        (c for c in ["first_contact_date", "created_at", "date", "timestamp"] if c in df.columns),
        None,
    )
    if date_col is None:
        return

    tmp = df.copy()
    tmp[date_col] = pd.to_datetime(tmp[date_col], errors="coerce")
    tmp["month"] = tmp[date_col].dt.to_period("M").astype(str)

    if "solved" in tmp.columns:
        trend = tmp.groupby("month").agg(
            Total=("solved", "count"),
            Solved=("solved", "sum"),
        ).reset_index()
    else:
        trend = tmp.groupby("month").size().reset_index(name="Total")
        trend["Solved"] = 0

    fig = go.Figure()
    fig.add_trace(go.Bar(
        name="Total",
        x=trend["month"],
        y=trend["Total"],
        marker_color=GOLD_1,          # bright gold
        marker_line_width=0,
    ))
    fig.add_trace(go.Bar(
        name="Solved",
        x=trend["month"],
        y=trend["Solved"],
        marker_color=GOLD_4,          # dark gold
        marker_line_width=0,
    ))

    _apply(fig)
    fig.update_layout(
        title=dict(text="Monthly Objection Volume", font=dict(size=14)),
        barmode="group",
        bargap=0.25,
        bargroupgap=0.05,
        xaxis=dict(tickangle=-45, tickfont=dict(size=9), gridcolor="#F5F0E0"),
        yaxis=dict(title="Objections", gridcolor="#F5F0E0"),
        legend=dict(orientation="h", x=0.55, y=1.12, font=dict(size=10)),
    )
    st.plotly_chart(fig, use_container_width=True, key="exec_vol_bar")


# ══════════════════════════════════════════════════════════════════════
# CHART 4 — Monthly Solve Rate %  (bottom-right)
# ══════════════════════════════════════════════════════════════════════

def monthly_solve_rate_chart(df: pd.DataFrame) -> None:
    date_col = next(
        (c for c in ["first_contact_date", "created_at", "date", "timestamp"] if c in df.columns),
        None,
    )
    if date_col is None or "solved" not in df.columns:
        return

    tmp = df.copy()
    tmp[date_col] = pd.to_datetime(tmp[date_col], errors="coerce")
    tmp["month"] = tmp[date_col].dt.to_period("M").astype(str)

    trend = tmp.groupby("month").agg(
        Total=("solved", "count"),
        Solved=("solved", "sum"),
    ).reset_index()
    trend["solve_rate"] = (trend["Solved"] / trend["Total"] * 100).round(1)
    avg_rate = round(trend["solve_rate"].mean(), 1)

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=trend["month"],
        y=trend["solve_rate"],
        mode="lines",
        fill="tozeroy",
        fillcolor="rgba(255,217,32,0.15)",   # gold tint fill
        line=dict(color=GOLD_4, width=2.5),  # dark gold line
        showlegend=False,
    ))
    fig.add_hline(
        y=avg_rate,
        line_dash="dash",
        line_color=GRAY,
        line_width=1.5,
        annotation_text=f"Avg {avg_rate}%",
        annotation_position="bottom right",
        annotation_font=dict(color=GRAY, size=11),
    )

    _apply(fig, show_legend=False)
    fig.update_layout(
        title=dict(text="Monthly Solve Rate %", font=dict(size=14)),
        xaxis=dict(tickangle=-45, tickfont=dict(size=9), gridcolor="#F5F0E0"),
        yaxis=dict(
            title="Solve rate (%)",
            range=[0, max(100, trend["solve_rate"].max() + 10)],
            gridcolor="#F5F0E0",
        ),
    )
    st.plotly_chart(fig, use_container_width=True, key="exec_rate_line")


# ══════════════════════════════════════════════════════════════════════
# MAIN RENDER
# ══════════════════════════════════════════════════════════════════════

def render_executive_dashboard(df: pd.DataFrame) -> None:
    theme.section_heading("Executive Overview", icon_key="bar_chart")
    render_kpis(df)

    st.markdown('<div style="height:16px;"></div>', unsafe_allow_html=True)

    col1, col2 = st.columns(2)
    with col1:
        objection_type_split_chart(df)
    with col2:
        top_destinations_chart(df)

    col3, col4 = st.columns(2)
    with col3:
        monthly_objection_volume_chart(df)
    with col4:
        monthly_solve_rate_chart(df)