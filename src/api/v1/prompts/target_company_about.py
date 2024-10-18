from typing import Type
from pydantic import BaseModel,Field

from mirascope.core import openai, Messages


class About(BaseModel):
    about_the_company: str = Field(description="Summary of what this company does")
    about_the_employee: str = Field(description="Summary of the employee")

class TargetCompanyAbout():

    def __init__(self, recipient_employee_name:str, recipient_employee_title:str, recipient_organization:str, online_sources:str):
        self.recipient_employee_name = recipient_employee_name
        self.recipient_employee_title = recipient_employee_title
        self.recipient_organization = recipient_organization
        self.online_sources = online_sources

    prompt_template = """

    You have to summurize what a company and a employee does given some information found online about them and submit this using the About tool/function.
    {recipient_employee_name} works as {recipient_employee_title} at {recipient_organization}.
    Preserve all the analytical information present on the website, including but not limited to 'how many customers has the company served to date?', 'how many countries does the company operate in?' and any other numerical information that might be present on the website.
    You will only provide the summary if it is about {recipient_employee_name} and {recipient_organization}. Otherwise the fields should be 'No information available'.
    Here is the information found online, this information may or may not be about the same employee/company so use it only when you are sure it is about the same employee/company:
    {online_sources}
    """


    @openai.call(model="gpt-4o",response_model=About)
    def extract(self) -> About:
        prompt = self.prompt_template.format(recipient_employee_name=self.recipient_employee_name, recipient_employee_title=self.recipient_employee_title, recipient_organization=self.recipient_organization, online_sources=self.online_sources)
        return {
            "messages":[Messages.User(content=prompt)],
            "call_params" : {"temperature":0}
        }