from transformers import pipeline
import torch
import pandas as pd

# Load once at import — reused for all quotes
DEVICE = 0 if torch.cuda.is_available() else -1

print("Loading DistilBERT sentiment model...")
_sentiment_pipe = pipeline(
    "sentiment-analysis",
    model="distilbert-base-uncased-finetuned-sst-2-english",
    device=DEVICE,
    truncation=True,
    max_length=128
)
print("✅ DistilBERT ready")


def get_sentiment(quote: str) -> dict:
    """
    Analyze sentiment of a single quote.
    Returns sentiment label and confidence score.
    """
    if not isinstance(quote, str) or len(quote.strip()) < 3:
        return {
            "sentiment":            "Neutral",
            "sentiment_confidence": 0.0
        }

    result     = _sentiment_pipe(quote)[0]
    label      = result["label"]    # POSITIVE or NEGATIVE
    confidence = round(result["score"], 3)

    # Add Neutral when model is uncertain
    if confidence < 0.70:
        sentiment = "Neutral"
    elif label == "POSITIVE":
        sentiment = "Positive"
    else:
        sentiment = "Negative"

    return {
        "sentiment":            sentiment,
        "sentiment_confidence": confidence
    }


def run_sentiment(df: pd.DataFrame,
                  batch_size: int = 32) -> pd.DataFrame:
    """
    Run sentiment on all quotes in the dataframe.
    Uses batching for speed.
    """
    quotes  = df["quote_english"].astype(str).tolist()
    results = []

    print(f"Running sentiment on {len(quotes)} quotes...")
    for i in range(0, len(quotes), batch_size):
        batch   = quotes[i : i + batch_size]
        outputs = _sentiment_pipe(
            batch, truncation=True, max_length=128)

        for out in outputs:
            conf  = round(out["score"], 3)
            if conf < 0.70:
                label = "Neutral"
            elif out["label"] == "POSITIVE":
                label = "Positive"
            else:
                label = "Negative"
            results.append({
                "sentiment":            label,
                "sentiment_confidence": conf
            })

        processed = min(i + batch_size, len(quotes))
        print(f"  {processed}/{len(quotes)} done")

    sentiment_df = pd.DataFrame(results)
    df = pd.concat(
        [df.reset_index(drop=True), sentiment_df], axis=1)

    print("✅ Sentiment complete")
    print(df["sentiment"].value_counts().to_string())
    return df


# ── Test ──────────────────────────────────────────────────────────────
if __name__ == "__main__":
    tests = [
        "I think everything is fake",
        "I'm afraid to fall again",
        "Work Visa?",
        "I will never pay before receiving the visa",
        "I don't believe it, Korea is not easy",
        "I want to go to Australia",
        "Can I see your license number?",
        "Other agency charges 100 and refunds if rejected",
    ]
    print("\n── Sentiment Test ───────────────────────\n")
    for q in tests:
        r = get_sentiment(q)
        print(f"Quote:      {q}")
        print(f"Sentiment:  {r['sentiment']} "
              f"({r['sentiment_confidence']})")
        print()