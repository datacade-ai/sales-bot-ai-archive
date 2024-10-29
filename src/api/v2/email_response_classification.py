from .request_response.classify_email import ClassifyEmailResponse
from .request_response.enums.classifications import SentimentCategory
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage

async def classify_email(email:str) -> ClassifyEmailResponse:
    system = \
    """
    You are an expert at classifying email responses into one of these categories:
        - Very Positive: Clear strong interest or commitment to buy/proceed
        - Positive: Shows interest, engagement, or willingness to continue discussion
        - Neutral: Routine communication or unclear sentiment
        - Negative: Shows disinterest, objections, or rejection
        - Out of Office: Automated absence notification
        - No Response: Use this only if there is no actual message content
    Return only the category name, no other text or formatting.
    """
    messages = [
        SystemMessage(content=system),
        HumanMessage(content=f"here is the email classify it into one of the categories: {email}")
    ]
    llm = ChatOpenAI(model="gpt-4o-mini").with_structured_output(ClassifyEmailResponse)
    response = await llm.ainvoke(messages)
    response.category = response.category.value
    return response

