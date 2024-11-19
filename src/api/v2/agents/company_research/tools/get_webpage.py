from langchain_core.tools import tool
from langchain_community.document_loaders import SpiderLoader
from langchain_core.messages import SystemMessage,HumanMessage
from langchain_openai import ChatOpenAI
from pydantic import BaseModel,Field
from dotenv import load_dotenv
import os
import re
import asyncio
import json
from typing import Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type

# Load environment variables
load_dotenv()

# Initialize OpenAI client with API key from environment
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
if not OPENAI_API_KEY:
    raise ValueError("OPENAI_API_KEY environment variable is not set")

class Input(BaseModel):
    url: str = Field(description="The URL of the webpage to fetch")
    question: str = Field(description="The question that we are trying to answer")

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
            "limit": 1
        }

async def fetch_with_timeout(loader: SpiderLoader, timeout: int = 30) -> Optional[list]:
    """Attempt to load the URL with a timeout"""
    try:
        return await asyncio.wait_for(loader.aload(), timeout=timeout)
    except asyncio.TimeoutError:
        print(f"Operation timed out after {timeout} seconds")
        return None

@retry(
    stop=stop_after_attempt(3),
    wait=wait_exponential(multiplier=1, min=1, max=10),
    retry=retry_if_exception_type((Exception)),
    reraise=True
)
async def fetch_with_retry(loader: SpiderLoader) -> list:
    """Retry wrapper for fetch operation"""
    result = await fetch_with_timeout(loader)
    if result is None or not result:
        raise Exception("No results returned from loader")
    return result

async def get_webpage(input: Input) -> str:
    """
    Get the contents of a webpage as a markdown string for the provided URL. 
    """
    url = input.url
    question = input.question

    print("fetching url: ", url)

    try:
        loader = SpiderLoader(
            url=url,
            mode="scrape",
            params=get_config(url)
        )

        # Use the retry mechanism
        try:
            coroutine = await fetch_with_retry(loader)
            data = coroutine[0].model_dump_json()
            
            # Parse the JSON data
            content_dict = json.loads(data)
            text_content = content_dict.get('page_content', '')
            
            # Generate a more detailed summary
            # Return both summary and metadata
            return json.dumps({
                "metadata": content_dict.get('metadata', {}),
                "raw_text": text_content[:2000] + "..." if len(text_content) > 2000 else text_content
            })
            
        except Exception as retry_error:
            return f"Error after all retry attempts: {str(retry_error)}"
            
    except Exception as e:
        return f"Error fetching webpage: {str(e)}"
