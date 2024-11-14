import aiohttp
from langchain_core.tools import tool
import json
import os

@tool
async def google_news(query):
  """
  Looks for news over the internet for a given query and return a description and sources.
  If any source is relevant, pass the URL into `get_webpage` to get a summarized version of the page.
  """
  print("searching news for:",query)
  try:
    async with aiohttp.ClientSession() as session:
        url = "https://example.invalid"
        payload = json.dumps({
            "q": query,
            "num": 1
        })
        headers = {
            'X-API-KEY': os.environ.get("SERPER_API_KEY"),
            'Content-Type': 'application/json'
        }
        async with session.post(url, data=payload, headers=headers) as response:
            data = await response.text()
    return data
  except Exception as e:
    print(e)