from fastapi import APIRouter
import logging
from .request_response.write_email import WriteEmailsRequest
from .write_email import write_email
from .request_response.signup_info import SignupInfoRequest
from .signup_info import get_user_by_email

logger = logging.getLogger(__name__)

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
