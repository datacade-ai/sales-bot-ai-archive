import pydantic
from typing import Any,List
from typing import Optional, Literal

class Approach(pydantic.BaseModel):
    tone: str
    language: str
    personality: str

class EmailInstructions(pydantic.BaseModel):
    type: Literal["email", "followup","subject","linkedin_message","linkedin_followup","linkedin_connection_message"]
    order: int
    instruction: str

class Context(pydantic.BaseModel):
    instructions: List[EmailInstructions]
    lead:Optional[Any] = None
    campaignId:Optional[int] = None
    userOrganizationId:Optional[int] = None
    leadId:Optional[int] = None
    
class WriteEmailsRequest(pydantic.BaseModel):
    context: Context
    organization_name: str
    recipient_employee_name: str
    recipient_employee_title: str
    recipient_company_name: str
    product_service_description: str
    product_service_name: str
    product_service: str
    pain_point: str
    key_feature: str
    proof_point: str  
    research: str
    approach: Approach
