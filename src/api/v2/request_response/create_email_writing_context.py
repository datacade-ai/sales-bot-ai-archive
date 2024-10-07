import pydantic
from .write_email import WriteEmailsRequest
from typing import Optional,List

class Context(pydantic.BaseModel):
    instructions: List[str]


class CreateEmailWritingContextRequest(WriteEmailsRequest):
    context: Context
