from typing import Type
from pydantic import BaseModel,Field

from mirascope.openai import OpenAIExtractor,OpenAICallParams


class Recipient(BaseModel):
    reason_for_choosing_employee: str = Field(description="The reason for selecting the employee")
    employee_name: str = Field(description="The name of employee, otherwise no employee found")
    employee_found: bool = Field(description="True if relevant employee found, false otherwise")

class SelectRecipient2(OpenAIExtractor[Recipient]):
    extract_schema: Type[Recipient] = Recipient
    prompt_template = """
Your job is to select the most closest person from the employees list given their function and seniority level. 

You will be given three lists "Function", "Seniority" and "Employees".

Assume that the list "function" is a list of departments within the organization (even if it is not). It, however isn't a comprehensive list. You need to think of what other departments are there in an organization.

The list "Seniority" contains different levels in a department.

the list "employees" contains a list of actual employee titles within an actual company across different departments; departments which may or may not be in the list "job titles".

Your job is to select the most closest person from the employees list given their function and seniority in the department/functions provided.

If a person of these seniorities in these deparments is not available choose the next highest seniority in that department.

If no revelant person in the deparment is available then employee_found should be false and employee_name should be "no employee found".

Only name the employee if they are in that specific department.

Now here are the lists:
Employees:
{employees_s}

Function:
{job_titles}

seniority:
{seniority}

"""
    job_titles:list[str]
    seniority:list[str]
    employees_s:str

    call_params = OpenAICallParams(model="gpt-4o", temperature=0)