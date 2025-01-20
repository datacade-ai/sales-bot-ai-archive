from pydantic import BaseModel
from typing import List,Optional

class RecipientCompany(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    website_url: Optional[str] = None
    linkedin_url: Optional[str] = None
    twitter_url: Optional[str] = None
    facebook_url: Optional[str] = None
    logo_url: Optional[str] = None
    domain: Optional[str] = None
    industry: Optional[str] = None
    keywords: Optional[List[str]] = None
    employees: Optional[int] = None
    city: Optional[str] = None
    state: Optional[str] = None
    country: Optional[str] = None
    postal_code: Optional[str] = None
    phone_number: Optional[str] = None
    description: Optional[str] = None


