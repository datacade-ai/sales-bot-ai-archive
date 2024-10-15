import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from bs4 import BeautifulSoup
from bs4.element import Comment
import urllib.request
import os
import logging
import requests
import aiohttp
import asyncio

logger = logging.getLogger(__name__)


def google_search(search_term, api_key, cse_id, **kwargs):
    service = build("customsearch", "v1", developerKey=api_key)
    res = service.cse().list(q=search_term, cx=cse_id, **kwargs).execute()
    if "items" in res:
        return res["items"]
    else:
        return []

def tag_visible(element):
    if element.parent.name in ['style', 'script', 'head', 'title', 'meta', '[document]']:
        return False
    if isinstance(element, Comment):
        return False
    return True


def text_from_html(body):
    soup = BeautifulSoup(body, 'html.parser')
    texts = soup.findAll(string=True)
    visible_texts = filter(tag_visible, texts)
    return u" ".join(t.strip() for t in visible_texts)

async def gather_online_sources(search_results,max_length=10000):
    text=''
    for result in search_results:
        try:
            print(result["link"])
            async with aiohttp.ClientSession() as session:
                async with session.get(result["link"], headers={'User-Agent': "Magic Browser"}) as response:
                    content = await response.text()
                    text1 = text_from_html(content)
            if (len(text.split()) + len(text1.split())) < max_length:
                text = text + text1
        except:
            print("An exception occurred")
    return text

def calculate_search_term(recipient_organization,recipient_employee_name):
    return recipient_organization + recipient_employee_name


async def gather_online_sources_wrapper(info,max_length=10000,num=5):
    GOOGLE_SEARCH_API_KEY = os.environ.get('GOOGLE_SEARCH_API_KEY')
    GOOGLE_SEARCH_CSE_ID = os.environ.get('GOOGLE_SEARCH_CSE_ID')
    search_term = info["recipient_organization"] + ' ' + info["recipient_employee_name"]
    search_results = google_search(
                search_term, GOOGLE_SEARCH_API_KEY, GOOGLE_SEARCH_CSE_ID, num=num)
    
    return await gather_online_sources(search_results,max_length=max_length)


async def gather_online_sources_wrapper1(info,max_length=10000,num=5):
    logger.info("enter gather_online_sources_wrapper1")
    search_term = info["recipient_organization"] + ' ' + info["recipient_employee_name"]
    links = await serper_to_links(search_term,num=num)

    return await gather_online_sources1(links,max_length=max_length)

async def gather_online_sources1(links,max_length=10000):
    text=''
    for i in links:
        try:
            print(i)
            async with aiohttp.ClientSession() as session:
                async with session.get(i, headers={'User-Agent': "Magic Browser"}, timeout=10) as response:
                    content = await response.text()
            text1= text_from_html(content)
            if (len(text.split()) + len(text1.split())) < max_length:
                text = text + text1
        except BaseException as e:
            print("An exception occurred", e)
    return text

async def serper_to_links(q,num=5):
    SERPER_API_KEY = os.environ.get('SERPER_API_KEY')
    url = "https://example.invalid"

    payload = json.dumps({
      "q": q,
    })
    headers = {
      'X-API-KEY': SERPER_API_KEY,
      'Content-Type': 'application/json'
    }

    async with aiohttp.ClientSession() as session:
        async with session.post(url, headers=headers, data=payload) as response:
            response_text = await response.json()
    
    sr = response_text["organic"][:num]
    l = []
    for i in sr:
        l.append(i["link"])
    return l