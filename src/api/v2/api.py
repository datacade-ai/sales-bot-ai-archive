from fastapi import APIRouter

from api.v2.agents.research.graph import research_assistant
from api.v2.request_response.campaign_smith import CampaignSmithRequest, CampaignSmithResponse
from api.v2.request_response.research import ResearchRequest, ResearchResponse
from .request_response.write_email import WriteEmailsRequest
from .agents.write_email.write_email import write_email
from .request_response.signup_info import SignupInfoRequest
from .signup_info import get_user_by_email
from .agents.campaign_smith.graph import campaign_smith


router = APIRouter()

@router.get("/")
async def read_root():
    return {"message": "HELLO FROM V2"}

@router.post("/write_email")
async def write_email_endpoint(request: WriteEmailsRequest):
    response = await write_email(request)
    return response

@router.post("/signup_info")
async def signup_info_endpoint(request: SignupInfoRequest):
    response = await get_user_by_email(request)
    return response

@router.post("/question")
async def question_endpoint(request: ResearchRequest) -> ResearchResponse:
    response = await research_assistant(request.question)
    return {"answer": response}

@router.post("/campaign_smith")
async def campaign_smith_endpoint(request: CampaignSmithRequest) -> CampaignSmithResponse:
    response = await campaign_smith(request)
    return CampaignSmithResponse.model_validate_json(response['messages'][-1].content)