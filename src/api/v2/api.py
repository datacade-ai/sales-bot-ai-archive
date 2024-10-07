from fastapi import APIRouter
import logging
from .request_response.create_email_writing_context import CreateEmailWritingContextRequest
from .create_email_writing_context import create_email_writing_context
logger = logging.getLogger(__name__)

router = APIRouter()

@router.get("/")
async def read_root():
    return {"message": "HELLO FROM V2"}

@router.post("/create_email_writing_context")
async def create_email_writing_context_endpoint(request: CreateEmailWritingContextRequest):
    response = await create_email_writing_context(request)
    return response


