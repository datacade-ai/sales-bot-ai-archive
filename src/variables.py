from dotenv import load_dotenv
import os
import urllib.parse

load_dotenv()

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# DeepSeek
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL")

# MongoDBpy
MONGO_DBNAME = os.getenv("MONGO_DBNAME")
MONGO_USERNAME = os.getenv("MONGO_USERNAME")
MONGO_PASSWORD = os.getenv("MONGO_PASSWORD")
MONGO_HOST = os.getenv("MONGO_HOST")

# Encode username and password to handle special characters
encoded_username = urllib.parse.quote_plus(MONGO_USERNAME) if MONGO_USERNAME else ""
encoded_password = urllib.parse.quote_plus(MONGO_PASSWORD) if MONGO_PASSWORD else ""

MONGO_CONNECTION_STRING = f"https://example.invalid{encoded_username}:{encoded_password}@{MONGO_HOST}/{MONGO_DBNAME}?retryWrites=true&w=majority"

# Bounce Ban
BOUNCE_BAN_API_KEY = os.getenv("BOUNCE_BAN_API_KEY")

# Google Search
GOOGLE_SEARCH_API_KEY = os.getenv("GOOGLE_SEARCH_API_KEY")
GOOGLE_SEARCH_CSE_ID = os.getenv("GOOGLE_SEARCH_CSE_ID")

# Apollo
APOLLO_API_KEY = os.getenv("APOLLO_API_KEY")

# Nest
NEST_API_BASE = os.getenv("NEST_API_BASE")

# Zero Bounce
ZERO_BOUNCE_API_KEY = os.getenv("ZERO_BOUNCE_API_KEY")

# Serper
SERPER_API_KEY = os.getenv("SERPER_API_KEY")

# Prospeo
PROSPEO_API_KEY = os.getenv("PROSPEO_API_KEY")

# Anthropic
ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY")

# Langchain
LANGCHAIN_API_KEY = os.getenv("LANGCHAIN_API_KEY")

FINDYEMAIL_API_KEY = os.getenv("FINDYEMAIL_API_KEY")

# Research
RESEARCH_ENDPOINT = os.getenv("RESEARCH_ENDPOINT")
