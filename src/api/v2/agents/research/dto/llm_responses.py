from pydantic import BaseModel, Field
from typing import List

class SearchQueries(BaseModel):
    queries: List[str] = Field(description="A list of search queries")

class IsRelevant(BaseModel):
    is_relevant: bool = Field(description="True if the source is relevant")
    reason: str = Field(description="return empty string if the url is not relevant else return a reason")
    url: str = Field(description="return empty string if the url is not relevant else return the url")

class SourceGroupResponse(BaseModel):
    relevant_sources: List[IsRelevant] = Field(description="List of relevant sources with their reasons")

class ResearchResponse(BaseModel):
    question: str = Field(description="The research question that was asked")
    answer: str = Field(description="The answer to the research question")
    sources: List[IsRelevant] = Field(description="List of relevant sources used to answer the question")

class CompanyResearchData(BaseModel):
    basic_info: List[ResearchResponse] = Field(description="Basic REDACTED information responses")
    research_results: List[ResearchResponse] = Field(description="Detailed research responses")
    context: dict = Field(description="The context of the company")
    
class ResearchData(BaseModel):
    type: str = Field(default="object", description="Type of the research data")
    researchData: CompanyResearchData = Field(description="Research data containing basic info and research results")

class CompanyResearchOutput(BaseModel):
    researchData: CompanyResearchData = Field(description="Research data containing basic info and research results")