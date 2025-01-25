import pydantic
from typing import Any,List
from typing import Optional, Literal
from pydantic import field_validator

class Approach(pydantic.BaseModel):
    tone: str
    language: str
    personality: str

class EmailInstructions(pydantic.BaseModel):
    type: Literal["email", "followup","subject","linkedin_message","linkedin_followup","linkedin_connection_message"]
    order: int
    instruction: str

    @field_validator('order')
    @classmethod
    def validate_order_for_linkedin_message(cls, v, info:pydantic.ValidationInfo):
        if info.data.get('type') in ['linkedin_message',"email","subject","linkedin_connection_message"] and v != 0:
            raise ValueError("""order must be 0 for "linkedin_message","email","subject","linkedin_connection_message" type""")
        return v

class Context(pydantic.BaseModel):
    instructions: List[EmailInstructions]
    lead:Optional[Any] = None
    campaignId:Optional[int] = None
    userOrganizationId:Optional[int] = None
    leadId:Optional[int] = None
    organizationLeadId:Optional[int] = None

    @field_validator('instructions')
    @classmethod
    def validate_instructions(cls, v:List[EmailInstructions], info:pydantic.ValidationInfo):
        types = [instruction.type for instruction in v]
        
        if "followup" in types and "email" not in types:
            raise ValueError("""if followup is present, email must be present""")
        
        if "linkedin_followup" in types and "linkedin_message" not in types:
            raise ValueError("""if linkedin_followup is present, linkedin_message must be present""")
                
        return v
    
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
