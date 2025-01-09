import aiohttp
from src.logging import get_logger
from .dto.people_search import PeopleSearchParams
import os
import json
import random

logger = get_logger()

class OceanioAPI:
    def __init__(self):
        self.base_url = "https://example.invalid"
        self.environment = os.getenv("ENVIRONMENT")

    async def people_search(self,params:PeopleSearchParams):
        if self.environment in ["prod","stage"]:
            url = f"{self.base_url}/search/people"
            data = params.model_dump(exclude_none=True,by_alias=True)
            print(data)
            print(f"getting {data['size']} leads starting from {data['from']}")
            return await self.post(url,data)
        else:
            logger.info("Using fake data for people search")
            with open("stash.json","r",encoding="utf-8") as f:
                data = json.load(f)
                random_indexes = random.sample(range(len(data)),params.size)
                return {
                    "people": [data[i] for i in random_indexes],
                    "total": len(data),
                    "searchAfter": "".join(random.choices("REDACTED", k=16)),
                    "detail":"OK"
                }
    
    async def company_search(self,domain:str):
        if self.environment in ["prod","stage"]:
            url = f"{self.base_url}/enrich/company"
            return await self.post(url, {"company": {"domain": domain}})
        else:
            logger.info("Using fake data for company search")
            with open("company_stash.json", "r", encoding="utf-8") as f:
                companies = json.load(f)
                return random.choice(companies)

    async def post(self,url:str,data:dict):
        url = url + f"?apiToken={os.getenv('OCEANIO_API_KEY')}"
        try:
            async with aiohttp.ClientSession() as session:
                async with session.post(url, json=data) as response:
                    if response.status == 404:
                        raise Exception("Resource not found")
                    elif response.status == 422:
                        raise Exception(await response.json())
                    elif response.status == 402:
                        raise Exception("Payment required - Please check your subscription")
                    elif response.status != 200:
                        raise Exception(f"Request failed with status code {response.status}")
                    
                    oceanio_response = await response.json()
                    return oceanio_response
        except Exception as e:
            logger.error(f"Error in Oceanio API: {e}")
            logger.error(await response.text())
            raise Exception("Error in Oceanio API")
        
    async def get(self,url:str):
        try:
            async with aiohttp.ClientSession() as session:
                async with session.get(url) as response:
                    oceanio_response = await response.json()
                    return oceanio_response
        except Exception as e:
            logger.error(f"Error in Oceanio API: {e}")
            logger.error(await response.text())
            raise Exception(str(e))
