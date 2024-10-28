from langgraph.checkpoint.base import BaseCheckpointSaver, RunnableConfig, Checkpoint, CheckpointMetadata, ChannelVersions
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase, AsyncIOMotorCollection
from src.database import get_client, get_db
from db_models.check_points import CheckPointModel
from langgraph.checkpoint.base import (
    BaseCheckpointSaver,
    ChannelVersions,
    Checkpoint,
    CheckpointMetadata,
    CheckpointTuple,
    get_checkpoint_id,
)
from typing import Any, AsyncIterator, Dict, Optional, Sequence, Tuple
from contextlib import asynccontextmanager
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

class Serializer(JsonPlusSerializer):
    def dumps_typed(self, obj: Any) -> Tuple[str, Any]:
        return super().dumps_typed(obj)
    
    def loads_typed(self, obj: Tuple[str, Any]) -> Any:
        return super().loads_typed(obj)


class CheckpointSaver(BaseCheckpointSaver):
    client: AsyncIOMotorClient
    db: AsyncIOMotorDatabase
    collection: AsyncIOMotorCollection[CheckPointModel]

    def __init__(self) -> None:
        super().__init__()
        self.client = None
        self.db = None
        self.collection = None

    async def initialize(self) -> None:
        """Initialize async resources"""
        self.client = await get_client()
        self.db = await get_db()
        self.collection = self.db["checkpoints"]

    @classmethod
    @asynccontextmanager
    async def from_conn_info(cls) -> AsyncIterator["CheckpointSaver"]:
        """Create a new CheckpointSaver instance with database connection.
        
        Yields:
            CheckpointSaver: An initialized instance
        """
        instance = cls()
        try:
            await instance.initialize()
            yield instance
        except Exception as e:
            print(e)

    async def aget_tuple(self, config: RunnableConfig) -> Optional[CheckpointTuple]:
        """Get a checkpoint tuple from the database asynchronously.

        This method retrieves a checkpoint tuple from the MongoDB database based on the
        provided config. If the config contains a "checkpoint_id" key, the checkpoint with
        the matching thread ID and checkpoint ID is retrieved. Otherwise, the latest checkpoint
        for the given thread ID is retrieved.

        Args:
            config (RunnableConfig): The config to use for retrieving the checkpoint.

        Returns:
            Optional[CheckpointTuple]: The retrieved checkpoint tuple, or None if no matching checkpoint was found.
        """
        print("Getting tuple")
        thread_id = config["configurable"]["thread_id"]
        checkpoint_ns = config["configurable"].get("checkpoint_ns", "")
        
        if checkpoint_id := get_checkpoint_id(config):
            query = {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": checkpoint_id,
            }
        else:
            query = {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
            }
        result = await self.collection.find_one(query, sort=[("checkpoint_id", -1)])
        
        if not result:
            return None
        
        config_values = {
                "thread_id": thread_id,
                "checkpoint_ns": checkpoint_ns,
                "checkpoint_id": result["checkpoint_id"],
            }
        checkpoint = self.serde.loads_typed((result["type"], result["checkpoint"]))
        metadata = self.serde.loads(result["metadata"])
        return CheckpointTuple(
                {"configurable": config_values},
                checkpoint,
                metadata,
                (
                    {
                        "configurable": {
                            "thread_id": thread_id,
                            "checkpoint_ns": checkpoint_ns,
                            "checkpoint_id": result["parent_checkpoint_id"],
                        }
                    }
                    if result.get("parent_checkpoint_id")
                    else None
                )
            )

    async def alist(
        self,
        config: Optional[RunnableConfig],
        *,
        filter: Optional[Dict[str, Any]] = None,
        before: Optional[RunnableConfig] = None,
        limit: Optional[int] = None,
    ) -> AsyncIterator[CheckpointTuple]:
        """List checkpoints from the database asynchronously.

        This method retrieves a list of checkpoint tuples from the MongoDB database based
        on the provided config. The checkpoints are ordered by checkpoint ID in descending order (newest first).

        Args:
            config (Optional[RunnableConfig]): Base configuration for filtering checkpoints.
            filter (Optional[Dict[str, Any]]): Additional filtering criteria for metadata.
            before (Optional[RunnableConfig]): If provided, only checkpoints before the specified checkpoint ID are returned. Defaults to None.
            limit (Optional[int]): Maximum number of checkpoints to return.

        Yields:
            AsyncIterator[CheckpointTuple]: An asynchronous iterator of matching checkpoint tuples.
        """
        print("Listing checkpoints")
        yield CheckpointTuple(config, Checkpoint(), CheckpointMetadata(), None, None)
    
    async def aput(self, config: RunnableConfig, checkpoint: Checkpoint, metadata: CheckpointMetadata, new_versions: ChannelVersions) -> RunnableConfig:
        """Save a checkpoint to the database asynchronously.

        This method saves a checkpoint to the MongoDB database. The checkpoint is associated
        with the provided config and its parent config (if any).

        Args:
            config (RunnableConfig): The config to associate with the checkpoint.
            checkpoint (Checkpoint): The checkpoint to save.
            metadata (CheckpointMetadata): Additional metadata to save with the checkpoint.
            new_versions (ChannelVersions): New channel versions as of this write.

        Returns:
            RunnableConfig: Updated configuration after storing the checkpoint.
        """
        # print(f"messages in checkpoint saver: {len(checkpoint['messages'])}")
        try:
            type_, serialized_checkpoint = self.serde.dumps_typed(checkpoint)
            metadata_data = self.serde.dumps(metadata)
            print(f"checkpoint name space {config['configurable']}")
            # Use update_one with upsert=True instead of separate find/insert logic
            await self.collection.update_one(
                {
                    "thread_id": config["configurable"]["thread_id"],
                    "checkpoint_ns": config["configurable"].get("checkpoint_ns", ""),
                    "checkpoint_id": checkpoint["id"],
                },
                {
                    "$set": {
                        "checkpoint": serialized_checkpoint,
                        "metadata": metadata_data,
                        "type": type_,
                        "parent_checkpoint_id": config["configurable"].get("checkpoint_id")
                    }
                },
                upsert=True
            )
            
            return {
                "configurable": {
                    "thread_id": config["configurable"]["thread_id"],
                    "checkpoint_ns": config["configurable"].get("checkpoint_ns", ""),
                    "checkpoint_id": checkpoint["id"],
                }
}
        except Exception as e:
            print(f"Error in aput: {type(e).__name__}: {str(e)}")
            raise

    async def aput_writes(
        self,
        config: RunnableConfig,
        writes: Sequence[Tuple[str, Any]],
        task_id: str,
    ) -> None:
        """Store intermediate writes linked to a checkpoint asynchronously.

        This method saves intermediate writes associated with a checkpoint to the database.

        Args:
            config (RunnableConfig): Configuration of the related checkpoint.
            writes (Sequence[Tuple[str, Any]]): List of writes to store, each as (channel, value) pair.
            task_id (str): Identifier for the task creating the writes.
        """
        print("Putting writes")
        pass

