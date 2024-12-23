from typing import List, Optional, Literal
from pydantic import BaseModel, Field
from src.api.v2.lead_databases.apollo.dto.lead import Lead

class RevealEmails(BaseModel):
    webhookUrl: Optional[str] = None
    includeEmails: Optional[bool] = None


class RevealPhones(BaseModel):
    webhookUrl: Optional[str] = None
    includePhones: Optional[bool] = None


class SocialMedias(BaseModel):
    mode: Optional[Literal["anyOf", "allOf"]] = None
    medias: Optional[List[Literal["linkedin", "x", "facebook", "instagram", "youtube", "xing", "tiktok"]]] = None


class YearFounded(BaseModel):
    to: Optional[int] = None
    from_: Optional[int] = Field(None, serialization_alias="from")


class CountriesCount(BaseModel):
    to: Optional[int] = None
    from_: Optional[int] = Field(None, serialization_alias="from")


class EmployeeCount(BaseModel):
    to: Optional[int] = None
    from_: Optional[int] = Field(None, serialization_alias="from")


class WebTrafficVisits(BaseModel):
    to: Optional[int] = None
    from_: Optional[int] = Field(None, serialization_alias="from")


class MobileApps(BaseModel):
    to: Optional[int] = None
    from_: Optional[int] = Field(None, serialization_alias="from")


class Geolocation(BaseModel):
    radius: Optional[int] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None


class LocationsCount(BaseModel):
    to: Optional[int] = None
    from_: Optional[int] = Field(None, serialization_alias="from")


class DepartmentSize(BaseModel):
    to: Optional[int] = None
    from_: Optional[int] = Field(None, serialization_alias="from")
    department: Optional[str] = None


class Keywords(BaseModel):
    mode: Optional[str] = None
    keywords: Optional[List[str]] = None


class State(BaseModel):
    country: Optional[str] = None
    abbreviation: Optional[str] = None


class Industries(BaseModel):
    mode: Optional[str] = None
    industries: Optional[List[str]] = None

class IndustryCategories(BaseModel):
    mode: Optional[str] = None
    industryCategories: Optional[List[str]] = None


class Technologies(BaseModel):
    mode: Optional[str] = None
    technologies: Optional[List[str]] = None


class PeopleFilters(BaseModel):
    includeIds: Optional[List[str]] = None
    excludeIds: Optional[List[str]] = None
    seniorities: Optional[List[str]] = None
    jobTitles: Optional[List[str]] = None
    excludeJobTitles: Optional[List[str]] = None
    departments: Optional[List[str]] = None
    countries: Optional[List[str]] = None
    names: Optional[List[str]] = None
    emailStatuses: Optional[List[Literal["verified", "guessed", "catchAll", "notAttempted"]]] = None
    emails: Optional[List[str]] = None
    keywords: Optional[List[str]] = None
    fieldsExist: Optional[List[Literal["country", "departments", "firstName", "jobTitle", "jobTitleEnglish", "lastName", "linkedinUrl", "location", "name", "photo", "seniorities", "summary"]]] = None
    fieldsNotExist: Optional[List[Literal["country", "departments", "firstName", "jobTitle", "jobTitleEnglish", "lastName", "linkedinUrl", "location", "name", "photo", "seniorities", "summary"]]] = None
    phoneStatuses: Optional[List[Literal["verified", "notFound", "inProgress", "notAttempted"]]] = None


class CompaniesFilters(BaseModel):
    lookalikeDomains: Optional[List[str]] = Field(None, max_length=10)
    minScore: Optional[float] = None
    includeDomains: Optional[List[str]] = None
    excludeDomains: Optional[List[str]] = None
    companySizes: Optional[List[Literal["0-1", "2-10", "11-50", "51-200", "201-500", "501-1000", "1001-5000", "5001-10000", "10001-50000", "50001-100000", "100001-500000", "500000+"]]] = None
    ecommerce: Optional[bool] = False
    socialMedias: Optional[SocialMedias] = None
    yearFounded: Optional[YearFounded] = None
    countriesCount: Optional[CountriesCount] = None
    revenues: Optional[List[Literal["0-1M", "1-10M", "10-50M", "50-100M", "100-500M", "500-1000M", ">1000M"]]] = None
    employeeCountOcean: Optional[EmployeeCount] = None
    webTrafficVisits: Optional[WebTrafficVisits] = None
    mobileApps: Optional[MobileApps] = None
    headquarterGeolocation: Optional[Geolocation] = None
    geolocation: Optional[Geolocation] = None
    locationsCount: Optional[LocationsCount] = None
    departmentSizes: Optional[List[DepartmentSize]] = None
    keywords: Optional[Keywords] = None
    states: Optional[List[State]] = None
    employeeCountLinkedin: Optional[EmployeeCount] = None
    countries: Optional[List[str]] = None
    primaryCountries: Optional[List[str]] = None
    industries: Optional[Industries] = None
    excludeIndustries: Optional[List[str]] = None
    industryCategories: Optional[IndustryCategories] = None
    excludeIndustryCategories: Optional[List[str]] = None
    technologies: Optional[Technologies] = None
    fieldsExist: Optional[List[Literal["companySize", "countries", "departmentSizes", "description", "emails", "faxes", "impressum", "industries", "industryCategories", "keywords", "legalName", "locations", "logo", "medias", "mobileApps", "name", "phones", "primaryCountry", "revenue", "rootUrl", "technologies", "technologyCategories", "webTraffic", "yearFounded"]]] = None
    fieldsNotExist: Optional[List[Literal["companySize", "countries", "departmentSizes", "description", "emails", "faxes", "impressum", "industries", "industryCategories", "keywords", "legalName", "locations", "logo", "medias", "mobileApps", "name", "phones", "primaryCountry", "revenue", "rootUrl", "technologies", "technologyCategories", "webTraffic", "yearFounded"]]] = None


class PeopleSearchParams(BaseModel):
    size: Optional[int] = 10
    from_: Optional[int] = Field(serialization_alias="from",exclude=False)
    searchAfter: Optional[str] = None
    peopleFilters: Optional[PeopleFilters] = None
    companiesFilters: Optional[CompaniesFilters] = None
    revealEmails: Optional[RevealEmails] = None
    revealPhones: Optional[RevealPhones] = None
    onePersonPerDomain: Optional[bool] = True

class PeopleSearchResponse(BaseModel):
    leads:List[Lead]
    context:dict
    totalAvailable:int
    totalExtracted:int
