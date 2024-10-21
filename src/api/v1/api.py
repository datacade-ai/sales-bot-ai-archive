from fastapi import APIRouter,HTTPException,BackgroundTasks
from db_models.campaign_document import CampaignDocument
from src.pydantic_models.request_respose_models import EmailRequest,CampaignDetails,SearchParameters,WhitelistRequest
from src.api.v1.pipelines.emails_pipeline import write_email_pipeline
from db_models.whitelist_document import WhitelistDocument
import logging

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/")
async def read_root():
    return {"message": "HELLO FROM V1"}

@router.post("/campaigns")
async def insert_campaign(campaign_details : CampaignDetails,search_parameters:SearchParameters ):
    logger.info("looking for campaign: ",campaign_details.campaign_id)
    print(campaign_details.campaign_id)
    campaign1 = await CampaignDocument.find_one(CampaignDocument.campaign_id.__eq__(campaign_details.campaign_id))
    if campaign1:
        raise HTTPException(status_code=401, detail="campaign already exists")
    c = CampaignDocument(**(campaign_details.model_dump()|search_parameters.model_dump()))
    result = await c.insert()

    return {"message": "success"}

@router.post("/emails")
async def email_request(email_request : EmailRequest,background_tasks: BackgroundTasks):
    logger.info("looking for campaign: ",email_request.campaign_id)
    campaign1 = await CampaignDocument.find_one(CampaignDocument.campaign_id.__eq__(email_request.campaign_id))
    if campaign1 is None:
        raise HTTPException(status_code=401, detail="campaign doesnt exists")
    background_tasks.add_task(write_email_pipeline,email_request)
    return {"message": "success"}

@router.post("/whitelist")
async def email_request(white_list_request : WhitelistRequest):
    campaign1 = await CampaignDocument.find_one(CampaignDocument.campaign_id.__eq__(white_list_request.campaign_id))
    if campaign1 is None:
        raise HTTPException(status_code=401, detail="campaign doesnt exists")
    else:
        l = []
        for i in white_list_request.primary_domains:
            wld = WhitelistDocument(
                campaign_id=white_list_request.campaign_id,
                org_id=campaign1.org_id,
                primary_domain=i
                )
            l.append(wld)
        await WhitelistDocument.insert_many(l)
        return {"message": "success"}

@router.get("/all-campaigns")
async def all_campaigns():
    campaigns = await CampaignDocument.find_all().to_list()
    return campaigns

