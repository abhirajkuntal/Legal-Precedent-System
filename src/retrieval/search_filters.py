class CaseFilter:
    @staticmethod
    def apply(
        chunks,
        court=None,
        jurisdiction=None,
        judge=None,
        category=None,
        start_year=None,
        end_year=None
    ):
        filtered = chunks

        if court:
            filtered = [c for c in filtered if c.court and court.lower() in c.court.lower()]

        if jurisdiction:
            filtered = [c for c in filtered if c.jurisdiction and jurisdiction.lower() in c.jurisdiction.lower()]

        if judge:
            filtered = [
                c for c in filtered
                if any(judge.lower() in j.lower() for j in c.judges)
            ]

        if category and category != "Unknown":
            filtered = [
                c for c in filtered
                if c.legal_category and category.lower() in c.legal_category.lower()
            ]

        if start_year is not None:
            filtered = [c for c in filtered if c.decision_year >= start_year]

        if end_year is not None:
            filtered = [c for c in filtered if c.decision_year <= end_year]

        return filtered
