import os
import sys
import streamlit as st
import pandas as pd
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import theme
from executive_dashboard import render_executive_dashboard
from lead_tracking_dashboard import render_lead_tracking_dashboard
from customer_objection_dashboard import render_customer_objection_dashboard
from nlp_analysis_dashboard import render_nlp_analysis_dashboard

# ══════════════════════════════════════════════════════════════════════
# PAGE CONFIG
# ══════════════════════════════════════════════════════════════════════

st.set_page_config(
    page_title="Explorer by SL — Objection Intelligence",
    page_icon="dashboard/assets/logo-transparent.png",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        "About": (
            "Explorer by SL — Client Objection "
            "Intelligence Dashboard\n"
            "Built by Data Analytics Team"
        )
    }
)

theme.inject_css()

# Override Streamlit's hardcoded block-container padding-top
st.markdown(
    "<style>div.block-container{padding-top:2rem!important;}</style>",
    unsafe_allow_html=True,
)


# ══════════════════════════════════════════════════════════════════════
# DATA LOADER
# ══════════════════════════════════════════════════════════════════════

@st.cache_data(ttl=300, show_spinner=False)
def load_data():
    from config.settings import (
        NLP_OBJECTIONS_PATH,
        CLEAN_OBJECTIONS_PATH,
    )

    for path, label in [
        (NLP_OBJECTIONS_PATH,   "NLP output"),
        (CLEAN_OBJECTIONS_PATH, "Clean data"),
    ]:
        if os.path.exists(path):
            df = pd.read_csv(path, encoding="utf-8-sig")
            df["first_contact_date"] = pd.to_datetime(
                df["first_contact_date"], errors="coerce")
            if "last_updated" in df.columns:
                df["last_updated"] = pd.to_datetime(
                    df["last_updated"], errors="coerce")
            return df, label

    return pd.DataFrame(), "No data"


def _get_previous_period(df: pd.DataFrame) -> pd.DataFrame:
    if "first_contact_date" not in df.columns or len(df) == 0:
        return pd.DataFrame()

    min_d = df["first_contact_date"].min()
    max_d = df["first_contact_date"].max()
    span  = max_d - min_d
    prev_end   = min_d - pd.Timedelta(days=1)
    prev_start = prev_end - span

    for path in ["data/processed/objections_nlp.csv",
                 "data/processed/objections_clean.csv"]:
        if os.path.exists(path):
            full = pd.read_csv(path, encoding="utf-8-sig")
            full["first_contact_date"] = pd.to_datetime(
                full["first_contact_date"], errors="coerce")
            return full[
                (full["first_contact_date"] >= prev_start) &
                (full["first_contact_date"] <= prev_end)
            ].copy()

    return pd.DataFrame()


# ══════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════

