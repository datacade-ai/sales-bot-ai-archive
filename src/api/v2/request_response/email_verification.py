from pydantic import BaseModel
from api.v2.agents.lead_search.utils.find_email import FindEmailOutput

class EmailVerificationRequest(BaseModel):
    first_name: str
    last_name: str
    domain: str

class EmailVerificationResponse(FindEmailOutput):
    pass

class VerifyEmailRequest(BaseModel):
    email: str
