import aiohttp
from src.api.v2.lead_databases.apollo.dto.lead import Lead
from src.api.v2.request_response.find_leads import FindLeadsResponse
from src.logging import get_logger
from src.variables import NEST_API_BASE
from src.api.v2.agents.lead_search.models.leads import LeadData

logger = get_logger()

async def send_data_to_backend(lead: Lead, context: dict):
    url = f"{NEST_API_BASE}/leads/ai/create-lead"
    object = FindLeadsResponse(
        lead=lead,      
        context=context 
    )
    data = object.model_dump(mode='json')

    await LeadData.find_one({"lead.id": lead.id}).upsert(
        {"$set": {
            "lead": lead,  
            "context": context
        }},
        on_insert=LeadData(lead=lead,context=context)
    )
    
    try:
        async with aiohttp.ClientSession() as session:
            async with session.post(url, json=data) as response:
                data = await response.json()
                logger.info(f"Sent lead {lead.id} to backend")
                logger.info(data)
                return data
    except Exception as e:
        logger.error(f"Error sending data to backend: {str(e)}")
        raise