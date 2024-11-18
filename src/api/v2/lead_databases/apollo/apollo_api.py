import os
from typing import List
from .dto.apollo_params import (
    ApolloOrganizationSearchParams, 
    ApolloOrganizationEnrichmentParams,
    ApolloPeopleSearchParams,
    ApolloPersonEnrichmentParams,
    ApolloBulkPersonEnrichmentParams,
    ApolloBulkOrganizationEnrichmentParams
)
import aiohttp
from src.logging import get_logger

logger = get_logger()

class ApolloAPI():
    def __init__(self):
        self.api_key = os.environ["APOLLO_API_KEY"]
        self.headers = {
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
            "X-Api-Key": self.api_key
        }

    async def organization_search(self,params:ApolloOrganizationSearchParams):
        url = "https://example.invalid"
        response = await self.post(url,params.model_dump())
        return response

    async def organization_enrichment(self,params:ApolloOrganizationEnrichmentParams):
        url = "https://example.invalid"
        response = await self.post(url,params.model_dump())
        return response
    
    async def bulk_organization_enrichment(self,params:ApolloBulkOrganizationEnrichmentParams):
        url = "https://example.invalid"
        response = await self.post(url,params.model_dump())
        return response
    
    async def people_search(self,params:ApolloPeopleSearchParams):
        url = "https://example.invalid"
        response = await self.post(url,params.model_dump())
        t = response["people"] + response["contacts"]
        return response
    
    async def people_enrichment(self,params:ApolloPersonEnrichmentParams):
        url = "https://example.invalid"
        response = await self.post(url,params.model_dump())
        return response
    
    async def bulk_people_enrichment(self,params:List[ApolloBulkPersonEnrichmentParams]):
        url = "https://example.invalid"
        response = await self.post(url,{"details":params})
        return response
    
    async def post(self,url:str,data:dict):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, headers=self.headers, json=data) as response:
                    apollo_response = await response.json()
                    return apollo_response
        except Exception as e:
            logger.error(f"Error in Apollo API: {e}")
            logger.error(await response.text())
            raise Exception(str(e))