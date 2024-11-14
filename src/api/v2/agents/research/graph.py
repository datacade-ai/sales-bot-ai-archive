from api.v2.agents.research.tools import google_search, google_news_search, get_webpage
from langgraph.graph import START, MessagesState, StateGraph,END
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import ToolNode
from langchain_core.messages import SystemMessage, HumanMessage
from typing import List
import aiohttp
import json
import os
from api.v2.agents.research.dto.llm_responses import SearchQueries, IsRelevant
from api.v2.request_response.research import ResearchResponse
import asyncio

class ResearchState(MessagesState):
  queries:List[str]
  search_results:List[dict]
  question:str
  scrape_urls:List[IsRelevant]
  context:str
  is_first:bool
  summaries:List[dict]

async def generate_search_queries(state:ResearchState):
  agent = ChatOpenAI(model="gpt-4o",temperature=0).with_structured_output(SearchQueries)

  sys_prompt_raw = open("src/api/v2/agents/research/prompts/generate_search_queries.txt","r").read()
  sys_prompt = SystemMessage(content=sys_prompt_raw)

  question = state["question"]
  context = state["context"]
  human_prompt = HumanMessage(content=f"Question: {question}\nContext: {context}")

  response = await agent.ainvoke([sys_prompt,human_prompt])
  return {"queries":response}

async def search(state:ResearchState):
  responses = []
  queries = state["queries"].queries
  for query in queries:
    try:
      async with aiohttp.ClientSession() as session:
          url = "https://example.invalid"
          payload = json.dumps({
              "q": query,
              "num": 4, 
              "gl": "us"
          })
          headers = {
              'X-API-KEY': os.environ.get("SERPER_API_KEY"),
              'Content-Type': 'application/json'
          }
          async with session.post(url, data=payload, headers=headers) as response:
              data = await response.json()
              
              print("query: ",query)
              #Filtering out the organic results
              cleaned_organic = []
              if 'organic' in data:
                  cleaned_organic = [
                    {
                        'title': result.get('title', ''),
                        'link': result.get('link', ''),
                        'snippet': result.get('snippet', ''),
                        'date': result.get('date', '')
                    }
                    for result in data['organic']
                ]
              responses.append(cleaned_organic)
    except Exception as e:
      print(e)
  return {"search_results":responses}

async def select_sources(state:ResearchState):
  search_results = state["search_results"]

  #Since organic results are already filtered out, we can directly use the search results
  sources_lists:List[List[dict]] = search_results

  sys_prompt_raw = open("src/api/v2/agents/research/prompts/source_selection.txt","r").read()
  sys_prompt = SystemMessage(content=sys_prompt_raw)
  
  responses = []
  for sources in sources_lists:
    for source in sources:

      #Added date to the prompt and removed sitelinks
      human_prompt = HumanMessage(content=f"""
        Question: {state['question']}
        Context: {state['context']}
        Source: 
          - Title: {source.get("title", "Not Available")}
          - URL: {source.get("link", "Not Available")}
          - Snippet: {source.get("snippet", "Not Available")} 
          - Date: {source.get("date", "Not Available")}
      """)
      agent = ChatOpenAI(model="gpt-4o-mini",temperature=0).with_structured_output(IsRelevant)
      response = await agent.ainvoke([sys_prompt,human_prompt])

      if response.is_relevant:
        responses.append(response)
        print("Relevant Source: ",response.url)
      else:
        print("Not Relavant Source: ",response.url)

  #Removing duplicate links
  unique_responses = list({r.url: r for r in responses}.values())
  return {"scrape_urls":unique_responses}

async def get_summary(state:ResearchState):
  scrape_urls = state["scrape_urls"]
  urls = [url.url for url in scrape_urls]

  async def fetch_single_summary(url: str) -> dict:
    input_ = get_webpage.Input(url=url, question=state["question"]) #, context=state["context"])
    summary = await get_webpage.get_webpage(input_)
    return {"url": url, "summary": summary}

  # Run all summary fetches concurrently
  summaries = await asyncio.gather(
    *[fetch_single_summary(url) for url in urls]
  )
  #print("summaries: ",summaries)
  return {"summaries": summaries}

async def research_model(state:ResearchState):
  model = ChatOpenAI(model="gpt-4o",temperature=0)

  messages = state['messages']
  is_first = state["is_first"]

  if is_first:
    messages.append(HumanMessage(content=f"Question: {state['question']}\n\Sources and Summaries: {state['summaries']}"))

  response = await model.ainvoke(messages)
  return {"messages":[response],"is_first":False}

def research_should_continue(state:ResearchState):
  messages = state["messages"]
  if messages[-1].tool_calls:
    return "tools"
  else:
    return "end"

graph_builder = StateGraph(ResearchState)

graph_builder.add_node("generate_queries",generate_search_queries)
graph_builder.add_node("search",search)
graph_builder.add_node("select_sources",select_sources)
graph_builder.add_node("get_summary",get_summary)
graph_builder.add_node("model",research_model)

graph_builder.add_edge(START,"generate_queries")
graph_builder.add_edge("generate_queries","search")
graph_builder.add_edge("search","select_sources")
graph_builder.add_edge("select_sources","get_summary")
graph_builder.add_edge("get_summary","model")
graph_builder.add_edge("model",END)

research_graph = graph_builder.compile()

async def research_assistant(question:str,context:str=""):

  research_agent_sys_prompt = open("REDACTED.txt","r").read()

  answer = await research_graph.ainvoke({
    "messages":[
        SystemMessage(content=research_agent_sys_prompt)
    ],
    "question":question,
    "scrape_urls":[],
    "queries":[],
    "search_results":[],
    "context":context,
    "is_first":True
  })

  response = ResearchResponse(question=question,answer=answer["messages"][-1].content,sources=answer["scrape_urls"])

  return response
