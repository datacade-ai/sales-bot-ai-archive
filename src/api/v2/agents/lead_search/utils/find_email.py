import aiohttp
from pydantic import BaseModel
from typing import Optional,Literal
from src.logging import get_logger
from variables import PROSPEO_API_KEY, FINDYEMAIL_API_KEY,BOUNCE_BAN_API_KEY
import asyncio
import time

logger = get_logger()

class FindEmailInput(BaseModel):
    domain:str
    first_name:Optional[str] = None
    last_name:Optional[str] = None

class FindEmailOutput(BaseModel):
    email:Optional[str] = None
    status:Optional[Literal["VALID","CATCH_ALL","INVALID"]]
    info:Optional[dict] = None

async def prospeo_finder(first_name:str,last_name:str,domain:str) -> FindEmailOutput:
    url = "https://example.invalid"
    required_headers = {
    'Content-Type': 'application/json',
    'X-KEY': PROSPEO_API_KEY
    }
    data ={}
    data["company"] = domain
    data["first_name"] = first_name
    data["last_name"] = last_name

    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=data, headers=required_headers) as response:
            results = await response.json()

    if results['error'] == False:
        results = results["response"]
        
        return FindEmailOutput(
            email=results["email"],
            status=results["email_status"]
            )
    else:
        return FindEmailOutput(
            email=None,
            status="INVALID"
            )

async def findyemail_finder(first_name:str,last_name:str,domain:str) -> FindEmailOutput:
    url = "https://example.invalid"

    if not first_name or not last_name:
        return FindEmailOutput(
            email=None,
            status="INVALID"
        )
    else:
        first_name = first_name if first_name else ""
        last_name = last_name if last_name else ""

    data = {
        "domain":domain,
        "name": first_name + " " + last_name
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {FINDYEMAIL_API_KEY}"
    }
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=data, headers=headers) as response:
            try:
                results = await response.json()
                if bool(results["contact"]["email"]):
                    return FindEmailOutput(
                        email=results["contact"]["email"],
                        status="VALID"
                    )
                else:
                    return FindEmailOutput(
                        email=None,
                        status="INVALID"
                    )
            except Exception as e:
                logger.error(f"Error in findymail: {await response.text()}")
                return FindEmailOutput(
                    email=None,
                    status="INVALID"
                )

async def bounce_ban_verification(email:str):
    url = f"https://example.invalid{email}"

    required_headers = {
        'Content-Type': 'application/json',
        'Authorization': BOUNCE_BAN_API_KEY
    }

    async with aiohttp.ClientSession() as session:
        async with session.get(url, headers=required_headers) as response:
            results = await response.json()
        
        url = f"https://example.invalid{results['id']}"
        # print(results)
        try:
            while results['status'] == 'verifying' or results['status'] == 'queue':
                if results['status'] == 'verifying':
                    current_time = int(time.time())
                    wait_seconds = max(0, results['try_again_at'] - current_time)
                    await asyncio.sleep(wait_seconds)
                    
                    async with session.get(url, headers=required_headers) as response:
                        results = await response.json()
                else:
                    await asyncio.sleep(10)
                    async with session.get(url, headers=required_headers) as response:
                        results = await response.json()
            if results["score"] >= 95:
                return FindEmailOutput(
                    email=results["email"],
                    status="VALID",
                    info={
                        "score":results["score"],
                        "smtp_provider":results["smtp_provider"],
                        "mx_records":results["mx_records"]
                    }
                )
            else:
                return FindEmailOutput(
                    email=results["email"],
                    status="INVALID",
                    info={
                        "score":results["score"],
                        "smtp_provider":results["smtp_provider"],
                        "mx_records":results["mx_records"]
                    }
                )
        except Exception as e:
            logger.error(f"Error verifying the lead using bounceban: {e}")
            logger.error(results)
            return FindEmailOutput(
                email=None,
                status="INVALID"
            )

async def email_finder(first_name: str, last_name: str, domain: str) -> FindEmailOutput:
    # Try Findymail first (priority service)
    findyemail_result = await findyemail_finder(first_name, last_name, domain)
    
    if findyemail_result.status == "VALID":
        logger.info(f"Verifying Findymail email {findyemail_result.email} using bounceban")
        bounce_result = await bounce_ban_verification(findyemail_result.email)
        
        # If Bounceban validates Findymail's result
        if bounce_result.status == "VALID":
            save_email(first_name, last_name, domain, bounce_result.status,True,False,True)
            return bounce_result
        
        # If Bounceban invalidates Findymail's result, try Prospeo
        prospeo_result = await prospeo_finder(first_name, last_name, domain)

        if prospeo_result.status in ["VALID", "CATCH_ALL"]:
            logger.info(f"Verifying Prospeo email {prospeo_result.email} using bounceban")
            bounce_result = await bounce_ban_verification(prospeo_result.email)
            save_email(first_name, last_name, domain, bounce_result.status, True,True,False,bounce_result.status == "VALID")
            return bounce_result
        
        save_email(first_name, last_name, domain, prospeo_result.status,True,True)
        return FindEmailOutput(email=None, status=prospeo_result.status)

    # If Findymail failed initially, try Prospeo
    prospeo_result = await prospeo_finder(first_name, last_name, domain)
    
    if prospeo_result.status in ["VALID", "CATCH_ALL"]:
        logger.info(f"Verifying Prospeo email {prospeo_result.email} using bounceban")
        bounce_result = await bounce_ban_verification(prospeo_result.email)
        save_email(first_name, last_name, domain, bounce_result.status,False,True,False,False,bounce_result.status == "VALID")
        return bounce_result

    # If both services failed
    save_email(first_name, last_name, domain, "INVALID")
    return FindEmailOutput(email=None, status="INVALID")

def save_email(first_name=None,last_name=None,domain=None,status=None,findymail=False,prospeo=False,bounceban_first=False,bounceban_second=False,bounceban_third=False):
    # import os
    
    # filename = "email_verification_log.csv"
    # file_exists = os.path.exists(filename)
    
    # with open(filename, 'a') as f:
    #     if not file_exists:
    #         # Write header if new file
    #         f.write('first_name,last_name,domain,status,findymail,prospeo,bounceban_first,bounceban_second,bounceban_third\n')
        
    #     # Convert values to strings and handle None values
    #     row = f"{first_name if first_name else 'None'},{last_name if last_name else 'None'},{domain if domain else 'None'},{status if status else 'None'},{findymail},{prospeo},{bounceban_first},{bounceban_second},{bounceban_third}\n"
    #     f.write(row)
    pass