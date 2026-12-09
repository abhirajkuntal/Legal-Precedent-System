import sqlite3
import json
from src.artifacts.artifact_paths import DB_PATH, MASTER_METADATA


def upgrade_database():
    print("Loading master metadata (this will spike RAM for a few seconds)...")
    with open(MASTER_METADATA, "r", encoding="utf-8") as f:
        meta = json.load(f)

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    try:
        cursor.execute("ALTER TABLE chunks ADD COLUMN decision_year INTEGER")
    except sqlite3.OperationalError:
        pass  # Column already exists

    print("Building index for massive speed boost...")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_case_id ON chunks(case_id)")

    print("Updating SQLite database with Categories and Years...")
    update_data = []

    for case_id, data in meta.items():
        cat = data.get("legal_category", "Unknown")
        date_str = data.get("decision_date", "0")
        year = int(date_str[:4]) if date_str and len(date_str) >= 4 and date_str[:4].isdigit() else 0
        court = data.get("court", "Unknown")
        juris = data.get("jurisdiction", "Unknown")
        judges = json.dumps(data.get("judges", []))

        update_data.append((cat, year, court, juris, judges, case_id))

    cursor.executemany("""
        UPDATE chunks
        SET legal_category = ?, decision_year = ?, court = ?, jurisdiction = ?, judges = ?
        WHERE case_id = ?
    """, update_data)

    conn.commit()
    conn.close()
    print("Database upgrade complete! Metadata is now disk-backed.")


if __name__ == "__main__":
    upgrade_database()
