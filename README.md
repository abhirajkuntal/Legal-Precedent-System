# Grotius — Legal Precedent Search Engine

A Retrieval-Augmented Generation (RAG) legal research engine built over the **Harvard Caselaw Access Project** corpus (~1M+ cases). Given a natural-language legal query, Grotius parses intent and metadata filters, performs dense semantic search + cross-encoder reranking, and returns ranked precedents with extractive summaries, named-entity extraction, and structured legal analysis.

---

## Architecture Evolution: v1 vs. v2

This repository evolved across two major architectures:

### v1 — In-RAM Prototype (Small Corpus / Local Testing)
The initial prototype loaded raw case JSONs directly into memory at startup:
- **Ingestion & Graph:** `src/ingestion/loader.py` (`load_all_cases`) read all files from `data/raw/`, parsed them into `NormalizedCase` objects, and built an in-RAM `CitationGraph` (`src/graph/`).
- **Indexing & Retrieval:** Chunked opinion text (3 paragraphs/chunk), generated 768-dim `all-mpnet-base-v2` embeddings, and built in-RAM FAISS (`IndexFlatL2`) + `BM25Okapi` (`rank-bm25`) indexes.
- **Entrypoints:** `main_rich.py` / `main_phase_2.py` (Rich terminal UI), plus `build_offline_artifacts.py` + `src/artifacts/artifact_builder.py` for serializing small `.pkl`/`.npy`/`.index` snapshots to `storage/artifacts/` (used for the 687-case test subset).
- **Limitation:** Loading 1M+ cases or full chunk pickles into RAM causes immediate Out-Of-Memory (OOM) crashes.

### v2 — 1M+ Artifact-Based Pipeline + Web API & Frontend (Active)
To scale to 1M+ cases on consumer hardware, v2 separates **offline artifact generation** from **disk-backed online serving**:
- **Prebuilt Artifacts (`/mnt/windows/artifacts`):**
  - `faiss_index/faiss.index` — Prebuilt 384-dim FAISS vector index (`sentence-transformers/all-MiniLM-L6-v2`).
  - `chunks/chunks_batch_*.jsonl` — Sharded chunk files (only string `chunk_id`s are mapped into RAM at startup).
  - `chunks/chunks.db` — Disk-backed SQLite database storing full chunk text and metadata (`case_id`, `title`, `court`, `jurisdiction`, `judges`, `pagerank`, `legal_category`, `decision_year`).
  - `metadata/case_metadata.json` — Master case metadata used to enrich `chunks.db`.
- **Online Query Pipeline (`src/services/legal_search_service.py` → `src/retrieval/chunk_search.py`):**
  1. **Query Parsing & Expansion:** `LLMQueryParser` (`src/llm/llm_query_parser.py`) uses Gemini (`models/gemini-flash-lite-latest`) to extract filters (`court`, `jurisdiction`, `judge`, `category`, `start_year`, `end_year`) and expand legal terminology.
  2. **FAISS Semantic Search:** `LegalEmbedder` (`all-MiniLM-L6-v2`) embeds the query and retrieves top candidates from `faiss.index`.
  3. **Disk-Backed SQLite Lookup:** Fetches only the matching candidate rows from `chunks.db` (`WHERE chunk_id IN (...)`) and applies metadata/year filters.
  4. **Scoring & Deduplication:** Combines semantic similarity, metadata boosts, and PageRank, then deduplicates by `case_id`.
  5. **Cross-Encoder Reranking:** `LegalCrossEncoder` (`cross-encoder/ms-marco-MiniLM-L-6-v2`) reranks the top unique cases.
  6. **Enrichment:** Runs `LegalSummarizer` (`sumy` LSA), `LegalNER` (`spaCy`), and `LegalCaseAnalyzer` (Gemini structured JSON extraction: `legal_issue`, `holding`, `procedural_posture`, `reasoning`).
