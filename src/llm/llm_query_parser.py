import json
import os
import google.generativeai as genai


class LLMQueryParser:
    def __init__(self):
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            print("[WARNING] GEMINI_API_KEY environment variable not set!")
        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(
            "models/gemini-flash-lite-latest",
            generation_config={"response_mime_type": "application/json"},
        )

    def parse_query(self, query):
        if not query or query.strip() == "":
            return {"semantic_query": "legal cases", "category": None}

        prompt = f"""
        You are a Legal Intelligence Parser. Your job is two-fold:
        1. Extract specific filters from the user query.
        2. Expand the search query into rich, professional legal language to improve semantic retrieval.

        User Query: "{query}"

        Instructions:
        - If the user provides a topic like "criminal law", rewrite the 'semantic_query' to include relevant legal doctrines (e.g., 'mens rea', 'statutory interpretation', 'procedural rights').
        - Extract filters: "court", "jurisdiction", "judge", "category", "start_year", "end_year".
        - If a filter is not mentioned, set its value to null.
        - For "category", if the user input implies one, infer the best fit from: [Criminal Law, Contract Law, Tort Law, Constitutional Law, Bankruptcy, Property Law, Other].

        Return ONLY a valid JSON object with these keys:
        "semantic_query", "court", "jurisdiction", "judge", "category", "start_year", "end_year"
        """

        try:
            response = self.model.generate_content(prompt)
            parsed = json.loads(response.text)

            print(f"[DEBUG] LLM Parsed query into: {parsed}")

            if not parsed.get("semantic_query") or str(parsed["semantic_query"]).lower() == "none":
                parsed["semantic_query"] = query

            cat = parsed.get("category")
            if cat and str(cat).lower() in ["none", "null", "unknown"]:
                parsed["category"] = None

            return parsed

        except Exception as e:
            print(f"[ERROR] LLM Query Parser failed: {e}")
            return {"semantic_query": query, "category": None}
