

import os
import sys
from datetime import datetime

import matplotlib
matplotlib.use("Agg")  # no display needed, just render to file
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak,
    ListFlowable, ListItem,
)
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfgen import canvas as canvas_mod

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import REPORT_DIR

# ══════════════════════════════════════════════════════
# FONT — Khmer client names need a Unicode font; Helvetica renders them
# as solid black boxes, so register a font that covers both scripts.
# ══════════════════════════════════════════════════════

_FONT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts", "NotoSansKhmer.ttf")
_FONT_NAME = "NotoSansKhmer"
if os.path.exists(_FONT_PATH):
    pdfmetrics.registerFont(TTFont(_FONT_NAME, _FONT_PATH))
else:
    _FONT_NAME = "Helvetica"  # fallback; Khmer names will render incorrectly

# ══════════════════════════════════════════════════════
# BRAND COLORS
# ══════════════════════════════════════════════════════

GOLD = colors.HexColor("#B8860B")
GOLD_LIGHT = colors.HexColor("#FFF6D9")
RED = colors.HexColor("#EF4444")
DARK = colors.HexColor("#1F2937")
GRAY = colors.HexColor("#9CA3AF")

GOLD_10_HEX = [
    "#5C3D00", "#8B6508", "#A0750A", "#B8860B", "#C89A0C",
    "#D4A000", "#E0B000", "#F5C400", "#FFD920", "#FFE96A",
]
SEVERITY_HEX = {"Critical": "#C89A0C", "Medium": "#F59E0B", "Low": "#FFD920"}
SENTIMENT_HEX = {"Positive": "#FFD920", "Neutral": "#F59E0B", "Negative": "#C89A0C"}

plt.rcParams.update({
    "font.size": 9,
    "axes.edgecolor": "#E8DFB8",
    "axes.grid": True,
    "grid.color": "#F5F0E0",
    "grid.linewidth": 0.6,
    "axes.axisbelow": True,
})


# ══════════════════════════════════════════════════════
# CHART BUILDERS — each renders one PNG and returns its path (or None)
# ══════════════════════════════════════════════════════

def _save(fig, out_path):
    fig.tight_layout()
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    return out_path


def _chart_severity_distribution(df, out_path):
    if "severity_label" not in df.columns or len(df) == 0:
        return None
    counts = df["severity_label"].value_counts().reindex(["Critical", "Medium", "Low"]).dropna()
    fig, ax = plt.subplots(figsize=(4.3, 3.4))
    ax.pie(counts.values, labels=counts.index, autopct="%1.1f%%", startangle=90,
           colors=[SEVERITY_HEX.get(k, "#999") for k in counts.index], textprops={"fontsize": 9})
    ax.set_title("Severity Distribution", fontsize=11, fontweight="bold")
    return _save(fig, out_path)


def _chart_severity_by_type(df, out_path):
    if "objection_type" not in df.columns or "severity_label" not in df.columns or len(df) == 0:
        return None
    cross = df.groupby(["objection_type", "severity_label"]).size().unstack(fill_value=0)
    for lvl in ["Low", "Medium", "Critical"]:
        if lvl not in cross.columns:
            cross[lvl] = 0
    cross = cross[["Low", "Medium", "Critical"]]
    totals = cross.sum(axis=1)
    crit_share = (cross["Critical"] / totals).sort_values(ascending=True)
    cross = cross.reindex(crit_share.index)

    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    left = np.zeros(len(cross))
    for lvl in ["Low", "Medium", "Critical"]:
        ax.barh(cross.index, cross[lvl], left=left, color=SEVERITY_HEX[lvl], label=lvl)
        left += cross[lvl].values
    ax.set_title("Severity Mix by Objection Type", fontsize=11, fontweight="bold")
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    ax.set_xlabel("Count")
    return _save(fig, out_path)


