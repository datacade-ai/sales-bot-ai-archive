from typing import Type
from pydantic import BaseModel,Field

from mirascope.logfire import with_logfire
from mirascope.openai import OpenAIExtractor,OpenAICallParams


class Recipient(BaseModel):
    reason_for_champion: str = Field(description="The reason for selecting the champion")
    champion: str = Field(description="The name of the person that will be the champion")
    reason_for_economic_buyer: str = Field(description="The reason for selecting the economic buyer")
    economic_buyer: str = Field(description="The name of the person that will be the economic buyer")

@with_logfire
class SelectRecipient(OpenAIExtractor[Recipient]):
    extract_schema: Type[Recipient] = Recipient
    prompt_template = """
You are selling a {product_service} to a target company. 

Following is the relevant information regarding the {product_service} you will be selling:
{product_service} Name: {product_service_name}.
{product_service} description: "{product_service_description}"
{product_service} average pricing per year: "{price_per_year_usd}"

Now, following is a list of employee names and their titles within the target company, target company size in terms of headcount, and some general information about the target company.

Following is the relevant information regarding the target company:
Target Company Size: {estimated_num_employees} Employees
Target Company Employee List: {employees_s}

Goal: Using all of the information provided to you, select one (best possible) name for a Champion and one (best possible) name for an Economic Buyer. The descriptions of a champion and an economic buyer are the following:

Champion : One name from the given list whose opinion carries a lot of weight, can speak on behalf of their department, and can champion the {product_service} and convince leadership to take a decision regarding buying the {product_service}. The champion may or may not have the authority to make the buying decision themselves.

Economic Buyer: One name from the given list that is the senior most person in the department this {product_service} is most relevant to. This person may or may not be able to make a buying decision regarding multiple departments.

Give preference to these job titles: {job_titles}

NOTE: keep in mind that The size of the target company and the nature of {product_service} you are selling is going to impact your decision regarding selecting a champion and/or economic buyer.
"""
    product_service:str
    product_service_name:str
    product_service_description:str
    company_name: str
    purpose:str
    pain_points:list[str]
    key_features:list[str]
    proof_points:list[str]
    purpose:str
    price_per_year_usd:float
    estimated_num_employees:int
    employees_s:str
    job_titles:list[str]

    call_params = OpenAICallParams(model="gpt-4o", temperature=0)