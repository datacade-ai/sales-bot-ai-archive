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
import json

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
        "about": f"What does {company_name} do, its main products and services and when was it founded?",
        #"specialties": f"What are {company_name}'s main products, services and expertise?",
        "competitors": f"Who are {company_name}'s main competitors?",
        "funding": f"What is {company_name}'s funding history, investors?",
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
        #company_description=state["company_description"],
        product_name=state["product_name"],
        product_description=state["product_description"],
        product_features="\n".join(state["key_features"])
        #basic_info="\n".join([info.answer for info in state["basic_info"]])
        )
    llm = ChatOpenAI(model="o1-preview",temperature=1)
    response = await llm.ainvoke([HumanMessage(content=prompt)])
    
    def parse_questions_safely(content):
        try:
            # Try to parse the JSON content
            data = json.loads(content)
            
            # Check if the response has the expected structure
            if isinstance(data, dict) and "questions" in data and isinstance(data["questions"], list):
                return data
            
            # If response is a list directly, convert to expected format
            if isinstance(data, list):
                return {"questions": data}
                
            # If we get unexpected format, create default structure
            print("Warning: Unexpected response format. Converting to standard format.")
            if isinstance(data, dict):
                # Extract any list values from the dict
                for value in data.values():
                    if isinstance(value, list):
                        return {"questions": value}
            
            # If no valid questions found, return empty list
            return {"questions": []}
            
        except json.JSONDecodeError as e:
            print(f"Error parsing JSON response: {e}")
            # If JSON parsing fails, try to extract questions using regex
            try:
                import re
                # Look for text that appears to be questions
                questions = re.findall(r'"([^"]*\?)"', content)
                if questions:
                    return {"questions": questions}
            except Exception as regex_error:
                print(f"Error extracting questions with regex: {regex_error}")
            
            return {"questions": []}
        except Exception as e:
            print(f"Unexpected error processing response: {e}")
            return {"questions": []}

    # Use the safe parser
    #print(response.content)

    try:
        questions_data = parse_questions_safely(response.content)
        if not questions_data["questions"]:
            print("Warning: No valid questions found in response")
    except Exception as e:
        print(f"Error processing response: {e}")
        questions_data = {"questions": []}

    # Parse the JSON string from the response content
    questions_data = json.loads(response.content)

    questions = Questions(questions=questions_data["questions"])
    
    # Print questions if needed
    for i, question in enumerate(questions.questions, 1):
        print(f"{i}. {question}")
        
    return {"questions": questions}  # Return the Questions model

async def research_phase(state: CompanyResearchState):
    # Convert basic_info to string context
    context = state["basic_info"]
    tasks = [research_assistant(question, context) for question in state["questions"].questions]
    results = await asyncio.gather(*tasks)
    return {"research_results": results}

graph_builder = StateGraph(CompanyResearchState)
graph_builder.add_node("generate_basic_info",generate_basic_info)
graph_builder.add_node("generate_questions",generate_questions)
graph_builder.add_node("research",research_phase)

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
        "company_domain": company_data.company_domain,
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
    print("data: ", data)
    save_email_data_url = f"{NEST_API_BASE}/leads/research"
    await asyncio.sleep(10)
    async with aiohttp.ClientSession() as session:
        async with session.post(save_email_data_url,json=data) as response:
            await response.text()

    return result