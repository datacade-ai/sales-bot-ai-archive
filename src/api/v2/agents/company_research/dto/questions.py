from pydantic import BaseModel
from typing import List

class Questions(BaseModel):
    questions: List[str]
