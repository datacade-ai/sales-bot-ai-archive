from pydantic import BaseModel
from typing import List,Optional

class ApolloOrganizationSearchRequestBody(BaseModel):
  organization_num_employees_ranges:List[str]
  organization_locations:List[str]
  q_organization_keyword_tags:List[str]
  page:int
  page_size:int

class EmployeeRange(BaseModel):
  minimum:int
  maximum:int

class ApolloOrganizationSearchParamsCampaignSmith(BaseModel):
  keywords:List[str]
  employee_range:List[EmployeeRange]
  locations:List[str]
  page:int
