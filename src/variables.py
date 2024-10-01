from dotenv import load_dotenv

load_dotenv()

import os

# OpenAI
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")

# MongoDB
MONGO_DBNAME = os.getenv("MONGO_DBNAME")
MONGO_USERNAME = os.getenv("MONGO_USERNAME")
MONGO_PASSWORD = os.getenv("MONGO_PASSWORD")
MONGO_HOST = os.getenv("MONGO_HOST")
MONGO_CONNECTION_STRING = f"https://example.invalid{MONGO_USERNAME}:{MONGO_PASSWORD}@{MONGO_HOST}"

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


