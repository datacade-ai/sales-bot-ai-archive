from fastapi import APIRouter
import logging
from .request_response.write_email import WriteEmailsRequest
from .write_email import write_email

logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/")
async def read_root():
    return {"message": "HELLO FROM V2"}

@router.post("/write_emails")
async def write_emails(request: WriteEmailsRequest):
    response = await write_email(request)
    return response
