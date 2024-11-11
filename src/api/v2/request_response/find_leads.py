from pydantic import BaseModel, field_validator
from typing import List,Optional,Any
from api.v2.lead_databases.apollo.dto.lead import Lead

class Persona(BaseModel):
    id:int
    job_titles:List[str]
    seniority:List[str]

class EmployeeRange(BaseModel):
    minimum:int
    maximum:int

class FindLeadsRequest(BaseModel):
    context:Optional[dict]
    keywords:List[str]
    locations:List[str]
    personas:List[Persona]
    employee_range:List[EmployeeRange]
    number_of_leads:int
    whitelist_domains:Optional[List[str]]
    blacklist_domains:Optional[List[str]]

    @field_validator('number_of_leads')
    @classmethod
    def validate_number_of_leads(cls, v):
        if v < 10:
            raise ValueError("Number of leads must be greater than 10")
        return v

class FindLeadsResponse(BaseModel):
    leads:Optional[List[Lead]] = None
    lead:Optional[Lead] = None
    context:Optional[dict] = None
