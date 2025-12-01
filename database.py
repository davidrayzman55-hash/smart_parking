import sqlite3
from datetime import datetime

DB_NAME = "parking.db"


def init_db():
    """יוצר את הטבלה אם היא לא קיימת"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    # יצירת טבלה עם עמודות: מזהה, מספר רכב, זמן, נתיב לתמונה
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS entries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            plate_number TEXT NOT NULL,
            timestamp TEXT NOT NULL,
            image_path TEXT NOT NULL
        )
        """
    )

    conn.commit()
    conn.close()
    print("Database initialized.")


def save_entry(plate_text: str, image_path: str) -> None:
    """שומר רכב חדש בבסיס הנתונים"""
    conn = sqlite3.connect(DB_NAME)
    cursor = conn.cursor()

    current_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute(
        """
        INSERT INTO entries (plate_number, timestamp, image_path)
        VALUES (?, ?, ?)
        """,
        (plate_text, current_time, image_path),
    )

    conn.commit()
    conn.close()
    print(f"SAVED TO DB: {plate_text} at {current_time}")


# הרצה ראשונית ליצירת הקובץ
if __name__ == "__main__":
    init_db()

