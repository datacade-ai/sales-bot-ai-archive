import pydantic
from typing import Dict, Any,List
from langchain_core.messages import BaseMessage
from typing import Optional

class Approach(pydantic.BaseModel):
    tone: str
    language: str
    formality: str
    word_choice: str

class Context(pydantic.BaseModel):
    thread_id: Optional[str]
    instruction: str

class WriteEmailsRequest(pydantic.BaseModel):
    context: Context
    organization_name: str
    recipient_employee_name: str
    recipient_employee_title: str
    recipient_company_name: str
    product_service_description: str
    product_service: str
    pain_point: str
    key_feature: str
    proof_point: str  
    research: str
    approach: Approach
    goal: str  
