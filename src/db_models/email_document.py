from beanie import Document
from pydantic_models.request_respose_models import Email
from datetime import datetime

class EmailDocument(Document):
    email_id: int
    campaign_id: int #replace with backlink
    org_id: int

    primary_domain: str
    recipient_employee_email: str

    createdAt: datetime = datetime.now()
    updatedAt: datetime = datetime.now()
    isDeleted: bool = False

    class Settings:
        name = "emails"