def _chart_sentiment_distribution(df, out_path):
    if "sentiment" not in df.columns or len(df) == 0:
        return None
    counts = df["sentiment"].value_counts().reindex(["Positive", "Neutral", "Negative"]).dropna()
    fig, ax = plt.subplots(figsize=(4.3, 3.4))
    ax.pie(counts.values, labels=counts.index, autopct="%1.1f%%", startangle=90,
           colors=[SENTIMENT_HEX.get(k, "#999") for k in counts.index], textprops={"fontsize": 9})
    ax.set_title("Sentiment Distribution", fontsize=11, fontweight="bold")
    return _save(fig, out_path)


def _chart_sentiment_by_type(df, out_path):
    if "objection_type" not in df.columns or "sentiment" not in df.columns or len(df) == 0:
        return None
    cross = df.groupby(["objection_type", "sentiment"]).size().unstack(fill_value=0)
    for s in ["Positive", "Neutral", "Negative"]:
        if s not in cross.columns:
            cross[s] = 0
    cross = cross[["Positive", "Neutral", "Negative"]]
    totals = cross.sum(axis=1)
    neg_share = (cross["Negative"] / totals).sort_values(ascending=True)
    cross = cross.reindex(neg_share.index)

    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    left = np.zeros(len(cross))
    for s in ["Positive", "Neutral", "Negative"]:
        ax.barh(cross.index, cross[s], left=left, color=SENTIMENT_HEX[s], label=s)
        left += cross[s].values
    ax.set_title("Sentiment Mix by Objection Type", fontsize=11, fontweight="bold")
    ax.legend(loc="lower right", fontsize=8, frameon=False)
    ax.set_xlabel("Count")
    return _save(fig, out_path)


def _chart_recovery_histogram(df, out_path):
    if "recovery_chance_%" not in df.columns or len(df) == 0:
        return None
    unresolved = df[df["solved"] == 0]["recovery_chance_%"] if "solved" in df.columns else df["recovery_chance_%"]
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    ax.hist(unresolved, bins=20, color="#B8860B", edgecolor="white")
    ax.axvline(unresolved.mean(), color="#EF4444", linestyle="--", linewidth=1.5,
               label=f"Avg {unresolved.mean():.1f}%")
    ax.set_title("Recovery Chance Distribution (Unsolved Cases)", fontsize=11, fontweight="bold")
    ax.set_xlabel("Recovery chance (%)")
    ax.set_ylabel("Count")
    ax.legend(fontsize=8, frameon=False)
    return _save(fig, out_path)


def _chart_objection_type_distribution(df, out_path):
    if "objection_type" not in df.columns or len(df) == 0:
        return None
    counts = df["objection_type"].value_counts().sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    colors_list = [GOLD_10_HEX[i % len(GOLD_10_HEX)] for i in range(len(counts))]
    ax.barh(counts.index, counts.values, color=colors_list)
    ax.set_title("Objection Type Distribution", fontsize=11, fontweight="bold")
    ax.set_xlabel("Count")
    return _save(fig, out_path)


def _chart_solve_rate_by_type(df, out_path):
    if "objection_type" not in df.columns or "solved" not in df.columns or len(df) == 0:
        return None
    stats = df.groupby("objection_type")["solved"].agg(["count", "sum"])
    stats["rate"] = (stats["sum"] / stats["count"] * 100).round(1)
    stats = stats.sort_values("rate", ascending=True)
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    colors_list = [GOLD_10_HEX[i % len(GOLD_10_HEX)] for i in range(len(stats))]
    ax.barh(stats.index, stats["rate"], color=colors_list)
    ax.set_title("Solve Rate by Objection Type", fontsize=11, fontweight="bold")
    ax.set_xlabel("Solve rate (%)")
    ax.set_xlim(0, 100)
    return _save(fig, out_path)


