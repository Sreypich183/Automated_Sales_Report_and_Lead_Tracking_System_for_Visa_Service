"""
dashboard/lead_tracking_dashboard.py
Lead Tracking page — scoped to just two things:
  1. Add New Lead (run a fresh quote through the saved models, save to CSV)
  2. Search / query an existing lead by name

All charts and tables (sentiment breakdown, recovery analysis, severe-quotes
table, category validation, recovery candidates, critical cases, and the
filter panel) live on the separate NLP Analysis page (nlp_analysis_dashboard.py).
"""

import os
from datetime import datetime
from shlex import quote
from sys import platform

import streamlit as st
import pandas as pd
import joblib

import theme
from dashboard_common import GOLD_10, GRAY

# ── Model / data file locations ──────────────────────────────────────
# Matches EXPLORER_REPORT_SYSTEM structure: pipeline/nlp/models/*.pkl
# Each .pkl below is expected to be a full sklearn Pipeline (vectorizer +
# estimator bundled together), so it can predict directly from raw text —
# no separate vectorizer file needed. Adjust if your real layout differs.
MODEL_DIR             = os.path.join("pipeline", "nlp", "models")
SEVERITY_MODEL_PATH   = os.path.join(MODEL_DIR, "severity_model.pkl")
RECOVERY_MODEL_PATH   = os.path.join(MODEL_DIR, "recovery_chance_model.pkl")
# Sentiment uses a pretrained Hugging Face model directly (see sentiment.ipynb) —
# no local .pkl to load, so no path constant needed here.
SENTIMENT_MODEL_NAME  = "lxyuan/distilbert-base-multilingual-cased-sentiments-student"
DATA_CSV_PATH         = os.path.join("data", "processed", "training_data.csv")


# ══════════════════════════════════════════════════════════════════════
# ADD NEW LEAD — Load saved models & predict from a fresh quote
# ══════════════════════════════════════════════════════════════════════

