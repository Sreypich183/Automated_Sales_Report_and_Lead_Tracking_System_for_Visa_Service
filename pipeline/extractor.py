
"""
pipeline/extractor.py
─────────────────────
Extract all objection data from Monday.com board
and save raw CSV.

Usage:
    python pipeline/extractor.py
"""

import os
import sys
import json
import time
import requests
import pandas as pd
from datetime import datetime

# ─────────────────────────────────────────────────────────────
# PATH SETUP
# ─────────────────────────────────────────────────────────────

sys.path.insert(
    0,
    os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )
)

from config.settings import (
    MONDAY_API_URL,
    MONDAY_API_KEY,
    OBJECTION_BOARD_ID,
    MONDAY_PAGE_LIMIT,
    MONDAY_MAX_RETRIES,
    MONDAY_RETRY_DELAY,
    RAW_DATA_DIR,
    RAW_OBJECTIONS_PATH,
    get_monday_headers,
)

# ─────────────────────────────────────────────────────────────
# EXPECTED OUTPUT COLUMNS
# ─────────────────────────────────────────────────────────────

EXPECTED_COLUMNS = [
    "Client name",
    "Objection status",
    "First contact date",
    "Nationality",
    "Main contact platform",
    "Service",
    "Ad source",
    "Objection type",
    "Exact quote",
    "Quote (English)",
    "Last updated",
]

# ─────────────────────────────────────────────────────────────
# QUERY
# ─────────────────────────────────────────────────────────────

def build_query(board_id, cursor=None):

    cursor_text = (
        f', cursor: "{cursor}"'
        if cursor else ""
    )

    query = f"""
    query {{

      boards(ids: [{board_id}]) {{

        name

        columns {{
          id
          title
          type
        }}

        items_page(limit: {MONDAY_PAGE_LIMIT}{cursor_text}) {{

          cursor

          items {{
            id
            name
            updated_at

            column_values {{
              id
              text
              value
              type
            }}
          }}
        }}
      }}
    }}
    """

    return {"query": query}

# ─────────────────────────────────────────────────────────────
# REQUEST
# ─────────────────────────────────────────────────────────────

def make_request(payload, attempt=1):

    try:

        response = requests.post(
            MONDAY_API_URL,
            json=payload,
            headers=get_monday_headers(),
            timeout=60,
        )

        if response.status_code == 429:

            wait = MONDAY_RETRY_DELAY * attempt

            print(f"Rate limited → wait {wait}s")

            time.sleep(wait)

            if attempt <= MONDAY_MAX_RETRIES:
                return make_request(payload, attempt + 1)

        response.raise_for_status()

        data = response.json()

        if "errors" in data:
            raise ValueError(data["errors"])

        return data

    except Exception as e:

        if attempt <= MONDAY_MAX_RETRIES:

            print(f"Retry {attempt}...")

            time.sleep(MONDAY_RETRY_DELAY)

            return make_request(payload, attempt + 1)

        raise e

# ─────────────────────────────────────────────────────────────
# SAFE VALUE PARSER
# ─────────────────────────────────────────────────────────────

def parse_value(text, value):

    # Use display text first
    if text and str(text).strip():
        return str(text).strip()

    # Fallback to JSON value
    if value:

        try:

            parsed = json.loads(value)

            if isinstance(parsed, dict):

                for key in [
                    "label",
                    "text",
                    "name",
                    "value",
                ]:

                    if key in parsed and parsed[key]:
                        return str(parsed[key]).strip()

            return str(parsed)

        except Exception:

            return str(value).strip()

    return ""

# ─────────────────────────────────────────────────────────────
# FETCH ALL ITEMS
# ─────────────────────────────────────────────────────────────

