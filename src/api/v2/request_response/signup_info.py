from pydantic import BaseModel

class SignupInfoRequest(BaseModel):
    email: str

class SignupInfoResponse(BaseModel):
    person_info: dict
    organization_info: dict

