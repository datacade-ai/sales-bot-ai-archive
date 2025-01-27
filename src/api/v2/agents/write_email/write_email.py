from langgraph.graph import StateGraph
from langchain_core.messages import BaseMessage
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
from typing import TypedDict, Literal, Optional
from src.logging import get_logger
from ...request_response.write_email import WriteEmailsRequest
from langgraph.graph import START, END
from langchain_google_genai import ChatGoogleGenerativeAI
from src.api.v2.request_response.write_email import EmailInstructions
import json
from langchain_openai import ChatOpenAI
from src.variables import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL
from datetime import datetime

logger = get_logger()

current_date_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

class Email(TypedDict):
    type: Literal["followup", "email","linkedin_message","linkedin_followup","linkedin_connection_message"]
    order: int
    body: str
    subject: Optional[str]

class State(TypedDict):
    messages: list[BaseMessage]
    request: WriteEmailsRequest
    contents:list[Email]

async def write_email(request: WriteEmailsRequest):
    state = State(
        messages=[], 
        request=request,
        contents=[]
        )
    
    graph = build_graph()
    result = await graph.ainvoke(state)

    return {"contents": result["contents"], "context": request.context.model_dump()}

def build_graph():
    graph_builder = StateGraph(State)

    graph_builder.add_node("write_body", write_body)
    graph_builder.add_node("write_subject", write_subject)
    graph_builder.add_node("write_followup", write_followup)
    graph_builder.add_node("write_linkedin_message", write_linkedin_message)
    graph_builder.add_node("write_linkedin_followup", write_linkedin_followup)
    graph_builder.add_node("write_linkedin_connection_message", write_linkedin_connection_message)

    graph_builder.add_edge(START, "write_body")
    graph_builder.add_edge("write_body", "write_subject")
    graph_builder.add_edge("write_subject", "write_followup")
    graph_builder.add_edge("write_followup", "write_linkedin_message")
    graph_builder.add_edge("write_linkedin_message", "write_linkedin_followup")
    graph_builder.add_edge("write_linkedin_followup", "write_linkedin_connection_message")
    graph_builder.add_edge("write_linkedin_connection_message", END)

    return graph_builder.compile()

async def write_body(state: State):
    logger.info("Writing the body")

    if not action_exists("email", state["request"].context.instructions):
        return {"contents": state["contents"]}

    instruction = next(instruction for instruction in state['request'].context.instructions if instruction.type == "email")

    request = state["request"]
    prompt_raw = open("src/api/v2/agents/write_email/prompts/write_email_test.txt").read()
    prompt = prompt_raw.format(**{
        "product_service_name": request.product_service_name,
        "recipient_employee_name": request.recipient_employee_name,
        "recipient_employee_title": request.recipient_employee_title,
        "recipient_company_name": request.recipient_company_name,
        "product_service_description": request.product_service_description,
        "product_service": request.product_service,
        "pain_point": request.pain_point,
        "key_feature": request.key_feature,
        "proof_point": request.proof_point,
        "research": request.research,
        "instruction": instruction.instruction
    })

    request = state["request"]
    sys_prompt_raw = open("src/api/v2/agents/write_email/prompts/personality_sys.txt", encoding="utf8").read()
    system = sys_prompt_raw.format(**{
        "tone": request.approach.tone,
        "language": request.approach.language,
        "personality": request.approach.personality,
        "current_date_time": current_date_time
    })
    messages = []
    system_prompt = SystemMessage(content=system)
    messages.append(system_prompt)

    user_prompt = HumanMessage(content=prompt)
    messages.append(user_prompt)

    response = await llm_calls(messages)

    system_prompt_cleaner = SystemMessage(content=open("REDACTED.txt").read())
    human_prompt_cleaner = HumanMessage(content=response.content)
    messages_cleaner = [system_prompt_cleaner, human_prompt_cleaner]
    response_cleaner = await llm_calls_cleaner(messages_cleaner)

    response = response_cleaner
    
    messages.append(response)
    content = Email(
        type="email",
        order=0,
        body=response.content,
        subject=None
    )
    state["contents"].append(content)

    return {"messages": messages, "contents": state["contents"]}

