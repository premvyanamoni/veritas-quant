import os
import langchain
from psycopg_pool import AsyncConnectionPool
from langgraph.checkpoint.postgres.aio import AsyncPostgresSaver
from langgraph.graph import StateGraph, END
from langgraph.types import interrupt, Command
from langchain_voyageai import VoyageAIEmbeddings
from langchain_community.cache import RedisSemanticCache
from langchain_core.messages import SystemMessage, HumanMessage
from tavily import TavilyClient

# Internal Modules
from state import AgentState
from vector_store import search_private_data

# --- 1. CONFIGURATION ---
DB_URI = "postgresql://admin:password@postgres:5432/langgraph_checkpoint?sslmode=disable"
REDIS_URL = "redis://redis:6379"

# --- 2. DATABASE INITIALIZATION (Pure Sync) ---
# This creates the checkpoint tables if they don't exist
# Using pure SQL to avoid any async complexity at import time
def bootstrap_db():
    print("--- POSTGRES: Starting Table Setup ---")
    try:
        import psycopg
        conn = psycopg.connect(DB_URI)
        cur = conn.cursor()
        
        # Create the checkpoint tables exactly as LangGraph expects them
        # These are the standard tables that AsyncPostgresSaver uses
        cur.execute("""
            CREATE TABLE IF NOT EXISTS checkpoint_writes (
                thread_id TEXT NOT NULL,
                checkpoint_ns TEXT NOT NULL,
                checkpoint_id TEXT NOT NULL,
                parent_checkpoint_id TEXT,
                checkpoint BYTEA NOT NULL,
                metadata BYTEA,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (thread_id, checkpoint_ns, checkpoint_id)
            )
        """)
        
        cur.execute("""
            CREATE TABLE IF NOT EXISTS checkpoint_blobs (
                thread_id TEXT NOT NULL,
                checkpoint_ns TEXT NOT NULL,
                blob_id TEXT NOT NULL,
                blob BYTEA NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                PRIMARY KEY (thread_id, checkpoint_ns, blob_id)
            )
        """)
        
        conn.commit()
        cur.close()
        conn.close()
        print("--- POSTGRES: Checkpoint tables ready! ---")
    except Exception as e:
        print(f"--- POSTGRES SETUP: {e} (will retry on runtime if needed) ---")

# Try to bootstrap, but don't fail if it can't connect yet
try:
    bootstrap_db()
except Exception as e:
    print(f"--- POSTGRES: Deferred initialization ({e}) ---")

# --- 3. ASYNC CONNECTION POOL & CACHE ---
# Lazy initialization: The pool will be created when first accessed
# This avoids "AsyncConnectionPool open with no running loop" errors
_connection_pool = None
_checkpointer = None

async def get_connection_pool():
    global _connection_pool
    if _connection_pool is None:
        _connection_pool = AsyncConnectionPool(conninfo=DB_URI, min_size=5, max_size=20)
    return _connection_pool

async def get_checkpointer():
    global _checkpointer
    if _checkpointer is None:
        pool = await get_connection_pool()
        _checkpointer = AsyncPostgresSaver(pool)
    return _checkpointer

embeddings = VoyageAIEmbeddings(
    model=os.getenv("VOYAGE_MODEL", "voyage-3.5-lite"),
)
langchain.llm_cache = RedisSemanticCache(
    redis_url=REDIS_URL, 
    embedding=embeddings,
    score_threshold=0.95
)

# --- 4. TOOLS & MODELS ---
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))

from langchain_anthropic import ChatAnthropic
llm = ChatAnthropic(model=os.getenv("ANTHROPIC_MODEL", "claude-haiku-4-5-20251001"), temperature=0)

async def search_finance_data(ticker: str, iteration: int):
    queries = [
        f"latest 2026 financial news and earnings for {ticker}",
        f"{ticker} stock bull vs bear case 2026",
        f"{ticker} revenue growth and debt analysis 2026"
    ]
    query_idx = min(iteration, len(queries) - 1)
    search_result = tavily.search(query=queries[query_idx], search_depth="advanced")
    
    context = ""
    for result in search_result['results']:
        context += f"\nSource: {result['url']}\nContent: {result['content']}\n"
    return context