@st.cache_resource(show_spinner="Downloading/loading pretrained sentiment model (DistilBERT)…")
def _load_sentiment_model():
    """Same model as sentiment.ipynb — lxyuan/distilbert-base-multilingual-cased-sentiments-student.
    Pretrained, no local file needed; transformers caches the weights after first download."""
    from transformers import AutoTokenizer, AutoModelForSequenceClassification
    tokenizer = AutoTokenizer.from_pretrained(SENTIMENT_MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(SENTIMENT_MODEL_NAME)
    model.eval()
    return tokenizer, model


def _predict_sentiment_pretrained(quote_text: str) -> dict:
    """Mirrors predict_sentiment() from sentiment.ipynb, for a single quote."""
    import torch
    import torch.nn.functional as F

    tokenizer, model = _load_sentiment_model()
    inputs = tokenizer([quote_text], return_tensors="pt", truncation=True, padding=True, max_length=256)
    with torch.no_grad():
        logits = model(**inputs).logits
    probs = F.softmax(logits, dim=-1)
    pred_id = int(torch.argmax(probs, dim=-1)[0])
    label = model.config.id2label[pred_id].capitalize()  # e.g. "positive" -> "Positive"
    confidence = round(float(probs[0][pred_id]) * 100, 1)
    return {"sentiment": label, "sentiment_confidence": confidence}


@st.cache_resource(show_spinner=False)
def _load_models(severity_path: str, recovery_path: str):
    """Load saved sklearn pipelines. Each is expected to accept raw text directly
    (vectorizer + estimator bundled in one Pipeline object). Missing/broken
    files are reported, not fatal — the rest of the dashboard keeps working."""
    paths = {"severity": severity_path, "recovery": recovery_path}
    models, errors = {}, []
    for key, path in paths.items():
        try:
            models[key] = joblib.load(path)
        except Exception as e:
            models[key] = None
            errors.append(f"**{key}** — couldn't load `{path}` ({e.__class__.__name__})")
    return models, errors


def _predict_quote(models: dict, quote_text: str, nationality: str, platform: str, objection_type: str,) -> dict:
    """Run one quote through the pretrained sentiment model plus whichever
    severity/recovery pipelines loaded successfully."""
    result = {}

    try:
        result.update(_predict_sentiment_pretrained(quote_text))
    except Exception as e:
        result["sentiment"] = "Unknown"
        result["_sentiment_error"] = f"{e.__class__.__name__}: {e}"

    sev_model = models.get("severity")
    if sev_model is not None:
        result["severity_label"] = sev_model.predict([quote_text])[0]
        if hasattr(sev_model, "predict_proba"):
            result["severity_confidence"] = round(float(max(sev_model.predict_proba([quote_text])[0])) * 100, 1)

    rec_model = models.get("recovery")
    if rec_model is not None:
        input_df = pd.DataFrame({
            "clean_quote": [quote_text],
            "platform": [platform],
            "nationality": [nationality],
            "objection_type": [objection_type],
        })

        pred = rec_model.predict(input_df)[0]
        result["recovery_chance_%"] = round(float(pred), 1)

    return result


def _render_add_lead_section(df: pd.DataFrame) -> None:
   
    models, errors = _load_models(
        st.session_state.get("al_sev_path", SEVERITY_MODEL_PATH),
        st.session_state.get("al_rec_path", RECOVERY_MODEL_PATH),
    )
    if errors:
        with st.expander("⚠️ Some models didn't load — click to view", expanded=False):
            for e in errors:
                st.markdown(e)
            st.caption("Fix the paths above (or edit the constants at the top of lead_tracking_dashboard.py) to match where your .pkl files are saved.")

    with st.form("add_lead_form", clear_on_submit=True):

        c1, c2 = st.columns(2)
        name = c1.text_input("Client Name")
        nat_options = ["Unknown"] + (
            sorted(df["nationality"].dropna().unique().tolist())
            if "nationality" in df.columns else []
        )
        nationality = c2.selectbox("Nationality", nat_options)

        c3, c4 = st.columns(2)
        platform_options = (
            sorted(df["platform"].dropna().unique().tolist())
            if "platform" in df.columns else
            ["Facebook", "Telegram", "Website", "Walk-in"]
        )
        platform = c3.selectbox("Platform", platform_options)

        objection_options = (
            sorted(df["objection_type"].dropna().unique().tolist())
            if "objection_type" in df.columns else
            ["Documentation", "Price", "Guarantee", "Processing Time", "Other"]
        )
        objection_type = c4.selectbox("Objection Type", objection_options)
        quote = st.text_area("Client Quote", height=100, placeholder="Type the quote in English…")
        submitted = st.form_submit_button("Predict & Save", use_container_width=True)

    if not submitted:
        return

    if not name.strip() or not quote.strip():
        st.warning("Please enter both a client name and a quote.")
        return

    if models.get("severity") is None and models.get("recovery") is None:
        st.error("Neither the severity nor recovery model could be loaded. Fix the paths in **Data source settings** above and try again.")
        return

    preds = _predict_quote(models, quote.strip(),nationality, platform, objection_type,)

    st.success("Prediction complete")

    sev_label = preds.get("severity_label", "—")
    severity = preds.get("severity_confidence", "—")
    recovery = preds.get("recovery_chance_%", "—")
    sentiment = preds.get("sentiment", "—")

    obj_type = objection_type if objection_type else "Unknown"

    sev_color = {
        "Critical": GOLD_10[0],
        "Medium": GOLD_10[5],
        "Low": GOLD_10[8],
    }.get(sev_label, GRAY)

    sent_color = {
        "Negative": GOLD_10[0],
        "Neutral": GOLD_10[5],
        "Positive": GOLD_10[9],
    }.get(sentiment, GRAY)

    with st.expander(f"👤 {name} — {obj_type}", expanded=True):

        c1, c2, c3 = st.columns(3)

        c1.markdown(
            f"""
            **Severity**<br>
            <span style="color:{sev_color};
                        font-weight:700;
                        font-size:1.1rem;">
            {sev_label} ({severity}% confidence)
            </span>
            """,
            unsafe_allow_html=True,
        )

        c2.markdown(
            f"""
            **Recovery Chance**<br>
            <span style="font-weight:700;
                        font-size:1.1rem;">
            {recovery}%
            </span>
            """,
            unsafe_allow_html=True,
        )

        c3.markdown(
            f"""
            **Sentiment**<br>
            <span style="color:{sent_color};
                        font-weight:700;
                        font-size:1.1rem;">
            {sentiment}
            </span>
            """,
            unsafe_allow_html=True,
        )

        st.markdown(f"**Client Quote:** *{quote.strip()}*")
        if preds.get("_sentiment_error"):
            st.caption(f"⚠️ Sentiment model failed, showing 'Unknown': {preds['_sentiment_error']}")

    # Build a row matching the existing dataframe's schema so the CSV stays consistent
    new_row = {col: None for col in df.columns}
    new_row.update({
        "client_name":  name.strip(),
        "quote_english": quote.strip(),
        "platform": platform,
        "objection_type": objection_type,
        "first_contact_date": pd.Timestamp(datetime.now().date()),
    })
    if "nationality" in new_row:
        new_row["nationality"] = None if nationality == "Unknown" else nationality
    for key, col in [("sentiment", "sentiment"), ("sentiment_confidence", "sentiment_confidence"),
                      ("severity_label", "severity_label"), ("severity_confidence", "severity_confidence"),
                      ("recovery_chance_%", "recovery_chance_%")]:
        if col in new_row and key in preds:
            new_row[col] = preds[key]

    active_csv_path = st.session_state.get("al_csv_path", DATA_CSV_PATH)
    try:
        new_df = pd.DataFrame([new_row])[df.columns.tolist()]
        file_exists = os.path.exists(active_csv_path)
        parent_dir = os.path.dirname(active_csv_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)
        new_df.to_csv(active_csv_path, mode="a" if file_exists else "w", header=not file_exists, index=False)
        st.info(f"Saved to `{active_csv_path}`. Reload the dashboard's data source to see it in NLP Analysis.")
    except Exception as e:
        st.error(f"Could not save to CSV: {e}")


# ══════════════════════════════════════════════════════════════════════
# SEARCH LEAD
# ══════════════════════════════════════════════════════════════════════

def _render_search_lead_section(df: pd.DataFrame) -> None:
    theme.section_heading("Search Lead", icon_key="search")

    search_col, clear_col = st.columns([5, 1])
    with search_col:
        search_query = st.text_input(
            "Search client by name",
            placeholder="Type client name…",
            label_visibility="collapsed",
            key="lt_search",
        )
    with clear_col:
        if st.button("Clear", key="lt_clear_search", use_container_width=True):
            st.session_state["lt_search"] = ""
            st.rerun()

    if not search_query:
        return

    mask = df["client_name"].str.contains(search_query, case=False, na=False) if "client_name" in df.columns else pd.Series(False, index=df.index)
    results = df[mask]
    if len(results) == 0:
        st.warning(f"No client found matching **{search_query}**.")
        return

    st.success(f"Found **{len(results)}** record(s) for '{search_query}'")
    for _, row in results.iterrows():
        client     = row.get("client_name", "Unknown")
        obj_type   = row.get("objection_type", "—")
        severity   = row.get("severity_confidence", "—")
        sev_label  = row.get("severity_label", "")
        recovery   = row.get("recovery_chance_%", "—")
        sentiment  = row.get("sentiment", "—")
        quote      = row.get("quote_english", "—")

        sev_color  = {"Critical": GOLD_10[0], "Medium": GOLD_10[5], "Low": GOLD_10[8]}.get(sev_label, GRAY)
        sent_color = {"Negative": GOLD_10[0], "Neutral": GOLD_10[5], "Positive": GOLD_10[9]}.get(sentiment, GRAY)

        with st.expander(f"👤 {client}  —  {obj_type}", expanded=True):
            c1, c2, c3 = st.columns(3)
            c1.markdown(f"**Severity**<br><span style='color:{sev_color};font-weight:700;font-size:1.1rem;'>{sev_label} ({severity}% confidence)</span>", unsafe_allow_html=True)
            c2.markdown(f"**Recovery Chance**<br><span style='font-weight:700;font-size:1.1rem;'>{recovery}%</span>", unsafe_allow_html=True)
            c3.markdown(f"**Sentiment**<br><span style='color:{sent_color};font-weight:700;font-size:1.1rem;'>{sentiment}</span>", unsafe_allow_html=True)
            st.markdown(f"**Client Quote:** _{quote}_")


# ══════════════════════════════════════════════════════════════════════
# MAIN RENDER
# ══════════════════════════════════════════════════════════════════════

def render_lead_tracking_dashboard(df: pd.DataFrame) -> None:
    theme.section_heading("Lead Tracking", icon_key="trending_up")

    _render_add_lead_section(df)
    st.divider()
    _render_search_lead_section(df)