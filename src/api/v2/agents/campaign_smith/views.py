import random
from fastapi import HTTPException
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage

from api.v2.agents.campaign_smith.dto.get_full_response import GetFullThreadRequest, GetFullThreadResponse
from .graph import get_graph
from .history import StateManager
from .dto.initiate_conversation import InitiateConversationRequest, InitiateConversationResponse
from api.v2.request_response.campaign_smith import CampaignSmithRequest, CampaignSmithResponse
from .dto.continue_conversation import ContinueConversationRequest, ContinueConversationResponse
import json 

async def initiate_conversation(request:InitiateConversationRequest) -> InitiateConversationResponse:
    thread_id = ''.join(random.choices('REDACTED', k=10))
    graph = await get_graph()
    history_checker = StateManager(thread_id,request.user_organization_id)

    system_prompt = open("REDACTED.txt","r").read()
    messages = [
        SystemMessage(content=system_prompt),
        HumanMessage(content="Hello!")
    ]

    response = await graph.ainvoke({"messages":messages})
    await history_checker.save_history(response)
    return InitiateConversationResponse(thread_id=thread_id,answer=response["last_response"][-1])

async def continue_conversation(request:ContinueConversationRequest) -> ContinueConversationResponse:
    graph = await get_graph()
    history_checker = StateManager(request.thread_id,request.user_organization_id)
    
    if history := await history_checker.get_history():
    
      history["messages"].append(HumanMessage(content=request.prompt))
      response = await graph.ainvoke(history)
      await history_checker.save_history(response)
      return ContinueConversationResponse(thread_id=request.thread_id,answer=response["last_response"][-1])
    else:
        raise HTTPException(status_code=404, detail="No thread exists for this user")

async def get_full_thread(request:GetFullThreadRequest) -> GetFullThreadResponse:
    history_checker = StateManager(request.thread_id,request.user_organization_id)
    if history := await history_checker.get_history():
        messages = []
        for idx,x in enumerate(history["messages"]):
            if isinstance(x,HumanMessage) or isinstance(x,AIMessage):
                _type = "user" if isinstance(x,HumanMessage) else "assistant"
                content = x.content if isinstance(x,HumanMessage) else json.loads(history["last_response"].pop(0))["answer"]
                messages.append({"type":_type,"content":content})

        return GetFullThreadResponse(thread_id=request.thread_id,messages=messages)
    else:
        raise HTTPException(status_code=404, detail="No thread exists for this user")