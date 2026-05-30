from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report
import pandas as pd
import joblib
import os

MODEL_DIR = "models/"


def train_category_validator(df: pd.DataFrame) -> None:
    """
    Train a classifier to predict objection category
    from quote_english.
    Uses existing staff labels as ground truth.
    """
    os.makedirs(MODEL_DIR, exist_ok=True)

    df = df.dropna(subset=["quote_english","objection_type"])
    X  = df["quote_english"].astype(str)
    y  = df["objection_type"].astype(str)

    print(f"Training category validator on {len(df)} rows")
    print(f"Categories found: {y.nunique()}")
    print(y.value_counts().to_string())

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2,
        random_state=42, stratify=y)

    model = Pipeline([
        ("tfidf", TfidfVectorizer(
            ngram_range=(1, 2),
            max_features=5000,
            sublinear_tf=True,
            min_df=2
        )),
        ("clf", RandomForestClassifier(
            n_estimators=200,
            random_state=42,
            class_weight="balanced"
        ))
    ])

    model.fit(X_tr, y_tr)
    y_pred = model.predict(X_te)

    print(f"\nValidation Accuracy: "
          f"{accuracy_score(y_te, y_pred):.2%}")
    print(classification_report(y_te, y_pred))

    joblib.dump(model, f"{MODEL_DIR}category_model.pkl")
    print(f"✅ Saved: {MODEL_DIR}category_model.pkl")


def apply_validation(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply saved category model to predict categories,
    then compare with existing staff labels.
    Adds predicted_category and category_match columns.
    """
    model = joblib.load(f"{MODEL_DIR}category_model.pkl")
    quotes = df["quote_english"].astype(str).tolist()

    df["predicted_category"] = model.predict(quotes)

    # Compare with staff label
    df["category_match"] = (
        df["predicted_category"] == df["objection_type"]
    )

    match_rate = df["category_match"].mean()
    print(f"✅ Category validation complete")
    print(f"   Match rate: {match_rate:.1%}")
    print(f"   Mismatches: {(~df['category_match']).sum()} rows")

    # Show mismatches for review
    mismatches = df[~df["category_match"]][[
        "client_name",
        "quote_english",
        "objection_type",
        "predicted_category"
    ]]
    if len(mismatches) > 0:
        print("\n── Sample Mismatches (first 5) ──────────")
        print(mismatches.head(5).to_string(index=False))

    return df


if __name__ == "__main__":
    df = pd.read_csv("data/processed/objections_clean.csv")
    train_category_validator(df)
    df = apply_validation(df)
    df.to_csv("data/processed/objections_validated.csv",
              index=False)