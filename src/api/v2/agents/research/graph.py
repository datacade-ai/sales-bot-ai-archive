from api.v2.agents.research.tools import google_search, google_news_search, get_webpage
from langgraph.graph import START, MessagesState, StateGraph,END
from langchain_openai import ChatOpenAI
from langgraph.prebuilt import ToolNode
from langchain_core.messages import SystemMessage, HumanMessage
from langchain_core.tools import tool

tools = [google_search.google_search, google_news_search.google_news, get_webpage.get_webpage]
research_agent_sys_prompt = open("REDACTED.txt","r").read()

class ResearchState(MessagesState):
  agent:ChatOpenAI

def research_model(state:ResearchState):
  model = state['agent']
  messages = state['messages']
  response = model.invoke(messages)
  return {"messages":[response]}

def research_should_continue(state:ResearchState):
  messages = state["messages"]
  if messages[-1].tool_calls:
    return "tools"
  else:
    return "end"

research_agent = ChatOpenAI(model="gpt-4o",temperature=0).bind_tools(tools)
tools = ToolNode(tools)

graph_builder = StateGraph(ResearchState)

graph_builder.add_node("model",research_model)
graph_builder.add_node("tools",tools)

graph_builder.add_edge(START,"model")
graph_builder.add_conditional_edges("model",research_should_continue,{
    "tools":"tools",
    "end":END
})
graph_builder.add_edge("tools","model")

research_graph = graph_builder.compile()

async def research_assistant(question:str):
  global research_agent_sys_prompt
  answer = await research_graph.ainvoke({
    "messages":[
        SystemMessage(content=research_agent_sys_prompt),
        HumanMessage(content=question)
    ],
      "agent":research_agent
  })
  return answer["messages"][-1].content