def _chart_type_by_nationality(df, out_path):
    if "objection_type" not in df.columns or "nationality" not in df.columns or len(df) == 0:
        return None
    cross = df[df["nationality"].isin(["KHM", "FOR"])].groupby(
        ["objection_type", "nationality"]).size().unstack(fill_value=0)
    if cross.empty:
        return None
    order = df["objection_type"].value_counts().index.tolist()
    cross = cross.reindex(order).dropna(how="all")
    fig, ax = plt.subplots(figsize=(6.6, 3.8))
    y = np.arange(len(cross))
    h = 0.35
    if "KHM" in cross.columns:
        ax.barh(y - h / 2, cross["KHM"], height=h, color="#F5C400", label="KHM")
    if "FOR" in cross.columns:
        ax.barh(y + h / 2, cross["FOR"], height=h, color="#B8860B", label="FOR")
    ax.set_yticks(y)
    ax.set_yticklabels(cross.index)
    ax.set_title("Objection Type by Nationality", fontsize=11, fontweight="bold")
    ax.set_xlabel("Count")
    ax.legend(fontsize=8, frameon=False)
    return _save(fig, out_path)


def _chart_top_destinations(df, out_path):
    if "destination_country" not in df.columns or len(df) == 0:
        return None
    counts = df["destination_country"].value_counts().head(10).sort_values(ascending=True)
    fig, ax = plt.subplots(figsize=(6.6, 3.6))
    colors_list = [GOLD_10_HEX[i % len(GOLD_10_HEX)] for i in range(len(counts))]
    ax.barh(counts.index, counts.values, color=colors_list)
    ax.set_title("Top 10 Destination Countries", fontsize=11, fontweight="bold")
    ax.set_xlabel("Count")
    return _save(fig, out_path)


def _chart_platform_mix(df, out_path):
    if "platform" not in df.columns or len(df) == 0:
        return None
    counts = df["platform"].value_counts()
    fig, ax = plt.subplots(figsize=(6.6, 3.4))
    colors_list = [GOLD_10_HEX[i % len(GOLD_10_HEX)] for i in range(len(counts))]
    ax.bar(counts.index, counts.values, color=colors_list)
    ax.set_title("Leads by Platform", fontsize=11, fontweight="bold")
    ax.set_ylabel("Count")
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right", fontsize=8)
    return _save(fig, out_path)


def _chart_monthly_trend(df, out_path):
    if "first_contact_date" not in df.columns or len(df) == 0:
        return None
    tmp = df.copy()
    tmp["first_contact_date"] = pd.to_datetime(tmp["first_contact_date"], errors="coerce")
    tmp = tmp.dropna(subset=["first_contact_date"])
    if len(tmp) == 0:
        return None
    tmp["month"] = tmp["first_contact_date"].dt.to_period("M").astype(str)
    trend = tmp.groupby("month").agg(Total=("solved", "count"), Solved=("solved", "sum")).reset_index()
    trend["rate"] = (trend["Solved"] / trend["Total"] * 100).round(1)

    fig, (ax1, ax2) = plt.subplots(2, 1, figsize=(6.6, 5.4), sharex=True)
    x = np.arange(len(trend))
    ax1.bar(x - 0.2, trend["Total"], width=0.4, color="#FFD920", label="Total")
    ax1.bar(x + 0.2, trend["Solved"], width=0.4, color="#B8860B", label="Solved")
    ax1.set_title("Monthly Objection Volume", fontsize=11, fontweight="bold")
    ax1.legend(fontsize=8, frameon=False)
    ax1.set_ylabel("Objections")

    ax2.plot(x, trend["rate"], color="#B8860B", marker="o", markersize=3)
    ax2.fill_between(x, trend["rate"], color="#FFD920", alpha=0.2)
    ax2.set_title("Monthly Solve Rate %", fontsize=11, fontweight="bold")
    ax2.set_ylabel("Solve rate (%)")
    ax2.set_xticks(x)
    ax2.set_xticklabels(trend["month"], rotation=45, ha="right", fontsize=7)
    return _save(fig, out_path)


