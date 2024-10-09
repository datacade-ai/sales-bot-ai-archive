import aiohttp
import asyncio
import json

#need to convert to async (using aiohttp?]
class ApolloAPI():

    def __init__(self, api_key):
        self.api_key = api_key 

    async def organization_search(self,
                        organization_num_employees_ranges=None, 
                        q_organization_keyword_tags=None,
                        organization_locations=None,
                        page=1,
                        per_page=100):
        
        headers = {"X-Api-Key": self.api_key,"Content-Type" : "application/json","Cache-Control" : "no-cache"}
        organization_search_url = 'https://example.invalid'
        data = {}

        if organization_num_employees_ranges:
            data["organization_num_employees_ranges"] = []
            s = str(organization_num_employees_ranges.minimum) + ',' + str(organization_num_employees_ranges.maximum)
            data["organization_num_employees_ranges"].append(s)


        if organization_locations:
            data["organization_locations"] = organization_locations

        if q_organization_keyword_tags:
            data["q_organization_keyword_tags"] = q_organization_keyword_tags

        data["page"] = page
        data["per_page"] = per_page

        json_object = json.dumps(data) 

        async with aiohttp.ClientSession() as session:
            async with session.post(organization_search_url,data=json_object,headers=headers) as response:
                response = await response.json()

        return(response)
    


    async def bulk_organization_enrichment(self,
                                    domains):

        headers = {"X-Api-Key": self.api_key,"Content-Type" : "application/json","Cache-Control" : "no-cache"}
        bulk_organization_enrichment_url = 'https://example.invalid'
        data = {}
        data["domains"] = domains

        json_object = json.dumps(data)

        async with aiohttp.ClientSession() as session:
            async with session.post(bulk_organization_enrichment_url,data=json_object,headers=headers) as response:
                response = await response.json()

        return(response)
    
    
    async def get_employees(self,
                    organization_ids,
                    person_titles=None,
                    person_seniorities=None,
                    page=1,
                    per_page=100):
        
        headers = {"X-Api-Key": self.api_key,"Content-Type" : "application/json","Cache-Control" : "no-cache"}
        people_search = 'https://example.invalid'
        data = {}
        if person_titles:
            data["person_titles"] = person_titles
        if person_seniorities:
            data["person_seniorities"] = person_seniorities
        data["organization_ids"] = organization_ids
        data["page"] = page
        data["per_page"] = per_page

        json_object = json.dumps(data)

        async with aiohttp.ClientSession() as session:
            async with session.post(people_search,data=json_object,headers=headers) as response:
                response = await response.json()

        return(response)
    

    async def bulk_people_enrichment(self,
                               ids=None,emails=None):
        headers = {"X-Api-Key": self.api_key,"Content-Type" : "application/json","Cache-Control" : "no-cache"}
        bulk_people_enrichment_url = 'https://example.invalid'
        data = {}
        details = []
        if ids:
            for i in ids:
                details.append({"id":str(i)})

        if emails:
            for i in emails:
                details.append({"email":i})
        
        #data["reveal_personal_emails"] = "true"
        data["details"]=details
        

        json_object = json.dumps(data) 

        async with aiohttp.ClientSession() as session:
            async with session.post(bulk_people_enrichment_url,data=json_object,headers=headers) as response:
                response = await response.json()

        return(response)