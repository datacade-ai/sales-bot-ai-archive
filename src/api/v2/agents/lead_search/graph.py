from typing import TypedDict,List
from api.v2.request_response.find_leads import FindLeadsRequest,EmployeeRange,Persona,FindLeadsResponse
from langgraph.graph import StateGraph,START,END
from api.v2.lead_databases.apollo.apollo import ApolloImplementation
from api.v2.lead_databases.apollo.dto.apollo_params import ApolloOrganizationSearchParams,ApolloPeopleSearchParams
from api.v2.lead_databases.apollo.dto.recipient_company import RecipientCompany
import asyncio
from api.v2.lead_databases.apollo.dto.lead import Lead
from langchain_openai import ChatOpenAI
from pydantic import BaseModel,Field
from typing import Optional
from langchain_core.messages import HumanMessage
from api.v2.agents.lead_search.utils.prospeo import EmailVerificationInput,prospeo_finder
from api.v2.agents.lead_search.utils.bounceban import bounce_ban_verification
from src.logging import get_logger
import math
from src.variables import NEST_API_BASE
import aiohttp
from database import get_collection

logger = get_logger()

class LeadSearchState(TypedDict):
    whitelist_domains:List[str]
    blacklist_domains:List[str]
    search_domains:List[str]
    enriched_organizations:List[RecipientCompany]

    # final answer
    selected_leads:List[Lead]
    classified_leads:List[Lead]
    verified_leads:List[Lead]

    # organization search parameters
    keywords:List[str]
    employee_range:List[EmployeeRange]
    locations:List[str]

    # person search parameters
    personas:List[Persona]

    # misc
    current_page:int
    target:int
    context:dict

apollo = ApolloImplementation()

async def initialize_state(state:LeadSearchState):
    logger.info("Initializing state")
    whitelist = state["whitelist_domains"]
    target = math.ceil((state["target"]-len(state["verified_leads"]))/len(state["personas"]))

    if len(whitelist) >= target:
        state["search_domains"] = whitelist[:target]
    elif len(whitelist) < target:
        number_of_leads = target - len(whitelist)
        search_params = ApolloOrganizationSearchParams(
            q_organization_keyword_tags=state["keywords"],
            organization_num_employees_ranges=[f"{range.minimum},{range.maximum}" for range in state["employee_range"]],
            organization_locations=state["locations"],
            per_page=number_of_leads,
            page=state["current_page"]
        )
        organizations = await apollo.get_organization_domains(search_params)
        state["search_domains"] = organizations + whitelist
    logger.info(f"Searched {len(state['search_domains'])} domains")
    return {"search_domains":state["search_domains"], "whitelist_domains":whitelist}

async def enrich_organization(state:LeadSearchState):
    logger.info("Enriching organizations")
    enriched = []
    chunks = [state["search_domains"][x:x+10] for x in range(0, len(state["search_domains"]), 10)]
    
    for chunk in chunks:
        organizations = await apollo.get_enriched_organizations(chunk)
        enriched.extend(organizations)
    
    state["enriched_organizations"] = enriched
    logger.info(f"Enriched {len(enriched)} organizations")
    return {"enriched_organizations":enriched}

async def process_organizations(state:LeadSearchState):
    logger.info("Processing organizations")
    personas = state["personas"]
    selected_leads = []
    job_titles = [job_title.lower() for persona in personas for job_title in persona.job_titles]
    seniorities = [seniority.lower() for persona in personas for seniority in persona.seniority]

    for organization in state["enriched_organizations"]:
        if organization.employees > 100 and organization.employees < 3000:
            params = ApolloPeopleSearchParams(
                organization_ids=[organization.id],
                person_seniorities=seniorities,
                per_page=10
            )
        elif organization.employees > 3000:
            params = ApolloPeopleSearchParams(
                organization_ids=[organization.id],
                person_seniorities=seniorities,
                person_titles=job_titles,
                per_page=10
            )
        else:
            params = ApolloPeopleSearchParams(
                organization_ids=[organization.id],
                per_page=10
            )
        people = await apollo.get_people_for_organization(params)
        for person in people:
            person.recipient_company = organization
            selected_leads.append(person)

    state["selected_leads"] = selected_leads
    logger.info(f"Selected {len(selected_leads)} leads")
    return {"selected_leads":selected_leads}

