"""
dashboard/theme.py
Shared visual theme — Explorer by SL dashboard.
"""

import streamlit as st

# ══════════════════════════════════════════════════════════════════════
# COLOR TOKENS
# ══════════════════════════════════════════════════════════════════════

GOLD       = "#FFD920"
GOLD_DEEP  = "#B8860B"
GOLD_PALE  = "#FFF6D9"
CREAM_BG   = "#FFFEF0"
PAGE_BG    = "#FFFFFF"
WHITE      = "#FFFFFF"
TEXT_DARK  = "#111827"
TEXT_GRAY  = "#6B7280"
TEXT_LIGHT = "#9CA3AF"
GREEN      = "#16A34A"
RED        = "#DC2626"
ORANGE     = "#F59E0B"
BORDER     = "#E5E7EB"

# Sidebar — warm gold-to-cream gradient background
SIDEBAR_BG_1     = "#FFE49A"   # warm deeper gold-cream, top of gradient
SIDEBAR_BG_2     = "#FFFDF6"   # soft near-white cream, bottom of gradient
SIDEBAR_TEXT     = "#8A6D3B"   # warm brown-gold — inactive nav labels/icons
SIDEBAR_TEXT_DIM = "#C9A227"   # divider / faint accents
SIDEBAR_ACTIVE_TEXT = "#B8860B"  # gold-deep text/icon on the white active pill


# ══════════════════════════════════════════════════════════════════════
# ICON LIBRARY (inline SVG)
# ══════════════════════════════════════════════════════════════════════

_SVG = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'

ICONS = {
    "users": _SVG + '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>',
    "target": _SVG + '<circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="5"/><circle cx="12" cy="12" r="1.4" fill="currentColor"/></svg>',
    "trending_up": _SVG + '<polyline points="22 7 13.5 15.5 8.5 10.5 2 17"/><polyline points="16 7 22 7 22 13"/></svg>',
    "alert_triangle": _SVG + '<path d="m21.73 18-8-14a2 2 0 0 0-3.46 0l-8 14A2 2 0 0 0 4 21h16a2 2 0 0 0 1.73-3Z"/><line x1="12" y1="9" x2="12" y2="13"/><line x1="12" y1="17" x2="12.01" y2="17"/></svg>',
    "frown": _SVG + '<circle cx="12" cy="12" r="9"/><path d="M16 16s-1.5-2-4-2-4 2-4 2"/><line x1="9" y1="9" x2="9.01" y2="9"/><line x1="15" y1="9" x2="15.01" y2="9"/></svg>',
    "alert_octagon": _SVG + '<path d="M7.86 2h8.28L22 7.86v8.28L16.14 22H7.86L2 16.14V7.86Z"/><line x1="12" y1="8" x2="12" y2="12"/><line x1="12" y1="16" x2="12.01" y2="16"/></svg>',
    "bar_chart": _SVG + '<line x1="18" y1="20" x2="18" y2="10"/><line x1="12" y1="20" x2="12" y2="4"/><line x1="6" y1="20" x2="6" y2="14"/><line x1="2" y1="20" x2="22" y2="20"/></svg>',
    "clock": _SVG + '<circle cx="12" cy="12" r="10"/><polyline points="12 6 12 12 16 14"/></svg>',
}


# ══════════════════════════════════════════════════════════════════════
# CSS
# ══════════════════════════════════════════════════════════════════════

