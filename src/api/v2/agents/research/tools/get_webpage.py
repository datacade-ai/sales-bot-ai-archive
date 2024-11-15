from langchain_core.tools import tool
from langchain_community.document_loaders import SpiderLoader
from langchain_core.messages import SystemMessage,HumanMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel,Field
import re

class Input(BaseModel):
  url: str = Field(description="The URL of the webpage to fetch")
  question: str = Field(description="The question that we are trying to answer")
  #context: str = Field(description="The context of the question")

def get_config(url:str) -> dict:
  if bool(re.search(r'linkedin\.com|linkedin\.[a-z]{2,3}', url.lower())):
    return {
            "limit": 1,
            "return_format": "markdown",
            "request": "smart_mode",
            "depth": 1,
            "metadata": True,
            "anti_bot": True,
            "stealth": True,
            "fingerprint": True,
            "proxy_mobile": True,
            "proxy_enabled": True,
        }
  else:
    return {
        "return_format": "markdown",
        "metadata": True,
        "request": "smart_mode",
        "depth": 1,
        "limit": 1,
        "anti_bot": True,
        "stealth": True,
        "fingerprint": True,
        "proxy_mobile": True,
        "proxy_enabled": True,
    }

async def get_webpage(input:Input) -> str:
  """
  Get the contents of a webpage as a markdown string for the provided URL. 
  """
  url = input.url
  question = input.question
  #context = input.context

  print("fetching url: ", url)

  try:
    agent = ChatOpenAI(model="gpt-4o-mini",temperature=0)
    #ChatGoogleGenerativeAI(model="gemini-1.5-flash-8b",temperature=0) #gemini-1.5-flash-8b

    loader = SpiderLoader(
      url=url,
      mode="scrape",
      params=get_config(url)
    )

    coroutine = await loader.aload()
    data = coroutine[0].model_dump_json()
    
    prompt_raw = open("src/api/v2/agents/research/prompts/websearch_tool.txt","r").read()
    prompt = SystemMessage(content=prompt_raw)
    
    human_prompt = HumanMessage(content=f"""
      Question: {question}
      Metadata and page content: {data}
    """)
    
    answer = await agent.ainvoke([prompt,human_prompt])

    return answer.content
  
  except Exception as e:
    return f"Error fetching webpage: {str(e)}"
