from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient 
from variables import MONGO_CONNECTION_STRING, MONGO_DBNAME

from db_models.campaign_document import CampaignDocument
from db_models.email_document import EmailDocument
from db_models.whitelist_document import WhitelistDocument
from db_models.check_points import CheckPointModel
from db_models.campaign_smith_history import CampaignSmithHistory
from typing import Optional
from src.api.v2.agents.lead_search.models.leads import LeadData
import sys
from src.logging import get_logger

logger = get_logger()

models = [
    CampaignDocument,
    EmailDocument,
    WhitelistDocument,
    CheckPointModel,
    CampaignSmithHistory,
    LeadData
]

client: Optional[AsyncIOMotorClient] = None

# Get the MongoDB client (singleton pattern)
async def get_client() -> AsyncIOMotorClient:
    global client

    if client is None:
        client = AsyncIOMotorClient(MONGO_CONNECTION_STRING)
    return client

# Get the database reference
async def get_db(dbname: Optional[str] = None):
    client = await get_client()
    db = dbname if dbname else MONGO_DBNAME
    return client[db]

async def get_collection(collection_name:str):
    db = await get_db()
    return db[collection_name]

# Initialize Beanie and MongoDB connection
async def init_db():
    try:
        async_mongodb_database = await get_db()
        await init_beanie(
            database=async_mongodb_database,
            document_models=models,
        )

        collections = await async_mongodb_database.list_collection_names()
        logger.info(f"Available collections: {collections}")
    except Exception as e:
        logger.error(f"Failed to start MongoDB. error={e}")
        sys.exit(1)