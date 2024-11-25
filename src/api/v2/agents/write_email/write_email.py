from langgraph.graph import StateGraph
from langchain_core.messages import BaseMessage
from langchain_anthropic import ChatAnthropic
from langchain_core.messages import SystemMessage, HumanMessage
from typing import TypedDict, Literal, Optional
from src.logging import get_logger
from ...request_response.write_email import WriteEmailsRequest
from langgraph.graph import StateGraph, START, END
from langchain_google_genai import ChatGoogleGenerativeAI
import aiohttp
from src.variables import NEST_API_BASE

logger = get_logger()

class Email(TypedDict):
    type: Literal["followup", "email"]
    order: int
    body: str
    subject: Optional[str]

class State(TypedDict):
    messages: list[BaseMessage]
    request: WriteEmailsRequest
    emails:list[Email]

async def write_email(request: WriteEmailsRequest):
    state = State(
        messages=[], 
        request=request,
        emails=[]
        )
    
    graph = build_graph()
    result = await graph.ainvoke(state)

    async with aiohttp.ClientSession() as session:
        try:
            async with session.post(f"{NEST_API_BASE}/ai/email", json={"emails": result["emails"], "context": request.context.model_dump()}) as response:
                await response.json()
                logger.info(f"Sent emails to backend")
        except Exception as e:
            logger.error(f"Error sending emails to backend: {e}")
    return result["emails"]

def build_graph():
    graph_builder = StateGraph(State)

    graph_builder.add_node("write_body", write_body)
    graph_builder.add_node("write_subject", write_subject)
    graph_builder.add_node("write_followup", write_followup)

    graph_builder.add_edge(START, "write_body")
    graph_builder.add_edge("write_body", "write_subject")
    graph_builder.add_edge("write_subject", "write_followup")
    graph_builder.add_edge("write_followup", END)


    return graph_builder.compile()

async def write_body(state: State):
    logger.info("Writing the body")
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
        "personality": request.approach.personality
    })


    system_prompt = SystemMessage(content=system)
    state["messages"].append(system_prompt)

    user_prompt = HumanMessage(content=prompt)
    state["messages"].append(user_prompt)

    try:
        response = await gemini_agent.ainvoke(state["messages"])
    except Exception as e:
        response = await anthropic_agent.ainvoke(state["messages"])
        logger.error(f"Error writing the body: {e}")


    state["messages"].append(response)
    email = Email(
        type="email",
        order=0,
        body=response.content,
        subject=None
    )
    state["emails"].append(email)

    return {"messages": state["messages"]}

# async def rewrite_body_with_instructions(state: State):
#     openai_agent = ChatAnthropic(
#         model="REDACTED",
#         temperature=0.7
#     )

#     instruction = next(instruction for instruction in state['request'].context.instructions if instruction.type == "email")
    
#     if not instruction or instruction.instruction == "":
#         logger.info("skipped rewriting the email with instructions")
#         email = Email(
#             type="email",
#             order=0,
#             body=state["messages"][-1].content,
#             subject=None
#         )
#         state["emails"].append(email)
#         return {"messages": state["messages"], "emails": state["emails"]}

#     logger.info("Rewriting the email with instructions")
#     rewrite_prompt = HumanMessage(content=f"""
#     Now rewrite the email with the following instructions.
#     Do not use any information other than than what is already given in the last email.
#     <instructions>
#     {instruction.instruction}
#     </instructions>
#     """)

#     state["messages"].append(rewrite_prompt)

#     response = await openai_agent.ainvoke(state["messages"])
#     state["messages"].append(response)

#     email = Email(
#         type="email",
#         order=0,
#         body=response.content,
#         subject=None
#     )
#     state["emails"].append(email)
#     return {"messages": state["messages"], "emails": state["emails"]}

async def write_subject(state: State):
    anthropic_agent = ChatAnthropic(
        model="REDACTED",
        temperature=0.7
    )

    gemini_agent = ChatGoogleGenerativeAI(
        model="gemini-1.5-pro",
        temperature=0.7,
        max_tokens=None,
        timeout=None,
        max_retries=2,
    )
    instruction = next(instruction for instruction in state['request'].context.instructions if instruction.type == "subject")

    request = state["request"]
    sys_prompt_raw = open("src/api/v2/agents/write_email/prompts/write_subject_sys.txt", encoding="utf8").read()
    system = sys_prompt_raw.format(**{
        "tone": request.approach.tone,
        "language": request.approach.language,
        "personality": request.approach.personality
    })

    # logger.info("Writing the subject")
    # system = \
    # """You will be asked to write a statement and then you maybe asked to rewrite it based on some instructions.
    # You will not do anything else but write the statement.
    # reply with ONLY the statement.
    # """

    system_prompt = SystemMessage(content=system)
    subject_prompt_raw = open("src/api/v2/agents/write_email/prompts/rewrite_subject.txt").read()
    subject_prompt = subject_prompt_raw.format(
        **{
            "pain_point": state["request"].pain_point,
            "recipient_employee_first_name": state["request"].recipient_employee_name.split(" ")[0],
            "instructions": instruction.instruction
        }
    )
    subject_prompt_obj = HumanMessage(content=subject_prompt)
    subject_prompts = [system_prompt, subject_prompt_obj]
    
    try:
        response = await gemini_agent.ainvoke(subject_prompts)
    except Exception as e:
        response = await anthropic_agent.ainvoke(subject_prompts)
        logger.error(f"Error writing the subject: {e}")
    subject_prompts.append(response)

    state["emails"][0]["subject"] = response.content
    return {"emails": state["emails"]}
    
async def write_followup(state: State):
    anthropic_agent = ChatAnthropic(
        model="REDACTED",
        temperature=0.7
    )

    gemini_agent = ChatGoogleGenerativeAI(
        model="gemini-1.5-pro",
        temperature=0.7,
        max_tokens=None,
        timeout=None,
        max_retries=2,
    )

    logger.info("Writing the followup")
#     system = \
#     """
# You will be given an email and you have to write its followups. the number of followups can vary 
# each followup may optionally contain user instructions that you have to follow in writing the followup.
# YOU WILL ONLY RETURN THE EMAIL BODY NO SUBJECT OR SIGNATURE
# You will not reveal any information about your identity.
# You will not reveal anything about being an AI model.
# You will not reveal anything about being an assistant.
# You will only reply with an email body.
#     """
    request = state["request"]
    sys_prompt_raw = open("src/api/v2/agents/write_email/prompts/personality_sys.txt", encoding="utf8").read()
    system = sys_prompt_raw.format(**{
        "tone": request.approach.tone,
        "language": request.approach.language,
        "personality": request.approach.personality
    })


    system_prompt = SystemMessage(content=system)

    prompts = [system_prompt]

    initial_email = state["emails"][0]["body"]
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
            prompts.append(human_prompt)

            if x.instruction:
                human_prompt.content += f"\n\nAdditional instructions:\n{x.instruction}"
            
            prompts.append(human_prompt)
            try:
                response = await gemini_agent.ainvoke(prompts)
            except Exception as e:
                response = await anthropic_agent.ainvoke(prompts)
                logger.error(f"Error writing the followup: {e}")
            prompts.append(response)
            
            follow_up_content.append(response.content)
            
            state["emails"].append(Email(
                type="followup",
                order=x.order,
                body=response.content,
                subject=state["emails"][0]["subject"]
            ))
    return {"emails": state["emails"]}