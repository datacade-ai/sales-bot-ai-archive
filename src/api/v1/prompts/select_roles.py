from typing import Type
from pydantic import BaseModel,Field

from mirascope.logfire import with_logfire
from mirascope.openai import OpenAIExtractor,OpenAICallParams


class Roles(BaseModel):
    role_search_keywords_list: list[str] = Field(description="list of ten most relevant keywords")

@with_logfire
class RoleSelect(OpenAIExtractor[Roles]):
    extract_schema: Type[Roles] = Roles
    prompt_template = """
You are selling a {product_service} to a target company.

Following is the relevant information regarding the {product_service} you will be selling:
This the purpose for reaching out to this target company:{purpose}
{product_service} name: {product_service_name}.
{product_service} description: {product_service_description}
{product_service} pricing per year (USD): {price_per_year_usd}
The roles should be selected keeping the purpose in mind.
You have been provided with relevant information regarding the {product_service} you will be selling.
The relevant departments for this product are: {departments}
which keywords would generally be present in the job titles of people within these departments?
Given the information provided, come up with all relevant keywords (one-word keyword that describes the role but not the seniority) that may be distinctly present in a designation for the people in the department the product will be most relevant for.
"""

    product_service: str
    product_service_name: str
    product_service_description: str
    price_per_year_usd: float
    purpose:str
    departments:list[str]

    call_params = OpenAICallParams(model="gpt-4o", temperature=0)