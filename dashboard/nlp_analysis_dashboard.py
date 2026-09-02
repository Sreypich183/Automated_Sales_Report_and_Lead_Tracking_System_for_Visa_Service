"""
dashboard/nlp_analysis_dashboard.py
NLP Analysis page — all charts and tables produced by the NLP pipeline:
filter panel, sentiment donut, sentiment by nationality, recovery by type,
top 10 severe quotes table, category validation, recovery candidates,
and critical cases.
"""

import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go

import theme
from dashboard_common import GOLD_10, GRAY, CREAM, GOLD_2, GOLD_4, SENTIMENT_COLORS, LAYOUT, empty_chart
from matplotlib.colors import LinearSegmentedColormap

# ══════════════════════════════════════════════════════════════════════
# CELL-HIGHLIGHT COLORS — severity_label / sentiment
# ══════════════════════════════════════════════════════════════════════

# Not currently defined in dashboard_common, so kept local here.
# Tweak these hex values any time to match the Explorer palette exactly.
SEVERITY_COLORS = {
    "Critical": "#DC8A80",  # deep red
    "Medium":   "#EDC57A",  # amber / gold
    "Low":      "#FFF6D9",  # muted green
}


def _hex_to_rgba(hex_color: str, alpha: float) -> str:
    """Convert a #RRGGBB hex string to an rgba() string with the given opacity,
    so highlighted cells stay tinted rather than solid blocks of color."""
    hex_color = hex_color.lstrip("#")
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (0, 2, 4))
    return f"rgba({r}, {g}, {b}, {alpha})"


def _categorical_highlight(colormap: dict, alpha: float = 0.35):
    """Returns a Styler-compatible function that gives each cell a flat,
    tinted background based on its value looked up in `colormap`."""
    def _style(val):
        color = colormap.get(val, GRAY)
        return f"background-color: {_hex_to_rgba(color, alpha)}; font-weight: 600;"
    return _style


def _apply_cell_highlights(styled, df: pd.DataFrame):
    """Chains severity_label / sentiment highlighting onto a Styler object,
    only for columns that are actually present."""
    map_fn = styled.map if hasattr(styled, "map") else styled.applymap
    if "severity_label" in df.columns:
        styled = map_fn(_categorical_highlight(SEVERITY_COLORS), subset=["severity_label"])
        map_fn = styled.map if hasattr(styled, "map") else styled.applymap
    if "sentiment" in df.columns:
        styled = map_fn(_categorical_highlight(SENTIMENT_COLORS), subset=["sentiment"])
    return styled


# ══════════════════════════════════════════════════════════════════════
# CHART 1 — Sentiment Breakdown (Donut)
# ══════════════════════════════════════════════════════════════════════

def _chart_sentiment_donut(df: pd.DataFrame) -> go.Figure:
    if "sentiment" not in df.columns or len(df) == 0:
        return empty_chart("Run NLP pipeline to see sentiment")

    counts = df["sentiment"].value_counts().reset_index()
    counts.columns = ["sentiment", "count"]
    colors = [SENTIMENT_COLORS.get(s, GRAY) for s in counts["sentiment"]]

    fig = go.Figure(go.Pie(
        labels=counts["sentiment"],
        values=counts["count"],
        hole=0.55,
        marker_colors=colors,
        textinfo="label+percent",
        textfont_size=12,
        hovertemplate="%{label}<br>Count: <b>%{value:,}</b><br>Share: <b>%{percent}</b><extra></extra>",
    ))
    fig.add_annotation(
        text=f"<b>{len(df):,}</b><br>total",
        x=0.5, y=0.5,
        font=dict(size=14, color=GOLD_10[4]),
        showarrow=False,
    )
    fig.update_layout(
        title="Sentiment Breakdown",
        showlegend=True,
        legend=dict(orientation="h", yanchor="bottom", y=-0.15, xanchor="center", x=0.5),
        margin=dict(l=0, r=0, t=40, b=30),
        height=300,
        **LAYOUT,
    )
    return fig


# ══════════════════════════════════════════════════════════════════════
# CHART 2 — Sentiment by Nationality
# ══════════════════════════════════════════════════════════════════════