async def write_subject(state: State):
    logger.info("Writing the subject")

    if not action_exists("subject", state["request"].context.instructions):
        return {"contents": state["contents"]}

    instruction = next(instruction for instruction in state['request'].context.instructions if instruction.type == "subject")

    request = state["request"]
    sys_prompt_raw = open("src/api/v2/agents/write_email/prompts/write_subject_sys.txt", encoding="utf8").read()
    system = sys_prompt_raw.format(**{
        "tone": request.approach.tone,
        "language": request.approach.language,
        "personality": request.approach.personality,
        "current_date_time": current_date_time
    })
    
    initial_email = state["contents"][0]["body"]
    
    system_prompt = SystemMessage(content=system)
    subject_prompt_raw = open("src/api/v2/agents/write_email/prompts/rewrite_subject.txt").read()
    subject_prompt = subject_prompt_raw.format(
        **{
            "initial_email": initial_email,
            #"pain_point": state["request"].pain_point,
            "recipient_employee_first_name": state["request"].recipient_employee_name.split(" ")[0],
            "instructions": instruction.instruction
        }
    )
    subject_prompt_obj = HumanMessage(content=subject_prompt)
    subject_prompts = [system_prompt, subject_prompt_obj]
    
    response = await llm_calls(subject_prompts)

    system_prompt_cleaner = SystemMessage(content=open("REDACTED.txt").read())
    human_prompt_cleaner = HumanMessage(content=response.content)
    messages_cleaner = [system_prompt_cleaner, human_prompt_cleaner]
    response_cleaner = await llm_calls_cleaner(messages_cleaner)

    response = response_cleaner

    subject_prompts.append(response)

    state["contents"][0]["subject"] = response.content
    return {"contents": state["contents"]}
    
async def write_followup(state: State):
    logger.info("Writing the followup")

    if not action_exists("followup", state["request"].context.instructions):
        return {"contents": state["contents"]}

    request = state["request"]
    sys_prompt_raw = open("src/api/v2/agents/write_email/prompts/personality_sys.txt", encoding="utf8").read()
    system = sys_prompt_raw.format(**{
        "tone": request.approach.tone,
        "language": request.approach.language,
        "personality": request.approach.personality,
        "current_date_time": current_date_time
    })

    system_prompt = SystemMessage(content=system)

    prompts = [system_prompt]

    initial_email = state["contents"][0]["body"]
    follow_up_content = []

    for x in state["request"].context.instructions:
        if x.type == "followup":
            follow_up_number = x.order 
            
            prompt_template = open("src/api/v2/agents/write_email/prompts/write_followup.txt").read().format(
                initial_email=initial_email,
                follow_up_number=follow_up_number,
                follow_up_content="\nNew follow up:\n".join(follow_up_content)
            )
            human_prompt = HumanMessage(content=prompt_template)
            #prompts.append(human_prompt) -> this was repeated!

            if x.instruction:
                human_prompt.content += f"\n\nAdditional instructions:\n{x.instruction}"
            
            prompts.append(human_prompt)

            response = await llm_calls(prompts)

            system_prompt_cleaner = SystemMessage(content=open("REDACTED.txt").read())
            human_prompt_cleaner = HumanMessage(content=response.content)
            messages_cleaner = [system_prompt_cleaner, human_prompt_cleaner]
            response_cleaner = await llm_calls_cleaner(messages_cleaner)

            response = response_cleaner

            prompts.append(response)
            
            follow_up_content.append(response.content)
            
            state["contents"].append(Email(
                type="followup",
                order=x.order,
                body=response.content,
                subject=state["contents"][0]["subject"]
            ))
    return {"contents": state["contents"]}

async def write_linkedin_message(state: State):
    logger.info("Writing the LinkedIn message")

    if not action_exists("linkedin_message", state["request"].context.instructions):
        return {"contents": state["contents"]}
    
    request = state["request"]
    instruction = next(instruction for instruction in state['request'].context.instructions if instruction.type == "linkedin_message")
    messages = []
    sys_prompt_raw = open("REDACTED.txt", encoding="utf8").read()
    system = sys_prompt_raw.format(**{
        "tone": request.approach.tone,
        "language": request.approach.language,
        "personality": request.approach.personality,
        "current_date_time": current_date_time
    })

    system_prompt = SystemMessage(content=system)
    messages.append(system_prompt)

    prompt_raw = open("src/api/v2/agents/write_email/prompts/linkedin_message.txt").read()
    prompt = prompt_raw.format(**{
        "product_service_name": request.product_service_name,
        "recipient_employee_name": request.recipient_employee_name,
        "recipient_employee_title": request.recipient_employee_title,
        "recipient_company_name": request.recipient_company_name,
        "product_service_description": request.product_service_description,
        "product_service": request.product_service,
        "pain_point": request.pain_point,
        "key_feature": request.key_feature,
        "proof_point": request.proof_point,
        "research": request.research,
        "instruction": instruction.instruction
    })

    user_prompt = HumanMessage(content=prompt)
    messages.append(user_prompt)

    response = await llm_calls(messages)

    system_prompt_cleaner = SystemMessage(content=open("REDACTED.txt").read())
    human_prompt_cleaner = HumanMessage(content=response.content)
    messages_cleaner = [system_prompt_cleaner, human_prompt_cleaner]
    response_cleaner = await llm_calls_cleaner(messages_cleaner)

    response = response_cleaner

    messages.append(response)

    state["contents"].append(Email(
        type="linkedin_message",
        order=instruction.order,
        body=response.content,
        subject=None
    ))
    return {"contents": state["contents"]}

