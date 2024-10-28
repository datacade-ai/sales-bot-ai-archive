from beanie import Document
from pydantic import Field
from typing import Optional
from pymongo.operations import IndexModel
from typing import Any
from pymongo import ASCENDING

class CheckPointModel(Document):
    thread_id: str = Field(...)
    checkpoint_ns: str = Field(default="")
    checkpoint_id: str = Field(...)
    parent_checkpoint_id: Optional[str] = Field(default=None)
    type: str = Field(...)
    checkpoint: Any = Field(...)
    metadata: Any = Field(...)

    class Settings():
        name = "checkpoints"
        keep_nulls = True
        indexes = [
            IndexModel(
                [
                    ("thread_id", ASCENDING),
                    ("checkpoint_id", ASCENDING),
                    ("checkpoint_ns", ASCENDING),
                ],
                unique=True,
                name="thread_checkpoint_ns_index"
            )
        ]