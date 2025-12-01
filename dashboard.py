"""
dashboard.py

Streamlit dashboard for the SmartParking project.

- Reads entries from the local SQLite database (`parking.db`)
- Displays plate number, timestamp and the captured image
- Allows filtering, sorting and CSV export

Run with:
    streamlit run dashboard.py
"""

import csv
import os
import sqlite3
from datetime import date, datetime
from io import StringIO
from typing import List, Optional, Tuple

import streamlit as st

# Database configuration
DB_NAME = "parking.db"


def get_db_connection() -> sqlite3.Connection:
    """Create a read-only connection to the SQLite database (if it exists)."""
    # If DB file does not exist yet, let the UI handle it gracefully
    if not os.path.exists(DB_NAME):
        raise FileNotFoundError(f"Database file '{DB_NAME}' not found.")
    return sqlite3.connect(DB_NAME)


def fetch_entries(limit: Optional[int] = None) -> List[Tuple]:
    """
    Fetch entries from the database ordered by newest first.

    :param limit: Optional int – number of latest records to return.
    :return: List of tuples (id, plate_number, timestamp, image_path)
    """
    conn = get_db_connection()
    cursor = conn.cursor()

    base_query = """
        SELECT id, plate_number, timestamp, image_path
        FROM entries
        ORDER BY datetime(timestamp) DESC, id DESC
    """
    if limit is not None:
        base_query += " LIMIT ?"
        cursor.execute(base_query, (limit,))
    else:
        cursor.execute(base_query)

    rows = cursor.fetchall()
    conn.close()
    return rows


def records_to_csv(records: List[dict]) -> bytes:
    """Convert the records list to CSV bytes for download."""
    buffer = StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["id", "plate_number", "timestamp", "image_path"])
    for r in records:
        # Ensure timestamp is string for CSV
        ts_val = (
            r["timestamp"].strftime("%Y-%m-%d %H:%M:%S")
            if isinstance(r["timestamp"], datetime)
            else str(r["timestamp"])
        )
        writer.writerow([r["id"], r["plate_number"], ts_val, r["image_path"]])
    return buffer.getvalue().encode("utf-8")


def main():
    st.set_page_config(page_title="SmartParking Dashboard", layout="wide")
    st.title("🚗 SmartParking Dashboard")

    # Sidebar controls
    st.sidebar.header("Controls")
    refresh = st.sidebar.button("Refresh data")
    max_rows = st.sidebar.slider(
        "Number of latest entries to display",
        min_value=10,
        max_value=500,
        value=50,
        step=10,
    )

    plate_filter = st.sidebar.text_input(
        "Filter by plate number (contains)",
        value="",
        help="Show only rows whose plate number includes this text.",
    )

    hide_missing_images = st.sidebar.checkbox(
        "Show only entries with existing image files", value=False
    )

    date_range: list[date] = st.sidebar.date_input(
        "Filter by date range (optional)",
        [],
        help="If you select a start and end date, only entries in that range will be shown.",
    )

    sort_field_display_to_key = {
        "Time": "timestamp",
        "Plate": "plate_number",
        "ID": "id",
    }
    sort_by_display = st.sidebar.selectbox(
        "Sort by",
        options=list(sort_field_display_to_key.keys()),
        index=0,
    )
    sort_key = sort_field_display_to_key[sort_by_display]

    sort_order_display = st.sidebar.radio(
        "Sort order",
        options=["Descending", "Ascending"],
        index=0,
        horizontal=True,
    )
    sort_reverse = sort_order_display == "Descending"

    # Load data
    try:
        if refresh:
            st.experimental_rerun()

        entries = fetch_entries(limit=max_rows)
    except FileNotFoundError:
        st.warning(
            f"Database file '{DB_NAME}' not found. "
            "Run `main.py` first so it can create the database and insert data."
        )
        return
    except Exception as e:
        st.error(f"Error loading data from database: {e}")
        return

    if not entries:
        st.info("No entries found in the database yet.")
        return

    # Convert to a more convenient structure for Streamlit
    records = []
    for row in entries:
        _id, plate_number, ts_str, image_path = row
        # Try to parse timestamp for nicer display / sorting
        try:
            dt = datetime.strptime(ts_str, "%Y-%m-%d %H:%M:%S")
        except Exception:
            dt = ts_str  # leave as string if parsing fails

        records.append(
            {
                "id": _id,
                "plate_number": plate_number,
                "timestamp": dt,
                "image_path": image_path,
            }
        )

    # Apply plate filter
    if plate_filter:
        filter_text = plate_filter.strip().upper()
        records = [
            r
            for r in records
            if filter_text in (r["plate_number"] or "").upper()
        ]

    # Optionally hide entries whose image file no longer exists
    if hide_missing_images:
        records = [
            r
            for r in records
            if r["image_path"] and os.path.exists(r["image_path"])
        ]

    # Apply date range filter (if two dates selected)
    if isinstance(date_range, list) and len(date_range) == 2:
        start_date, end_date = date_range
        if start_date and end_date:
            records = [
                r
                for r in records
                if isinstance(r["timestamp"], datetime)
                and start_date <= r["timestamp"].date() <= end_date
            ]

    if not records:
        st.info("No entries match the current filters.")
        return

    # Sort according to user choice
    records = sorted(records, key=lambda r: r[sort_key], reverse=sort_reverse)

    # Show table (without image path by default)
    st.subheader("Detected cars (table view)")
    table_data = [
        {
            "ID": r["id"],
            "Plate": r["plate_number"],
            "Timestamp": r["timestamp"],
        }
        for r in records
    ]
    st.dataframe(table_data, use_container_width=True)

    # CSV download
    csv_bytes = records_to_csv(records)
    st.download_button(
        label="Download current view as CSV",
        data=csv_bytes,
        file_name="smartparking_entries.csv",
        mime="text/csv",
    )

    # Image gallery
    st.subheader("Captured images")
    cols = st.columns(3)

    for idx, r in enumerate(records):
        col = cols[idx % 3]
        with col:
            st.caption(
                f"ID: {r['id']} | Plate: {r['plate_number']} | "
                f"Time: {r['timestamp']}"
            )

            img_path = r["image_path"]
            if img_path and os.path.exists(img_path):
                st.image(img_path, use_container_width=True)
            else:
                st.text("(image not found)")


if __name__ == "__main__":
    main()