def _chart_sentiment_by_nationality(df: pd.DataFrame) -> go.Figure:
    if "sentiment" not in df.columns or "nationality" not in df.columns or len(df) == 0:
        return empty_chart("No sentiment / nationality data")

    cross = df.groupby(["nationality", "sentiment"]).size().reset_index(name="count")
    cross = cross[cross["nationality"].isin(["KHM", "FOR"])]

    fig = px.bar(
        cross, x="nationality", y="count", color="sentiment",
        barmode="group", color_discrete_map=SENTIMENT_COLORS,
        title="Sentiment by Nationality",
        labels={"count": "Count", "nationality": "Nationality", "sentiment": "Sentiment"},
        text="count",
    )
    fig.update_traces(textposition="outside")
    fig.update_layout(
        margin=dict(l=0, r=0, t=40, b=0),
        height=300,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        **LAYOUT,
    )
    return fig


# ══════════════════════════════════════════════════════════════════════
# CHART 3 — Recovery Chance by Objection Type
# ══════════════════════════════════════════════════════════════════════

def _chart_recovery_by_type(df: pd.DataFrame) -> go.Figure:
    if "recovery_chance_%" not in df.columns or "objection_type" not in df.columns or len(df) == 0:
        return empty_chart("No recovery / type data")

    avg_rec = df.groupby("objection_type")["recovery_chance_%"].mean().reset_index()
    avg_rec.columns = ["type", "recovery"]
    avg_rec = avg_rec.sort_values("recovery", ascending=True)

    colors = [GOLD_10[i % len(GOLD_10)] for i in range(len(avg_rec))]

    fig = go.Figure(go.Bar(
        x=avg_rec["recovery"],
        y=avg_rec["type"],
        orientation="h",
        marker_color=colors,
        text=[f"{r:.1f}%" for r in avg_rec["recovery"]],
        textposition="outside",
        hovertemplate="%{y}<br>Avg recovery: <b>%{x:.1f}%</b><extra></extra>",
    ))
    fig.update_layout(
        title="Avg Recovery Chance by Objection Type",
        xaxis_title="Recovery chance (%)",
        xaxis=dict(range=[0, 105]),
        yaxis_title=None,
        showlegend=False,
        margin=dict(l=0, r=60, t=40, b=0),
        height=360,
        **LAYOUT,
    )
    return fig


# ══════════════════════════════════════════════════════════════════════
# TABLE — Top 10 Most Severe Quotes
# ══════════════════════════════════════════════════════════════════════

def _table_top_severe(df: pd.DataFrame) -> None:
    if "severity_label" not in df.columns or len(df) == 0:
        st.info("Run NLP pipeline to see severe quotes.")
        return

    cols = ["client_name", "quote_english", "objection_type", "severity_label",
            "severity_confidence", "recovery_chance_%", "sentiment"]
    available = [c for c in cols if c in df.columns]

    # Rank Critical > Medium > Low first (the actual model classification),
    # then use the model's confidence as a tiebreaker within the same class.
    sort_cols = [c for c in ["severity_rank", "severity_confidence"] if c in df.columns]
    top10 = df.sort_values(sort_cols, ascending=False)[available].head(10).reset_index(drop=True)
    top10.index += 1

    rename = {
        "client_name": "Client", "quote_english": "Quote",
        "objection_type": "Objection Type", "severity_label": "Level",
        "severity_confidence": "Confidence %", "recovery_chance_%": "Recovery %",
        "sentiment": "Sentiment",
    }
    top10 = top10.rename(columns=rename)

    theme.section_heading("Top 10 Most Severe Objections", icon_key="alert_octagon")
    st.dataframe(
        top10,
        use_container_width=True,
        height=360,
        column_config={
            "Confidence %": st.column_config.ProgressColumn("Confidence %", min_value=0, max_value=100, format="%.1f%%"),
            "Recovery %": st.column_config.ProgressColumn("Recovery %", min_value=0, max_value=100, format="%.1f%%"),
            "Quote": st.column_config.TextColumn("Quote", width="large"),
        }
    )


# ══════════════════════════════════════════════════════════════════════
# TABLE — Recovery Candidates
# ══════════════════════════════════════════════════════════════════════
 