# ══════════════════════════════════════════════════════
# TABLE HELPER
# ══════════════════════════════════════════════════════

def _df_to_table(df: pd.DataFrame, col_widths=None) -> Table:
    data = [list(df.columns)] + df.astype(str).values.tolist()
    table = Table(data, colWidths=col_widths, repeatRows=1)
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), GOLD),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTNAME", (0, 0), (-1, -1), _FONT_NAME),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, GOLD_LIGHT]),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#E8DFB8")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 3),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
    ]))
    return table


# ══════════════════════════════════════════════════════
# AUTO-GENERATED KEY FINDINGS
# ══════════════════════════════════════════════════════

def _key_findings(df: pd.DataFrame) -> list:
    findings = []
    if "objection_type" in df.columns and len(df) > 0:
        top_type = df["objection_type"].value_counts().idxmax()
        findings.append(f"Most common objection type: <b>{top_type}</b> "
                         f"({df['objection_type'].value_counts().max()} cases, "
                         f"{df['objection_type'].value_counts().max()/len(df)*100:.1f}% of all objections).")
    if "severity_label" in df.columns:
        crit_pct = (df["severity_label"] == "Critical").mean() * 100
        findings.append(f"<b>{crit_pct:.1f}%</b> of all objections are classified Critical severity.")
    if "objection_type" in df.columns and "severity_label" in df.columns:
        crit_by_type = df[df["severity_label"] == "Critical"]["objection_type"].value_counts()
        if len(crit_by_type) > 0:
            findings.append(f"Objection type most associated with Critical severity: "
                             f"<b>{crit_by_type.idxmax()}</b> ({crit_by_type.max()} cases).")
    if "sentiment" in df.columns:
        neg_pct = (df["sentiment"] == "Negative").mean() * 100
        findings.append(f"<b>{neg_pct:.1f}%</b> of client quotes carry Negative sentiment.")
    if "recovery_chance_%" in df.columns and "solved" in df.columns:
        avg_rec = df[df["solved"] == 0]["recovery_chance_%"].mean()
        findings.append(f"Average recovery chance across unsolved objections: <b>{avg_rec:.1f}%</b>.")
    if "recommended_action" in df.columns:
        n_escalate = df["recommended_action"].str.startswith("Escalate", na=False).sum()
        findings.append(f"<b>{n_escalate}</b> cases currently need escalation "
                         f"(Critical severity + low recovery odds).")
    if "solved" in df.columns:
        solve_rate = df["solved"].mean() * 100
        findings.append(f"Overall solve rate: <b>{solve_rate:.1f}%</b> "
                         f"({int(df['solved'].sum())} of {len(df)} objections resolved).")
    return findings


# ══════════════════════════════════════════════════════
# COVER PAGE + PER-PAGE HEADER/FOOTER BANDS
# ══════════════════════════════════════════════════════

PAGE_W, PAGE_H = letter


