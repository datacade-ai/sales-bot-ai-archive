from api.v2.apollo import ApolloAPI
from api.v2.request_response.apollo import ApolloOrganizationSearchParams
from langchain_core.tools import tool
from typing import List
from api.v2.agents.research.graph import research_assistant as assistant
apollo = ApolloAPI()

def extract_data(organization:dict):
  return {
      "name":organization["name"],
      "website_url":organization["website_url"],
      "primary_domain":organization["primary_domain"],
  }

@tool
async def get_organization(params:ApolloOrganizationSearchParams):
    """
    This tool will give you a list of 10 organizations based on args passed.
    """
    global apollo
    organizations = await apollo.search_organizations(params)
    ids = []
    while len(ids) < 10 or organizations["page"] < 10:
        response = await apollo.search_organizations(params)
        ids = [extract_data(org) for org in response["organizations"] if org["primary_domain"] != None]
        params.page += 1

    return ids

@tool 
async def get_organization_keywords(domains:List[str]):
    """
    This tool will take a list of organization domains(without the http or anything just plain domain e.g 'google.com','facebook.com' etc) and return a list of keywords that best explain the organizations.
    """
    global apollo
    organizations = await apollo.bulk_enrich_organizations(domains)
    keywords = []

    for x in organizations['organizations']:
        keywords.extend(x["keywords"])

    return keywords

@tool
async def research_assistant(question:str):
  """
  this is a research assistant. you can ask it any question and it will respond with an answer or tell you that it has no answers
  """
  return await assistant(question)