def _render_recovery_candidates(df: pd.DataFrame) -> None:
    if "recovery_chance_%" not in df.columns:
        return
    theme.section_heading("Recovery Candidates", icon_key="trending_up")
    cols = [c for c in ["client_name", "objection_type", "recovery_chance_%",
                         "severity_label", "sentiment"] if c in df.columns]
    top_df = df.sort_values("recovery_chance_%", ascending=False).head(10)[cols].copy()
 
    gold_cmap = LinearSegmentedColormap.from_list("gold_scale", [CREAM, GOLD_2, GOLD_4])
    styled = (
        top_df.style
        .background_gradient(subset=["recovery_chance_%"], cmap=gold_cmap)
        .set_properties(**{"text-align": "left"})
        .set_table_styles([{"selector": "th", "props": [("text-align", "left")]}])
        .format({"recovery_chance_%": "{:.1f}%"})
    )
    styled = _apply_cell_highlights(styled, top_df)
    st.dataframe(styled, use_container_width=True, height=400)
 
 
# ══════════════════════════════════════════════════════════════════════
# TABLE — Critical Cases
# ══════════════════════════════════════════════════════════════════════
 
def _render_critical_cases(df: pd.DataFrame) -> None:
    if "severity_label" not in df.columns:
        return
    theme.section_heading("Critical Objection Cases", icon_key="alert_triangle")
    critical = df[df["severity_label"] == "Critical"].copy()
    if "severity_confidence" in critical.columns:
        critical = critical.sort_values("severity_confidence", ascending=False)
    critical = critical.head(10)
    cols = [c for c in ["client_name", "objection_type", "severity_label", "severity_confidence",
                         "sentiment"] if c in critical.columns]
    critical = critical[cols].copy()
 
    if "severity_confidence" in critical.columns:
        gold_cmap = LinearSegmentedColormap.from_list("gold_scale", [CREAM, GOLD_2, GOLD_4])
        styled = (
            critical.style
            .background_gradient(subset=["severity_confidence"], cmap=gold_cmap)
            .set_properties(**{"text-align": "left"})
            .set_table_styles([{"selector": "th", "props": [("text-align", "left")]}])
            .format({"severity_confidence": "{:.1f}%"})
        )
        styled = _apply_cell_highlights(styled, critical)
        st.dataframe(styled, use_container_width=True, height=350)
    else:
        styled = _apply_cell_highlights(critical.style, critical)
        st.dataframe(styled, use_container_width=True, height=350)
 
 
# ══════════════════════════════════════════════════════════════════════
# CATEGORY VALIDATION (optional)
# ══════════════════════════════════════════════════════════════════════

def _chart_category_validation(df: pd.DataFrame):
    if "predicted_category" not in df.columns or "objection_type" not in df.columns or len(df) == 0:
        return None
    if "category_match" not in df.columns:
        df["category_match"] = (df["predicted_category"] == df["objection_type"])

    match_by_type = df.groupby("objection_type")["category_match"].agg(["sum", "count"]).reset_index()
    match_by_type.columns = ["type", "matched", "total"]
    match_by_type["match_rate"] = (match_by_type["matched"] / match_by_type["total"] * 100).round(1)
    match_by_type = match_by_type.sort_values("match_rate", ascending=True)

    overall = round(df["category_match"].mean() * 100, 1)

    colors = [GOLD_10[i % len(GOLD_10)] for i in range(len(match_by_type))]

    fig = go.Figure(go.Bar(
        x=match_by_type["match_rate"],
        y=match_by_type["type"],
        orientation="h",
        marker_color=colors,
        text=[f"{r:.1f}%  ({m}/{t})" for r, m, t in zip(
            match_by_type["match_rate"], match_by_type["matched"], match_by_type["total"])],
        textposition="outside",
        hovertemplate="%{y}<br>Match rate: <b>%{x:.1f}%</b><extra></extra>",
    ))
    fig.add_vline(x=overall, line_dash="dash", line_color=GOLD_10[4],
                  annotation_text=f"Overall {overall:.1f}%",
                  annotation_position="bottom right",
                  annotation_font_color=GOLD_10[4])
    fig.update_layout(
        title="NLP Category Validation (NLP vs Staff Label)",
        xaxis_title="Match rate (%)",
        xaxis=dict(range=[0, 110]),
        yaxis_title=None,
        showlegend=False,
        margin=dict(l=0, r=60, t=40, b=0),
        height=360,
        **LAYOUT,
    )
    return fig


