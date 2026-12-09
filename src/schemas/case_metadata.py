from dataclasses import dataclass
from typing import Optional


@dataclass
class CaseMetadata:

    case_id: int

    title: str

    court: str

    jurisdiction: str

    judges: list[str]

    head_matter: str

    opinion_text: str

    pagerank: float

    # FIX (BUG 1): Added decision_date so it can be surfaced in API responses
    decision_date: Optional[str] = ""
