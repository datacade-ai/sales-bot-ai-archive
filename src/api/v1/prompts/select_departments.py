from typing import Type
from pydantic import BaseModel,Field

from mirascope.logfire import with_logfire
from mirascope.openai import OpenAIExtractor,OpenAICallParams


class Departments(BaseModel):
    departments: list[str] = Field(description="list of relevant departments")

@with_logfire
class DepartmentSelect(OpenAIExtractor[Departments]):
    extract_schema: Type[Departments] = Departments
    prompt_template = """
You are selling a {product_service} to a target company.

Following is the relevant information regarding the {product_service} you will be selling:
This the purpose for reaching out to this target company:{purpose}
{product_service} name: {product_service_name}.
{product_service} description: {product_service_description}
{product_service} pricing per year (USD): {price_per_year_usd}
The departments should be selected keeping the purpose in mind.
Which departments would be the most relevant within these companies for us to reach out to?
"""

    product_service: str
    product_service_name: str
    product_service_description: str
    price_per_year_usd: float
    purpose:str

    call_params = OpenAICallParams(model="gpt-4o", temperature=0)