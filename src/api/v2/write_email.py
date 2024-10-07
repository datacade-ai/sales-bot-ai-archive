from .request_response.write_email import WriteEmailsRequest
from langchain_openai import ChatOpenAI
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import HumanMessage, SystemMessage, AIMessage, BaseMessage
from langgraph.graph import StateGraph, START, END
from typing import TypedDict, Literal
from src.logging import get_logger
from src.api.v2.checkpoint_saver import CheckpointSaver
import asyncio

logger = get_logger()

class State(TypedDict):
    messages: list[BaseMessage]
    request: WriteEmailsRequest
    instruction: str

def build_graph():
    graph_builder = StateGraph(State)

    graph_builder.add_node("open_ai_call", open_ai_call)
    graph_builder.add_node("anthropic_call", anthropic_call)
    graph_builder.add_node("rewrite_with_feedback", rewrite_with_feedback)
    graph_builder.add_node("create_checkpoint", add_checkpoint)
    graph_builder.add_node("update_checkpoint", update_checkpoint)

    graph_builder.add_conditional_edges(
        START,
        write_or_rewrite_email,
        {
            "write_email": "open_ai_call",
            "rewrite_email": "rewrite_with_feedback"
        }
    )
    graph_builder.add_edge("open_ai_call", "anthropic_call")
    graph_builder.add_edge("anthropic_call", "create_checkpoint")
    graph_builder.add_edge("rewrite_with_feedback", "update_checkpoint")
    graph_builder.add_edge("create_checkpoint", END)
    graph_builder.add_edge("update_checkpoint", END)

    return graph_builder.compile()

async def write_email(request: WriteEmailsRequest):
    thread_id = request.context.thread_id
    checkpoint = await CheckpointSaver.get_checkpoint(thread_id)

    if checkpoint:
        state = State(messages=checkpoint.messages, request=request, instruction=request.context.instruction)
    else:
        state = State(messages=[], request=request, instruction="")
    
    graph = build_graph()
    result = await graph.ainvoke(state)

    return result["messages"][-1]

def write_or_rewrite_email(state:State):
    if len(state["messages"]) == 0:
        return "write_email"
    else:
        return "rewrite_email"

def open_ai_call(state:State):
    logger.info("Calling OpenAI")
    openai_agent = ChatOpenAI(
        model="gpt-4o",
        temperature=0
    )

    request = state["request"]
    prompt_raw = open("src/api/v2/prompts/write_email.txt").read()
    prompt = prompt_raw.format(**{
        "organization_name": request.organization_name,
        "recipient_employee_name": request.recipient_employee_name,
        "recipient_employee_title": request.recipient_employee_title,
        "recipient_company_name": request.recipient_company_name,
        "product_service_description": request.product_service_description,
        "product_service": request.product_service,
        "pain_point": request.pain_point,
        "key_feature": request.key_feature,
        "proof_point": request.proof_point,
        "research": request.research,
        "tone": request.approach.tone,
        "formality": request.approach.formality,
        "word_choice": request.approach.word_choice,
        "goal": request.goal
    })

    system_prompt = SystemMessage(content="You are a helpful assisten that follows the instuctions given to it and writes an email.",)
    state["messages"].append(system_prompt)

    user_prompt = HumanMessage(content=prompt)
    state["messages"].append(user_prompt)

    response = openai_agent.invoke(state["messages"])
    state["messages"].append(response)

    return {"messages": state["messages"]}

def anthropic_call(state:State):
    logger.info("Calling Anthropic")
    anthropic_agent = ChatAnthropic(
        model="REDACTED",
        temperature=0.0
    )

    prompt = HumanMessage(content="rewrite the email")

    state["messages"].append(prompt)
    response = anthropic_agent.invoke(state["messages"])
    return {"messages": state["messages"] + [response]}

async def add_checkpoint(state:State):
    context = state["request"].context
    thread_id = context.thread_id
    messages = state["messages"]
    await CheckpointSaver.save_checkpoint(thread_id, messages)
    return {"messages": messages}

async def update_checkpoint(state:State):
    thread_id = state["request"].context.thread_id
    await CheckpointSaver.update_checkpoint(thread_id, state["messages"])
    return {"messages": state["messages"]}

def rewrite_with_feedback(state:State):
    instruction = state["instruction"]
    anthropic_agent = ChatAnthropic(
        model="REDACTED",
        temperature=0.0
    )

    prompt = HumanMessage(content=instruction)
    state["messages"].append(prompt)
    response = anthropic_agent.invoke(state["messages"])
    return {"messages": state["messages"] + [response]}


