from beanie import Document
from datetime import datetime

class WhitelistDocument(Document):
    campaign_id: int
    org_id: int
    primary_domain: str
    isUsed: bool = False

    createdAt: datetime = datetime.now()
    updatedAt: datetime = datetime.now()
    isDeleted: bool = False

    class Settings:
        name = "whitelist"