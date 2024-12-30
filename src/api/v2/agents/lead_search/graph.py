from typing import TypedDict,List
from api.v2.agents.lead_search.models.leads import LeadData
from api.v2.agents.lead_search.utils.verify_email import email_verifier
from api.v2.request_response.find_leads import FindLeadsRequest,EmployeeRange,Persona,FindLeadsResponse
from langgraph.graph import StateGraph,START,END
from api.v2.lead_databases.apollo.apollo import ApolloImplementation
from api.v2.lead_databases.apollo.dto.apollo_params import ApolloOrganizationSearchParams,ApolloPeopleSearchParams
from api.v2.lead_databases.apollo.dto.recipient_company import RecipientCompany
from api.v2.lead_databases.apollo.dto.lead import Lead
from langchain_openai import ChatOpenAI
from pydantic import BaseModel,Field
from langchain_core.messages import HumanMessage
from api.v2.agents.lead_search.utils.find_email import email_finder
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
    enriched_leads:List[Lead]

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
    start_page:int
    target:int
    context:dict

apollo = ApolloImplementation()

async def initialize_state(state:LeadSearchState):
    logger.info("Initializing state")
    whitelist = state["whitelist_domains"]
    target = math.ceil((state["target"]-len(state["verified_leads"]))/len(state["personas"]))

    blacklist = state["blacklist_domains"]

    if len(whitelist) >= target:
        state["search_domains"] = whitelist[:target]
    elif len(whitelist) < target:
        number_of_leads = 10
        search_params = ApolloOrganizationSearchParams(
            q_organization_keyword_tags=state["keywords"],
            organization_num_employees_ranges=[f"{range.minimum},{range.maximum}" for range in state["employee_range"]],
            organization_locations=state["locations"],
            per_page=number_of_leads,
            page=state["current_page"]
        )
        organizations = await apollo.get_organization_domains(search_params)
        filtered_organizations = [organization for organization in organizations if organization not in blacklist]
        state["search_domains"] = filtered_organizations + whitelist
    logger.info(f"Searched {len(state['search_domains'])} domains")
    
    blacklist.extend(state["search_domains"])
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
                contact_email_status=["verified"],
                per_page=100
            )
        elif organization.employees > 3000:
            params = ApolloPeopleSearchParams(
                organization_ids=[organization.id],
                person_seniorities=seniorities,
                person_titles=job_titles,
                contact_email_status=["verified"],
                per_page=100
            )
        else:
            params = ApolloPeopleSearchParams(
                organization_ids=[organization.id],
                per_page=100,
                contact_email_status=["verified"],
            )
        logger.info(f"Searching for people in {organization.name}")
        people = await apollo.get_people_for_organization(params)
        logger.info(f"Found {len(people)} people in {organization.name}")
        for person in people:
            person.recipient_company = organization
            # logger.info(f"Checking if {person.id} is already in the database")
            # lead = await LeadData.find_one({
            #     "lead.id":person.id,
            #     "context.organizationId":state["context"]["organizationId"]
            #     })
            # if not lead:
            #     logger.info(f"Adding {person.id} to selected leads")
            #     selected_leads.append(person)
            # else:
            #     logger.info(f"Lead {person.id} already exists in the database")
            selected_leads.append(person)

    state["selected_leads"] = selected_leads
    logger.info(f"Selected {len(selected_leads)} leads")
    return {"selected_leads":selected_leads}

