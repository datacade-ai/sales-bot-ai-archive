from beanie import Document
from pymongo import ASCENDING, IndexModel
from src.api.v2.lead_databases.apollo.dto.lead import Lead

class LeadData(Document):
    lead:Lead
    context:dict

    class Settings:
        name = "leads"
        keep_nulls = True
        indexes = [
            IndexModel([("lead.email", ASCENDING)]),
        ]
