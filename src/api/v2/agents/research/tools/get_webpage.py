from langchain_core.tools import tool
from langchain_community.document_loaders import SpiderLoader
from langchain_core.messages import SystemMessage,HumanMessage
from langchain_openai import ChatOpenAI
from langchain_google_genai import ChatGoogleGenerativeAI
from pydantic import BaseModel,Field
import re
import json
from datetime import datetime
from src.logging import get_logger

logger = get_logger()

class Input(BaseModel):
  url: str = Field(description="The URL of the webpage to fetch")
  question: str = Field(description="The question that we are trying to answer",default="")
  #context: str = Field(description="The context of the question")

def get_config(url:str) -> dict:
  if bool(re.search(r'linkedin\.com|linkedin\.[a-z]{2,3}', url.lower())):
    return {
        "return_format": "text",
        "request": "smart_mode",
        "depth": 1,
        "limit": 1,
        "anti_bot": True,
        "stealth": True,
        "fingerprint": True,
        "proxy_mobile": True,
        "proxy_enabled": True,
        "readability":True,
        "request_timeout":15,
        }
  else:
    return {
        "return_format": "text",
        "request": "smart_mode",
        "depth": 1,
        "limit": 1,
        "anti_bot": True,
        "stealth": True,
        "fingerprint": True,
        "proxy_mobile": True,
        "proxy_enabled": True,
        "readability":True,
        "request_timeout":15,
    }

async def get_webpage(input:Input) -> str:
  """
  Get the contents of a webpage as a markdown string for the provided URL. 
  """
  url = input.url
  question = input.question

  try:
    #agent = ChatOpenAI(model="gpt-4o-mini",temperature=0)
    agent = ChatGoogleGenerativeAI(model="gemini-1.5-flash-8b",temperature=0) 
    #gemini-1.5-flash-8b

    loader = SpiderLoader(
      url=url,
      mode="scrape",
      params=get_config(url)
    )

    coroutine = await loader.aload()
    data = coroutine[0].page_content[:3500]

    if not data or data.strip() == "":
      logger.error("Fetching webpage failed")
      logger.error(f"{coroutine}")
      return "No data found"

    else:
      
      prompt_raw = open("src/api/v2/agents/research/prompts/websearch_tool.txt","r").read()
      prompt = SystemMessage(content=prompt_raw)
      
      human_prompt = HumanMessage(content=f"""
        Page content: {data}
      """)
      
      answer = await agent.ainvoke([prompt,human_prompt])      
      return answer.content
  except Exception as e:
    logger.error(f"Error fetching webpage: {e}")
    return "No data found"


# async def get_webpage(input:Input) -> str:
#   """
#   Get the contents of a webpage as a markdown string for the provided URL.
#   """
#   url = input.url
#   question = input.question
#   try:
#     #agent = ChatOpenAI(model="gpt-4o-mini",temperature=0)
#     agent = ChatGoogleGenerativeAI(model="gemini-1.5-flash-8b",temperature=0)
#     #gemini-1.5-flash-8b
#     loader = SpiderLoader(
#       url=url,
#       mode="scrape",
#       params=get_config(url)
#     )
#     print("Fetching webpage:",url)
#     coroutine = await loader.aload()
#     data = coroutine[0].page_content[:3500]
#     print("Fetched webpage:",url)
#     if not data or data.strip() == "":
#       print("No Data found on the webpage:",url)
#       return "No data found"
#     else:
#       prompt_raw = open("src/api/v2/agents/research/prompts/websearch_tool.txt","r").read()
#       prompt = SystemMessage(content=prompt_raw)
#       human_prompt = HumanMessage(content=f"""
#         Page content: {data}
#       """)
#       answer = await agent.ainvoke([prompt,human_prompt])
#       return answer.content
#   except Exception as e:
#     print("url:",url)
#     return "Error fetching webpage"