- **API & Website:**
  - **Backend (`online_backend/`):** FastAPI + Uvicorn server exposing `POST /search`, `GET /case/{case_id}`, `POST /analyze`, and `GET /health`.
  - **Frontend (`online_frontend/`):** Static HTML/CSS/JS app hosted on Vercel (`https://grotiuslps.vercel.app`) connecting to the FastAPI backend (locally or via ngrok).

---

## Repository Components

| Component | Path | Purpose |
|---|---|---|
| **Data Crawler** | `data_crawler/download_case_law_zips.py`, `data_crawler/case_law_download_status.py`, `extractor.zsh` | Downloads and extracts Harvard Caselaw Access Project `.zip` dumps into `data/raw/`. |
| **Artifact Builder (v1)** | `build_offline_artifacts.py`, `src/artifacts/artifact_builder.py` | Builds `.pkl`/`.npy`/`.index` artifacts in `storage/artifacts/` for small test datasets. |
| **SQLite DB Builder (v2)** | `build_db.py`, `upgrade_db.py` | Imports `chunks_batch_*.jsonl` into `chunks.db` and populates metadata/years from `case_metadata.json`. |
| **Artifact Loader (v2)** | `src/artifacts/artifact_paths.py`, `src/artifacts/artifact_loader.py` | Loads `faiss.index`, opens `chunks.db`, and maps `chunk_id`s from `/mnt/windows/artifacts`. |
| **Search & Retrieval** | `src/retrieval/chunk_search.py`, `src/retrieval/search_filters.py`, `src/reranking/cross_encoder.py` | FAISS retrieval, SQLite fetch, filtering, scoring, dedup, and Cross-Encoder reranking. |
| **LLM & NLP** | `src/llm/`, `src/summarization/`, `src/extraction/` | Gemini query parser & case analyzer, `sumy` LSA summarizer, and `spaCy` legal NER. |
| **Online Backend** | `run_api.py`, `online_backend/api/` | FastAPI app, Pydantic schemas, CORS configuration, and route handlers. |
| **Online Frontend** | `online_frontend/` | Web UI (`index.html`, `app.js`, `style.css`, `about.html`). |

---

## How to Use

### 1. Environment Setup
Activate your Python environment and install dependencies from `Rquiremetnts_improved.txt` (plus `google-generativeai` for Gemini):
```bash
source .venv/bin/activate   # or your virtualenv alias (e.g. pyenv-legal)
pip install -r Rquiremetnts_improved.txt google-generativeai
```

Create a `.env` file in the project root with your Gemini API key:
```env
GEMINI_API_KEY=your_gemini_api_key_here
```

### 2. Prepare Artifacts (First-Time Only)
Ensure your prebuilt 1M+ artifacts are located at `/mnt/windows/artifacts`:
```text
/mnt/windows/artifacts/
├── chunks/
│   ├── chunks_batch_*.jsonl
│   └── chunks.db
├── faiss_index/
│   └── faiss.index
└── metadata/
    └── case_metadata.json
```
If `chunks.db` has not been built or upgraded with metadata/years yet, run:
```bash
python build_db.py
python upgrade_db.py
```

### 3. Start the Backend API
```bash
python run_api.py
```
The FastAPI server starts on `http://0.0.0.0:8000`:
- `GET /health` — Service health check
- `POST /search` — Semantic + metadata legal precedent search (`query`, `top_k`, `court`, `jurisdiction`, `judge`, `category`, `start_year`, `end_year`)
- `GET /case/{case_id}` — Fetch full case metadata and opinion text from SQLite
- `POST /analyze` — Summarize, extract entities, and analyze arbitrary legal text

### 4. Run the Frontend
- **Hosted:** Open `https://grotiuslps.vercel.app` (configured in `online_frontend/app.js` via `API_BASE` to point to your ngrok backend URL).
- **Local:** Serve `online_frontend/` with any static server (e.g. `python -m http.server 3000 --directory online_frontend`) and switch `API_BASE` in `online_frontend/app.js` to `'http://127.0.0.1:8000'`.
