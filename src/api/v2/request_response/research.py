from pydantic import BaseModel
from typing import List
from api.v2.agents.research.dto.llm_responses import IsRelevant

class ResearchRequest(BaseModel):
    question: str
    context: str

class ResearchResponse(BaseModel):
    question: str
    answer: str
    sources: List[IsRelevant]


