from pydantic import BaseModel
from api.v2.request_response.campaign_smith import CampaignSmithRequest, CampaignSmithResponse

class InitiateConversationResponse(BaseModel):
    thread_id:str
    answer: CampaignSmithResponse

class InitiateConversationRequest(BaseModel):
    user_organization_id:int

