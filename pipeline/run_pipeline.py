"""
pipeline/run_pipeline.py
─────────────────────────
Applies the 3 trained models to objections_clean.csv and saves ONE merged
file (objections_nlp.csv) with everything the dashboard needs:

    severity_label, severity_confidence, severity_rank, recovery_chance_%,
    sentiment, recommended_action

Run from the project root:
    python pipeline/run_pipeline.py
"""

import os
import re
import sys

import joblib
import numpy as np
import pandas as pd

# Make `config` importable regardless of where this script is invoked from
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from config.settings import (
    CLEAN_OBJECTIONS_PATH,
    NLP_OBJECTIONS_PATH,
    SEVERITY_MODEL_PATH,
    RECOVERY_MODEL_PATH,
    SENTIMENT_MODEL_NAME,
)


# ══════════════════════════════════════════════════════
# TEXT CLEANING (must match what each model was trained on)
# ══════════════════════════════════════════════════════

def clean_text(t):
    t = str(t).lower().replace("\u2019", "'")
    contractions = {
        "don't": "do not", "doesn't": "does not", "didn't": "did not",
        "can't": "cannot", "won't": "will not", "isn't": "is not",
        "aren't": "are not", "i'm": "i am", "it's": "it is",
        "that's": "that is", "there's": "there is",
    }
    for k, v in contractions.items():
        t = t.replace(k, v)
    t = re.sub(r"[^a-z0-9\s]", " ", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t


# ══════════════════════════════════════════════════════
# STEP 1 — SEVERITY  (severity_model.pkl → Low / Medium / Critical)
# ══════════════════════════════════════════════════════

def apply_severity(df: pd.DataFrame) -> pd.DataFrame:
    print("Applying severity model...")
    model = joblib.load(SEVERITY_MODEL_PATH)

    preds = model.predict(df["clean_quote"])
    probs = model.predict_proba(df["clean_quote"])
    confidence = probs.max(axis=1)

    # Honest model outputs — no fabricated numbers:
    #   severity_label      -> the actual predicted class (Low / Medium / Critical)
    #   severity_confidence -> how confident the model is in that prediction (0-100%)
    #   severity_rank       -> integer 1/2/3, ONLY used for sorting Low<Medium<Critical
    #                          in the dashboard; not a magnitude score
    rank_by_label = {"Low": 1, "Medium": 2, "Critical": 3}

    df["severity_label"] = preds
    df["severity_confidence"] = (confidence * 100).round(1)
    df["severity_rank"] = [rank_by_label[label] for label in preds]
    return df


# ══════════════════════════════════════════════════════
# STEP 2 — RECOVERY CHANCE  (recovery_chance_model.pkl → probability of "solved")
# ══════════════════════════════════════════════════════

def apply_recovery(df: pd.DataFrame) -> pd.DataFrame:
    print("Applying recovery chance model...")
    model = joblib.load(RECOVERY_MODEL_PATH)

    features = df[["clean_quote", "objection_type", "nationality", "platform"]].copy()
    for col in ["objection_type", "nationality", "platform"]:
        features[col] = features[col].fillna("Unknown").astype(str)

    probs = model.predict_proba(features)[:, 1]  # P(solved = 1)
    df["recovery_chance_%"] = (probs * 100).round(1)
    return df


# ══════════════════════════════════════════════════════
# STEP 3 — SENTIMENT  (pretrained DistilBERT, 3-class)
# ══════════════════════════════════════════════════════

def apply_sentiment(df: pd.DataFrame, batch_size: int = 16) -> pd.DataFrame:
    print("Loading sentiment model (downloads on first run)...")
    import torch
    import torch.nn.functional as F
    from transformers import AutoTokenizer, AutoModelForSequenceClassification

    tokenizer = AutoTokenizer.from_pretrained(SENTIMENT_MODEL_NAME)
    model = AutoModelForSequenceClassification.from_pretrained(SENTIMENT_MODEL_NAME)
    model.eval()
    id2label = model.config.id2label

    quotes = df["quote_english"].astype(str).tolist()
    sentiments, confidences = [], []

    print("Applying sentiment model...")
    for i in range(0, len(quotes), batch_size):
        batch = quotes[i:i + batch_size]
        inputs = tokenizer(batch, return_tensors="pt", truncation=True, padding=True, max_length=256)
        with torch.no_grad():
            logits = model(**inputs).logits
        probs = F.softmax(logits, dim=-1)
        pred_ids = torch.argmax(probs, dim=-1)
        for j in range(len(batch)):
            sentiments.append(id2label[pred_ids[j].item()].capitalize())
            confidences.append(round(probs[j][pred_ids[j]].item(), 4))
        if i % (batch_size * 10) == 0:
            print(f"  {i + len(batch)}/{len(quotes)}")

    df["sentiment"] = sentiments
    df["sentiment_confidence"] = confidences
    return df



# ══════════════════════════════════════════════════════
# RUN
# ══════════════════════════════════════════════════════

def main():
    print("=" * 50)
    print("NLP MODEL PIPELINE")
    print("=" * 50)

    df = pd.read_csv(CLEAN_OBJECTIONS_PATH, encoding="utf-8-sig")
    df = df.dropna(subset=["quote_english"]).copy()
    df["clean_quote"] = df["quote_english"].apply(clean_text)
    for col in ["objection_type", "nationality", "platform"]:
        df[col] = df[col].fillna("Unknown").astype(str)
    print(f"Loaded {len(df)} rows from {CLEAN_OBJECTIONS_PATH}")

    df = apply_severity(df)
    df = apply_recovery(df)
    df = apply_sentiment(df)
    

    df.to_csv(NLP_OBJECTIONS_PATH, index=False, encoding="utf-8-sig")
    print(f"\n✅ Saved: {NLP_OBJECTIONS_PATH}")
    print(f"\nSeverity distribution:\n{df['severity_label'].value_counts()}")
    print(f"\nSentiment distribution:\n{df['sentiment'].value_counts()}")
    print(f"\nAvg recovery chance: {df['recovery_chance_%'].mean():.1f}%")


if __name__ == "__main__":
    main()
