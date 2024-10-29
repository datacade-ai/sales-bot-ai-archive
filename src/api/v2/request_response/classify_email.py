from pydantic import BaseModel, field_validator
from .enums.classifications import SentimentCategory

class ClassifyEmailRequest(BaseModel):
    email: str

class ClassifyEmailResponse(BaseModel):
    category: SentimentCategory

    @field_validator("category", mode="before")
    def validate_category(cls, value):
        if isinstance(value, SentimentCategory):
            return value.value
        return value