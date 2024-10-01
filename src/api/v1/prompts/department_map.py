from typing import Type
from pydantic import BaseModel,Field

from mirascope.openai import OpenAIExtractor,OpenAICallParams


class ExcludeList(BaseModel):
    mappings: str = Field(description="employee -> department mapping")
    employee_list: list[str] = Field(description="list of the names of employees that do not map onto any of the given departments.")

class DepartmentMap(OpenAIExtractor[ExcludeList]):
    extract_schema: Type[ExcludeList] = ExcludeList
    prompt_template = """
Here is a list of Keywords: {departments}
C-suite
Founder
Assume the provided list of keywords represents some out of the many departments within a company. 

You are to map a list of employees that'll be provided to you to the departments already provided, based on their job titles. Map an employee to a department in the list if and only if the employee should be part of a department from the list, otherwise map the employee to a department not in the list that you think best fits the employee given their job title.

DO NOT map employees to departments based on matching keywords in their job titles, but analyse the job title as a whole and think which department is this person generally part of.

After mapping the departments, also give a list of the employees that dont map onto these departments: 
{departments}
C-suite
Founder


Employee list:
{employees_s}

Some Examples on how mappings work:

Correct Mappings:
Go-To-Market (GTM) Engineer -> (Sales/GTM)
People Analyst -> (HR/People)
IT Recruiter  -> HR/Recruitment


Wrong Mappings: 
Go-To-Market (GTM) Engineer - (Engineering)
People Analyst - (Analytics)
IT Recruiter  -> IT
"""
    departments:list[str]
    employees_s:str
    call_params = OpenAICallParams(model="gpt-4o", temperature=0)