def _make_cover_drawer(period_label: str, total_records: int, generated_str: str):
    """Returns an onFirstPage callback that draws a full branded cover page."""

    def draw_cover(c: canvas_mod.Canvas, doc):
        c.saveState()

        # Top gold band
        band_h = 1.5 * inch
        c.setFillColor(GOLD)
        c.rect(0, PAGE_H - band_h, PAGE_W, band_h, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont(_FONT_NAME, 22)
        c.drawString(0.75 * inch, PAGE_H - 0.85 * inch, "EXPLORER BY SL")
        c.setFont(_FONT_NAME, 12)
        c.drawString(0.75 * inch, PAGE_H - 1.15 * inch, "Client Objection Intelligence Report")

        # Title block
        c.setFillColor(DARK)
        c.setFont(_FONT_NAME, 20)
        c.drawString(0.75 * inch, PAGE_H - band_h - 0.9 * inch, period_label)

        # Stat rows
        c.setFont(_FONT_NAME, 11)
        c.setFillColor(colors.HexColor("#4B5563"))
        lines = [
            f"Total Records Analyzed: {total_records:,}",
            f"Report Generated: {generated_str}",
            "Prepared by: Automated Reporting System",
        ]
        y = PAGE_H - band_h - 1.5 * inch
        for line in lines:
            c.drawString(0.75 * inch, y, line)
            y -= 0.28 * inch

        # Accent rule
        c.setStrokeColor(GOLD)
        c.setLineWidth(2)
        c.line(0.75 * inch, y - 0.1 * inch, PAGE_W - 0.75 * inch, y - 0.1 * inch)

        # Bottom gold band (confidential)
        foot_h = 0.5 * inch
        c.setFillColor(GOLD)
        c.rect(0, 0, PAGE_W, foot_h, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont(_FONT_NAME, 9)
        c.drawString(0.75 * inch, foot_h / 2 - 3, "CONFIDENTIAL — Internal Use Only")

        c.restoreState()

    return draw_cover


def _make_header_footer_drawer(period_label: str):
    """Returns an onLaterPages callback drawing a slim branded header/footer on every page after the cover."""

    def draw_header_footer(c: canvas_mod.Canvas, doc):
        c.saveState()

        # Header band
        head_h = 0.55 * inch
        c.setFillColor(GOLD)
        c.rect(0, PAGE_H - head_h, PAGE_W, head_h, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont(_FONT_NAME, 11)
        c.drawString(0.6 * inch, PAGE_H - head_h / 2 - 4, "Explorer by SL")
        c.setFont(_FONT_NAME, 9)
        c.drawRightString(PAGE_W - 0.6 * inch, PAGE_H - head_h / 2 - 3, period_label)

        # Footer band
        foot_h = 0.4 * inch
        c.setFillColor(GOLD)
        c.rect(0, 0, PAGE_W, foot_h, fill=1, stroke=0)
        c.setFillColor(colors.white)
        c.setFont(_FONT_NAME, 8)
        c.drawString(0.6 * inch, foot_h / 2 - 3, "CONFIDENTIAL — Internal Use Only")
        c.drawRightString(PAGE_W - 0.6 * inch, foot_h / 2 - 3, f"Page {doc.page}")

        c.restoreState()

    return draw_header_footer


# ══════════════════════════════════════════════════════
# MAIN REPORT BUILDER
# ══════════════════════════════════════════════════════

def generate_pdf_report(df: pd.DataFrame, output_path: str = None) -> str:
    os.makedirs(REPORT_DIR, exist_ok=True)
    if output_path is None:
        stamp = datetime.now().strftime("%Y-%m-%d_%H%M")
        output_path = os.path.join(REPORT_DIR, f"objection_report_{stamp}.pdf")

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle("TitleGold", parent=styles["Title"], textColor=GOLD, fontName=_FONT_NAME)
    subtitle_style = ParagraphStyle("Subtitle", parent=styles["Normal"], textColor=DARK, fontSize=12, fontName=_FONT_NAME)
    heading_style = ParagraphStyle("HeadingGold", parent=styles["Heading2"], textColor=DARK, spaceBefore=14, fontName=_FONT_NAME)
    subheading_style = ParagraphStyle("SubheadingGray", parent=styles["Heading3"], textColor=GRAY, fontName=_FONT_NAME)
    normal = ParagraphStyle("NormalUnicode", parent=styles["Normal"], fontName=_FONT_NAME)
    footer_style = ParagraphStyle("Footer", parent=normal, fontSize=8, textColor=colors.gray)

    chart_dir = REPORT_DIR
    chart_paths = []  # track temp files for cleanup
    story = []

    def chart_image(builder_fn, width=6.5, height=None):
        fname = os.path.join(chart_dir, f"_tmp_{builder_fn.__name__}.png")
        result = builder_fn(df, fname)
        if result:
            chart_paths.append(result)
            h = height or width * 0.6
            return Image(result, width=width * inch, height=h * inch)
        return None

    # ══════════════════════════════════════════
    # COVER PAGE (drawn on the canvas — see _make_cover_drawer)
    # ══════════════════════════════════════════
    dates = pd.to_datetime(df["first_contact_date"], errors="coerce").dropna() if "first_contact_date" in df.columns else pd.Series([], dtype="datetime64[ns]")
    if len(dates) > 0:
        period_label = f"{dates.min().strftime('%d %b %Y')} - {dates.max().strftime('%d %b %Y')}"
    else:
        period_label = "All Available Data"
    generated_str = datetime.now().strftime("%d %B %Y, %H:%M")

    story.append(PageBreak())

    # ══════════════════════════════════════════
    # KPI SUMMARY + KEY FINDINGS
    # ══════════════════════════════════════════
    total_leads = len(df)
    solved = int(df["solved"].sum()) if "solved" in df.columns else 0
    avg_recovery = round(df["recovery_chance_%"].mean(), 1) if "recovery_chance_%" in df.columns else 0
    critical_pct = round((df["severity_label"] == "Critical").mean() * 100, 1) if "severity_label" in df.columns else 0
    negative_pct = round(df["sentiment"].eq("Negative").mean() * 100, 1) if "sentiment" in df.columns else 0
    avg_sev_conf = round(df["severity_confidence"].mean(), 1) if "severity_confidence" in df.columns else 0

    story.append(Paragraph("1. Executive Summary", heading_style))
    kpi_data = pd.DataFrame({
        "Metric": ["Total Leads", "Solved Objections", "Avg Recovery Chance",
                   "% Critical Cases", "Negative Sentiment", "Avg Severity Confidence"],
        "Value": [f"{total_leads:,}", f"{solved:,}", f"{avg_recovery}%",
                  f"{critical_pct}%", f"{negative_pct}%", f"{avg_sev_conf}%"],
    })
    story.append(_df_to_table(kpi_data, col_widths=[3 * inch, 2 * inch]))
    story.append(Spacer(1, 14))

    story.append(Paragraph("Key Findings", subheading_style))
    findings = _key_findings(df)
    story.append(ListFlowable(
        [ListItem(Paragraph(f, normal), leftIndent=10) for f in findings],
        bulletType="bullet", start="•",
    ))
    story.append(PageBreak())

    # ══════════════════════════════════════════
    # SEVERITY ANALYSIS
    # ══════════════════════════════════════════
    story.append(Paragraph("2. Severity Analysis", heading_style))
    img1 = chart_image(_chart_severity_distribution, width=3.4, height=2.7)
    img2 = chart_image(_chart_severity_by_type, width=6.5, height=3.5)
    if img1:
        story.append(img1)
        story.append(Spacer(1, 8))
    if img2:
        story.append(img2)
    story.append(PageBreak())

    # ══════════════════════════════════════════
    # SENTIMENT ANALYSIS
    # ══════════════════════════════════════════
    story.append(Paragraph("3. Sentiment Analysis", heading_style))
    img3 = chart_image(_chart_sentiment_distribution, width=3.4, height=2.7)
    img4 = chart_image(_chart_sentiment_by_type, width=6.5, height=3.5)
    if img3:
        story.append(img3)
        story.append(Spacer(1, 8))
    if img4:
        story.append(img4)
    story.append(PageBreak())

    # ══════════════════════════════════════════
    # RECOVERY CHANCE ANALYSIS
    # ══════════════════════════════════════════
    story.append(Paragraph("4. Recovery Chance Analysis", heading_style))
    img5 = chart_image(_chart_recovery_histogram, width=6.5, height=3.4)
    if img5:
        story.append(img5)
    story.append(PageBreak())

    # ══════════════════════════════════════════
    # OBJECTION TYPE ANALYSIS
    # ══════════════════════════════════════════
    story.append(Paragraph("5. Objection Type Analysis", heading_style))
    img6 = chart_image(_chart_objection_type_distribution, width=6.5, height=3.8)
    img7 = chart_image(_chart_solve_rate_by_type, width=6.5, height=3.8)
    if img6:
        story.append(img6)
        story.append(Spacer(1, 8))
    if img7:
        story.append(img7)
    story.append(PageBreak())

    # ══════════════════════════════════════════
    # NATIONALITY & DESTINATION
    # ══════════════════════════════════════════
    story.append(Paragraph("6. Nationality &amp; Destination Breakdown", heading_style))
    img8 = chart_image(_chart_type_by_nationality, width=6.5, height=3.8)
    img9 = chart_image(_chart_top_destinations, width=6.5, height=3.6)
    if img8:
        story.append(img8)
        story.append(Spacer(1, 8))
    if img9:
        story.append(img9)
    story.append(PageBreak())

    # ══════════════════════════════════════════
    # PLATFORM & TIME TRENDS
    # ══════════════════════════════════════════
    story.append(Paragraph("7. Platform &amp; Time Trends", heading_style))
    img10 = chart_image(_chart_platform_mix, width=6.5, height=3.4)
    img11 = chart_image(_chart_monthly_trend, width=6.5, height=5.4)
    if img10:
        story.append(img10)
        story.append(Spacer(1, 8))
    if img11:
        story.append(img11)
    story.append(PageBreak())

    # ══════════════════════════════════════════
    # CASES NEEDING ESCALATION
    # ══════════════════════════════════════════
    if "recommended_action" in df.columns:
        story.append(Paragraph("8. Cases Needing Escalation", heading_style))
        escalate = df[df["recommended_action"].str.startswith("Escalate", na=False)]
        cols = [c for c in ["client_name", "objection_type", "severity_label",
                             "recovery_chance_%", "sentiment"] if c in escalate.columns]
        if len(escalate) > 0:
            top_escalate = escalate[cols].head(20).rename(columns={
                "client_name": "Client", "objection_type": "Objection Type",
                "severity_label": "Severity", "recovery_chance_%": "Recovery %",
                "sentiment": "Sentiment",
            })
            story.append(_df_to_table(top_escalate))
        else:
            story.append(Paragraph("No cases currently need escalation.", normal))
        story.append(PageBreak())

    # ══════════════════════════════════════════
    # TOP RECOVERY CANDIDATES
    # ══════════════════════════════════════════
    if "recovery_chance_%" in df.columns:
        story.append(Paragraph("9. Top Recovery Candidates", heading_style))
        cols = [c for c in ["client_name", "objection_type", "recovery_chance_%",
                             "severity_label", "sentiment"] if c in df.columns]
        top_recovery = (
            df[df["solved"] == 0][cols]
            .sort_values("recovery_chance_%", ascending=False)
            .head(20)
            .rename(columns={
                "client_name": "Client", "objection_type": "Objection Type",
                "recovery_chance_%": "Recovery %", "severity_label": "Severity",
                "sentiment": "Sentiment",
            })
        )
        story.append(_df_to_table(top_recovery))

    story.append(Spacer(1, 16))
    story.append(Paragraph(
        "Explorer by SL - Automated Client Objection Intelligence System - CONFIDENTIAL -- Internal Use Only",
        footer_style,
    ))

    doc = SimpleDocTemplate(output_path, pagesize=letter,
                             topMargin=0.9 * inch, bottomMargin=0.7 * inch)
    doc.build(
        story,
        onFirstPage=_make_cover_drawer(period_label, len(df), generated_str),
        onLaterPages=_make_header_footer_drawer(period_label),
    )

    # clean up temp chart images
    for p in chart_paths:
        if os.path.exists(p):
            os.remove(p)

    return output_path


if __name__ == "__main__":
    from config.settings import NLP_OBJECTIONS_PATH
    df = pd.read_csv(NLP_OBJECTIONS_PATH, encoding="utf-8-sig")
    path = generate_pdf_report(df)
    print(f"Saved: {path}")