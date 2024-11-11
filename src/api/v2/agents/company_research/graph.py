import json
import openai
import os
from dotenv import load_dotenv
from datetime import datetime
import aiohttp
import asyncio
from typing import List, Dict
from .dto.company_models import (
    CompanyInfo,
    AboutInfo,
    CompanyResearchInput,
    SpecialtyInfo,
    CompetitorInfo,
    FundingInfo,
    NewsInfo,
    KeyFiguresInfo,
    CustomersInfo,
    InfoWithConfidence
)
from .tools.get_webpage import get_webpage, Input
from src.logging import get_logger

logger = get_logger()

load_dotenv()

client = openai.OpenAI(api_key=os.getenv("OPENAI_API_KEY"))
SERPER_API_KEY = os.getenv('SERPER_API_KEY')
HEADERS = {
    'X-API-KEY': SERPER_API_KEY,
    'Content-Type': 'application/json'
}
SERPER_URL = 'https://example.invalid'

def generate_queries(company_data: CompanyResearchInput):
    """Generate search queries for different information categories"""
    company_name = company_data.product
    
    return {
        "about": [
            f'"{company_name}" company about us',
            f'"{company_name}" linkedin'
        ],
        "specialties": [
            f'"{company_name}" specialties expertise',
            f'"{company_name}" main products services'
        ],
        "competitors": [
            f'"{company_name}" main competitors',
            f'"{company_name}" market competitors analysis'
        ],
        "funding": [
            f'"{company_name}" funding rounds investment',
            f'"{company_name}" investors funding history'
        ],
        "news": [
            f'"{company_name}" latest news',
            f'"{company_name}" recent developments'
        ],
        "key_figures": [
            f'"{company_name}" leadership team linkedin',
            f'"{company_name}" company founders'
        ],
        "customers": [
            f'"{company_name}" case studies customers',
            f'"{company_name}" customer success stories'
        ]
    }

# Add logging to API calls
async def search_query(session, query):
    """Async function to perform a single search"""
    try:
        search_params = {
            "q": query,
            "num": 2,
            "gl": "us",
            "hl": "en"
        }
        
        async with session.post(
            SERPER_URL,
            json=search_params
        ) as response:
            json_response = await response.json()
            results = json_response.get('organic', [])
            return {
                "query": query,
                "results": results
            }
        
    except Exception as e:
        return {"query": query, "results": []}

async def search_category(session, company_data: CompanyResearchInput, category: str):
    """Async search function for a category"""
    
    queries = generate_queries(company_data)[category]
    
    tasks = [search_query(session, query) for query in queries]
    results = await asyncio.gather(*tasks)
    return results

async def scrape_category_content(company_name: str, search_results: List[Dict], category: str) -> List[Dict]:
    """Scrape content from URLs for any category"""
    
    questions = {
        "about": f"What is {company_name}'s business description and when was it founded?",
        "specialties": f"What are {company_name}'s main products, services and expertise?",
        "competitors": f"Who are {company_name}'s main competitors?",
        "funding": f"What is {company_name}'s funding history and investors?",
        "news": f"What are the recent developments and news about {company_name}?",
        "key_figures": f"Who are the key executives and leaders at {company_name}?",
        "customers": f"Who are {company_name}'s main customers and case studies?"
    }
    
    for result_group in search_results:
        
        for item in result_group.get('results', []):
            url = item.get('link', '')
            
            try:
                webpage_input = Input(
                    url=url,
                    question=questions[category]
                )
                content = await get_webpage(webpage_input)
                item['scraped_content'] = content  # Add scraped content to each result

            except Exception as e:
                logger.error(f"Error scraping URL: {str(e)}")
    
    return search_results

async def process_category(session, company_name: str, category: str, search_results: List[Dict], company_summary=None, processed_urls=None):
    """Process a single category concurrently"""
    try:
        if processed_urls is None:
            processed_urls = {}
            
        # Scrape content
        search_results_with_content = await scrape_category_content(company_name, search_results, category)
        
        prompt = get_prompt(category, company_name, search_results_with_content, company_summary)
                
        # Map categories to their corresponding models
        category_models = {
            "about": AboutInfo,
            "specialties": SpecialtyInfo,
            "competitors": CompetitorInfo,
            "funding": FundingInfo,
            "news": NewsInfo,
            "key_figures": KeyFiguresInfo,
            "customers": CustomersInfo
        }
        
        response = await asyncio.to_thread(
            client.beta.chat.completions.parse,
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Extract structured information about the company."},
                {"role": "user", "content": prompt}
            ],
            response_format=category_models[category]
        )

        parsed_result = response.choices[0].message.parsed
        return category, parsed_result
        
    except Exception as e:
        return category, None

