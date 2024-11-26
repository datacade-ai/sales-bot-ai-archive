import aiohttp
import os
import json
from typing import List
from api.v2.lead_databases.apollo.dto.apollo_campaign_smith import ApolloOrganizationSearchParamsCampaignSmith
from api.v2.lead_databases.apollo.dto.apollo_params import (
    ApolloPersonEnrichmentParams,
    ApolloOrganizationSearchParams,
    ApolloBulkOrganizationEnrichmentParams,
    ApolloPeopleSearchParams,
    ApolloBulkPersonEnrichmentParams
)
from api.v2.lead_databases.apollo.apollo_api import ApolloAPI
from api.v2.lead_databases.apollo.dto.recipient_company import RecipientCompany
from api.v2.lead_databases.apollo.dto.lead import Lead,EmploymentInstance
from src.logging import get_logger

logger = get_logger()

class ApolloImplementation():

    def __init__(self):
        self.apollo_api = ApolloAPI()
    
    async def find_lead_by_email(self,email:str):
        params = ApolloPersonEnrichmentParams(email=email)
        return await self.apollo_api.people_enrichment(params)
    
    async def search_organizations_campaign_smith(self,params:ApolloOrganizationSearchParamsCampaignSmith):
            try:
                ranges = []
                for range in params.employee_range:
                    ranges.append(f"{range.minimum},{range.maximum}")
                
                request_body = ApolloOrganizationSearchParams(
                    organization_num_employees_ranges=ranges,
                    organization_locations=params.locations,
                    q_organization_keyword_tags=params.keywords,
                    page=params.page,
                    page_size=10
                )
                response = await self.apollo_api.organization_search(request_body)
                org = response["organizations"]
                accounts = response["accounts"]
                response["organizations"] = org + accounts
                return response
            except Exception as e:
                logger.error(f"Request Body: {request_body}")
                logger.error(f"Response: {response}")
                logger.error(f"Error in search_organizations_campaign_smith: {e}")
                raise
    
    async def bulk_enrich_organizations(self,domains:List[str]):
        params = ApolloBulkOrganizationEnrichmentParams(domains=domains)
        return await self.apollo_api.bulk_organization_enrichment(params)
    
    async def get_organization_domains(self,params:ApolloOrganizationSearchParams):
            try:
                response = await self.apollo_api.organization_search(params)
                print(response.get("pagination",{}))
                org = response["organizations"]
                accounts = response["accounts"]
                organizations = org + accounts
                return [org["primary_domain"] for org in organizations if org.get("primary_domain")]
            except Exception as e:
                logger.error(f"Request Body: {params}")
                logger.error(f"Response: {response}")
                logger.error(f"Error in get_organization_domains: {e}")
                raise
    
    async def get_enriched_organizations(self,domains:List[str]) -> List[RecipientCompany]:
        try:
            params = ApolloBulkOrganizationEnrichmentParams(domains=domains)
            response = await self.apollo_api.bulk_organization_enrichment(params)
            companies = []
            for company in response["organizations"]:
                companies.append(
                    RecipientCompany(
                        id=company.get("id", None),
                        name=company.get("name", None),
                        domain=company.get("primary_domain", None),
                        employees=company.get("estimated_num_employees", 0),
                        website_url=company.get("website_url", None),
                        linkedin_url=company.get("linkedin_url", None),
                        twitter_url=company.get("twitter_url", None),
                        facebook_url=company.get("facebook_url", None),
                        logo_url=company.get("logo_url", None),
                        industry=company.get("industry", None),
                        keywords=company.get("keywords", []),
                        city=company.get("city", None),
                        state=company.get("state", None),
                        country=company.get("country", None),
                        postal_code=company.get("postal_code", None),
                        phone_number=company.get("phone_numbers", [{}])[0].get("sanitized_number", None)
                    )
                )
            
            return companies
        except Exception as e:
            logger.error(f"Request Body: {params}")
            logger.error(f"Response: {response}")
            logger.error(f"Error in get_enriched_organizations: {e}")
            raise
    
    async def get_people_for_organization(self,params:ApolloPeopleSearchParams) -> List[Lead]:
        try:
            response = await self.apollo_api.people_search(params)
            raw_leads = response["people"] + response["contacts"]
            leads = []
            for lead in raw_leads:
                employment_history = []
                for instance in lead.get("employment_history", []):
                    history = EmploymentInstance(
                        id=instance.get("organization_id", None),
                        organization_name=instance.get("organization_name", None),
                        start_date=instance.get("start_date", None),
                        job_title=instance.get("title", None),
                        end_date=instance.get("end_date", None)
                    )
                    employment_history.append(history)
                leads.append(
                    Lead(
                        id=lead.get("id", None),
                        first_name=lead.get("first_name", None),
                        last_name=lead.get("last_name", None),
                        email=lead.get("email", None),
                        title=lead.get("title", None),
                        photo_url=lead.get("photo_url", None),
                        linkedin_url=lead.get("linkedin_url", None),
                        twitter_url=lead.get("twitter_url", None),
                        github_url=lead.get("github_url", None),
                        facebook_url=lead.get("facebook_url", None),
                        headline=lead.get("headline", None),
                        state=lead.get("state", None),
                        city=lead.get("city", None),
                        country=lead.get("country", None),
                        lead_employment_history=employment_history
                    )
                )
            return leads
        except Exception as e:
            logger.error(f"Request Body: {params}")
            logger.error(f"Response: {response}")
            logger.error(f"Error in get_people_for_organization: {e}")
            raise

    async def enrich_people(self,leads:List[Lead]) -> List[Lead]:
        lead_chunks = [leads[i:i + 10] for i in range(0, len(leads), 10)]
        enriched_leads = []
        
        for chunk in lead_chunks:
            params = [ApolloBulkPersonEnrichmentParams(id=lead.id).model_dump() for lead in chunk]
            response = await self.apollo_api.bulk_people_enrichment(params)
            matches = [x for x in response["matches"] if x]
            
            if len(matches) == 0:
                continue

            for lead in matches:
                employment_history = []
                for instance in lead.get("employment_history", []):
                    history = EmploymentInstance(
                        id=instance.get("organization_id", None),
                        organization_name=instance.get("organization_name", None),
                        start_date=instance.get("start_date", None),
                        job_title=instance.get("title", None),
                        end_date=instance.get("end_date", None)
                    )
                    employment_history.append(history)

                lead_obj:Lead = next(filter(lambda x:x.id == lead.get("id"),leads),None)
                if not lead_obj:
                    continue
                
                lead_obj = lead_obj.model_copy(deep=True)
                lead_obj.email = lead.get("email", None)
                lead_obj.linkedin_url = lead.get("linkedin_url", None)
                lead_obj.twitter_url = lead.get("twitter_url", None)
                lead_obj.github_url = lead.get("github_url", None)
                lead_obj.facebook_url = lead.get("facebook_url", None)
                lead_obj.lead_employment_history = employment_history
                enriched_leads.append(lead_obj)

        return enriched_leads