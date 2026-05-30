from sklearn.pipeline import Pipeline
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import classification_report
import pandas as pd
import joblib
import os

MODEL_DIR = "models/"


def train_recovery(df: pd.DataFrame) -> None:
    """
    Train a classifier to predict recovery chance
    using quote_english → solved (0 or 1).
    """
    os.makedirs(MODEL_DIR, exist_ok=True)

    df = df.dropna(subset=["quote_english", "solved"])
    X  = df["quote_english"].astype(str)
    y  = df["solved"].astype(int)

    print(f"Training recovery model on {len(df)} rows")
    print(f"Solved: {y.sum()} | Unsolved: {(y==0).sum()}")

    X_tr, X_te, y_tr, y_te = train_test_split(
        X, y, test_size=0.2, random_state=42)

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

    # Evaluate
    y_pred    = model.predict(X_te)
    cv_scores = cross_val_score(model, X, y, cv=5)

    print(f"\nTest Accuracy:    {(y_pred==y_te).mean():.2%}")
    print(f"CV Accuracy (5x): {cv_scores.mean():.2%} "
          f"± {cv_scores.std():.2%}")
    print(classification_report(y_te, y_pred,
          target_names=["Unsolved","Solved"]))

    joblib.dump(model, f"{MODEL_DIR}recovery_model.pkl")
    print(f"✅ Saved: {MODEL_DIR}recovery_model.pkl")


def apply_recovery(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply saved recovery model to get
    recovery_chance_% for each quote.
    """
    model   = joblib.load(f"{MODEL_DIR}recovery_model.pkl")
    quotes  = df["quote_english"].astype(str).tolist()
    proba   = model.predict_proba(quotes)
    classes = list(model.classes_)
    idx     = classes.index(1) if 1 in classes else 0

    df["recovery_chance_%"] = (proba[:, idx] * 100).round(1)
    print("✅ Recovery chance applied")
    return df


if __name__ == "__main__":
    df = pd.read_csv("data/processed/objections_clean.csv")
    train_recovery(df)
    df = apply_recovery(df)
    print(df[["quote_english",
              "solved",
              "recovery_chance_%"]].head(10).to_string())