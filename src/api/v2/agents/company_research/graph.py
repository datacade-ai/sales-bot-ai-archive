from api.v2.agents.company_research.dto.company_models import CompanyResearchInput
from api.v2.agents.company_research.tools.json_helpers import parse_json_safely
from langgraph.graph import StateGraph,START,END
from typing import TypedDict,List
from api.v2.agents.company_research.dto.questions import Questions
from api.v2.agents.research.graph import research_assistant
from api.v2.request_response.research import ResearchResponse
from langchain_openai import ChatOpenAI
from langchain_core.messages import HumanMessage, SystemMessage
from api.v2.agents.company_research.dto.company_models import Company_Summarised
import asyncio
import aiohttp
from variables import NEST_API_BASE
from src.logging import get_logger
from langchain_google_genai import ChatGoogleGenerativeAI
from api.v2.agents.research.dto.llm_responses import CompanyResearchData, ResearchResponse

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
    company_info_summarised: Company_Summarised
    final_synthesis: str
    
async def generate_basic_info(state: CompanyResearchState):
    company_name = state["company_name"]
    context = state["company_description"]
    company_domain = state["company_domain"]
    lead_name = state["lead_name"]
    lead_title = state["lead_title"]

    questions = {
        "about": f"What is {company_name}'s background, key executives, and current size?",
        "competitors": f"Who are {company_name}'s main competitors, target markets?", 
        "customers": f"Who are {company_name}'s main customers and case studies, and what kind of reviews do they have for {company_name}?",
        "funding/news": f"What are {company_name}'s financial details and recent news, including expansion plans?",
        "products/services": f"What are {company_name}'s main products or services, and what sets them apart in the market?",
        "future_outlook": f"What is {company_name}'s long-term strategy, vision, and upcoming initiatives?"
    }

    tasks = [research_assistant(question,context, company_name, company_domain, lead_name, lead_title) for question in questions.values()]
    results = await asyncio.gather(*tasks)
    return {"basic_info": results}

async def basic_info_summariser(state: CompanyResearchState):
    context_raw = state["basic_info"]

    prompt_raw = """
        You are tasked with creating a concise validator paragraph for company identification. Your output should:
        Include ONLY these key elements:
        Company domain (website)
        2-3 key executive names with titles
        office locations
        Primary specialization/service
        Employee count range
        Year founded
        Any other relevant information that you feel is important
        Format Rules:
        Maximum 60 words
        One concise paragraph
        Focus on unique identifiers
        No additional context or details.
            """
    llm = ChatGoogleGenerativeAI(model="gemini-1.5-flash",temperature=0.2)
    prompt = SystemMessage(content=prompt_raw)

    human_prompt = HumanMessage(content=f"""
        Context: {context_raw} 
      """)

    answer = await llm.ainvoke([prompt,human_prompt])
    context = answer.content

    return {"company_info_summarised": context}

async def generate_questions(state: CompanyResearchState):
    prompt = open("REDACTED.txt","r").read()
    prompt = prompt.format(
        context = state["company_info_summarised"],
        company_name=state["company_name"],
        product_name=state["product_name"],
        product_description=state["product_description"],
        product_features="\n".join(state["key_features"])
        )

    llm = ChatOpenAI(model="o1-mini",temperature=1)
    response = await llm.ainvoke([HumanMessage(content=prompt)])

    try:
        questions_data = parse_json_safely(response.content)
        if not questions_data["questions"]:
            print("Warning: No valid questions found in response")
    except Exception as e:
        print(f"Error processing response: {e}")
        questions_data = {"questions": []}

    questions = Questions(questions=questions_data["questions"])
    
    # Print questions if needed
    for i, question in enumerate(questions.questions, 1):
        print(f"{i}. {question}")
        
    return {"questions": questions}  # Return the Questions model

async def research_phase(state: CompanyResearchState):
    context = state["company_info_summarised"]
    
    # Add error handling and logging
    try:
        tasks = [
            research_assistant(
                question=question, 
                context=context,
                company_name=state["company_name"],
                company_domain=state["company_domain"],
                lead_name=state["lead_name"],
                lead_title=state["lead_title"]
            ) 
            for question in state["questions"].questions
        ]
        results = await asyncio.gather(*tasks)
        return {"research_results": results}
    except Exception as e:
        logger.error(f"Error in research phase: {e}")
        raise

graph_builder = StateGraph(CompanyResearchState)
graph_builder.add_node("generate_basic_info",generate_basic_info)           
graph_builder.add_node("basic_info_summariser", basic_info_summariser)
graph_builder.add_node("generate_questions",generate_questions)
graph_builder.add_node("research",research_phase)

graph_builder.add_edge(START,"generate_basic_info")
graph_builder.add_edge("generate_basic_info","basic_info_summariser")
graph_builder.add_edge("basic_info_summariser","generate_questions")
graph_builder.add_edge("generate_questions","research")
graph_builder.add_edge("research",END)

graph = graph_builder.compile()

def clean_sources(sources: List[ResearchResponse]):
    responses = []
    for response in sources:
        inner_sources = []
        for source in response.sources:
            if source.url != "" and source.reason != "":
                inner_sources.append(source)
        responses.append(ResearchResponse(question=response.question,answer=response.answer,sources=inner_sources))
    return responses

async def research_endpoint(company_data: CompanyResearchInput) -> CompanyResearchData:
    logger.info(f"Researching {company_data}")
    result = await graph.ainvoke({
        "company_name": company_data.company_name,
        "company_description": company_data.company_description,
        "product_name": company_data.product_name,
        "product_description": company_data.product_description,
        "company_domain": company_data.company_domain,
        "key_features": company_data.key_features,
        "lead_name": company_data.lead_name,
        "lead_title": company_data.lead_title,
        "basic_info": [],
        "research_results": [],
        "questions": None,
        "company_info_summarised": None,
        "final_synthesis": None
    })

    basic_info: List[ResearchResponse] = clean_sources(result["basic_info"])
    research_results: List[ResearchResponse] = clean_sources(result["research_results"])

    # Create output using the result directly since it's already structured
    output = CompanyResearchData(
        basic_info=[response.model_dump() for response in basic_info],
        research_results=[response.model_dump() for response in research_results],
        context=company_data.context
    )

    data = output.model_dump()

    print("Saving to company_research_data")
    save_email_data_url = f"{NEST_API_BASE}/leads/research"
    await asyncio.sleep(2)

    async with aiohttp.ClientSession() as session:
        async with session.post(save_email_data_url, json=data) as response:
            resp = await response.json()
            print(resp)
    
    logger.info(f"Research done for {company_data.company_name}")
    return result