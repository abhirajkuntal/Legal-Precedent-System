import sqlite3
import json
import glob
import re
from src.indexing.storage import load_faiss_index
from src.indexing.faiss_index import FaissIndexer
from src.artifacts.artifact_paths import CHUNK_DIR, FAISS_INDEX, DB_PATH


class ArtifactLoader:
    def load(self):
        print("[INFO] Loading FAISS...")
        faiss_index_raw = load_faiss_index(str(FAISS_INDEX))
        index = FaissIndexer(384)
        index.load_existing_index(faiss_index_raw)

        print("[INFO] Connecting to SQLite...")
        db_conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)

        print("[INFO] Loading chunk ID map...")
        chunk_ids = []
        chunk_files = glob.glob(str(CHUNK_DIR / "chunks_batch_*.jsonl"))
        chunk_files.sort(key=lambda f: int(re.search(r"batch_(\d+)", f).group(1)))

        for file_path in chunk_files:
            with open(file_path, "r", encoding="utf-8") as f:
                for line in f:
                    # We ONLY load the string ID, leaving the heavy text on the hard drive
                    chunk_ids.append(json.loads(line)["chunk_id"])

        print("[INFO] System RAM protected. Artifacts loaded successfully.")
        return {
            "db_conn": db_conn,
            "index": index,
            "chunk_ids": chunk_ids,
        }
