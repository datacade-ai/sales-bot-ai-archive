from langgraph.checkpoint.base import BaseCheckpointSaver, RunnableConfig, Checkpoint, CheckpointMetadata, ChannelVersions
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from src.database import get_client, get_db
from db_models.check_points import CheckPoint as CheckPointModel

class CheckpointSaver(BaseCheckpointSaver):
    client: AsyncIOMotorClient
    db: AsyncIOMotorDatabase
    collection: CheckPointModel

    async def __init__(self):
        super().__init__()
        self.client = await get_client()
        self.db = await get_db()

    async def aput(
        self,
        config: RunnableConfig,
        checkpoint: Checkpoint,
        metadata: CheckpointMetadata,
        new_versions: ChannelVersions,
    ) -> RunnableConfig:
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"]["checkpoint_ns"]
        checkpoint_id = checkpoint["id"]

        type_, serialized_checkpoint = self.serde.dumps_typed(checkpoint)
        
        doc = {
            "parent_checkpoint_id": config["configurable"].get("checkpoint_id"),
            "type": type_,
            "checkpoint": serialized_checkpoint,
            "metadata": self.serde.dumps(metadata),
        }

        upsert_query = {
            "thread_id": thread_id,
            "checkpoint_ns": checkpoint_ns,
            "checkpoint_id": checkpoint_id,
        }

        # Perform your operations here
        existing = await self.collection.find_one(upsert_query)
        if existing:
            await self.collection.update(upsert_query, doc)
        else:
            await self.collection.insert_one(doc)

        return {
            "configurable": {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": checkpoint_id,
            }
        }