def main() -> None:
    # Sidebar nav — must come first so active_page is set
    active_page = theme.render_sidebar_nav(
        logo_path="dashboard/assets/logo-transparent.png")

    # ── Send Report Now (on-demand PDF + email) ──────────────────────
    with st.sidebar:
        st.markdown(
            f'<hr style="border:none;border-top:1.5px solid {theme.GOLD_PALE};'
            f'margin:4px 0 4px 0;">',
            unsafe_allow_html=True,
        )

        _send_icon_gray = (
            "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 24 24' width='16' height='16' "
            f"fill='none' stroke='{theme.TEXT_GRAY.replace('#', '%23')}' stroke-width='2' "
            "stroke-linecap='round' stroke-linejoin='round' xmlns='http://www.w3.org/2000/svg'%3E"
            "%3Cline x1='22' y1='2' x2='11' y2='13'/%3E"
            "%3Cpolygon points='22 2 15 22 11 13 2 9 22 2'/%3E"
            "%3C/svg%3E\")"
        )
        _send_icon_gold = (
            "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 24 24' width='16' height='16' "
            f"fill='none' stroke='{theme.GOLD_DEEP.replace('#', '%23')}' stroke-width='2' "
            "stroke-linecap='round' stroke-linejoin='round' xmlns='http://www.w3.org/2000/svg'%3E"
            "%3Cline x1='22' y1='2' x2='11' y2='13'/%3E"
            "%3Cpolygon points='22 2 15 22 11 13 2 9 22 2'/%3E"
            "%3C/svg%3E\")"
        )
        st.markdown(f"""
        <style>
        div[class*="st-key-send_report_btn_box"] {{
            background-color: {theme.WHITE} !important;
            border: 1.5px solid {theme.GOLD} !important;
            border-radius: 12px !important;
            padding: 0px !important;
            margin-top: -10px !important;
            margin-bottom: 0 !important;
            transition: box-shadow 0.18s ease, transform 0.18s ease !important;
        }}
        div[class*="st-key-send_report_btn_box"]:hover {{
            box-shadow: 0 4px 14px rgba(255,217,32,0.25) !important;
            transform: translateY(-1px) !important;
        }}
        div[class*="st-key-send_report_btn_box"] button[kind="secondary"] {{
            display: flex !important;
            align-items: center !important;
            justify-content: flex-start !important;
            background-color: transparent !important;
            border: none !important;
            box-shadow: none !important;
            color: {theme.TEXT_GRAY} !important;
            padding: 0.7rem 1rem !important;
            font-size: 0.98rem !important;
            margin-bottom: 0 !important;
            min-height: unset !important;
        }}
        div[class*="st-key-send_report_btn_box"] button[kind="secondary"]:hover {{
            background-color: transparent !important;
            color: {theme.GOLD_DEEP} !important;
        }}
        div[class*="st-key-send_report_btn_box"] button p {{
            display: flex !important;
            align-items: center !important;
            margin: 0 !important;
        }}
        div[class*="st-key-send_report_btn_box"] button p::before {{
            content: {_send_icon_gray} !important;
            display: inline-block !important;
            width: 20px !important;
            height: 20px !important;
            margin-right: 12px !important;
            flex-shrink: 0 !important;
            background-position: center center !important;
            background-repeat: no-repeat !important;
            background-size: 18px 18px !important;
        }}
        div[class*="st-key-send_report_btn_box"] button:hover p::before {{
            content: {_send_icon_gold} !important;
        }}
        </style>
        """, unsafe_allow_html=True)


        with st.container(key="send_report_btn_box"):
            send_clicked = st.button(
                "Send Report Now", key="btn_send_report", use_container_width=True
            )

        if send_clicked:
            with st.spinner("Generating and emailing report..."):
                try:
                    from reports.send_report import run as send_report_now
                    pdf_path = send_report_now()
                    st.toast(f"Report sent! ({os.path.basename(pdf_path)})", icon="✅")
                except Exception as e:
                    st.toast(f"Failed to send report: {e}", icon="❌")

    # Load data
    with st.spinner("Loading data..."):
        df_full, data_label = load_data()

    if df_full is None or len(df_full) == 0:
        st.error(
            "❌ No data found.  \n"
            "Run the pipeline first:  \n"
            "`python pipeline/run_pipeline.py`")
        st.stop()

    df = df_full.copy()

    # Header (no wrapping container — render_header manages its own layout)
    refreshed = theme.render_header(
        title="Client Objection Intelligence Dashboard",
        subtitle="Explorer by SL · Automated Report & Analytics System",
        total_rows=len(df_full),
        filtered_rows=len(df),
        updated_str=datetime.now().strftime("%d %b %Y %H:%M"),
    )
    if refreshed:
        load_data.clear()   # clear only this cache entry, not all caches
        st.rerun()

    # Page content in cream area
    with st.container(key="page_body"):
        if active_page == "Executive Overview":
            render_executive_dashboard(df)
        elif active_page == "Lead Tracking":
            render_lead_tracking_dashboard(df)
        elif active_page == "Objection Analysis":
            render_customer_objection_dashboard(df)
        elif active_page == "NLP Analysis":
            render_nlp_analysis_dashboard(df)

    st.divider()
    st.caption(
        "Explorer by SL  ·  "
        "Automated Client Objection Intelligence System  ·  "
        f"Generated {datetime.now().strftime('%d %b %Y %H:%M')}  ·  "
        "CONFIDENTIAL — Internal Use Only"
    )


if __name__ == "__main__":
    main()