async def write_linkedin_followup(state: State):
    logger.info("Writing the followup")

    if not action_exists("linkedin_followup", state["request"].context.instructions):
        return {"contents": state["contents"]}
    
    request = state["request"]
    sys_prompt_raw = open("REDACTED.txt", encoding="utf8").read()
    system = sys_prompt_raw.format(**{
        "tone": request.approach.tone,
        "language": request.approach.language,
        "personality": request.approach.personality,
        "current_date_time": current_date_time
    })

    system_prompt = SystemMessage(content=system)

    prompts = [system_prompt]
    initial_message = next(message.get("body") for message in state["contents"] if message.get("type") == "linkedin_message" and message.get("order") == 0)
    followup_content = []

    for x in state["request"].context.instructions:
        if x.type == "linkedin_followup":
            follow_up_number = x.order
            prompt_template = open("REDACTED.txt").read().format(
                initial_message=initial_message,
                follow_up_number=follow_up_number,
                follow_up_content="\nNew follow up:\n".join(followup_content)
            )
            human_prompt = HumanMessage(content=prompt_template)
            #prompts.append(human_prompt) -> this was repeated!

            if x.instruction:
                human_prompt.content += f"\n\nAdditional instructions:\n{x.instruction}"
            
            prompts.append(human_prompt)
            response = await llm_calls(prompts)

            system_prompt_cleaner = SystemMessage(content=open("REDACTED.txt").read())
            human_prompt_cleaner = HumanMessage(content=response.content)
            messages_cleaner = [system_prompt_cleaner, human_prompt_cleaner]
            response_cleaner = await llm_calls_cleaner(messages_cleaner)

            response = response_cleaner

            prompts.append(response)
            
            followup_content.append(response.content)

            state["contents"].append(Email(
                type="linkedin_followup",
                order=x.order,
                body=response.content,
                subject=None
            ))
    return {"contents": state["contents"]}


async def write_linkedin_connection_message(state: State):
    logger.info("Writing the LinkedIn connection message")

    if not action_exists("linkedin_connection_message", state["request"].context.instructions):
        return {"contents": state["contents"]}
    
    request = state["request"]
    instruction = next(instruction for instruction in state['request'].context.instructions if instruction.type == "linkedin_connection_message")
    messages = []
    
    sys_prompt_raw = open("REDACTED.txt", encoding="utf8").read()
    system = sys_prompt_raw.format(**{
        "tone": request.approach.tone,
        "language": request.approach.language,
        "personality": request.approach.personality,
        "current_date_time": current_date_time
    })

    system_prompt = SystemMessage(content=system)
    messages.append(system_prompt)

    prompt_raw = open("src/api/v2/agents/write_email/prompts/linkedin_connection.txt").read()
    prompt = prompt_raw.format(**{
        "recipient_employee_name": request.recipient_employee_name,
        "recipient_employee_title": request.recipient_employee_title,
        "recipient_company_name": request.recipient_company_name,
        "product_service_name": request.product_service_name,
        "research": request.research,
        "instruction": instruction.instruction
    })

    user_prompt = HumanMessage(content=prompt)
    messages.append(user_prompt)

    response = await llm_calls(messages)

    state["contents"].append(Email(
        type="linkedin_connection_message",
        order=instruction.order,
        body=response.content,
        subject=None
    ))
    return {"contents": state["contents"]}

async def llm_calls(messages: list[BaseMessage]) -> BaseMessage:
    
    gemini_agent = ChatGoogleGenerativeAI(
        model="gemini-1.5-pro",
        temperature=0.7,
        max_tokens=None,
        timeout=None,
        max_retries=2,
    )

    anthropic_agent = ChatAnthropic(
        model="REDACTED",
        temperature=0.7
    )

    deepseek_agent = ChatOpenAI(
        model="deepseek-chat",
        api_key=DEEPSEEK_API_KEY,
        temperature=0.8,
        base_url=DEEPSEEK_BASE_URL
    )
    
    try:
        response = await deepseek_agent.ainvoke(messages)

    except Exception as e:
        logger.error(f"DeepSeek error: {e}, using Anthropic")
        response = await anthropic_agent.ainvoke(messages)
        logger.error(f"Error writing the message: {e}")
    return response


async def llm_calls_cleaner(messages: list[BaseMessage]) -> BaseMessage:
    
    gemini_agent = ChatGoogleGenerativeAI(
        model="gemini-1.5-flash",
        temperature=0.7,
        max_tokens=None,
        timeout=None,
        max_retries=2,
    )

    chat_gpt_agent = ChatOpenAI(
        model="gpt-4o-mini",
        temperature=0
    )
    

    try:
        response = await chat_gpt_agent.ainvoke(messages)

    except Exception as e:
        logger.error(f"ChatGPT error: {e}, using Gemini")
        response = await gemini_agent.ainvoke(messages)
        logger.error(f"Error writing the message: {e}")
    return response


def action_exists(
        action: Literal["email", "followup","subject","linkedin_message","linkedin_followup","linkedin_connection_message"]
        ,instructions: list[EmailInstructions]
        ) -> bool:
    types = [instruction.type for instruction in instructions]
    if action in types:
        return True
    return False