class ClassifyingObject(BaseModel):
    lead_id:str = Field(description="The id of the lead")
    persona_id:str = Field(description="The id of the persona that the lead belongs to")
class ClassifyingResponse(BaseModel):
    objects:List[ClassifyingObject] = Field(description="The list of leads and their personas")

async def lead_classification(state:LeadSearchState):
    logger.info("Classifying leads")
    system_prompt = open("src/api/v2/agents/lead_search/prompts/persona_classifying.txt","r").read()
    classified_leads = []
    agent = ChatOpenAI(model="gpt-4o", temperature=0).with_structured_output(ClassifyingResponse)
    
    for organization in state["enriched_organizations"]:
        leads = list(filter(lambda x:x.recipient_company.id == organization.id,state["selected_leads"]))
        prompt_raw = ""
        
        for lead in leads:
            lead_info = f"Lead ID: {lead.id} \nTitle: {lead.title},\nEmployment History: {lead.lead_employment_history}"
            prompt_raw += f"{lead_info}\n"
        
        persona_prompt = ""
        for persona in state["personas"]:
            persona_prompt += f"Persona ID: {persona.id}\nPersona Job Titles: {persona.job_titles}\nPersona Seniorities: {persona.seniority}\n"

        human_message = HumanMessage(content=system_prompt.format(personas=persona_prompt,leads=prompt_raw))

        try:
            response:ClassifyingResponse = await agent.ainvoke([human_message])
            
            for obj in response.objects:
                lead = next(filter(lambda x:x.id == obj.lead_id,state["selected_leads"]), None)
                if lead:
                    lead.persona_id = obj.persona_id
                    classified_leads.append(lead)
                else:
                    logger.error(f"Lead {obj.lead_id} not found")
        except Exception as e:
            logger.error(f"Error classifying leads for organization {organization.id}: {str(e)}")
            continue

    state["classified_leads"] = classified_leads
    logger.info(f"Classified {len(classified_leads)} leads")
    return {"classified_leads":classified_leads}

async def enrich_leads(state:LeadSearchState):
    logger.info("Enriching leads")
    enriched_leads = await apollo.enrich_people(state["classified_leads"])
    state["classified_leads"] = list(filter(lambda x:x.email != None, enriched_leads))
    logger.info(f"Enriched {len(state['classified_leads'])} leads")
    return {"classified_leads":state["classified_leads"]}

async def prospeo_verification(state:LeadSearchState):
    logger.info("Verifying leads with prospeo")
    for lead in state["classified_leads"]:
        await asyncio.sleep(3)
        verified = list(filter(lambda x:x.is_verified,state["classified_leads"]))
        if len(verified) >= state["target"]:
            logger.info(f"Found {len(verified)} verified leads, stopping verification")
            break
        
        if not lead.is_verified:
            params = EmailVerificationInput(id=lead.id,domain=lead.recipient_company.domain,first_name=lead.first_name,last_name=lead.last_name)
            result = await prospeo_finder(params)
            lead = next(filter(lambda x:x.id == result.id,state["classified_leads"]))
            lead.is_verified = result.status == "VALID"
            if lead.is_verified:
                lead.email = result.email
                await send_data_to_backend(lead,state["context"])
    verified_count = len([lead for lead in state['classified_leads'] if lead.is_verified])
    logger.info(f"Verified {verified_count} leads using prospeo")
    return {"classified_leads":state["classified_leads"]}

async def bounceban_verification(state:LeadSearchState):
    logger.info("Verifying leads with bounceban")
    for lead in state["classified_leads"]:
        await asyncio.sleep(4)
        verified = list(filter(lambda x:x.is_verified,state["classified_leads"]))
        if len(verified) >= state["target"]:
            logger.info(f"Found {len(verified)} verified leads, stopping verification")
            break
        if not lead.is_verified:
            try:
                result = await bounce_ban_verification(lead.email)
                lead.is_verified = result["result"] == "deliverable" and result["score"] >= 97
                lead.smtp_provider = result["smtp_provider"]
                lead.mx_records = result["mx_records"]
                await send_data_to_backend(lead,state["context"])
            except Exception as e:
                logger.error(f"Error verifying lead {lead.id}: {str(e)}")
    verified_count = len([lead for lead in state['classified_leads'] if lead.is_verified])
    logger.info(f"Verified {verified_count} leads using bounceban")

    return {"classified_leads":state["classified_leads"]}

