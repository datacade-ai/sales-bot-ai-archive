from pydantic import BaseModel
from typing import List, Optional

# Basic Info Models
class InfoWithConfidence(BaseModel):
    text: str
    confidence: float
    references: List[str]

class Reference(BaseModel):
    url: str
    date: Optional[str] = None

# Category-specific Models
class AboutInfo(BaseModel):
    description: InfoWithConfidence
    founding_year: InfoWithConfidence
    summary: InfoWithConfidence

class SpecialtyInfo(BaseModel):
    specialties: List[InfoWithConfidence]

class CompetitorInfo(BaseModel):
    competitors: List[InfoWithConfidence]

class InvestorInfo(BaseModel):
    name: str
    confidence: float
    references: List[str]

class FundingInfo(BaseModel):
    total_funding: InfoWithConfidence
    latest_round: InfoWithConfidence
    key_investors: List[InvestorInfo]

class NewsReference(BaseModel):
    url: str
    date: str

class NewsItem(BaseModel):
    news: str
    confidence: float
    references: List[NewsReference]

class NewsInfo(BaseModel):
    recent_news: List[NewsItem]

class KeyFigure(BaseModel):
    name: str
    title: str
    confidence: float
    references: List[str]

class KeyFiguresInfo(BaseModel):
    key_figures: List[KeyFigure]

class Customer(BaseModel):
    name: str
    title: Optional[str]
    customer_company: str
    confidence: float
    references: List[str]

class CustomersInfo(BaseModel):
    key_customers: List[Customer]

# Main Company Info Model
class CompanyInfo(BaseModel):
    company_name: str
    search_timestamp: str
    website: str
    linkedin: str
    about: AboutInfo
    specialties: List[InfoWithConfidence]
    key_competitors: List[InfoWithConfidence]
    funding_information: FundingInfo
    recent_news: List[NewsItem]
    key_figures: List[KeyFigure]
    key_customers: List[Customer]

class CompanyResearchInput(BaseModel):
    company_name: str
    company_description: str
    company_domain: Optional[str]

    lead_name: str
    lead_title: str
    
    product_name: str
    product_description: str
    key_features: List[str]

    context:dict

class Company_Summarised(BaseModel):
    company_info_summarised: str
    