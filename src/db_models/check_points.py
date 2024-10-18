from beanie import Document
from pydantic import Field
from typing import Optional
from pymongo.operations import IndexModel
from typing import List, Dict, Any
from langchain_core.messages import BaseMessage

class CheckPoint(Document):
    thread_id: str
    messages: List[Dict[str, Any]]

    class Settings():
        name = "checkpoints"
        keep_nulls = False
        indexes = [
            IndexModel(
                "thread_id",
                unique=True, 
                name="thread_index"
            )
        ]