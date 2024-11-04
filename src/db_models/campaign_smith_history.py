from beanie import Document
from typing import Any
from pymongo import ASCENDING
from pymongo.operations import IndexModel

class CampaignSmithHistory(Document):
    thread_id:str
    user_organization_id:int
    state:Any

    class Settings():
        name = "campaign_smith_history"
        indexes = [
            IndexModel([("thread_id", ASCENDING)])
        ]
    