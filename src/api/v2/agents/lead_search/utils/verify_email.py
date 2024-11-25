from variables import PROSPEO_API_KEY, FINDYEMAIL_API_KEY,BOUNCE_BAN_API_KEY
import aiohttp
from pydantic import BaseModel
from typing import Optional
import asyncio
import time
from src.logging import get_logger

logger = get_logger()

class EmailVerificationOutput(BaseModel):
    email:Optional[str] = None
    status:Optional[str] = None
    info:Optional[dict] = None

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
                return EmailVerificationOutput(
                    email=results["email"],
                    status="VALID",
                    info={
                        "score":results["score"],
                        "smtp_provider":results["smtp_provider"],
                        "mx_records":results["mx_records"]
                    }
                )
            else:
                return EmailVerificationOutput(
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
            return EmailVerificationOutput(
                email=None,
                status="INVALID"
            )

async def prospeo_verification(email:str):
    url = "https://example.invalid"
    api_key = PROSPEO_API_KEY
    
    required_headers = {
        'Content-Type': 'application/json',
        'X-KEY': api_key
    }
    
    data = {
        'email': email
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=data, headers=required_headers) as response:
            results = await response.json()
    
    if results["error"]:
        return EmailVerificationOutput(
            email=None,
            status="INVALID"
        )
    else:
        response = results["response"]
        return EmailVerificationOutput(
            email=response["email"],
            status=response["email_status"],
            info={
                "smtp_provider":response["smtp_provider"],
                "mx_records":[x[0] for x in response["mx_record_list"]]
            }
        )

async def findymail_verification(email: str):
    url = "https://example.invalid"
    
    required_headers = {
        'Content-Type': 'application/json',
        'Accept': 'application/json',
        'Authorization': f'Bearer {FINDYEMAIL_API_KEY}'
    }
    
    data = {
        'email': email
    }
    
    async with aiohttp.ClientSession() as session:
        async with session.post(url, json=data, headers=required_headers) as response:
            results = await response.json()
    
    if "error" in results:
        logger.error(f"FindYmail API error: {results['error']}")
        return EmailVerificationOutput(
            email=None,
            status="INVALID"
        )
    
    return EmailVerificationOutput(
        email=results["email"],
        status="VALID" if results["verified"] else "INVALID",
        info={
            "verified": results["verified"]
        }
    )

async def email_verifier(email: str):
    # using prospeo first, then bounce_ban, then findymail
    try:
        result = await prospeo_verification(email)
        if result.status == "VALID":
            logger.info(f"Prospeo returned VALID")
            return result
        elif result.status == "CATCH_ALL":
            logger.info(f"Prospeo returned CATCH_ALL, trying bounceban")
            bounceban_result = await bounce_ban_verification(email)
            if bounceban_result.status == "VALID":
                return bounceban_result
            else:
                return EmailVerificationOutput(
                    email=bounceban_result.email,
                    status=bounceban_result.status,
                    info=bounceban_result.info
                )
        else:
            logger.info(f"Prospeo returned INVALID")
            return EmailVerificationOutput(
                email=result.email,
                status=result.status,
                info=result.info
            )
    except Exception as e:
        logger.error(f"Prospeo verification failed: {e}")
    
    try:
        result = await findymail_verification(email)
        if result.status == "VALID":
            logger.info(f"FindYmail returned VALID, trying bounceban now")
            bounceban_result = await bounce_ban_verification(email)
            if bounceban_result.status == "VALID":
                return bounceban_result
            else:
                return EmailVerificationOutput(
                    email=bounceban_result.email,
                    status=bounceban_result.status,
                    info=bounceban_result.info
                )
        else:
            return EmailVerificationOutput(
                email=result.email,
                status=result.status,
                info=result.info
            )
    except Exception as e:
        logger.error(f"FindYmail verification failed: {e}")
    
    logger.info(f"No service verified the email as valid")
    # If no service returned VALID, return invalid status
    return EmailVerificationOutput(
        email=email,
        status="INVALID",
        info={"error": "No service verified the email as valid"}
    )
    