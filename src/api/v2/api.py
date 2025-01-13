from fastapi import APIRouter

from api.v2.agents.campaign_smith.dto.continue_conversation import ContinueConversationRequest, ContinueConversationResponse
from api.v2.agents.campaign_smith.dto.get_full_response import GetFullThreadRequest, GetFullThreadResponse
from api.v2.agents.campaign_smith.dto.initiate_conversation import InitiateConversationRequest, InitiateConversationResponse
from api.v2.agents.company_research.dto.company_models import CompanyResearchInput
from api.v2.agents.company_research.graph import research_endpoint
from api.v2.agents.lead_search.utils.find_email import email_finder
from api.v2.agents.lead_search.utils.verify_email import email_verifier
from api.v2.agents.research.graph import research_assistant
from api.v2.email_response_classification import classify_email
from api.v2.request_response.email_verification import EmailVerificationRequest, EmailVerificationResponse, VerifyEmailRequest
from .request_response.write_email import WriteEmailsRequest
from .agents.write_email.write_email import write_email
from .request_response.signup_info import SignupInfoRequest
from .signup_info import get_user_by_email
from .agents.campaign_smith.views import get_full_thread, initiate_conversation,continue_conversation
from .request_response.classify_email import ClassifyEmailRequest, ClassifyEmailResponse
from .agents.lead_search.graph import get_leads
from .request_response.find_leads import FindLeadsRequest
from src.api.v2.agents.lead_search_ocean.dto.find_leads import FindLeadsRequest as FindLeadsOceanRequest
from fastapi import BackgroundTasks
from .agents.lead_search_ocean.graph import find_leads as find_leads_ocean
from .lead_databases.oceanio.oceanio import people_search
from .agents.gpt_researcher.views import get_research_report
from .agents.gpt_researcher.dto.research_request import ResearchRequest,ResearchResponse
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
    response = await research_assistant(request.question,request.context)
    return response

@router.post("/classify_email")
async def classify_email_endpoint(request: ClassifyEmailRequest) -> ClassifyEmailResponse:
    response = await classify_email(request.email)
    return response

@router.post("/campaign-smith/initiate")
async def campaign_smith_initiate_endpoint(request: InitiateConversationRequest) -> InitiateConversationResponse:
    response = await initiate_conversation(request)
    return response

@router.post("/campaign-smith/continue")
async def campaign_smith_continue_endpoint(request: ContinueConversationRequest) -> ContinueConversationResponse:
    response = await continue_conversation(request)
    return response

@router.post("/campaign-smith/get-full-thread")
async def campaign_smith_get_full_thread_endpoint(request: GetFullThreadRequest) -> GetFullThreadResponse:
    response = await get_full_thread(request)
    return response

@router.post("/find-leads")
async def find_leads_endpoint(request:FindLeadsRequest,background_tasks:BackgroundTasks):
    background_tasks.add_task(get_leads,request)
    return {"message":"Success"}

@router.post("/find-email")
async def email_verification_endpoint(request: EmailVerificationRequest) -> EmailVerificationResponse:
    response = await email_finder(request.first_name,request.last_name,request.domain)
    return response

@router.post("/company-research")
async def company_research_endpoint(request: ResearchRequest):
    response = await get_research_report(request)
    return response

@router.post("/verify-email")
async def verify_email_endpoint(request: VerifyEmailRequest):
    response = await email_verifier(request.email)
    return response

@router.post("/find-leads-ocean")
async def find_leads_ocean_endpoint(request:FindLeadsOceanRequest):
    print("Finding leads!")
    response = await find_leads_ocean(request)
    return response

@router.post("/find-leads-ocean-sample")
async def find_leads_ocean_sample_endpoint(request:FindLeadsOceanRequest):
    response = await people_search(
        people_filters=request.peopleFilters,
        companies_filters=request.companiesFilters,
        size=5
    )
    return response


