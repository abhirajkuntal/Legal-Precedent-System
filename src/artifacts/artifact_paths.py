from pathlib import Path

ARTIFACTS_DIR = Path("/mnt/windows/artifacts")
CHUNK_DIR = ARTIFACTS_DIR / "chunks"
FAISS_INDEX_PATH = ARTIFACTS_DIR / "faiss_index"
FAISS_INDEX = FAISS_INDEX_PATH / "faiss.index"
DB_PATH = CHUNK_DIR / "chunks.db"
MASTER_METADATA_PATH = ARTIFACTS_DIR / "metadata"
MASTER_METADATA = MASTER_METADATA_PATH / "case_metadata.json"
