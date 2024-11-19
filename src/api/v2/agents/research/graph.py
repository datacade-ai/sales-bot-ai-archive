from api.v2.agents.research.tools import google_search, google_news_search, get_webpage
from langgraph.graph import START, MessagesState, StateGraph,END
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import ToolNode
from langchain_core.messages import SystemMessage, HumanMessage
from typing import List
import aiohttp
import json
import os
from api.v2.agents.research.dto.llm_responses import SearchQueries, IsRelevant, SourceGroupResponse
from api.v2.request_response.research import ResearchResponse
import asyncio
from langchain_google_genai import ChatGoogleGenerativeAI
from datetime import datetime
from src.logging import get_logger

logger = get_logger()

class ResearchState(MessagesState):
  queries:List[str]
  search_results:List[dict]
  question:str
  scrape_urls:List[IsRelevant]
  context:str
  is_first:bool
  summaries:List[dict]
  company_name:str = ""
  company_domain:str = ""
  company_description:str = ""
  lead_name:str = ""
  lead_title:str = ""

async def generate_search_queries(state:ResearchState):
  agent = ChatOpenAI(model="gpt-4o",temperature=0.2, max_tokens=1000).with_structured_output(SearchQueries)


  sys_prompt_raw = open("src/api/v2/agents/research/prompts/generate_search_queries.txt","r").read()
  sys_prompt = SystemMessage(content=sys_prompt_raw)

  question = state["question"]
  context = state["context"]
  human_prompt = HumanMessage(content=f"""Question: {question}
Context: {context}
Company Name: {state.get('company_name', '')}
Company Domain: {state.get('company_domain', '')}
Lead Name: {state.get('lead_name', '')}
Lead Title: {state.get('lead_title', '')}
""")

  response = await agent.ainvoke([sys_prompt,human_prompt])


  print("Search queries generated")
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
              "num": 7, 
              "gl": "us"
          })
          headers = {
              'X-API-KEY': os.environ.get("SERPER_API_KEY"),
              'Content-Type': 'application/json'
          }
          async with session.post(url, data=payload, headers=headers) as response:
              data = await response.json()
              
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
  
  human_prompt = HumanMessage(content=f"""
        Question: {state['question']}
        Context: {state['context']}
        Company Name: {state.get('company_name', '')}
        Company Domain: {state.get('company_domain', '')}
        Lead Name: {state.get('lead_name', '')}
        Lead Title: {state.get('lead_title', '')}
        
        Source: 
        {sources_lists}
  """)

  agent = ChatOpenAI(model="gpt-4o",temperature=0, max_tokens=3000).with_structured_output(SourceGroupResponse)
  #agent = ChatVertexAI(model="gemini-1.5-flash",temperature=0.2, google_api_key='REDACTED').with_structured_output(SourceGroupResponse)
  response = await agent.ainvoke([sys_prompt,human_prompt])

  logger.info(f"Found sources: {response.model_dump_json(indent=4)}")

  print("Resources have been selected")

  return {"scrape_urls": response.relevant_sources}

# async def get_summary(state:ResearchState):
#   scrape_urls = state["scrape_urls"]
#   urls = [url.url for url in scrape_urls]

#   async def fetch_single_summary(url: str) -> dict:
    
#     input_ = get_webpage.Input(url=url, question=state["question"]) #, context=state["context"])
#     summary = await get_webpage.get_webpage(input_)
#     return {"url": url, "summary": summary}
  
#   # Run all summary fetches concurrently
#   summaries = await asyncio.gather(
#     *[fetch_single_summary(url) for url in urls]
#   )

#   summaries = [
#     summary_dict for summary_dict in summaries 
#     if summary_dict['summary'] != "No data found" 
#     and summary_dict['summary'] != "Error fetching webpage"
#   ]

#   print("Summaries fetched")
#   return {"summaries": summaries}

async def get_summary(state:ResearchState):
  scrape_urls = state["scrape_urls"]
  urls = [url.url for url in scrape_urls]
  summaries = []
  print("Getting summaries")
  async def fetch_single_summary(url: str) -> dict:
      input_ = get_webpage.Input(url=url, question=state["question"])
      logger.info(f"Fetching summary for {input_.model_dump_json(indent=4)}")
      summary = await get_webpage.get_webpage(input_)
      
      logger.info(f"Got summary: {summary[:10]}")
      return {"url": url, "summary": summary}
  
  # Process URLs sequentially with delay
  for url in urls:
      # Add delay before each fetch (except the first one)
      if summaries:  # If not the first URL
          await asyncio.sleep(5)
          
      summary = await fetch_single_summary(url)
      if summary['summary'] != "No data found" and summary['summary'] != "Error fetching webpage":
          summaries.append(summary)

  print("Got summaries")

  return {"summaries": summaries}

async def research_model(state:ResearchState):
  current_datetime = datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
  
  model = ChatGoogleGenerativeAI(model="gemini-1.5-flash",temperature=0.1) 
  #model = ChatOpenAI(model="gpt-4o-mini",temperature=0)

  #add delay
  #await asyncio.sleep(12)
  messages = state['messages']
  is_first = state["is_first"]

  if is_first:
        # Use values from state instead
        messages.append(HumanMessage(content=f"""
                                     
        Question: {state['question']}
        Context: {state['context']}
        Company Name: {state.get('company_name', '')}
        Company Domain: {state.get('company_domain', '')}
        Lead Name: {state.get('lead_name', '')}
        Lead Title: {state.get('lead_title', '')}

        Sources and Summaries: {state['summaries']}"""))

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

async def research_assistant(question: str, context: str = "", company_name: str = "", company_domain: str = "", lead_name: str = "", lead_title: str = ""):
    research_agent_sys_prompt = open("REDACTED.txt","r").read()

    # Initialize state with company info if provided
    initial_state = {
        "messages": [
            SystemMessage(content=research_agent_sys_prompt)
        ],
        "question": question,
        "scrape_urls": [],
        "queries": [],
        "search_results": [],
        "context": context,
        "is_first": True,
        "summaries": [],
        # Add company info to state
        "company_name": company_name,
        "company_domain": company_domain,
        "lead_name": lead_name,
        "lead_title": lead_title
    }

    #add delay
    answer = await research_graph.ainvoke(initial_state)

    response = ResearchResponse(question=question,answer=answer["messages"][-1].content,sources=answer["scrape_urls"])
    return response
