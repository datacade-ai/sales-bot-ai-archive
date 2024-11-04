from pydantic import BaseModel
from api.v2.request_response.campaign_smith import CampaignSmithRequest, CampaignSmithResponse

class ContinueConversationRequest(BaseModel):
    thread_id:str
    user_organization_id:int
    prompt:str

class ContinueConversationResponse(BaseModel):
    thread_id:str
    answer:CampaignSmithResponse



