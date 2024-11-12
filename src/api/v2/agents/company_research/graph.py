from api.v2.agents.company_research.dto.company_models import CompanyResearchInput
from langgraph.graph import StateGraph,START,END
from typing import TypedDict,List
from api.v2.agents.company_research.dto.questions import Questions
from api.v2.agents.research.graph import research_assistant
from api.v2.request_response.research import ResearchResponse
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage
import asyncio
import aiohttp
from variables import NEST_API_BASE
from src.logging import get_logger

logger = get_logger()

class CompanyResearchState(TypedDict):
    company_name: str
    company_description: str
    product_name: str
    product_description: str
    company_domain: str
    lead_name: str
    lead_title: str
    key_features: List[str]

    basic_info: List[ResearchResponse]
    questions: Questions
    research_results: List[ResearchResponse]

async def generate_basic_info(state: CompanyResearchState):
    company_name = state["company_name"]
    context = state["company_description"]

    questions = {
        "about": f"What is {company_name}'s business description and when was it founded?",
        "specialties": f"What are {company_name}'s main products, services and expertise?",
        "competitors": f"Who are {company_name}'s main competitors?",
        "funding": f"What is {company_name}'s funding history and investors?",
        "news": f"What are the recent developments and news about {company_name}?",
        "key_figures": f"Who are the key executives and leaders at {company_name}?",
        "customers": f"Who are {company_name}'s main customers and case studies?"
    }

    tasks = [research_assistant(question,context) for question in questions.values()]
    results = await asyncio.gather(*tasks)
    return {"basic_info": results}

async def generate_questions(state: CompanyResearchState):
    prompt = open("REDACTED.txt","r").read()
    prompt = prompt.format(
        company_name=state["company_name"],
        company_description=state["company_description"],
        product_name=state["product_name"],
        product_description=state["product_description"],
        product_features="\n".join(state["key_features"]),
        basic_info="\n".join([info.answer for info in state["basic_info"]])
        )
    llm = ChatOpenAI(model="gpt-4o",temperature=0).with_structured_output(Questions)
    response = await llm.ainvoke([HumanMessage(content=prompt)])
    for i, question in enumerate(response.questions, 1):
        print(f"{i}. {question}")
    return {"questions": response}

async def research_endpoint(state: CompanyResearchState):
    context = state["basic_info"]
    tasks = [research_assistant(question,context) for question in state["questions"].questions]
    results = await asyncio.gather(*tasks)
    return {"research_results": results}

graph_builder = StateGraph(CompanyResearchState)
graph_builder.add_node("generate_basic_info",generate_basic_info)
graph_builder.add_node("generate_questions",generate_questions)
graph_builder.add_node("research",research_endpoint)

graph_builder.add_edge(START,"generate_basic_info")
graph_builder.add_edge("generate_basic_info","generate_questions")
graph_builder.add_edge("generate_questions","research")
graph_builder.add_edge("research",END)

graph = graph_builder.compile()

async def research_endpoint(company_data: CompanyResearchInput):
    logger.info(f"Researching {company_data}")
    result = await graph.ainvoke({
        "company_name": company_data.company_name,
        "company_description": company_data.company_description,
        "product_name": company_data.product_name,
        "product_description": company_data.product_description,
        "key_features": company_data.key_features,
        "lead_name": company_data.lead_name,
        "lead_title": company_data.lead_title,
        "basic_info": [],
        "research_results": [],
        "questions": None
    })

    data = {
        "context": company_data.context,
        "researchData": {
            "basic_info": [x.model_dump_json() for x in result["basic_info"]],
            "research_results": [x.model_dump_json() for x in result["research_results"]],
        }
    }
    save_email_data_url = f"{NEST_API_BASE}/leads/research"
    await asyncio.sleep(10)
    async with aiohttp.ClientSession() as session:
        async with session.post(save_email_data_url,json=data) as response:
            await response.text()

    return result