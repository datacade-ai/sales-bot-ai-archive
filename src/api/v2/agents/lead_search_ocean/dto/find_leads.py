from pydantic import BaseModel
from src.api.v2.lead_databases.oceanio.dto.people_search import PeopleFilters,CompaniesFilters

class FindLeadsRequest(BaseModel):
    context:dict
    people_filters:PeopleFilters
    companies_filters:CompaniesFilters
    target:int
