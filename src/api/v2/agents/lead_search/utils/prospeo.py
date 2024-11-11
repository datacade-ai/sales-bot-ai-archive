import os
import aiohttp
from database import get_collection
from pydantic import BaseModel
from typing import Optional,List
import asyncio

PROSPEO_API_KEY = os.getenv("PROSPEO_API_KEY")

class EmailVerificationInput(BaseModel):
    id:str
    domain:str
    first_name:Optional[str] = None
    last_name:Optional[str] = None
    full_name:Optional[str] = None

class EmailVerificationOutput(BaseModel):
    id:str
    email:Optional[str] = None
    status:str

async def prospeo_finder(params:EmailVerificationInput) -> EmailVerificationOutput:
    url = "https://example.invalid"
    required_headers = {
    'Content-Type': 'application/json',
    'X-KEY': PROSPEO_API_KEY
    }
    data ={}
    data["company"] = params.domain
    if params.first_name and params.last_name:
        data["first_name"] = params.first_name
        data["last_name"] = params.last_name
    if params.full_name:
        data["full_name"] = params.full_name

    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=data, headers=required_headers) as response:
            results = await response.json()

    if results['error'] == False:
        results = results["response"]
        col = await get_collection("prospeo")
        await col.insert_one(results)
        return EmailVerificationOutput(
            id=params.id,
            email=results["email"],
            status=results["email_status"]
            )
    else:
        return EmailVerificationOutput(
            id=params.id,
            email=None,
            status=results["message"]
            )

async def prospeo_bulk_verification(params:List[EmailVerificationInput]) -> List[EmailVerificationOutput]:
    jobs = []
    for param in params:
        jobs.append(prospeo_finder(param))
    return await asyncio.gather(*jobs)
