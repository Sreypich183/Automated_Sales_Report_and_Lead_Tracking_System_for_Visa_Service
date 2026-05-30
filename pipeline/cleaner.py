"""
pipeline/cleaner.py
───────────────────
Creates TWO datasets:

1. training_data.csv
2. objections_clean.csv
"""

import os
import re
import pandas as pd

# ══════════════════════════════════════════════════════
# PATHS
# ══════════════════════════════════════════════════════

RAW_PATH = "data/raw/objections_raw.csv"

TRAIN_DATA_PATH = "data/processed/training_data.csv"
CLEAN_OBJECTIONS_PATH = "data/processed/objections_clean.csv"

os.makedirs("data/processed", exist_ok=True)

# ══════════════════════════════════════════════════════
# COLUMN MAP
# ══════════════════════════════════════════════════════

RENAME_MAP = {
    "Client name": "client_name",
    "Objection status": "objection_status",
    "First contact date": "first_contact_date",
    "Nationality": "nationality",
    "Main contact platform": "platform",
    "Service": "service",
    "Ad source": "ad_source",
    "Objection type": "objection_type",
    "Quote (English)": "quote_english",
    "Last updated": "last_updated",
}

# ══════════════════════════════════════════════════════
# CLEANERS
# ══════════════════════════════════════════════════════

def _clean_quote(q):
    if not isinstance(q, str):
        return ""
    q = re.sub(r"[\u200b\ufeff\u00ad]", "", q)
    q = re.sub(r"\s+", " ", q).strip()
    return q


def _clean_objection_status(status):
    if not isinstance(status, str):
        return "Unknown"

    status = status.encode("utf-8", "ignore").decode("utf-8")

    # remove emojis + symbols
    status = re.sub(r"[^\w\s]", " ", status)

    # normalize whitespace
    status = re.sub(r"\s+", " ", status).strip().lower()

    if status == "unsolved":
        return "Unsolved"
    if status == "solved":
        return "Solved"

    return "Unknown"


def _clean_objection_type(val):
    if not isinstance(val, str):
        return "Others"

    val = val.strip()

    val = val.replace("Employme - Out Of Scope", "Employee - Out Of Scope")
    val = val.replace("Employment - Out Of Scope", "Employee - Out Of Scope")

    variants = {
        "Time Processing": "Processing Time",
        "Risk/Guarantee Concerns": "Risk / Guarantee Concerns",
        "Comparison/Competitor Claim": "Comparison / Competitor Claim",
    }

    return variants.get(val, val if val else "Others")


def _clean_nationality(val):
    if not isinstance(val, str):
        return "Unknown"

    val = val.strip().upper()
    if val in ["KHM", "FOR"]:
        return val

    return "Unknown"


# ══════════════════════════════════════════════════════
# TRAINING DATA
# ══════════════════════════════════════════════════════

def make_training_data(df):

    df = df.rename(columns=RENAME_MAP)

    for col in ["quote_english", "objection_type", "objection_status"]:
        if col not in df.columns:
            df[col] = ""

    df["quote_english"] = df["quote_english"].astype(str).apply(_clean_quote).str.lower()
    df["objection_type"] = df["objection_type"].astype(str).apply(_clean_objection_type)
    df["objection_status"] = df["objection_status"].astype(str).apply(_clean_objection_status)

    df["solved"] = df["objection_status"].map({
        "Solved": 1,
        "Unsolved": 0
    }).fillna(0)

    df = df[df["quote_english"].str.strip() != ""]

    df = df[["quote_english", "objection_type", "solved"]].reset_index(drop=True)

    print("\nTraining dataset created")
    print(f"Rows: {len(df)}")

    return df


# ══════════════════════════════════════════════════════
# CLEAN DATASET
# ══════════════════════════════════════════════════════

