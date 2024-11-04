from langchain_core.messages import HumanMessage,SystemMessage,AIMessage
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph,START,END,MessagesState
from langgraph.prebuilt import ToolNode
from api.v2.agents.campaign_smith.tools.get_organization import get_organization,get_organization_keywords,research_assistant
from api.v2.agents.campaign_smith.history import StateManager
from api.v2.request_response.campaign_smith import CampaignSmithRequest, CampaignSmithResponse
from api.v2.checkpoint_experiments.checkpoint_saver import CheckpointSaver
from db_models.campaign_smith_history import CampaignSmithHistory
from langchain_openai import ChatOpenAI
from typing import Annotated, List

campaign_tool_list = [get_organization,get_organization_keywords,research_assistant]

def add_messages(left: List[CampaignSmithResponse], right: List[CampaignSmithResponse]) -> List[CampaignSmithResponse]:
  if not isinstance(left, list):
    left = [left]
  if not isinstance(right, list):
    right = [right]
  return left + right

class CampaignState(MessagesState):
  last_response:Annotated[List[CampaignSmithResponse], add_messages]

async def model(state:CampaignState):
  global campaign_tool_list
  messages = state['messages']
  # ChatAnthropic(model="REDACTED").bind_tools(campaign_tool_list)

  chat = ChatOpenAI(model="gpt-4o").bind_tools(campaign_tool_list)

  response = await chat.ainvoke(messages)
  return {"messages":[response]}

def should_continue(state:CampaignState):
  messages = state["messages"]
  if len(messages[-1].tool_calls) > 0:
    return "tools"
  else:
    return "user"

async def structure_output(state:CampaignState):
  messages = state["messages"]
  last_message = messages[-1]
  system_prompt = open("src/api/v2/agents/campaign_smith/prompts/structured_output.txt","r").read()
  anthropic = ChatOpenAI(model="gpt-4o-mini").with_structured_output(CampaignSmithResponse)
  response = await anthropic.ainvoke([SystemMessage(content=system_prompt),last_message])
  return {"last_response":[response]}

async def get_graph():
  global campaign_tool_list
  tools = ToolNode(campaign_tool_list)

  graph_builder = StateGraph(CampaignState)
  # graph_builder.add_node(user,"user")
  graph_builder.add_node(model,"model")
  graph_builder.add_node(tools,"tools")
  graph_builder.add_node(structure_output,"structure_output")

  graph_builder.add_edge(START,"model")
  graph_builder.add_conditional_edges("model",should_continue,{
      "tools":"tools",
      "user":"structure_output"
  })
  graph_builder.add_edge("tools","model")
  graph_builder.add_edge("structure_output",END)
  graph = graph_builder.compile()
  return graph
