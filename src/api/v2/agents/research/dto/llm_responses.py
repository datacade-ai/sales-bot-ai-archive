from pydantic import BaseModel, Field
from typing import List

class SearchQueries(BaseModel):
  queries:List[str] = Field(description="A list of search queries")


class IsRelevant(BaseModel):
  is_relevant:bool = Field(description="True if the source is relevant")
  reason:str = Field(description="return empty string if the url is not relevant else return a reason")
  url:str = Field(description="return empty string if the url is not relevant else return the url")

class SourceGroupResponse(BaseModel):
    relevant_sources: List[IsRelevant] = Field(description="List of relevant sources with their reasons")