import os
import json
import google.generativeai as genai


class LegalCaseAnalyzer:
    def __init__(self):
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            print("[WARNING] GEMINI_API_KEY environment variable not set!")

        genai.configure(api_key=api_key)
        self.model = genai.GenerativeModel(
            "models/gemini-flash-lite-latest",
            generation_config={"response_mime_type": "application/json"},
        )

    def analyze_case(self, chunk_text):
        prompt = f"""
        You are an expert legal analyst.
        Analyze the following legal case excerpt.

        Extract:
        1. legal_issue
        2. holding
        3. procedural_posture
        4. reasoning
        5. category ( Must be one of : [Criminal Law, Contract Law, Tort Law, Constitutional Law, Bankruptcy, Property Law, Other] ) - Or any other relevant category

        Return ONLY valid JSON using this exact schema:
        {{
            "legal_issue": "string",
            "holding": "string",
            "procedural_posture": "string",
            "reasoning": "string",
            "category": "string"
        }}

        Case excerpt:
        {chunk_text[:1500]}
        """

        try:
            response = self.model.generate_content(prompt)
            parsed = json.loads(response.text)
            return parsed

        except Exception as e:
            print(f"[ERROR] LegalCaseAnalyzer failed: {e}")
            return {
                "legal_issue": "",
                "holding": "",
                "procedural_posture": "",
                "reasoning": "",
            }
