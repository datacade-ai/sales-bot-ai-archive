import os
import aiohttp
import asyncio
import time
from database import get_collection
from src.logging import get_logger

logger = get_logger()

BOUNCE_BAN_API_KEY = os.getenv("BOUNCE_BAN_API_KEY")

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
        except Exception as e:
            logger.error(f"Error verifying the lead using bounceban: {e}")
            logger.error(results)
        
        col = await get_collection("bounceban")
        await col.insert_one(results)
        return results