def make_clean_data(df):

    df = df.rename(columns=RENAME_MAP)

    for col in RENAME_MAP.values():
        if col not in df.columns:
            df[col] = None

    df["quote_english"] = df["quote_english"].astype(str).apply(_clean_quote)
    df["objection_status"] = df["objection_status"].astype(str).apply(_clean_objection_status)
    df["objection_type"] = df["objection_type"].astype(str).apply(_clean_objection_type)
    # DROP ROWS WITH MULTIPLE OBJECTION TYPES (comma-separated)
    df = df[~df["objection_type"].astype(str).str.contains(",", na=False)]
    df["nationality"] = df["nationality"].astype(str).apply(_clean_nationality)

    # remove empty quotes
    df = df[df["quote_english"].str.strip() != ""]

    # ❗ DROP UNKNOWN ROWS (IMPORTANT FIX)
    unknown_count = (df["objection_status"] == "Unknown").sum()
    print(f"Removed Unknown rows: {unknown_count}")

    df = df[df["objection_status"] != "Unknown"]

    # parse service
    def parse_service(service):
        empty = {
            "destination_country": None,
            "visa_purpose": None,
            "entry_type": None,
            "visa_validity": None,
            "stay_duration": None,
            "visa_format": None,
            "customer_type": None,
        }

        if not isinstance(service, str):
            return empty

        parts = [p.strip() for p in service.split("|")]
        result = empty.copy()

        if len(parts) > 0:
            match = re.search(r"VISA[-\s]+([A-Z]+)", parts[0], re.IGNORECASE)
            if match:
                result["destination_country"] = match.group(1).upper()

        if len(parts) > 1:
            result["visa_purpose"] = parts[1]

        if len(parts) > 2:
            sub = parts[2].split("-")
            result["entry_type"] = sub[0] if len(sub) > 0 else None
            result["visa_validity"] = sub[1] if len(sub) > 1 else None
            result["stay_duration"] = sub[2] if len(sub) > 2 else None

        if len(parts) > 3:
            result["visa_format"] = parts[3]

        if len(parts) > 4:
            result["customer_type"] = parts[4]

        return result

    service_df = pd.DataFrame(df["service"].apply(parse_service).tolist())
    df = pd.concat([df.reset_index(drop=True), service_df], axis=1)

    # dates
    df["first_contact_date"] = pd.to_datetime(df["first_contact_date"], errors="coerce")
    df["last_updated"] = pd.to_datetime(df["last_updated"], errors="coerce")

    df["fcontact_year"] = df["first_contact_date"].dt.year
    df["fcontact_month"] = df["first_contact_date"].dt.month
    df["fcontact_month_name"] = df["first_contact_date"].dt.month_name()
    df["fcontact_week"] = df["first_contact_date"].dt.isocalendar().week
    df["fcontact_weekday"] = df["first_contact_date"].dt.day_name()
    df["fcontact_quarter"] = df["first_contact_date"].dt.quarter

    # FIXED solved column
    df["solved"] = df["objection_status"].map({
        "Solved": 1,
        "Unsolved": 0
    }).fillna(0).astype(int)

    OUTPUT_COLUMNS = [
        "client_name","objection_status","first_contact_date","nationality",
        "platform","service","ad_source","objection_type","quote_english",
        "last_updated","destination_country","visa_purpose","entry_type",
        "visa_validity","stay_duration","visa_format","customer_type",
        "fcontact_year","fcontact_month","fcontact_month_name",
        "fcontact_week","fcontact_weekday","fcontact_quarter","solved"
    ]

    for col in OUTPUT_COLUMNS:
        if col not in df.columns:
            df[col] = None

    df = df[OUTPUT_COLUMNS]

    print("\nClean dataset created")
    print(f"Rows: {len(df)} | Columns: {len(df.columns)}")

    return df.reset_index(drop=True)


# ══════════════════════════════════════════════════════
# RUN
# ══════════════════════════════════════════════════════

if __name__ == "__main__":

    print("=" * 50)
    print("DATA CLEANING PIPELINE")
    print("=" * 50)

    raw_df = pd.read_csv(RAW_PATH, encoding="utf-8-sig")
    print(f"Raw rows: {len(raw_df)}")

    train_df = make_training_data(raw_df.copy())
    train_df.to_csv(TRAIN_DATA_PATH, index=False, encoding="utf-8-sig")
    print(f"Saved: {TRAIN_DATA_PATH}")

    clean_df = make_clean_data(raw_df.copy())
    clean_df.to_csv(CLEAN_OBJECTIONS_PATH, index=False, encoding="utf-8-sig")
    print(f"Saved: {CLEAN_OBJECTIONS_PATH}")

    print("\n✅ DONE")