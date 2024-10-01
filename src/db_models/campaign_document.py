from datetime import datetime 
from beanie import Document
from src.db_models.pydantic_models.problem_mapping import ProblemMapping
from src.pydantic_models.request_respose_models import CampaignDetails, SearchParameters
from src.pydantic_models.request_respose_models import EmployeeRange, Approach, ProductServiceEnum, Persona
from pydantic import Field
from typing import Optional, List

class CampaignDocument(Document):
    # Campaign Identification
    campaign_id: int = Field(..., description="Unique ID for the campaign")
    
    # Status and metadata
    status: Optional[str] = Field(default=None)
    apollo_curr_page: int = Field(default=1)

    # Query parameters
    keywords: Optional[List[str]] = Field(default=None)
    locations: Optional[List[str]] = Field(default=None)
    num_employees_range: Optional[EmployeeRange] = Field(default=None)
    lead_per_company: int = Field(default=2)

    # Campaign details
    org_id: int = Field(..., description="Organization ID")
    company_name: str = Field(..., description="Name of the company")
    product_service_description: str = Field(..., description="Description of the product/service")
    pain_points: List[str] = Field(..., description="Pain points addressed by the product/service")
    key_features: List[str] = Field(..., description="Key features of the product/service")
    proof_points: List[str] = Field(..., description="Proof points for the product/service")
    purpose: str = Field(..., description="Purpose of the campaign")
    product_service_name: str = Field(..., description="Name of the product/service")
    product_service: ProductServiceEnum = Field(..., description="Type of product/service")
    target_company_product_service: ProductServiceEnum = Field(..., description="Target company product/service")
    price_per_year_usd: float = Field(default=10000, gt=0, description="Average price per year in USD")
    personas: List[Persona] = Field(..., description="Target personas for the campaign")
    target_prev_leads: bool = Field(default=False, description="Flag indicating if previous leads are targeted")
    approach: Approach = Field(default=Approach.personalized)

    # Metadata fields
    createdAt: datetime = Field(default_factory=datetime.now)
    updatedAt: datetime = Field(default_factory=datetime.now)
    isDeleted: bool = Field(default=False)
    problem_mappings: Optional[ProblemMapping] = Field(default=None)

    class Settings:
        name = "campaigns"

