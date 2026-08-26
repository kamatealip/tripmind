from langchain_core.language_models import LLM
import os 
import certifi
from dotenv import load_dotenv


load_dotenv()

os.environ['SSL_CERT_FILE'] = certifi.where()
os.environ["REQUESTS_CA-BUNDLE"] = certifi.where()

from typing import TypedDict, Annotated

import operator
import uuid

import psycopg
from psycopg.rows import dict_row

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import (
    AnyMessage,
    HumanMessage,
    AIMessage,
    SystemMessage
)

from langchain_google_genai import ChatGoogleGenerativeAI
from tools.tavily_tool import tavily_search
from tools.flight_tool import search_flights



def get_database_url():
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise ValueError(
            "DATABASE URL is missing. Please add Your render postgresql. External DataBase URL to .env"
        )
        
    if "sslmode" not in database_url:
        
        seperator = "&" if "?" in database_url else "?"
        database_url = f"{database_url}{seperator}sslmode=require"
        
    return database_url

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
if not GEMINI_API_KEY:
    raise ValueError("Google gemini Api key is missing. Please add it to your .env file")

# ==========================
#      LLM
# =========================

llm = ChatGoogleGenerativeAI(
    model = "gemini-3.5-flash",
    api_key = GEMINI_API_KEY
)


# ==========================
#      State
# =========================
class TravelState(TypedDict):
    messages: Annotated[list[AnyMessage],operator.add]
    user_query: str
    flight_result: str
    hotel_result:str 
    itinerary: str 
    llm_calls:int
    
    

# ==========================
#      FLIGHT AGENT
# =========================

def flight_agent(state: TravelState):
    query = state['user_query']
    flight_data = search_flights(query)
    
    return {
        "flight_results": flight_data,
        "messages":[
            AIMessage(content="Flight results fetched")
        ],
        "llm_calls": state.get('llm_calls',0) + 1
    }