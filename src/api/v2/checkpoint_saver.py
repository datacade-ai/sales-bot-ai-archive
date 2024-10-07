from db_models.check_points import CheckPoint
from langchain_core.messages import BaseMessage, messages_from_dict, messages_to_dict
from typing import Dict, Any, List

class CheckpointSaver:
    @staticmethod
    async def save_checkpoint(thread_id: str, messages: List[BaseMessage]):
        messages_list = messages_to_dict(messages)
        await CheckPoint(
            thread_id=thread_id,
            messages=messages_list
        ).save()
        return True

    @staticmethod
    async def get_checkpoint(thread_id: str) -> CheckPoint | None:
        checkpoint = await CheckPoint.find_one({"thread_id": thread_id})

        if checkpoint:
            checkpoint.messages = messages_from_dict(checkpoint.messages)

        return checkpoint

    @staticmethod
    async def update_checkpoint(thread_id: str, messages: List[BaseMessage]):
        checkpoint = await CheckPoint.find_one(CheckPoint.thread_id == thread_id)
        checkpoint.messages = messages_to_dict(messages)
        await checkpoint.save()
        return True

