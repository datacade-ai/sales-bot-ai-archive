from api.v2.lead_databases.apollo.apollo import ApolloImplementation
from api.v2.lead_databases.apollo.dto.apollo_campaign_smith import ApolloOrganizationSearchParamsCampaignSmith
from langchain_core.tools import tool
from typing import List
from api.v2.agents.research.graph import research_assistant as assistant
import logging

apollo = ApolloImplementation()

def extract_data(organization:dict):
  return {
      "name":organization["name"],
      "website_url":organization["website_url"],
      "primary_domain":organization["primary_domain"],
  }

@tool
async def get_organization(params:ApolloOrganizationSearchParamsCampaignSmith):
    """
    This tool will give you a list of 10 organizations based on args passed.
    You must return the list to the users as is without formatting in the form on a dict

    Example Output:
    [
        {
            "name":"organization name",
            "website_url":"organization website url",
            "primary_domain":"organization primary domain"
        },
        ...
    ]
    """
    print(f"get_organization called with params: {params}")
    global apollo
    try:
        response = await apollo.search_organizations_campaign_smith(params)

        ids = []

        while len(ids) < 10 or response["pagination"]["page"] < 10:
            ids = [extract_data(org) for org in response["organizations"] if org["primary_domain"] != None]
            response = await apollo.search_organizations_campaign_smith(params)
            params.page += 1

        return ids
    except Exception as e:
        logging.error(e, exc_info=True)
        raise e

@tool 
async def get_organization_keywords(domains:List[str]):
    """
    This tool will take a list of organization domains(without the http or anything just plain domain e.g 'google.com','facebook.com' etc) and return a list of keywords that best explain the organizations.
    """
    print(f"get_organization_keywords called with domains: {domains}")
    global apollo
    organizations = await apollo.bulk_enrich_organizations(domains)
    keywords = []

    for x in organizations['organizations']:
        keywords.extend(x["keywords"])

    return keywords

@tool
async def research_assistant(question:str)->dict:
  """
  this is a research assistant. you can ask it any question and it will respond with an answer or tell you that it has no answers
  """
  print(f"research assistant called with question: {question}")
  answer = await assistant(question)
  return {"answer":answer}
