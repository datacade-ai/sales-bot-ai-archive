from pydantic import BaseModel
from typing import List
class GetFullThreadRequest(BaseModel):
    thread_id:str
    user_organization_id:int

class GetFullThreadResponse(BaseModel):
    thread_id:str
    messages:List[dict]

