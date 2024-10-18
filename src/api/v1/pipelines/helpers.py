
import os
import logging
from motor.motor_asyncio import AsyncIOMotorClient
import requests
from db_models.email_document import EmailDocument
from database import get_collection
from api.v1.apollo import ApolloAPI
# from api.v1.zerobouncesdk import ZeroBounce, ZBException
import asyncio
from variables import MONGO_PASSWORD,MONGO_USERNAME,APOLLO_API_KEY,PROSPEO_API_KEY,BOUNCE_BAN_API_KEY
import aiohttp
logger = logging.getLogger(__name__)

def create_db_connection():
    uri = f"https://example.invalid{MONGO_USERNAME}:{MONGO_PASSWORD}@example.invalid/"
    client = AsyncIOMotorClient(uri)
    db  = client.get_database("sales_bot")
    print("MongoDB connected in bg process")
    return db

def create_apollo():
    return ApolloAPI(api_key=APOLLO_API_KEY)

# async def zerobounce_validation(email):
#     ZERO_BOUNCE_API_KEY = os.environ.get('ZERO_BOUNCE_API_KEY')
#     zero_bounce = ZeroBounce(ZERO_BOUNCE_API_KEY)
#     print("enter zero bounce")
#     try:
#         col = get_collection("zerobounce")
#         response = zero_bounce.validate(email)
#         print(response)
#         response_dict = response.__dict__
#         if response.status and response.sub_status:
#             response_dict["status"] = response.status.value
#             response_dict["sub_status"] = response.sub_status.value
#             await col.insert_one(response_dict)
#             return response.status
#         else:
#             return None
#     except ZBException as e:
#         print("ZeroBounce validate error: " + str(e))

async def bounce_ban_verification(email, domain=None):
    try:
        logger.info("enter bounce ban")
        url = f"https://example.invalid{email}"

        required_headers = {
            'Content-Type': 'application/json',
            'Authorization': BOUNCE_BAN_API_KEY
        }

        async with aiohttp.ClientSession() as session:
            async with session.get(url, headers=required_headers) as response:
                results = await response.json()
        url = f"https://example.invalid{results['id']}"
        while results['status'] == 'verifying' or results['status'] == 'queue':
            logger.info(f"results: {results}")
            if results['status'] == 'verifying':
                logger.info("Sleeping for ", results['try_again_at'])
                await asyncio.sleep(results['try_again_at'])
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=required_headers) as response:
                        results = await response.json()
            else:
                logger.info("Sleeping for 10 seconds")
                await asyncio.sleep(10)
                async with aiohttp.ClientSession() as session:
                    async with session.get(url, headers=required_headers) as response:
                        results = await response.json()

        logger.info(f"results: {results}")
        col = await get_collection("bounceban")
        await col.insert_one(results)
        return results['score'],results['result']
    except Exception as e:
        logger.error(f"Exception in bounce_ban_verification: {e}")
        return None, None

async def prospeo_finder(domain,first_name=None,last_name=None,full_name=None):
    print("enter prospeo")
    url = "https://example.invalid"
    required_headers = {
    'Content-Type': 'application/json',
    'X-KEY': PROSPEO_API_KEY
    }
    data ={}
    data["company"] = domain
    if first_name and last_name:
        data["first_name"] = first_name
        data["last_name"] = last_name
    if full_name:
        data["full_name"] = full_name

    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=data, headers=required_headers) as response:
            results = await response.json()

    if results['error'] == False:
        results = results["response"]
        col = await get_collection("prospeo")
        await col.insert_one(results)
        return results["email_status"],results["email"]
    else:
        return results["message"],None





def extract_enriched_people_information(match):
    info = {}
    if match == None:
        return
    
    if "first_name" in match and match["first_name"]:
        info["recipient_employee_first_name"] = match["first_name"]
    else:
        info["recipient_employee_first_name"] = None

    if "last_name" in match and match["last_name"]:
        info["recipient_employee_last_name"] = match["last_name"]
    else:
        info["recipient_employee_last_name"] = None

    info["recipient_employee_name"] = match["name"]
    info["recipient_employee_title"]= match["title"]
    info["recipient_employee_email"]= match["email"]
    info["recipient_organization"]= match["organization"]["name"]


    for key, value in info.items():
        print(f"{key}: {value}")

    return info


    
async def primary_domain_exlude_check(primary_domain, org_id):
    e = await EmailDocument.find_one(EmailDocument.org_id.__eq__(org_id), EmailDocument.primary_domain.__eq__(primary_domain))
    if e:
        return False
    else:
        return True 
    
async def check_and_mark_is_used_whitelist(wl,primary_domain):
    for i in wl:
        if i.primary_domain == primary_domain:
            i.isUsed = True
            await i.save()