class ClassifyingObject(BaseModel):
    rank:int = Field(description="The rank of the lead based on how similar they are to the persona, a number between 1 and 5 inclusive. 1 being the most similar.")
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
        logger.info(f"Processing {len(leads)} leads for organization {organization.name}")
        
        if not leads:
            logger.warning(f"No leads found for organization {organization.id}")
            continue
            
        employee_prompt = ""
        for lead in leads:
            lead_info = f"Employee ID: {lead.id} \nTitle: {lead.title}\n\n"
            employee_prompt += f"{lead_info}\n"
        
        persona_prompt = ""
        for persona in state["personas"]:
            persona_prompt += f"Persona ID: {persona.id}\nPersona Job Titles: {persona.job_titles}\nPersona Seniorities: {persona.seniority}\n\n"

        human_message = HumanMessage(content=system_prompt.format(personas=persona_prompt,employees=employee_prompt))

        try:
            response:ClassifyingResponse = await agent.ainvoke([human_message])
            logger.info(f"Classified {len(response.objects)} leads for organization {organization.name}")
            
            # Add debug logging for each classification
            for obj in response.objects:
                lead = next(filter(lambda x:x.id == obj.lead_id,state["selected_leads"]), None)
                if lead:
                    classified_lead = lead.model_copy(deep=True) 
                    classified_lead.persona_id = obj.persona_id
                    classified_lead.rank = obj.rank
                    classified_leads.append(classified_lead)
                else:
                    logger.error(f"Lead {obj.lead_id} not found")
        except Exception as e:
            logger.error(f"Error classifying leads for organization {organization.id}: {str(e)}")
            continue

    # Add final debug logging
    logger.info(f"Classified {len(classified_leads)} leads")
    
    state["classified_leads"] = classified_leads
    return {"classified_leads":classified_leads}

async def enrich_leads(state:LeadSearchState):
    logger.info("Enriching leads")
    
    enriched_leads = await apollo.enrich_people(state["classified_leads"])
    logger.info(f"Enriched {len(enriched_leads)} leads")
    state["enriched_leads"] = enriched_leads
    return {"enriched_leads":enriched_leads}

async def verification(state:LeadSearchState):
    logger.info("Verifying lead emails")
    organization_keys = list(set([lead.recipient_company.id.strip() for lead in state["enriched_leads"]]))
    verified_leads = state["verified_leads"]

    for organization_key in organization_keys:
        organization = next(filter(lambda x:x.recipient_company.id.strip() == organization_key.strip(),state["enriched_leads"]), None)
        if not organization:
            continue
            
        for persona in state["personas"]:
            if len(verified_leads) >= state["target"]:
                break

            leads = list(filter(
                lambda x: (
                    x.recipient_company.id.strip() == organization_key.strip() and 
                    str(x.persona_id).strip() == str(persona.id).strip()
                ), 
                state["enriched_leads"]
            ))
            sorted_leads:List[Lead] = sorted(leads, key=lambda x: x.rank)
            for lead in sorted_leads:
                if lead.email is not None:
                    
                    result = await email_verifier(lead.email)
                    if result.status == "VALID":
                        verified_lead = lead.model_copy(deep=True)
                        verified_lead.is_verified = True
                        verified_lead.email = result.email
                        verified_lead.mx_records = result.info.get("mx_records",[])
                        verified_lead.smtp_provider = result.info.get("smtp_provider",None)
                        verified_leads.append(verified_lead)
                        await send_data_to_backend(verified_lead, state["context"])
                        break

                    logger.info(f"Could not verify lead email {lead.email}, finding by name and domain")
                    result = await email_finder(lead.first_name, lead.last_name, lead.recipient_company.domain)
                    if result.status == "VALID":
                        verified_lead = lead.model_copy(deep=True)
                        verified_lead.is_verified = True
                        verified_lead.email = result.email
                        verified_lead.mx_records = result.info["mx_records"]
                        verified_lead.smtp_provider = result.info["smtp_provider"]
                        verified_leads.append(verified_lead)
                        logger.info(f"Verified lead {lead.id} with email {lead.email}")
                        await send_data_to_backend(verified_lead, state["context"])
                        break
                else:
                    logger.info(f"No email found for {lead.first_name} {lead.last_name} {lead.recipient_company.domain}")
                    logger.info(f"finding by, {lead.first_name} {lead.last_name} {lead.recipient_company.domain}")

                    result = await email_finder(lead.first_name, lead.last_name, lead.recipient_company.domain)
                    if result.status == "VALID":
                        verified_lead = lead.model_copy(deep=True)
                        verified_lead.is_verified = True
                        verified_lead.email = result.email
                        verified_lead.mx_records = result.info["mx_records"]
                        verified_lead.smtp_provider = result.info["smtp_provider"]
                        verified_leads.append(verified_lead)
                        await send_data_to_backend(verified_lead, state["context"])
                        break

    return {"verified_leads":verified_leads}

