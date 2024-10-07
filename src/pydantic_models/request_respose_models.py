from pydantic import BaseModel,Field
from src.pydantic_models.enums import *
from typing import Optional

class EmployeeRange(BaseModel):
    minimum: int # greater than zero validation check
    maximum: int # greater than minimum validation check

class Persona(BaseModel):
    job_titles : list[str]
    seniority : list[str]
    pain_points_mapping:list[int]
    key_features_mapping:list[int]
    proof_points_mapping:list[int]


class CampaignDetails(BaseModel):
    campaign_id: int
    org_id: int
    company_name: str
    product_service_description: str
    pain_points: list[str]
    key_features: list[str]
    proof_points: list[str]
    purpose: str
    product_service_name: str
    product_service: ProductServiceEnum
    target_company_product_service: ProductServiceEnum
    price_per_year_usd: float = Field(default=10000, gt=0, description="The average price of the product/service per year in USD")
    personas: list[Persona]
    target_prev_leads : bool = False
    approach: Approach = Approach.personalized
    
class SearchParameters(BaseModel):
    keywords: list[str] | None = None
    locations: list[str] | None = None
    num_employees_range: EmployeeRange | None = None
    lead_per_company: int = 2

class EmailRequest(BaseModel):
    campaign_id: int
    num_emails: int


class Research(BaseModel):
    heading: str
    body: str

class Email(BaseModel):
    email_id:int
    order: int
    subject_line: str
    email_body: str


class EmailResponse(BaseModel):
    organization_id: int
    campaign_id: int
    emails : Optional[list[Email]] = None
    research: list[Research]
    recipient_employee_apollo:dict
    recipient_organization_apollo:dict


class RewriteEmailRequest(BaseModel):
    email_id: int

class ChangeLeadRequest(BaseModel):
    campaign_id: int
    recipient_organization_primary_domain: str
    recipient_names: list[str]

class OrganizationEmailRequest(BaseModel):
    campaign_id: int
    recipient_organization_primary_domain: str

class EmailFollowUpRequest(BaseModel):
    campaign_id:int
    subject_line: str
    email_body: str
    follow_up1_body: str | None

class WhitelistRequest(BaseModel):
    campaign_id: int
    primary_domains: list[str]


class ClassifyEmailRequest(BaseModel):
    email_id: int
    email_body: str



class ClassifyEmailResponse(BaseModel):
    email_id: int
    email_response_type: EmailResponseTypeEnum
    follow_up_email_body: str | None
    
