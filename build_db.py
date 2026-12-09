import sqlite3
import json
import glob
from src.artifacts.artifact_paths import CHUNK_DIR, DB_PATH


def build_chunk_db():
    print("Building local SQLite database... this will take a few minutes and run on disk.")

    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            chunk_id TEXT PRIMARY KEY,
            case_id TEXT,
            title TEXT,
            chunk_text TEXT,
            court TEXT,
            jurisdiction TEXT,
            judges TEXT,
            pagerank REAL,
            legal_category TEXT
        )
    """)

    chunk_files = glob.glob(str(CHUNK_DIR / "chunks_batch_*.jsonl"))

    for file_path in chunk_files:
        print(f"Processing {file_path}...")
        with open(file_path, "r", encoding="utf-8") as f:
            for line in f:
                data = json.loads(line)
                cursor.execute("""
                    INSERT OR REPLACE INTO chunks VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    data.get("chunk_id"),
                    data.get("case_id"),
                    data.get("title", "Unknown"),
                    data.get("chunk_text", ""),
                    "N/A", "N/A", json.dumps([]), 0.0, "General/Other"
                ))

    conn.commit()
    conn.close()
    print(f"Success! Database saved to {DB_PATH}")


if __name__ == "__main__":
    build_chunk_db()
