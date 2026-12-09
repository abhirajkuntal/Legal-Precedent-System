from src.retrieval.chunk_search import ChunkSearchEngine
from src.llm.llm_query_parser import LLMQueryParser


class LegalSearchService:

    def __init__(self):
        print("[INFO] Booting LegalSearchService (Large Scale Mode)...")
        self.search_engine = ChunkSearchEngine(citation_graph=None)
        self.query_parser = LLMQueryParser()

    def get_case(self, case_id: str):
        return self.search_engine.get_case(case_id)

    def analyze_text(self, text: str):
        summary = self.search_engine.summarizer.summarize(text)
        analysis = self.search_engine.case_analyzer.analyze_case(text[:1000])
        entities = self.search_engine.ner.extract_entities(text[:3000])

        return {
            "summary": summary,
            "legal_issue": analysis.get("legal_issue", ""),
            "procedural_posture": analysis.get("procedural_posture", ""),
            "holding": analysis.get("holding", ""),
            "reasoning": analysis.get("reasoning", ""),
            "entities": entities,
        }

    def search(
        self,
        query,
        top_k=5,
        court=None,
        jurisdiction=None,
        judge=None,
        category=None,
        start_year=None,
        end_year=None,
    ):
        parsed = self.query_parser.parse_query(query)

        court = court or parsed.get("court")
        jurisdiction = jurisdiction or parsed.get("jurisdiction")
        judge = judge or parsed.get("judge")
        category = category or parsed.get("category")
        start_year = start_year if start_year is not None else parsed.get("start_year")
        end_year = end_year if end_year is not None else parsed.get("end_year")

        return self.search_engine.search(
            query=parsed.get("semantic_query", query),
            top_k=top_k,
            court=court,
            jurisdiction=jurisdiction,
            judge=judge,
            category=category,
            start_year=start_year,
            end_year=end_year,
        )
