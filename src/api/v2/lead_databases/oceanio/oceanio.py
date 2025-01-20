from .oceanio_api import OceanioAPI
from .dto.people_search import PeopleFilters,CompaniesFilters,PeopleSearchParams,PeopleSearchResponse
from motor.motor_asyncio import AsyncIOMotorCollection
from src.api.v2.lead_databases.apollo.dto.lead import Lead,EmploymentInstance,RecipientCompany
from src.database import get_collection
from typing import List
from src.logging import get_logger
import random
import string

logger = get_logger()
ocean = OceanioAPI()

async def people_search(
        people_filters:PeopleFilters,
        companies_filters:CompaniesFilters,
        context:dict=None,
        size:int=10,
    ) -> PeopleSearchResponse:
    
    if context:    
        collection = await get_collection("lead_find_state")
        state = await collection.find_one({"context":context})

        if state:
            total_extracted = state["total_extracted"]
        else:
            total_extracted = 1
    else:
        total_extracted = 1

    print(f"total_extracted: {total_extracted}")

    people_search_params = PeopleSearchParams(
        peopleFilters=people_filters,
        companiesFilters=companies_filters,
        onePersonPerDomain=True,
        size=size,
        from_=total_extracted
    )
    
    results_raw = await ocean.people_search(people_search_params)
    leads = ocean_response_to_leads(results_raw["people"])
    
    total_extracted = total_extracted + len(leads)
    
    results = PeopleSearchResponse(
        leads=leads,
        context={} if not context else context,
        totalAvailable=results_raw["total"],
        totalExtracted=total_extracted
    )

    if context:
        await upsert_state(context,total_extracted,results_raw["total"],collection)
    
    return results

async def upsert_state(context:dict,total_extracted:int,total_available:int,collection:AsyncIOMotorCollection):
    await collection.update_one(
        {"context":context},
        {
            "$set":{
                "total_extracted":total_extracted,
                "total_available":total_available
            }
        },
        upsert=True
    )

def ocean_response_to_leads(leads:List[dict]) -> List[Lead]:
    result:List[Lead] = []
    
    for lead in leads:
        # Create employment instance for current job
        current_employment = EmploymentInstance(
            organization_name=lead.get("domain"),
            job_title=lead.get("jobTitle")
        )
        
        recipient_company = RecipientCompany(
            name=lead.get("domain"),
            domain=lead.get("domain")
        )
        
        # Create Lead object
        lead_obj = Lead(
            id=lead.get("id"),
            first_name=lead.get("firstName"),
            last_name=lead.get("lastName"),
            linkedin_url=lead.get("linkedinUrl"),
            title=lead.get("jobTitle"),
            photo_url=lead.get("photo"),
            country=lead.get("country"),
            city=lead.get("location", "").split(",")[0].strip() if lead.get("location") else None,
            headline=lead.get("summary"),
            lead_employment_history=[current_employment],
            recipient_company=recipient_company
        )
        
        result.append(lead_obj)
    
    return result

async def company_search(domain:str) -> RecipientCompany:
    response = await ocean.company_search(domain)
    company = ocean_response_to_company(response)
    return company

def ocean_response_to_company(response: dict) -> RecipientCompany:
    # Get social media URLs
    medias = response.get("medias", {})
    linkedin_url = medias.get("linkedin", {}).get("url")
    twitter_url = medias.get("twitter", {}).get("url")
    facebook_url = medias.get("facebook", {}).get("url")
    
    # Get primary location data
    primary_location = next((loc for loc in response.get("locations", []) if loc.get("primary")), {})
    
    return RecipientCompany(
        id=''.join(random.choices(string.ascii_letters + string.digits, k=10)),
        name=response.get("name"),
        domain=response.get("domain"),
        website_url=response.get("rootUrl"),
        linkedin_url=linkedin_url,
        twitter_url=twitter_url,
        facebook_url=facebook_url,
        logo_url=response.get("logo"),
        industry=response.get("industries", [None])[0],  # Get first industry if available
        keywords=response.get("keywords"),
        employees=response.get("employeeCountLinkedin") or response.get("employeeCountOcean"),
        city=primary_location.get("locality"),
        state=primary_location.get("state"),
        country=primary_location.get("country"),
        postal_code=primary_location.get("postalCode"),
        phone_number=next((phone["number"] for phone in response.get("phones", []) if phone.get("primary")), None),
        description=response.get("description")
    )
