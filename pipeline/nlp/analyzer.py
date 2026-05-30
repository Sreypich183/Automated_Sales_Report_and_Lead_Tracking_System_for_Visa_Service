import os
import sys
import pandas as pd

# ═════════════════════════════════════════════════════
# FIX IMPORT PATH
# ═════════════════════════════════════════════════════

sys.path.insert(
    0,
    os.path.dirname(
        os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))
        )
    )
)

# ═════════════════════════════════════════════════════
# IMPORT NLP MODULES
# ═════════════════════════════════════════════════════

from pipeline.nlp.sentiment import run_sentiment
from pipeline.nlp.severity import (
    train_severity,
    apply_severity
)
from pipeline.nlp.recovery import (
    train_recovery,
    apply_recovery
)
from pipeline.nlp.validation import (
    train_category_validator,
    apply_validation
)
from pipeline.nlp.action import (
    get_recommended_action
)

# ═════════════════════════════════════════════════════
# CONSTANTS
# ═════════════════════════════════════════════════════

MODEL_DIR = "models/"
BERTOPIC_DIR = f"{MODEL_DIR}bertopic_model"

# ═════════════════════════════════════════════════════
# TRAIN ALL MODELS
# ═════════════════════════════════════════════════════

def train_all_models(df: pd.DataFrame) -> pd.DataFrame:
    """
    Run once to train all NLP models.

    Input:
        data/processed/objections_clean.csv

    Output:
        data/processed/objections_nlp.csv
    """

    print("=" * 50)
    print("NLP TRAINING PIPELINE")
    print("=" * 50)

    # ─────────────────────────────────────────────
    # STEP 1 — SENTIMENT
    # ─────────────────────────────────────────────

    print("\n[1/5] Sentiment Analysis...")
    df = run_sentiment(df)

    # ─────────────────────────────────────────────
    # STEP 2 — SEVERITY
    # ─────────────────────────────────────────────

    print("\n[2/5] Severity Scoring...")
    df = train_severity(df)

    # ─────────────────────────────────────────────
    # STEP 3 — RECOVERY MODEL
    # ─────────────────────────────────────────────

    print("\n[3/5] Recovery Chance...")
    train_recovery(df)
    df = apply_recovery(df)

    # ─────────────────────────────────────────────
    # STEP 4 — CATEGORY VALIDATION
    # ─────────────────────────────────────────────

    print("\n[4/5] Category Validation...")
    train_category_validator(df)
    df = apply_validation(df)

    # ─────────────────────────────────────────────
    # STEP 5 — RECOMMENDED ACTIONS
    # ─────────────────────────────────────────────

    print("\n[5/5] Recommended Actions...")

    df["recommended_action"] = df.apply(
        lambda r: get_recommended_action(
            r["severity_score"],
            r["objection_type"]
        ),
        axis=1
    )

    # ─────────────────────────────────────────────
    # SUMMARY
    # ─────────────────────────────────────────────

    print("\n" + "=" * 50)
    print("ALL NLP STEPS COMPLETE")
    print("=" * 50)

    _print_summary(df)

    # save
    output_path = "data/processed/objections_nlp.csv"

    os.makedirs("data/processed", exist_ok=True)

    df.to_csv(
        output_path,
        index=False,
        encoding="utf-8-sig"
    )

    print(f"\nSaved: {output_path}")

    return df


# ═════════════════════════════════════════════════════
# APPLY SAVED MODELS
# ═════════════════════════════════════════════════════

def run_on_new_data(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply saved models to new weekly/monthly data.
    No retraining.
    """

    print("Running NLP on new data...")

    df = run_sentiment(df)
    df = apply_severity(df)
    df = apply_recovery(df)
    df = apply_validation(df)

    df["recommended_action"] = df.apply(
        lambda r: get_recommended_action(
            r["severity_score"],
            r["objection_type"]
        ),
        axis=1
    )

    return df


# ═════════════════════════════════════════════════════
# SUMMARY REPORT
# ═════════════════════════════════════════════════════

def _print_summary(df: pd.DataFrame) -> None:

    print("\n── NLP OUTPUT SUMMARY ─────────────────")

    print(f"Total rows: {len(df)}")

    # sentiment
    if "sentiment" in df.columns:
        print("\nSentiment Distribution:")
        print(df["sentiment"].value_counts().to_string())

    # severity
    if "severity_label" in df.columns:
        print("\nSeverity Labels:")
        print(df["severity_label"].value_counts().to_string())

    # avg severity
    if "severity_score" in df.columns:
        print(
            f"\nAverage Severity Score: "
            f"{df['severity_score'].mean():.2f}"
        )

    # recovery
    if "recovery_chance_%" in df.columns:
        print(
            f"Average Recovery Chance: "
            f"{df['recovery_chance_%'].mean():.1f}%"
        )

    # validation
    if "category_match" in df.columns:
        print(
            f"\nCategory Match Rate: "
            f"{df['category_match'].mean():.1%}"
        )


# ═════════════════════════════════════════════════════
# MAIN
# ═════════════════════════════════════════════════════

if __name__ == "__main__":

    input_path = "data/processed/objections_clean.csv"

    print(f"Loading: {input_path}")

    df = pd.read_csv(
        input_path,
        encoding="utf-8-sig"
    )

    print(f"Rows loaded: {len(df)}")

    df = train_all_models(df)