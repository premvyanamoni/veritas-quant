from dotenv import load_dotenv
load_dotenv()

from fastapi import FastAPI  # noqa: E402
from langfuse import observe, Langfuse  # noqa: E402

from veritas_quant.agents import app_graph  # noqa: E402

# 2. Initialize the main client
# (Even with decorators, we keep this for flushing data)
langfuse = Langfuse()

app = FastAPI(title="Veritas-Quant AI")

@app.on_event("startup")
async def startup_event():
    print("🚀 Starting Veritas-Quant API...")

@app.get("/")
@observe() # This decorator creates the Trace automatically
async def health_check():
    """
    Standard health check.
    @observe() will capture the input, output, and latency.
    """
    # Optional: Add custom tags or metadata to the trace
    langfuse.update_current_span(
        name="HealthCheck",
        metadata={"env": "development", "user": "Prem"}
    )

    return {
        "status": "online",
        "project": "Veritas-Quant",
        "version": "0.1.0"
    }

@app.post("/research/{ticker}")
@observe()
async def run_research(ticker: str):
    # Initialize EVERY key in your AgentState
    initial_state = {
        "ticker": ticker,
        "research_notes": [],      # Start with an empty list
        "feedback": "",            # No feedback yet
        "memo": "",                # No memo yet
        "current_status": "started",
        "loop_count": 0            # Explicitly start at 0
    }

    # Run the compiled graph
    # Note: using 'config' allows for checkpointing/thread IDs later
    result = await app_graph.ainvoke(
        initial_state,
        config={"configurable": {"thread_id": ticker}}
    )

    return result
# 3. Best Practice: Ensure all traces are sent before the server stops
@app.on_event("shutdown")
def shutdown_event():
    langfuse.flush()

if __name__ == "__main__":
    import uvicorn
    # Use the same port we discussed
    uvicorn.run(app, host="0.0.0.0", port=8000)
