from pydantic import BaseModel
from src.api.v2.lead_databases.oceanio.dto.people_search import PeopleFilters,CompaniesFilters

class FindLeadsRequest(BaseModel):
    context:dict
    peopleFilters:PeopleFilters
    companiesFilters:CompaniesFilters
    target:int
