import aiohttp
import os
import json
from typing import List
from api.v2.request_response.apollo import ApolloOrganizationSearchParams, ApolloOrganizationSearchRequestBody

class ApolloAPI():

    def __init__(self):
        self.api_key = os.environ["APOLLO_API_KEY"]
        self.headers = {
            "Content-Type": "application/json",
            "Cache-Control": "no-cache",
            "X-Api-Key": self.api_key
        }
    
    async def find_lead_by_email(self,email:str):
        url = "https://example.invalid"
        data = {
            "email":email
        }
        return await self.post(url,data)
    
    async def search_organizations(self,params:ApolloOrganizationSearchParams):
        url = "https://example.invalid"
        ranges = []
        for range in params.employee_range:
            ranges.append(f"{range.minimum},{range.maximum}")
        
        request_body = ApolloOrganizationSearchRequestBody(
            organization_num_employees_ranges=ranges,
            organization_locations=params.locations,
            q_organization_keyword_tags=params.keywords,
            page=params.page,
            page_size=10
        )
        response = await self.post(url,request_body.model_dump())
        org = response["organizations"]
        accounts = response["accounts"]
        response["organizations"] = org + accounts
        return response
    
    async def bulk_enrich_organizations(self,domains:List[str]):
        url = "https://example.invalid"
        data = {
            "domains":domains
        }
        return await self.post(url,data)

    async def post(self,url:str,data:dict):
        async with aiohttp.ClientSession() as session:
            async with session.post(url,headers=self.headers,json=data) as response:
                return await response.json()

