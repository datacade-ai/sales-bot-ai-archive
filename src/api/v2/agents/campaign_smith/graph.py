from langchain_core.messages import HumanMessage,SystemMessage,AIMessage
from langchain_anthropic import ChatAnthropic
from langgraph.graph import StateGraph,START,END,MessagesState
from langgraph.prebuilt import ToolNode
from api.v2.agents.campaign_smith.tools.get_organization import get_organization,get_organization_keywords,research_assistant
from api.v2.request_response.campaign_smith import CampaignSmithRequest, CampaignSmithResponse
from api.v2.checkpoint_saver import CheckpointSaver

class CampaignState(MessagesState):
  last_response:CampaignSmithResponse

async def model(state:CampaignState):
  messages = state['messages']
  chat = ChatAnthropic(model="REDACTED").bind_tools(campaign_tool_list).with_structured_output(CampaignSmithResponse)
  response = await chat.ainvoke(messages)
  return {"messages":[AIMessage(content=response.model_dump_json())],"last_response":response}

def should_continue(state:CampaignState):
  messages = state["messages"]
  if len(messages[-1].tool_calls) > 0:
    return "tools"
  else:
    return "user"
  
campaign_tool_list = [get_organization,get_organization_keywords,research_assistant]
tools = ToolNode(campaign_tool_list)

async def get_graph():
  graph_builder = StateGraph(CampaignState)
  # graph_builder.add_node(user,"user")
  graph_builder.add_node(model,"model")
  graph_builder.add_node(tools,"tools")

  graph_builder.add_edge(START,"model")
  graph_builder.add_conditional_edges("model",should_continue,{
      "tools":"tools",
      "user":END
  })
  graph_builder.add_edge("tools","model")

  async with CheckpointSaver.from_conn_info() as saver:
    graph = graph_builder.compile(checkpointer=saver)

  return graph

async def campaign_smith(request:CampaignSmithRequest):
    system_prompt = open("REDACTED.txt","r").read()

    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content=request.prompt)
    ]

    graph = await get_graph()

    return await graph.ainvoke({
      "messages":messages
    },config={"configurable": {"thread_id": "saboor","checkpoint_ns":"campaign_smith"}})