def clean_state(state:LeadSearchState):
    logger.info("Cleaning state")
    state["verified_leads"].extend([lead for lead in state["classified_leads"] if lead.is_verified])
    return {
        "verified_leads":state["verified_leads"], 
        "current_page":state["current_page"]+1,
        "search_domains":[],
        "enriched_organizations":[],
        "selected_leads":[],
        "classified_leads":[]
        }

async def send_data_to_backend(lead: Lead, context: dict):
    url = f"{NEST_API_BASE}/campaigns.ai/v2"
    data = FindLeadsResponse(
        lead=lead,      
        context=context 
    ).model_dump()
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data) as response:
                data = await response.json()
                logger.info(f"Sent lead {lead.id} to backend")
                return data
    except Exception as e:
        logger.error(f"Error sending data to backend: {str(e)}")

def is_completed(state:LeadSearchState):
    if len(state["verified_leads"]) >= state["target"] or state["current_page"] > 3:
        return "completed"
    else:
        logger.info(f"Found {len(state['verified_leads'])} leads, still looking for {state['target'] - len(state['verified_leads'])} leads")
        return "not_completed"

graph_builder = StateGraph(LeadSearchState)

graph_builder.add_node("initialize_state",initialize_state)
graph_builder.add_node("enrich_organization",enrich_organization)
graph_builder.add_node("process_organizations",process_organizations)
graph_builder.add_node("lead_classification",lead_classification)
graph_builder.add_node("enrich_leads",enrich_leads)
graph_builder.add_node("bounceban_verification",bounceban_verification)
graph_builder.add_node("prospeo_verification",prospeo_verification)
graph_builder.add_node("clean_state",clean_state)

graph_builder.add_edge(START,"initialize_state")
graph_builder.add_edge("initialize_state","enrich_organization")
graph_builder.add_edge("enrich_organization","process_organizations")
graph_builder.add_edge("process_organizations","lead_classification")
graph_builder.add_edge("lead_classification","enrich_leads")
graph_builder.add_edge("enrich_leads","bounceban_verification")
graph_builder.add_edge("bounceban_verification","prospeo_verification")
graph_builder.add_edge("prospeo_verification","clean_state")
graph_builder.add_conditional_edges("clean_state",is_completed,{
    "completed":END,
    "not_completed":"initialize_state"
})

graph = graph_builder.compile()

async def get_leads(request:FindLeadsRequest):
    logger.info(request.model_dump_json(indent=4))
    collection = await get_collection("lead_find_state")
    # Search for existing state using all context items
    state = await collection.find_one({"context": request.context})
    
    if state:
        logger.info(f"Found existing context, resuming from page {state['current_page']}")
        current_page = state["current_page"]
    else:
        logger.info(f"No existing context found, starting from page 1")
        current_page = 1
    
    response = await graph.ainvoke({
        "target":request.number_of_leads,
        "whitelist_domains":request.whitelist_domains,
        "blacklist_domains":request.blacklist_domains,
        "search_domains":[],
        "keywords":request.keywords,
        "personas":request.personas,
        "locations":request.locations,
        "employee_range":request.employee_range,
        "current_page":current_page,
        "verified_leads":[],
        "context":request.context
    })
    
    await collection.update_one(
        {"context": request.context},  # Filter by context
        {
            "$set": {
                "context": request.context,
                "current_page": response["current_page"]
            }
        },
        upsert=True
    )
    
    campaign_id = request.context["campaignId"]
    save_email_data_url = f"{NEST_API_BASE}/campaigns.ai/finishedProcessing?campaignId={campaign_id}"
    asyncio.sleep(10)
    async with aiohttp.ClientSession() as session:
        async with session.get(save_email_data_url) as response:
            await response.text()
    