import requests
import bs4
from langchain_core.tools import tool
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage

@tool
async def get_webpage(url):
  """
  get the summarized contents of any webpage url that is provided to it.
  """
  print("fetching url: ",url)
  response = requests.get(url)
  soup = bs4.BeautifulSoup(response.text)
  text = soup.get_text()
  agent = ChatOpenAI(model="gpt-4",temperature=0)
  response = agent.invoke([HumanMessage(content=f"Summarize the following\n\n{text}")])
  return response.content