# --- 5. NODES ---

async def researcher_node(state: AgentState):
    ticker = state["ticker"]
    count = state.get("loop_count", 0)
    
    public_data = await search_finance_data(ticker, count)
    private_data = search_private_data(ticker)
    private_context = "\n".join(private_data)
    
    prompt = (
        f"You are a Research Assistant. I have two sources for {ticker}:\n\n"
        f"1. INTERNAL DATA: {private_context}\n"
        f"2. PUBLIC NEWS: {public_data}\n\n"
        "Summarize key trends, especially internal projects like 'Neural Ring'."
    )
    response = await llm.ainvoke(prompt)
    
    return {
        "research_notes": [response.content],
        "current_status": "research_complete",
        "loop_count": count + 1
    }

async def analyst_node(state: AgentState):
    raw_notes = state.get("research_notes", [])
    research_context = "\n".join([str(n) for n in raw_notes])
    
    system_prompt = (
        "You are a Senior Equity Analyst. Write a structured Investment Memo: "
        "1. Executive Summary, 2. Key Bull Case, 3. Key Bear Case."
    )
    
    response = await llm.ainvoke([
        SystemMessage(content=system_prompt),
        HumanMessage(content=f"Ticker: {state['ticker']}\nNotes:\n{research_context}")
    ])
    
    return {"memo": response.content, "current_status": "analysis_complete"}

async def critic_node(state: AgentState):
    memo = state["memo"]
    prompt = f"Review this memo. If low quality, respond 'REJECT: [reason]'. Else 'ACCEPT'.\n\n{memo}"
    response = await llm.ainvoke(prompt)
    return {"feedback": response.content.strip(), "current_status": "critique_complete"}

def human_review_node(state: AgentState):
    """
    PAUSE POINT: Execution stops here until the user provides feedback in the UI.
    """
    print("--- PAUSING FOR HUMAN REVIEW ---")
    
    # Surface current state to the Chainlit UI
    review_data = {
        "action": "review_memo",
        "memo": state["memo"],
        "critic_feedback": state.get("feedback", "")
    }
    
    # The 'interrupt' function triggers a state save and wait in LangGraph 2026
    user_input = interrupt(review_data)
    
    if user_input.lower() in ["ok", "approved", "yes", "accept"]:
        return Command(goto=END)
    else:
        return Command(
            goto="analyst", 
            update={"feedback": f"Human: {user_input}", "current_status": "revising"}
        )

def should_continue(state: AgentState):
    if state.get("loop_count", 0) >= 3:
        return "human_review"
    if "REJECT" in state.get("feedback", ""):
        return "researcher"
    return "human_review"

# --- 6. GRAPH CONSTRUCTION ---

builder = StateGraph(AgentState)

builder.add_node("researcher", researcher_node)
builder.add_node("analyst", analyst_node)
builder.add_node("critic", critic_node)
builder.add_node("human_review", human_review_node)

builder.set_entry_point("researcher")
builder.add_edge("researcher", "analyst")
builder.add_edge("analyst", "critic")

builder.add_conditional_edges(
    "critic",
    should_continue,
    {
        "researcher": "researcher",
        "human_review": "human_review"
    }
)

# --- 7. EXPORT COMPILED GRAPH ---
# First compile without checkpointer (will be added at runtime)
_base_graph = builder.compile()

# Create an async wrapper that initializes the graph with checkpointer
async def get_graph():
    """Get the graph with proper async checkpointer initialization"""
    checkpointer = await get_checkpointer()
    # Recompile with checkpointer
    return builder.compile(checkpointer=checkpointer)

# For synchronous imports, provide the base graph
# It will be replaced with async version when used
app_graph = _base_graph