def get_prompt(category, company_name, search_results, company_summary=None):
    """Generate appropriate prompt based on category"""
    # Format scraped content for the prompt
    about_text = "\nBaseline Company Information:\n"
    category_text = "\nCategory-specific Information:\n"
    
    for result_group in search_results:
        for item in result_group.get('results', []):
            if 'scraped_content' in item:
                if 'about us' in result_group.get('query', '').lower():
                    about_text += f"\nFrom {item['link']}:\n{item['scraped_content']}\n"
                else:
                    category_text += f"\nFrom {item['link']}:\n{item['scraped_content']}\n"

    prompts = {
        "about": f"""Based on these search results and the following scraped webpage contents:
{category_text}
Please provide:
1. A two to three line description about {company_name}, the language must be simple, concise and to the point. No jargons. And an exact description of what the company does. 
2. Their founding year
3. A comprehensive summary of their core business including any analysis and statistics mentioned (This will be used as context for other analyses)

Include confidence score (0-1) for each piece of information and references (URLs).
Return as JSON: {{
    "description": {{
        "text": "two to three lines",
        "confidence": 0.XX,
        "references": ["url1", "url2"]
    }},
    "founding_year": {{
        "value": YYYY,
        "confidence": 0.XX,
        "references": ["url1", "url2"]
    }},
    "summary": {{
        "text": "Detailed summary of the company's core business including any analysis and statistics mentioned",
        "confidence": 0.XX,
        "references": ["url1", "url2"]
    }}
}}""",
        
        "specialties": f"""Based on these search results and the following information:

Company Summary: {company_summary}

{category_text}

List the main specialties/expertise of {company_name}. The about text provides a baseline description of the company. Any information that is goes against the about text is not relevant and must be discarded. For instance, if the about text says {company_name} is a software company, then specialties about other non-software products should be discarded.

Use the company summary to verify if the specialty is indeed related to the company. 

Posting no results is better than posting false results.

Include confidence score (0-1) for each specialty and references. Include top 5 specialties and no more, if there are less than 5, do not force it. Only inlcude results with a confidence score of 0.8 or higher.
Return as JSON: {{
    "specialties": [
        {{
            "specialty": "specialty1",
            "confidence": 0.XX,
            "references": ["url1", "url2"]
        }}
    ]
}}""",
        
        "competitors": f"""Based on these search results and the following information:

Company Summary: {company_summary}

{category_text}

List the top 5 main competitors of {company_name}. The company summary provides a baseline description of the company. For instance, if the company summary says {company_name} is a services company specializing in cloud computing, then competitors in the finance industry or software companies providing different services should be discarded.

Use the company summary to verify if the competitor is indeed related to the company. 

Posting no results is better than posting false results.

Include confidence score (0-1) for each competitor and references. Only include results with a confidence score of 0.8 or higher.
Return as JSON: {{
    "competitors": [
        {{
            "name": "competitor1",
            "confidence": 0.XX,
            "references": ["url1", "url2"]
        }}
    ]
}}""",
        
        "funding": f"""Based on these search results and the following information:

Company Summary: {company_summary}

{category_text}

Provide funding information for {company_name}. The about text provides a baseline description of the company. Any information that is goes against the about text is not relevant and must be discarded. 

Include confidence score (0-1) for each piece of information and references. Only include results with a confidence score of 0.8 or higher.

Posting no results is better than posting false results.

Return as JSON: {{
    "total_funding": {{
        "amount": "amount",
        "confidence": 0.XX,
        "references": ["url1", "url2"]
    }},
    "latest_round": {{
        "details": "details",
        "confidence": 0.XX,
        "references": ["url1", "url2"]
    }},
    "key_investors": [
        {{
            "name": "investor1",
            "confidence": 0.XX,
            "references": ["url1", "url2"]
        }}
    ]
}}""",
        
        "news": f"""Based on these search results and the following information:

Company Summary: {company_summary}

{category_text}

Provide 3 most recent significant developments about {company_name} in chronological order. If the dates are not recent, discard the news item. If the news seems to be not about the company, discard the news item. Use the about text to verify if the company mentioned in the news item is indeed {company_name}.

Use the company summary to verify if the news item is indeed related to the company. Only include results with a confidence score of 0.8 or higher.

Important: 
1. Convert any relative dates (e.g., "2 days ago", "last week") to actual dates (YYYY-MM-DD format), the current date is {datetime.now().strftime("%Y-%m-%d")}. If you cannot find the date, discard the news item.
2. Sort news by date with most recent first
3. Include confidence score (0-1) for each news item
4. For each reference URL, include its publication date
5. A news item can be any news relevant to the company, not just press releases. A funding round announcement is also news. Growth milestones are also news. Product launches are also news. New hires are also news.

Posting no results is better than posting false results.

Return as JSON: {{
    "recent_news": [
        {{
            "news": "news1",
            "confidence": 0.XX,
            "references": [
                {{
                    "url": "url1",
                    "date": "YYYY-MM-DD"  # Convert relative dates to actual dates
                }},
                {{
                    "url": "url2",
                    "date": "YYYY-MM-DD"
                }}
            ]
        }}
    ]
}}""",
        
        "key_figures": f"""Based on these search results and the following information:

Company Summary: {company_summary}

{category_text}

Identify the top 3 key figures in {company_name}. Using the category text to identify the key figures.

Only include results with a confidence score of 0.8 or higher.

Focus on finding:
1. CEO/Founder(s)
2. Other C-level executives
3. Senior leadership team members
4. Key directors or managers
5. Include only top 3 key figures and no more

Return as JSON: {{
    "key_figures": [
        {{
            "name": "Person Name",
            "title": "Current Title",
            "confidence": 0.XX,
            "references": ["url1", "url2"]
        }}
    ]
}}""",
        
        "customers": f"""Based on these search results and the following information:

Company Summary: {company_summary}

{category_text}

Identify the top 5 key customers of {company_name}. The about text provides a baseline description of the company. The customers must be of the {company_name}'s main products or services. If their is ambiguity, discard the customer.

Only include results with a confidence score of 0.6 or higher.

The customer must be a company, not an individual. (ignore b2c customers). A customer is a company who has used the product or service. There should be no ambiguity in the customer.
A customer is not just a person who has talked about the company on LinkedIn. They must be a company who has used the product or service.

Posting no results is better than posting false results.

Focus on:
1. Notable customer companies
2. Decision makers who implemented the solution
3. Customer success stories

Return as JSON: {{
    "key_customers": [
        {{
            "name": "Person Name/Customer Name",
            "title": "Current Title",
            "customer_company": "Company Name",
            "confidence": 0.XX,
            "references": ["url1", "url2"]
        }}
    ]
}}""",
    }
    
    return prompts.get(category, "") + f"\n\nSearch results: {json.dumps(search_results)}"

