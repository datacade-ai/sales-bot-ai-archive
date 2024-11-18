from typing import List, Optional, Dict
from pydantic import BaseModel
from .recipient_company import RecipientCompany

class EmploymentInstance(BaseModel):
    id: Optional[str] = None
    organization_name: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    job_title: Optional[str] = None


class Lead(BaseModel):
    id: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    linkedin_url: Optional[str] = None
    title: Optional[str] = None
    photo_url: Optional[str] = None
    twitter_url: Optional[str] = None
    github_url: Optional[str] = None
    facebook_url: Optional[str] = None
    headline: Optional[str] = None
    email: Optional[str] = None
    state: Optional[str] = None
    city: Optional[str] = None
    country: Optional[str] = None
    persona_id: Optional[str] = None
    is_verified: bool = False
    smtp_provider: Optional[str] = None
    mx_records: Optional[List[str]] = None
    # Relations as dictionaries
    recipient_company: Optional[RecipientCompany] = None
    lead_education_history: Optional[Dict] = None
    lead_employment_history: List[Optional[EmploymentInstance]] = None

    rank: Optional[int] = None
