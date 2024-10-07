import pydantic
from .request_response.create_email_writing_context import CreateEmailWritingContextRequest
from typing import TypedDict
from langchain_core.messages import BaseMessage
from langgraph.graph import StateGraph
from .write_email import write_email

async def create_email_writing_context(request: CreateEmailWritingContextRequest):
    response = await write_email(request)
    return response


