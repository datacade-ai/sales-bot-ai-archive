from typing import List, Optional, Literal
from pydantic import BaseModel, Field, EmailStr, HttpUrl

class ApolloOrganizationSearchParams(BaseModel):
    organization_num_employees_ranges: Optional[List[str]] = Field(
        default=None,
        description="Employee count ranges (e.g., '1,10', '250,500')",
        example=["1,10", "250,500"]
    )
    
    organization_locations: Optional[List[str]] = Field(
        default=None,
        description="Company headquarters locations (cities, states, countries)",
        example=["texas", "tokyo", "spain"]
    )
    
    organization_not_locations: Optional[List[str]] = Field(
        default=None,
        description="Locations to exclude from search",
        example=["minnesota", "ireland", "seoul"]
    )
    
    q_organization_keyword_tags: Optional[List[str]] = Field(
        default=None,
        description="Keywords associated with companies",
        example=["mining", "sales strategy", "consulting"]
    )
    
    q_organization_name: Optional[str] = Field(
        default=None,
        description="Company name to filter by (partial matches accepted)",
        example="apollo"
    )
    
    organization_ids: Optional[List[str]] = Field(
        default=None,
        description="Apollo IDs for specific companies",
        example=["REDACTED"]
    )
    
    page: Optional[int] = Field(
        default=None,
        description="Page number for pagination",
        example=4,
        ge=1  # Ensures page number is greater than or equal to 1
    )
    
    per_page: Optional[int] = Field(
        default=None,
        description="Number of results per page",
        example=10,
        ge=1  # Ensures per_page is greater than or equal to 1
    )

class ApolloOrganizationEnrichmentParams(BaseModel):
    domain: str = Field(
        ...,  # ... means required in Pydantic
        description="The domain of the company to enrich (without https://example.invalid or @ symbol)",
        example="apollo.io"
    )

class ApolloBulkOrganizationEnrichmentParams(BaseModel):
    domains: List[str] = Field(
        ...,  # ... means required in Pydantic
        description="The domains of the companies to enrich (without https://example.invalid or @ symbol)",
        example=["apollo.io", "microsoft.com"]
    )

class ApolloPeopleSearchParams(BaseModel):
    person_titles: Optional[List[str]] = Field(
        default=None,
        description="Job titles to search for (partial matches included)",
        example=["sales development representative", "marketing manager"]
    )
    
    person_locations: Optional[List[str]] = Field(
        default=None,
        description="Person's residential locations (cities, states, countries)",
        example=["california", "ireland", "chicago"]
    )
    
    person_seniorities: Optional[List[str]] = Field(
        default=None,
        description="Job seniority levels to search for",
        example=["director", "senior", "vp"]
    )
    
    organization_locations: Optional[List[str]] = Field(
        default=None,
        description="Company headquarters locations (cities, states, countries)",
        example=["texas", "tokyo", "spain"]
    )
    
    q_organization_domains: Optional[List[str]] = Field(
        default=None,
        description="Company domain names (without https://example.invalid or @ symbol)",
        example=["apollo.io", "microsoft.com"]
    )
    
    contact_email_status: Optional[List[Literal["verified", "unverified", "likely to engage", "unavailable"]]] = Field(
        default=None,
        description="Email verification status to filter by",
        example=["verified", "likely to engage"]
    )
    
    organization_ids: Optional[List[str]] = Field(
        default=None,
        description="Apollo IDs for specific companies",
        example=["REDACTED"]
    )
    
    organization_num_employees_ranges: Optional[List[str]] = Field(
        default=None,
        description="Employee count ranges (e.g., '1,10', '250,500')",
        example=["1,10", "250,500"]
    )
    
    q_keywords: Optional[str] = Field(
        default=None,
        description="Keywords to filter results",
        example="startup technology"
    )
    
    page: Optional[int] = Field(
        default=None,
        description="Page number for pagination",
        example=4,
        ge=1  # Ensures page number is greater than or equal to 1
    )
    
    per_page: Optional[int] = Field(
        default=None,
        description="Number of results per page",
        example=10,
        ge=1  # Ensures per_page is greater than or equal to 1
    )

class ApolloPersonEnrichmentParams(BaseModel):
    first_name: Optional[str] = Field(
        default=None,
        description="The first name of the person",
        example="tim"
    )
    
    last_name: Optional[str] = Field(
        default=None,
        description="The last name of the person",
        example="zheng"
    )
    
    name: Optional[str] = Field(
        default=None,
        description="The full name of the person (first and last name separated by space)",
        example="tim zheng"
    )
    
    email: Optional[EmailStr] = Field(
        default=None,
        description="The email address of the person",
        example="redacted@example.invalid"
    )
    
    hashed_email: Optional[str] = Field(
        default=None,
        description="The hashed email (MD5 or SHA-256 format)",
        example="REDACTED",
        pattern="^[a-fA-F0-9]{32}$|^[a-fA-F0-9]{64}$"  # Matches MD5 (32 chars) or SHA-256 (64 chars)
    )
    
    organization_name: Optional[str] = Field(
        default=None,
        description="The name of the person's employer (current or previous)",
        example="apollo"
    )
    
    domain: Optional[str] = Field(
        default=None,
        description="The domain of the person's employer (without https://example.invalid or @ symbol)",
        example="apollo.io"
    )
    
    id: Optional[str] = Field(
        default=None,
        description="The Apollo ID for the person",
        example="REDACTED"
    )
    
    linkedin_url: Optional[HttpUrl] = Field(
        default=None,
        description="The URL for the person's LinkedIn profile",
        example="https://example.invalid"
    )

class ApolloBulkPersonEnrichmentParams(BaseModel):
    first_name: Optional[str] = Field(
        default=None,
        description="The first name of the person",
        example="tim"
    )
    
    last_name: Optional[str] = Field(
        default=None,
        description="The last name of the person",
        example="zheng"
    )
    
    name: Optional[str] = Field(
        default=None,
        description="The full name of the person (first and last name separated by space)",
        example="tim zheng"
    )
    
    email: Optional[EmailStr] = Field(
        default=None,
        description="The email address of the person",
        example="redacted@example.invalid"
    )
    
    hashed_email: Optional[str] = Field(
        default=None,
        description="The hashed email (MD5 or SHA-256 format)",
        example="REDACTED",
        pattern="^[a-fA-F0-9]{32}$|^[a-fA-F0-9]{64}$"  # Matches MD5 (32 chars) or SHA-256 (64 chars)
    )
    
    organization_name: Optional[str] = Field(
        default=None,
        description="The name of the person's employer (current or previous)",
        example="apollo"
    )
    
    domain: Optional[str] = Field(
        default=None,
        description="The domain of the person's employer (without https://example.invalid or @ symbol)",
        example="apollo.io"
    )
    
    id: Optional[str] = Field(
        default=None,
        description="The Apollo ID for the person",
        example="REDACTED"
    )
    
    linkedin_url: Optional[HttpUrl] = Field(
        default=None,
        description="The URL for the person's LinkedIn profile",
        example="https://example.invalid"
    )