def fetch_all_items(board_id):

    all_items = []

    cursor = None

    page = 1

    board_name = "Unknown"

    # id -> title map
    column_map = {}

    while True:

        print(f"\nFetching page {page}...")

        payload = build_query(board_id, cursor)

        response = make_request(payload)

        boards = response.get("data", {}).get("boards", [])

        if not boards:
            print("Board not found")
            break

        board = boards[0]

        board_name = board.get("name", "Unknown")

        columns = board.get("columns", [])

        # Build ID → TITLE map
        for col in columns:

            column_map[col["id"]] = col["title"]

        # Print once
        if page == 1:

            print("\nREAL MONDAY COLUMNS:\n")

            for col in columns:

                print(
                    f"{col['title']:<30} "
                    f"ID: {col['id']:<20} "
                    f"TYPE: {col['type']}"
                )

        items_page = board.get("items_page", {})

        items = items_page.get("items", [])

        next_cursor = items_page.get("cursor")

        print(f"\nItems fetched: {len(items)}")

        all_items.extend(items)

        if not next_cursor:
            break

        cursor = next_cursor

        page += 1

        time.sleep(0.3)

    return all_items, board_name, column_map

# ─────────────────────────────────────────────────────────────
# PARSE ONE ITEM
# ─────────────────────────────────────────────────────────────

def parse_item(item, column_map):

    row = {}

    # Item name
    row["Client name"] = item.get("name", "").strip()

    # Built-in updated timestamp
    row["Last updated"] = item.get("updated_at", "")

    # Parse all board columns
    for col in item.get("column_values", []):

        col_id = col.get("id", "")

        col_title = column_map.get(col_id, "").strip()

        value = parse_value(
            col.get("text"),
            col.get("value")
        )

        # Match by COLUMN TITLE
        if col_title.lower() == "objection status":
            row["Objection status"] = value

        elif col_title.lower() == "first contact date":
            row["First contact date"] = value

        elif col_title.lower() == "nationality":
            row["Nationality"] = value

        elif col_title.lower() == "main contact platform":
            row["Main contact platform"] = value

        elif col_title.lower() == "service":
            row["Service"] = value

        elif col_title.lower() == "ad source":
            row["Ad source"] = value

        elif col_title.lower() == "objection type":
            row["Objection type"] = value

        elif col_title.lower() == "exact quote":
            row["Exact quote"] = value

        elif col_title.lower() == "quote (english)":
            row["Quote (English)"] = value

    return row

# ─────────────────────────────────────────────────────────────
# MAIN EXTRACTION
# ─────────────────────────────────────────────────────────────

def extract_objections():

    print("=" * 55)
    print("MONDAY EXTRACTION")
    print("=" * 55)

    print(
        f"Time: "
        f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"
    )

    raw_items, board_name, column_map = fetch_all_items(
        OBJECTION_BOARD_ID
    )

    if not raw_items:

        print("No data found")

        return pd.DataFrame(columns=EXPECTED_COLUMNS)

    print("\nParsing items...")

    rows = [
        parse_item(item, column_map)
        for item in raw_items
    ]

    df = pd.DataFrame(rows)

    # Ensure all expected columns exist
    for col in EXPECTED_COLUMNS:

        if col not in df.columns:
            df[col] = ""

    # Reorder
    df = df[EXPECTED_COLUMNS]

    # Save
    os.makedirs(RAW_DATA_DIR, exist_ok=True)

    df.to_csv(
        RAW_OBJECTIONS_PATH,
        index=False,
        encoding="utf-8-sig",
    )

    print("\n" + "=" * 55)

    print(f"Board     : {board_name}")
    print(f"Rows      : {len(df)}")
    print(f"Columns   : {len(df.columns)}")

    print(f"\nSaved to:")
    print(RAW_OBJECTIONS_PATH)

    print("\nSample row:\n")

    if not df.empty:

        sample = df.iloc[0]

        for col in EXPECTED_COLUMNS:

            print(
                f"{col:<28} "
                f"{str(sample[col])[:60]}"
            )

    print("\n" + "=" * 55)

    return df

# ─────────────────────────────────────────────────────────────
# ENTRY POINT
# ─────────────────────────────────────────────────────────────

if __name__ == "__main__":

    try:

        extract_objections()

    except Exception as e:

        print("\nERROR:")
        print(e)

