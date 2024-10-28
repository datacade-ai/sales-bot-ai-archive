from pydantic import BaseModel,Field
from typing import List,Optional,Literal

class CampaignSmithRequest(BaseModel):
    prompt:str
    thread_id:Optional[str]

class Organization(BaseModel):
    name:str
    website_url:str
    primary_domain:str

class CampaignSmithResponse(BaseModel):
    answer:str = Field(description="the answer to the user's prompt this can be any text that you want to convey to the user. It can be a question or a comment")
    organizations:Optional[List[Organization]] = Field(description="a list of organizations that the user might be interested in. Only add this when you are giving the user the list of organizations to choose from",default=None)
 