# ══════════════════════════════════════════════════════════════════════
# MAIN RENDER
# ══════════════════════════════════════════════════════════════════════

def render_nlp_analysis_dashboard(df: pd.DataFrame) -> None:
    theme.section_heading("NLP Analysis", icon_key="bar_chart_2")

    if len(df) == 0:
        st.warning("No data matches the current filters.")
        return

    # ══════════════════════════════════════════════════════════════════
    # SECTION A — FILTER PANEL
    # ══════════════════════════════════════════════════════════════════

    sel_types  = st.session_state.get("oa_filter_type", [])
    sel_sev    = st.session_state.get("oa_filter_sev",  [])
    sel_sent   = st.session_state.get("oa_filter_sent", [])
    date_range = None

    with st.expander("Filter Data", expanded=False):
        fc1, fc2, fc3, fc4 = st.columns(4)

        with fc1:
            obj_types = sorted(df["objection_type"].dropna().unique().tolist()) if "objection_type" in df.columns else []
            sel_types = st.multiselect("Objection Type", obj_types, key="oa_filter_type")

        with fc2:
            sev_labels    = ["Critical", "Medium", "Low"]
            available_sev = [s for s in sev_labels if "severity_label" in df.columns and s in df["severity_label"].values]
            sel_sev       = st.multiselect("Severity Level", available_sev, key="oa_filter_sev")

        with fc3:
            sentiments = sorted(df["sentiment"].dropna().unique().tolist()) if "sentiment" in df.columns else []
            sel_sent   = st.multiselect("Sentiment", sentiments, key="oa_filter_sent")

        with fc4:
            if "first_contact_date" in df.columns:
                min_d = df["first_contact_date"].min()
                max_d = df["first_contact_date"].max()
                if pd.notna(min_d) and pd.notna(max_d):
                    date_range = st.date_input(
                        "Date Range",
                        value=(min_d.date(), max_d.date()),
                        min_value=min_d.date(),
                        max_value=max_d.date(),
                        key="oa_filter_date",
                    )

    df_filtered = df.copy()
    if sel_types:
        df_filtered = df_filtered[df_filtered["objection_type"].isin(sel_types)]
    if sel_sev:
        df_filtered = df_filtered[df_filtered["severity_label"].isin(sel_sev)]
    if sel_sent:
        df_filtered = df_filtered[df_filtered["sentiment"].isin(sel_sent)]
    if date_range and isinstance(date_range, (list, tuple)) and len(date_range) == 2:
        start, end  = pd.Timestamp(date_range[0]), pd.Timestamp(date_range[1])
        df_filtered = df_filtered[
            (df_filtered["first_contact_date"] >= start) &
            (df_filtered["first_contact_date"] <= end)
        ]

    active_filters = len(sel_types) + len(sel_sev) + len(sel_sent)
    if active_filters > 0:
        st.info(f"Showing **{len(df_filtered):,}** of {len(df):,} records ({active_filters} filter(s) active)")

    if len(df_filtered) == 0:
        st.warning("No records match the selected filters.")
        return

    st.markdown('<div style="height:8px;"></div>', unsafe_allow_html=True)

    # ══════════════════════════════════════════════════════════════════
    # SECTION B — CHARTS
    # ══════════════════════════════════════════════════════════════════

    col1, col2 = st.columns([2, 3])
    with col1:
        st.plotly_chart(_chart_sentiment_donut(df_filtered), use_container_width=True, key="oa_sentiment_donut")
    with col2:
        st.plotly_chart(_chart_sentiment_by_nationality(df_filtered), use_container_width=True, key="oa_sentiment_nat")

    st.markdown('<div style="height:8px;"></div>', unsafe_allow_html=True)

    st.plotly_chart(_chart_recovery_by_type(df_filtered), use_container_width=True, key="oa_rec_by_type")

    st.markdown('<div style="height:8px;"></div>', unsafe_allow_html=True)

    _table_top_severe(df_filtered)

    val_chart = _chart_category_validation(df_filtered)
    if val_chart is not None:
        with st.expander("Optional: Category Validation Details", expanded=False):
            st.plotly_chart(val_chart, use_container_width=True, key="oa_cat_validation")

    st.divider()
    _render_recovery_candidates(df_filtered)

    st.divider()
    _render_critical_cases(df_filtered)