async def company_research(company_data: CompanyResearchInput):
    
    company_info = CompanyInfo(
        company_name=company_data.product,
        search_timestamp=datetime.now().isoformat(),
        website="APOLLO_PLACEHOLDER",
        linkedin="APOLLO_PLACEHOLDER",
        about=AboutInfo(
            description=InfoWithConfidence(text="", confidence=0, references=[]),
            founding_year=InfoWithConfidence(text="", confidence=0, references=[]),
            summary=InfoWithConfidence(text="", confidence=0, references=[])
        ),
        specialties=[],
        key_competitors=[],
        funding_information=FundingInfo(
            total_funding=InfoWithConfidence(text="", confidence=0, references=[]),
            latest_round=InfoWithConfidence(text="", confidence=0, references=[]),
            key_investors=[]
        ),
        recent_news=[],
        key_figures=[],
        key_customers=[]
    )
    
    categories = ["about", "specialties", "competitors", "funding", "news", "key_figures", "customers"]
    
    processed_urls = {}  # Dictionary to store already processed URLs
    
    async with aiohttp.ClientSession(headers=HEADERS) as session:
        # 1. Process about section first
        about_search_results = await search_category(session, company_data, "about")
        about_with_content = await scrape_category_content(company_data.product, about_search_results, "about")
        
        # Get prompt and process without re-scraping
        prompt = get_prompt("about", company_data.product, about_with_content)

        
        about_result = await asyncio.to_thread(
            client.beta.chat.completions.parse,
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": "Extract structured information about the company."},
                {"role": "user", "content": prompt}
            ],
            response_format=AboutInfo
        )
        
        # Update company_info with about results
        if about_result and about_result.choices and about_result.choices[0].message.parsed:
            about_info = about_result.choices[0].message.parsed
            company_info.about = about_info  # Add this line to update the about section
            company_summary = about_info.summary.text
        else:
            company_summary = "No summary available"
        
        # 2. Process remaining categories
        tasks = []
        for category in categories[1:]:  # Skip 'about' since it's already processed
            search_results = await search_category(session, company_data, category)
            tasks.append(
                process_category(
                    session, 
                    company_data.product, 
                    category, 
                    search_results, 
                    company_summary,
                    processed_urls
                )
            )
        
        # Wait for all tasks to complete
        results = await asyncio.gather(*tasks)
        
        # Process results and update company_info
        for category, result in results:
            if result:
                if category == "specialties":
                    company_info.specialties = result.specialties
                elif category == "competitors":
                    company_info.key_competitors = result.competitors
                elif category == "funding":
                    company_info.funding_information = result
                elif category == "news":
                    company_info.recent_news = result.recent_news
                elif category == "key_figures":
                    company_info.key_figures = result.key_figures
                elif category == "customers":
                    company_info.key_customers = result.key_customers
    
    return company_info