from langgraph.graph import StateGraph, MessagesState,START,END
from typing import List

from pydantic import BaseModel, Field
from src.api.v2.lead_databases.apollo.dto.lead import Lead
from src.api.v2.agents.lead_search_ocean.dto.find_leads import FindLeadsRequest as FindLeadsOceanRequest
from src.api.v2.lead_databases.oceanio.dto.people_search import PeopleFilters,CompaniesFilters
from src.api.v2.lead_databases.oceanio.oceanio import people_search,company_search
from src.api.v2.agents.lead_search.utils.find_email import email_finder
from src.logging import get_logger
from src.api.v2.lead_databases.oceanio.utils.send_data import send_data_to_backend
from langchain_openai import ChatOpenAI
from langchain_core.messages import SystemMessage, HumanMessage

logger = get_logger()

class LeadSearchOceanState(MessagesState):
    target:int
    people_filters:PeopleFilters
    companies_filters:CompaniesFilters
    focused_leads:List[Lead]
    discarded_leads:List[Lead]
    selected_leads:List[Lead]
    context:dict

async def find_leads_node(state:LeadSearchOceanState):
    people_filters = state["people_filters"]
    companies_filters = state["companies_filters"]
    target = state["target"] - len(state["selected_leads"])

    logger.info(f"Finding {target} leads")
    
    people_search_result = await people_search(
        people_filters=people_filters,
        companies_filters=companies_filters,
        size=target,
        context=state["context"]
    )

    logger.info(f"Found {len(people_search_result.leads)} leads")

    return {
        "focused_leads": people_search_result.leads,
    }

async def find_emails_node(state:LeadSearchOceanState):
    discarded_leads = state["discarded_leads"]
    selected_leads = state["selected_leads"]
    focused_leads = state["focused_leads"]

    for lead in focused_leads:
        result = await email_finder(lead.first_name, lead.last_name, lead.recipient_company.domain)
        
        if result.status == "VALID":
            lead.is_verified = True
            lead.email = result.email
            lead.mx_records = result.info["mx_records"]
            lead.smtp_provider = result.info["smtp_provider"]
            
            city_and_country = await get_city_and_country(lead.city, lead.country)
            lead.city = city_and_country.city
            lead.country = city_and_country.country
            
            company = await company_search(lead.recipient_company.domain)
            lead.recipient_company = company
            
            await send_data_to_backend(lead,state["context"])
            selected_leads.append(lead)
        else:
            discarded_leads.append(lead)

    logger.info(f"Found {len(selected_leads)} valid emails")
    logger.info(f"Found {len(discarded_leads)} invalid emails")
    logger.info(f"Discarded leads: {[lead.email for lead in discarded_leads]}")

    return {
        "selected_leads": selected_leads,
        "discarded_leads": discarded_leads,
        "focused_leads": []
    }

def should_continue(state:LeadSearchOceanState):
    if len(state["selected_leads"]) < state["target"]:
        return "yes"
    else:
        return "no"

def build_graph():
    graph_builder = StateGraph(LeadSearchOceanState)

    graph_builder.add_node("find_leads", find_leads_node)
    graph_builder.add_node("find_emails", find_emails_node)

    graph_builder.add_edge(START, "find_leads")
    graph_builder.add_edge("find_leads", "find_emails")
    graph_builder.add_conditional_edges("find_emails", should_continue, {"yes": "find_leads", "no": END})

    return graph_builder.compile()

async def find_leads(input:FindLeadsOceanRequest):
    state = LeadSearchOceanState(
        target=input.target,
        people_filters=input.peopleFilters,
        companies_filters=input.companiesFilters,
        focused_leads=[],
        discarded_leads=[],
        selected_leads=[],
        context=input.context
    )

    graph = build_graph()
    response = await graph.ainvoke(state)

    return response["selected_leads"]

class CityAndCountry(BaseModel):
    city: str = Field(description="The correct city name")
    country: str = Field(description="The correct country name")

async def get_city_and_country(city:str, country:str) -> CityAndCountry:
    model = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0
    ).with_structured_output(CityAndCountry)

    print(city, country)
    prompt = SystemMessage(content=open("src/api/v2/agents/lead_search_ocean/search_city.txt", "r").read())
    response = await model.ainvoke([prompt, HumanMessage(content=f"City: {city}\nCountry: {country}")])
    print(response)
    return response