def clean_state(state:LeadSearchState):
    return {
        "verified_leads":state["verified_leads"], 
        "current_page":state["current_page"]+1,
        "search_domains":[],
        "enriched_organizations":[],
        "selected_leads":[],
        "classified_leads":[],
        "enriched_leads":[]
        }

async def send_data_to_backend(lead: Lead, context: dict):
    logger.info(f"Sending lead {lead.id} to backend")
    url = f"{NEST_API_BASE}/campaigns.ai/v2"
    logger.info("before object")
    object = FindLeadsResponse(
        lead=lead,      
        context=context 
    )
    logger.info("after object")
    logger.info("before model dump")
    data = object.model_dump(mode="json")
    logger.info("after model dump")
    # lead_dict = object.lead.model_dump()

    # await LeadData.find_one({"lead.id": lead.id}).upsert(
    #     {"$set": {
    #         "lead": lead_dict,  
    #         "context": context
    #     }},
    #     on_insert=LeadData(lead=lead_dict,context=context)
    # )
    logger.info("before try catch")
    
    try:
        logger.info("inside aiohttp catch try")
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data) as response:
                data = await response.json()
                logger.info(f"Sent lead {lead.id} to backend")
                return data
    except Exception as e:
        logger.error(f"Error sending data to backend: {str(e)}")

def is_completed(state:LeadSearchState):
    if len(state["verified_leads"]) >= state["target"] or state["current_page"] > state["start_page"] + 3:
        return "completed"
    else:
        logger.info(f"Found {len(state['verified_leads'])} leads, still looking for {state['target'] - len(state['verified_leads'])} leads")
        return "not_completed"

def get_graph():

    graph_builder = StateGraph(LeadSearchState)

    graph_builder.add_node("initialize_state",initialize_state)
    graph_builder.add_node("enrich_organization",enrich_organization)
    graph_builder.add_node("process_organizations",process_organizations)
    graph_builder.add_node("lead_classification",lead_classification)
    graph_builder.add_node("verification",verification)
    graph_builder.add_node("clean_state",clean_state)
    graph_builder.add_node("enrich_leads",enrich_leads)
    

    graph_builder.add_edge(START,"initialize_state")
    graph_builder.add_edge("initialize_state","enrich_organization")
    graph_builder.add_edge("enrich_organization","process_organizations")
    graph_builder.add_edge("process_organizations","lead_classification")
    graph_builder.add_edge("lead_classification","enrich_leads")
    graph_builder.add_edge("enrich_leads","verification")
    graph_builder.add_edge("verification","clean_state")
    graph_builder.add_conditional_edges("clean_state",is_completed,{
        "completed":END,
        "not_completed":"initialize_state"
    })

    graph = graph_builder.compile()
    return graph

async def get_leads(request:FindLeadsRequest):
    collection = await get_collection("lead_find_state")
    # Search for existing state using all context items
    context_data = {
        "campaignId":request.context.get("parentCampaignId"),
        "organizationId":request.context.get("organizationId")
    }
    state = await collection.find_one({"context": context_data})
    
    if state:
        logger.info(f"Found existing context, resuming from page {state['current_page']}")
        current_page = state["current_page"]
    else:
        logger.info("No existing context found, starting from page 1")
        current_page = 1
    
    graph = get_graph()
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
        "start_page":current_page,
        "verified_leads":[],
        "context":request.context,
        "enriched_leads":[]
    })
    
    await collection.update_one(
        {"context": context_data},  # Filter by context
        {
            "$set": {
                "context": context_data,
                "current_page": response["current_page"]
            }
        },
        upsert=True
    )
    
    
    return response["verified_leads"]