def inject_css() -> None:
    st.markdown(f"""
    <style>
    .stApp {{ background-color: {PAGE_BG}; }}

    [data-testid="stAppViewContainer"] .main .block-container {{
        background-color: {WHITE};
        border-radius: 20px;
        padding-top: 2rem !important;
        padding-left: 2rem !important;
        padding-right: 2rem !important;
        padding-bottom: 2rem !important;
        margin-top: 0 !important;
        box-shadow: 0 2px 20px rgba(0,0,0,0.06);
    }}

    /* Sidebar */
    [data-testid="stSidebar"] {{
        background-color: #FFFDF4;
        border-right: 1.5px solid {GOLD};
        border-top-right-radius: 24px;
    }}
    [data-testid="stSidebar"] > div:first-child {{
        padding-top: 0;
        padding-bottom: 1.4rem;
    }}
    [data-testid="stSidebar"] button {{
        justify-content: flex-start !important;
        text-align: left !important;
        box-shadow: none !important;
        font-size: 0.93rem !important;
        font-weight: 500 !important;
        padding: 0.65rem 1rem !important;
        margin-bottom: 4px !important;
        border-radius: 10px !important;
        transition: all 0.18s ease !important;
    }}
    [data-testid="stSidebar"] button[kind="secondary"] {{
        background-color: transparent !important;
        color: {TEXT_GRAY} !important;
        border: none !important;
    }}
    [data-testid="stSidebar"] button[kind="secondary"]:hover {{
        background-color: {GOLD_PALE} !important;
        color: {GOLD_DEEP} !important;
    }}
    [data-testid="stSidebar"] button[kind="primary"] {{
        background-color: {GOLD_PALE} !important;
        color: {GOLD_DEEP} !important;
        border: none !important;
        font-weight: 700 !important;
    }}
    [data-testid="stSidebar"] [data-testid="stSidebarContent"] {{
        padding-left: 1rem !important;
        padding-right: 1rem !important;
        scrollbar-width: none !important;
        -ms-overflow-style: none !important;
    }}
    [data-testid="stSidebarContent"]::-webkit-scrollbar {{ display: none !important; }}
    [data-testid="collapsedControl"] {{
        background: #FFFDF4 !important;
        border-right: 2px solid {GOLD} !important;
    }}

    /* Refresh button */
    div[class*="st-key-refresh_btn_box"] button {{
        border: 1.2px solid {GOLD} !important;
        border-radius: 16px !important;
        background-color: {WHITE} !important;
        color: {TEXT_DARK} !important;
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        box-shadow: none !important;
        transition: all 0.18s ease !important;
    }}
    div[class*="st-key-refresh_btn_box"] button:hover {{
        background-color: {GOLD_PALE} !important;
        border-color: {GOLD_DEEP} !important;
    }}

    /* Page body cream area */
    div[class*="st-key-page_body"] {{
        background-color: {CREAM_BG};
        border-radius: 16px;
        padding: 1.6rem 1.8rem 1.4rem 1.8rem;
        margin-top: 0.5rem;
    }}

    /* KPI rows — only add gap between cards, no outer padding */
    div[class*="st-key-kpi_row_1"],
    div[class*="st-key-kpi_row_2"] {{
        padding: 0 !important;
    }}
    div[class*="st-key-kpi_row_1"] [data-testid="stHorizontalBlock"],
    div[class*="st-key-kpi_row_2"] [data-testid="stHorizontalBlock"] {{
        gap: 56px !important;
    }}

    /* Header text */
    .header-title {{
        font-size: 2rem !important;
        font-weight: 900 !important;
        color: #111827 !important;
        line-height: 1.1 !important;
        margin: 0;
    }}
    .header-subtitle {{
        color: {TEXT_LIGHT} !important;
        font-size: 0.85rem !important;
        margin-top: 6px;
        font-weight: 500 !important;
    }}
    .header-stats {{
        font-size: 0.88rem !important;
        color: {TEXT_DARK} !important;
        line-height: 1.75 !important;
        text-align: right !important;
    }}
    .header-stats b {{ font-weight: 700 !important; }}

    /* Section heading */
    .section-heading {{
        display: flex;
        align-items: center;
        gap: 10px;
        font-size: 1.35rem;
        font-weight: 800;
        color: {TEXT_DARK};
        margin: 0 0 1.2rem 0;
        padding-bottom: 10px;
        border-bottom: 2px solid {GOLD_PALE};
    }}

    /* KPI card — rendered one per st.markdown call inside st.columns */
    /* KPI card — rendered one per st.markdown call inside st.columns */
    .kpi-card {{
        background: {WHITE};
        border: 2px solid {GOLD};
        border-radius: 16px;
        padding: 16px 18px;
        transition: box-shadow 0.2s ease, transform 0.18s ease;
    }}
    .kpi-card:hover {{
        box-shadow: 0 4px 16px rgba(255,217,32,0.22);
        transform: translateY(-2px);
    }}
    .kpi-card-top {{
        display: flex;
        align-items: center;
        justify-content: space-between;
        margin-bottom: 12px;
    }}
    .kpi-label {{
        color: {TEXT_GRAY};
        font-size: 0.82rem;
        font-weight: 600;
        line-height: 1.35;
        max-width: 70%;
    }}
    .kpi-icon-circle {{
        width: 40px;
        height: 40px;
        min-width: 40px;
        border-radius: 10px;
        display: flex;
        align-items: center;
        justify-content: center;
    }}
    .kpi-divider {{
        display: none;
    }}
    .kpi-value-row {{
        display: flex;
        align-items: baseline;
        gap: 8px;
        margin: 0 0 4px 0;
    }}
    .kpi-value {{
        font-size: 1.85rem;
        font-weight: 900;
        color: {TEXT_DARK};
        letter-spacing: -1px;
        line-height: 1;
    }}
    .kpi-delta {{
        font-size: 0.75rem;
        font-weight: 700;
        white-space: nowrap;
    }}
    .kpi-caption {{
        color: {TEXT_LIGHT};
        font-size: 0.75rem;
        margin-top: 4px;
        font-weight: 500;
    }}

    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {{
        gap: 4px;
        background-color: {WHITE};
        border-radius: 10px;
        padding: 4px;
        border: 1px solid {GOLD_PALE};
    }}
    .stTabs [data-baseweb="tab"] {{
        border-radius: 8px;
        padding: 6px 18px;
        font-size: 0.86rem;
        font-weight: 500;
        color: {TEXT_GRAY};
    }}
    .stTabs [aria-selected="true"] {{
        background-color: {GOLD} !important;
        color: {TEXT_DARK} !important;
        font-weight: 700 !important;
    }}

    h2, h3 {{ color: {TEXT_DARK} !important; font-weight: 800 !important; }}
    h4 {{ color: {GOLD_DEEP} !important; font-weight: 700 !important; }}
    hr {{ border-color: {GOLD_PALE} !important; margin: 1.2rem 0 !important; }}

    [data-testid="stDataFrame"] {{
        background-color: {CREAM_BG};
        border: 1px solid {GOLD_PALE};
        border-radius: 10px;
    }}
    [data-testid="stMetric"] {{
        background: {WHITE};
        border: 2px solid {GOLD};
        border-radius: 14px;
        padding: 16px 20px;
    }}
    [data-testid="stMetricLabel"] {{
        font-size: 0.88rem !important;
        color: {TEXT_GRAY} !important;
        font-weight: 600 !important;
    }}
    [data-testid="stMetricValue"] {{
        font-size: 1.9rem !important;
        font-weight: 900 !important;
        color: {TEXT_DARK} !important;
    }}
    .js-plotly-plot {{ border-radius: 12px; }}
    </style>
    """, unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════
# KPI CARD — one card per call, rendered inside a native st.column
# ══════════════════════════════════════════════════════════════════════

def kpi_card(label: str,
             value: str,
             icon_key: str,
             caption: str = "",
             delta_text: str | None = None,
             delta_good: bool = True,
             circle_bg: str = GOLD_PALE,
             icon_color: str = GOLD_DEEP) -> None:
    """Render a single KPI card. Call this INSIDE an st.column."""
    delta_html = ""
    if delta_text:
        arrow = "↑" if delta_good else "↓"
        color = GREEN if delta_good else RED
        delta_html = f'<span class="kpi-delta" style="color:{color};">{arrow} {delta_text}</span>'

    icon_svg = ICONS.get(icon_key, ICONS["target"])

    html = f"""
<div class="kpi-card">
  <div class="kpi-card-top">
    <span class="kpi-label">{label}</span>
    <span class="kpi-icon-circle" style="background:{circle_bg};color:{icon_color};">{icon_svg}</span>
  </div>
  <div class="kpi-divider"></div>
  <div class="kpi-value-row">
    <span class="kpi-value">{value}</span>
    {delta_html}
  </div>
  <div class="kpi-caption">{caption}</div>
</div>"""

    st.markdown(html, unsafe_allow_html=True)


def section_heading(title: str, icon_key: str = "bar_chart") -> None:
    icon_svg = ICONS.get(icon_key, ICONS["bar_chart"])
    st.markdown(
        f'<div class="section-heading">{icon_svg} {title}</div>',
        unsafe_allow_html=True,
    )


# ══════════════════════════════════════════════════════════════════════
# SIDEBAR NAV
# ══════════════════════════════════════════════════════════════════════

NAV_ITEMS = [
    ("Executive Overview", "Executive Overview"),
    ("Objection Analysis", "Objection Analysis"),
    ("NLP Analysis",       "NLP Analysis"),
    ("Lead Tracking",      "Lead Tracking"),
]

# SVG strings for each nav item — injected via CSS into button ::before pseudo-element
_NAV_ICONS_CSS = {
    "Executive Overview": (
        "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 24 24' width='18' height='18' "
        "fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' "
        "stroke-linejoin='round' xmlns='http://www.w3.org/2000/svg'%3E"
        "%3Cline x1='18' y1='20' x2='18' y2='10'/%3E"
        "%3Cline x1='12' y1='20' x2='12' y2='4'/%3E"
        "%3Cline x1='6' y1='20' x2='6' y2='14'/%3E"
        "%3Cline x1='2' y1='20' x2='22' y2='20'/%3E"
        "%3C/svg%3E\")"
    ),
    "Lead Tracking": (
        "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 24 24' width='18' height='18' "
        "fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' "
        "stroke-linejoin='round' xmlns='http://www.w3.org/2000/svg'%3E"
        "%3Cpolyline points='22 7 13.5 15.5 8.5 10.5 2 17'/%3E"
        "%3Cpolyline points='16 7 22 7 22 13'/%3E"
        "%3C/svg%3E\")"
    ),
    "Objection Analysis": (
        "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 24 24' width='18' height='18' "
        "fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' "
        "stroke-linejoin='round' xmlns='http://www.w3.org/2000/svg'%3E"
        "%3Cpath d='M7.86 2h8.28L22 7.86v8.28L16.14 22H7.86L2 16.14V7.86Z'/%3E"
        "%3Cline x1='12' y1='8' x2='12' y2='12'/%3E"
        "%3Cline x1='12' y1='16' x2='12.01' y2='16'/%3E"
        "%3C/svg%3E\")"
    ),
    "NLP Analysis": (
        "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 24 24' width='18' height='18' "
        "fill='none' stroke='currentColor' stroke-width='2' stroke-linecap='round' "
        "stroke-linejoin='round' xmlns='http://www.w3.org/2000/svg'%3E"
        "%3Cpath d='M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z'/%3E"
        "%3Cline x1='7' y1='8' x2='17' y2='8'/%3E"
        "%3Cline x1='7' y1='12' x2='13' y2='12'/%3E"
        "%3C/svg%3E\")"
    ),
}


_NAV_SVG_INLINE = {
    "Executive Overview": (
        "<svg viewBox='0 0 24 24' width='16' height='16' fill='none' stroke='currentColor' "
        "stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>"
        "<line x1='18' y1='20' x2='18' y2='10'/><line x1='12' y1='20' x2='12' y2='4'/>"
        "<line x1='6' y1='20' x2='6' y2='14'/><line x1='2' y1='20' x2='22' y2='20'/></svg>"
    ),
    "Objection Analysis": (
        "<svg viewBox='0 0 24 24' width='16' height='16' fill='none' stroke='currentColor' "
        "stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M7.86 2h8.28L22 7.86v8.28L16.14 22H7.86L2 16.14V7.86Z'/>"
        "<line x1='12' y1='8' x2='12' y2='12'/><line x1='12' y1='16' x2='12.01' y2='16'/></svg>"
    ),
    "NLP Analysis": (
        "<svg viewBox='0 0 24 24' width='16' height='16' fill='none' stroke='currentColor' "
        "stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>"
        "<path d='M21 15a2 2 0 0 1-2 2H7l-4 4V5a2 2 0 0 1 2-2h14a2 2 0 0 1 2 2z'/>"
        "<line x1='7' y1='8' x2='17' y2='8'/><line x1='7' y1='12' x2='13' y2='12'/></svg>"
    ),
    "Lead Tracking": (
        "<svg viewBox='0 0 24 24' width='16' height='16' fill='none' stroke='currentColor' "
        "stroke-width='2' stroke-linecap='round' stroke-linejoin='round'>"
        "<polyline points='22 7 13.5 15.5 8.5 10.5 2 17'/>"
        "<polyline points='16 7 22 7 22 13'/></svg>"
    ),
}


def render_sidebar_nav(logo_path: str | None = None) -> str:
    if "active_page" not in st.session_state:
        st.session_state.active_page = NAV_ITEMS[0][0]

    with st.sidebar:
        if logo_path:
            _, col_c, _ = st.columns([0.8, 3, 0.8])
            with col_c:
                st.image(logo_path, use_container_width=True)

        st.markdown(
            f'<div style="height:1px;background:{GOLD};margin:16px 0 20px 0;'
            f'opacity:0.4;border-radius:2px;"></div>',
            unsafe_allow_html=True,
        )

        # Each nav item is now a REAL st.button — no invisible overlay
        # button stacked on a separate styled div. There is exactly one
        # element, it's both what the user sees and what they click, so
        # there's nothing left to ever go out of alignment.
        #
        # Active/inactive look comes from Streamlit's own button
        # `type` ("primary"/"secondary"), which the global sidebar
        # button CSS above already colors correctly. We only need to
        # add the icon (via ::before, same trick as the refresh button)
        # and a little flex layout so the icon sits next to the label.
        icon_css_rules = []
        for label, _ in NAV_ITEMS:
            btn_key   = f"nav_btn_{label.replace(' ', '_')}"
            gray_icon = _NAV_ICONS_CSS[label].replace(
                "currentColor", TEXT_GRAY.replace("#", "%23"))
            gold_icon = _NAV_ICONS_CSS[label].replace(
                "currentColor", GOLD_DEEP.replace("#", "%23"))
            icon_css_rules.append(f"""
            div[class*="st-key-{btn_key}"] button[kind="secondary"] p::before {{
                content: {gray_icon} !important;
            }}
            div[class*="st-key-{btn_key}"] button[kind="primary"] p::before {{
                content: {gold_icon} !important;
            }}
            """)

        st.markdown(f"""
        <style>
        [data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div {{
            gap: 4px !important;
        }}
        [data-testid="stSidebar"] div[class*="st-key-nav_btn_"] button {{
            display: flex !important;
            align-items: center !important;
        }}
        [data-testid="stSidebar"] div[class*="st-key-nav_btn_"] button p {{
            display: flex !important;
            align-items: center !important;
            margin: 0 !important;
        }}
        [data-testid="stSidebar"] div[class*="st-key-nav_btn_"] button p::before {{
            display: inline-block !important;
            width: 24px !important;
            min-width: 24px !important;
            height: 18px !important;
            margin-right: 12px !important;
            flex-shrink: 0 !important;

            background-position: center center !important;
            background-repeat: no-repeat !important;
            background-size: 18px 18px !important;
        }}
        div[class*="st-key-nav_btn_Lead_Tracking"] button p::before {{
            margin-left: -24px !important;
        }}
        div[class*="st-key-nav_btn_NLP_Analysis"] button p::before {{
            margin-left: -34px !important;
        }}
        {''.join(icon_css_rules)}
        </style>
        """, unsafe_allow_html=True)

        for label, _ in NAV_ITEMS:
            is_active = st.session_state.active_page == label
            if st.button(
                label,
                key=f"nav_btn_{label.replace(' ', '_')}",
                use_container_width=True,
                type="primary" if is_active else "secondary",
            ):
                st.session_state.active_page = label
                st.rerun()

    return st.session_state.active_page


# ══════════════════════════════════════════════════════════════════════
# HEADER
# ══════════════════════════════════════════════════════════════════════

def render_header(title: str,
                  subtitle: str,
                  total_rows: int,
                  filtered_rows: int,
                  updated_str: str) -> bool:
    col_title, col_info = st.columns([1.8, 1.2])

    with col_title:
        st.markdown(f'<p class="header-title">{title}</p>', unsafe_allow_html=True)
        st.markdown(f'<p class="header-subtitle">{subtitle}</p>', unsafe_allow_html=True)

    with col_info:
        st.markdown(
            f'<div class="header-stats">'
            f'<b>Total records:</b> {total_rows:,}<br>'
            f'<b>Filtered:</b> {filtered_rows:,}<br>'
            f'<b>Updated:</b> {updated_str}</div>',
            unsafe_allow_html=True,
        )
        st.markdown('<div style="height:8px;"></div>', unsafe_allow_html=True)
        # Inject SVG refresh icon via CSS ::before on the button
        _refresh_icon = (
            "url(\"data:image/svg+xml,%3Csvg viewBox='0 0 24 24' width='16' height='16' "
            "fill='none' stroke='%23111827' stroke-width='2' stroke-linecap='round' "
            "stroke-linejoin='round' xmlns='http://www.w3.org/2000/svg'%3E"
            "%3Cpolyline points='23 4 23 10 17 10'/%3E"
            "%3Cpolyline points='1 20 1 14 7 14'/%3E"
            "%3Cpath d='M3.51 9a9 9 0 0 1 14.85-3.36L23 10M1 14l4.64 4.36A9 9 0 0 0 20.49 15'/%3E"
            "%3C/svg%3E\")"
        )
        st.markdown(f"""
        <style>
        div[class*="st-key-refresh_btn_box"] button {{
            display: flex !important;
            align-items: center !important;
            justify-content: center !important;
            gap: 8px !important;
        }}
        div[class*="st-key-refresh_btn_box"] button p::before {{
            content: {_refresh_icon} !important;
            display: inline-block !important;
            width: 16px !important;
            height: 16px !important;
            vertical-align: middle !important;
            margin-right: 6px !important;
            flex-shrink: 0 !important;
        }}

        div[class*="st-key-refresh_btn_box"] {{
            margin-top: -1rem !important;
            display: flex !important;
            justify-content: flex-end !important;
        }}
        div[class*="st-key-refresh_btn_box"] > div {{
            display: flex !important;
            justify-content: flex-end !important;
            width: 100% !important;
        }}
        div[class*="st-key-refresh_btn_box"] button {{
            width: 180px !important;
            margin-left: auto !important;
        }}
        </style>
        """, unsafe_allow_html=True)
        with st.container(key="refresh_btn_box"):
            clicked = st.button("Refresh Data", key="btn_refresh", use_container_width=False)

    st.markdown(
        f'<hr style="border:none;border-top:1.5px solid {GOLD_PALE};margin:12px 0 0 0;">',
        unsafe_allow_html=True,
    )
    return clicked