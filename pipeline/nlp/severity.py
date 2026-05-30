from bertopic import BERTopic
from sentence_transformers import SentenceTransformer
import pandas as pd
import numpy as np
import joblib
import os

MODEL_DIR    = "models/"
BERTOPIC_DIR = f"{MODEL_DIR}bertopic_model"


def train_severity(df: pd.DataFrame) -> pd.DataFrame:
    """
    Step 1: BERTopic clusters quotes by meaning
    Step 2: Each cluster gets severity = unsolved rate scaled to 1–10
    Step 3: Score is mapped back to every row
    """
    os.makedirs(MODEL_DIR, exist_ok=True)

    quotes = df["quote_english"].astype(str).tolist()

    # Sentence embeddings — captures meaning not just words
    print("Loading sentence transformer...")
    embedding_model = SentenceTransformer(
        "paraphrase-MiniLM-L6-v2")

    # BERTopic
    print("Training BERTopic...")
    topic_model = BERTopic(
        embedding_model=embedding_model,
        language="english",
        calculate_probabilities=True,
        nr_topics="auto",
        min_topic_size=5,    # at least 5 quotes per cluster
        verbose=True
    )
    topics, probs = topic_model.fit_transform(quotes)

    # Get topic info
    topic_info = topic_model.get_topic_info()
    print(f"\n✅ Found {len(topic_info)-1} clusters "
          f"(-1 = outliers)")
    print(topic_info[["Topic","Count","Name"]]\
          .to_string(index=False))

    # Add cluster assignments
    df["cluster_id"]    = topics
    df["cluster_label"] = df["cluster_id"].map(
        topic_info.set_index("Topic")["Name"].to_dict()
    )

    # ── Calculate severity per cluster ────────────────────────────────
    # Severity = how often quotes in this cluster are unsolved
    # Unsolved rate 100% → severity 10
    # Unsolved rate 0%   → severity 1
    cluster_stats = df.groupby("cluster_id").agg(
        total         = ("solved", "count"),
        unsolved_rate = ("solved", lambda x: 1 - x.mean())
    ).reset_index()

    # Scale unsolved rate (0.0–1.0) to severity (1.0–10.0)
    cluster_stats["severity_score"] = (
        cluster_stats["unsolved_rate"] * 9 + 1
    ).round(1)

    print("\n── Cluster Severity Scores ──────────────")
    print(cluster_stats[["cluster_id","total",
                          "unsolved_rate",
                          "severity_score"]].to_string(index=False))

    # Map severity back to dataframe
    severity_map = cluster_stats.set_index(
        "cluster_id")["severity_score"].to_dict()
    df["severity_score"] = df["cluster_id"]\
        .map(severity_map).fillna(5.0)

    # Add severity label
    df["severity_label"] = df["severity_score"].apply(
        _severity_label)

    # Save BERTopic model and cluster severity map
    topic_model.save(BERTOPIC_DIR)
    joblib.dump(severity_map,
                f"{MODEL_DIR}severity_map.pkl")
    print(f"\n✅ BERTopic saved to {BERTOPIC_DIR}")
    print(f"✅ Severity map saved to "
          f"{MODEL_DIR}severity_map.pkl")

    return df


def apply_severity(df: pd.DataFrame) -> pd.DataFrame:
    """
    Apply saved BERTopic model to new quotes
    without retraining.
    """
    print("Loading saved BERTopic model...")
    topic_model  = BERTopic.load(BERTOPIC_DIR)
    severity_map = joblib.load(
        f"{MODEL_DIR}severity_map.pkl")

    quotes       = df["quote_english"].astype(str).tolist()
    topics, _    = topic_model.transform(quotes)

    df["cluster_id"]    = topics
    df["severity_score"] = pd.Series(topics)\
        .map(severity_map).fillna(5.0).values
    df["severity_label"] = df["severity_score"]\
        .apply(_severity_label)

    print("✅ Severity scores applied")
    return df


def _severity_label(score: float) -> str:
    if score >= 8:   return "Critical"
    elif score >= 6: return "High"
    elif score >= 4: return "Medium"
    else:            return "Low"


if __name__ == "__main__":
    df = pd.read_csv("data/processed/objections_clean.csv")
    df = train_severity(df)
    df.to_csv("data/processed/objections_severity.csv",
              index=False)
    print("\nSeverity distribution:")
    print(df["severity_label"].value_counts().to_string())