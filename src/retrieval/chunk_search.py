import time
import json
from types import SimpleNamespace
import numpy as np

from src.artifacts.artifact_loader import ArtifactLoader
from src.embedding.embedder import LegalEmbedder
from src.reranking.cross_encoder import LegalCrossEncoder
from src.summarization.legal_summarizer import LegalSummarizer
from src.extraction.legal_ner import LegalNER
from src.llm.legal_case_analyzer import LegalCaseAnalyzer
from src.retrieval.search_filters import CaseFilter


class ChunkSearchEngine:
    def __init__(self, citation_graph=None):
        print("[DEBUG] Booting ChunkSearchEngine...")
        loader = ArtifactLoader()
        artifacts = loader.load()

        self.index = artifacts["index"]
        self.db_conn = artifacts["db_conn"]
        self.chunk_ids = artifacts["chunk_ids"]

        self.citation_graph = citation_graph
        self.embedder = LegalEmbedder()
        self.reranker = LegalCrossEncoder()
        self.summarizer = LegalSummarizer()
        self.ner = LegalNER()
        self.case_analyzer = LegalCaseAnalyzer()
        self.case_filter = CaseFilter()

    def get_citation_score(self, case_id):
        if not self.citation_graph:
            return 0
        return min(self.citation_graph.citation_count(case_id) / 10, 1.0)

    def calculate_metadata_score(self, chunk, court, jurisdiction, judge, category):
        score = 0
        if court and chunk.court and court.lower() in chunk.court.lower():
            score += 0.3
        if jurisdiction and chunk.jurisdiction and jurisdiction.lower() in chunk.jurisdiction.lower():
            score += 0.2
        if judge and any(judge.lower() in j.lower() for j in chunk.judges):
            score += 0.4
        if category and chunk.legal_category and category.lower() in chunk.legal_category.lower():
            score += 0.3
        return score

    def get_case(self, case_id: str):
        cursor = self.db_conn.cursor()
        cursor.execute(
            "SELECT chunk_id, case_id, title, chunk_text, court, jurisdiction, judges, pagerank, legal_category, decision_year "
            "FROM chunks WHERE case_id = ?",
            (str(case_id),),
        )
        rows = cursor.fetchall()
        if not rows:
            return None

        first = rows[0]
        return {
            "case_id": first[1],
            "title": first[2],
            "court": first[4],
            "jurisdiction": first[5],
            "judges": json.loads(first[6]) if first[6] else [],
            "pagerank": first[7],
            "legal_category": first[8],
            "decision_year": first[9],
            "opinion_text": "\n\n".join(r[3] for r in rows if r[3]),
        }

    def search(
        self,
        query,
        top_k=5,
        initial_k=400,
        court=None,
        jurisdiction=None,
        judge=None,
        category=None,
        start_year=None,
        end_year=None,
    ):
        if not query or query == "None":
            query = "legal precedents"

        print("\n[DEBUG] --- STARTING SEARCH PIPELINE ---")
        print(f"[DEBUG] Executing FAISS semantic search for: '{query}'")
        query_embedding = self.embedder.embed_query(query)
        distances, indices = self.index.search(query_embedding, top_k=initial_k)

        semantic_candidates = {}
        dists = distances[0] if np.ndim(distances) == 2 else distances
        idxs = indices[0] if np.ndim(indices) == 2 else indices

        for dist, idx in zip(dists, idxs):
            idx_int = int(idx)
            if 0 <= idx_int < len(self.chunk_ids):
                chunk_id = self.chunk_ids[idx_int]
                semantic_candidates[chunk_id] = 1 / (1 + float(dist))

        if not semantic_candidates:
            print("[DEBUG] FAISS returned zero valid chunk IDs.")
            return {"results": []}

        print(f"[DEBUG] FAISS found {len(semantic_candidates)} candidate chunks. Fetching from SQLite...")

        placeholders = ",".join("?" * len(semantic_candidates))
        cursor = self.db_conn.cursor()
        cursor.execute(
            f"SELECT * FROM chunks WHERE chunk_id IN ({placeholders})",
            list(semantic_candidates.keys()),
        )

        combined = []
        rows = cursor.fetchall()
        print(f"[DEBUG] SQLite successfully retrieved {len(rows)} full case records.")

        for row in rows:
            chunk = SimpleNamespace(
                chunk_id=row[0],
                case_id=row[1],
                title=row[2],
                chunk_text=row[3],
                court=row[4],
                jurisdiction=row[5],
                judges=json.loads(row[6]) if row[6] else [],
                pagerank=row[7] or 0.0,
                legal_category=row[8],
                decision_year=row[9] if len(row) > 9 else 0,
            )

            if start_year and chunk.decision_year and chunk.decision_year < start_year:
                continue
            if end_year and chunk.decision_year and chunk.decision_year > end_year:
                continue
            if court and chunk.court and court.lower() not in chunk.court.lower():
                continue

            s_score = semantic_candidates.get(chunk.chunk_id, 0)
            c_score = self.get_citation_score(chunk.case_id)
            m_score = self.calculate_metadata_score(chunk, court, jurisdiction, judge, None)

            score = (0.6 * s_score) + (0.2 * c_score) + (m_score * 0.2) + (chunk.pagerank * 0.1)
            combined.append({"score": score, "chunk": chunk})

        print(f"[DEBUG] {len(combined)} chunks survived metadata filtering.")
        combined.sort(key=lambda x: x["score"], reverse=True)

        seen_cases = set()
        unique = []
        for item in combined:
            if item["chunk"].case_id not in seen_cases:
                seen_cases.add(item["chunk"].case_id)
                unique.append(item)
                if len(unique) >= top_k:
                    break

        print(f"[DEBUG] {len(unique)} unique cases passed to reranker.")

        if not unique:
            print("[DEBUG] Pipeline killed at Checkpoint 7 (No unique cases to rerank).")
            return {"results": []}

        print("[DEBUG] Executing Cross-Encoder Reranking...")
        reranked = self.reranker.rerank(query, unique)
        reranked.sort(key=lambda x: x["rerank_score"], reverse=True)

        results = []
        for r in reranked[:top_k]:
            c = r["chunk"]
            analysis = self.case_analyzer.analyze_case(
                f"Case: {c.title}\n\nExcerpt: {c.chunk_text[:1500]}"
            )
            if not analysis.get("category"):
                analysis["category"] = getattr(c, "legal_category", "Uncategorized") or "Uncategorized"

            decision_year = getattr(c, "decision_year", None)
            decision_year_str = str(decision_year) if decision_year else "Unknown"

            results.append({
                "score": r["score"],
                "rerank_score": r.get("rerank_score", 0.0),
                "case_metadata": {
                    "case_id": c.case_id,
                    "title": c.title,
                    "court": c.court,
                    "jurisdiction": c.jurisdiction,
                    "judges": c.judges,
                    "decision_year": decision_year_str,
                    "legal_category": getattr(c, "legal_category", "N/A"),
                    "pagerank": getattr(c, "pagerank", 0.0),
                },
                "summary": self.summarizer.summarize(c.chunk_text),
                "analysis": analysis,
                "entities": self.ner.extract_entities(c.chunk_text[:3000]),
            })

            time.sleep(2)

        print(f"[DEBUG] --- PIPELINE COMPLETE. Yielding {len(results)} results ---")
        return {"results": results}
