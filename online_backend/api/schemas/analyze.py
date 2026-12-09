from pydantic import BaseModel


class AnalyzeRequest(BaseModel):
    text: str


class EntitiesResponse(BaseModel):
    persons: list[str]
    organizations: list[str]
    dates: list[str]
    laws: list[str]
    courts: list[str]
    judges: list[str]


class AnalyzeResponse(BaseModel):
    summary: str
    legal_issue: str
    holding: str
    reasoning: str
    # FIX (BUG 5): Added missing procedural_posture field.
    # The service returns it but it was silently stripped by FastAPI serialization.
    procedural_posture: str = ""
    entities: EntitiesResponse
