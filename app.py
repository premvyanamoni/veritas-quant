import chainlit as cl
import uuid
from langgraph.types import Command
from agents import app_graph, get_graph

# Global graph instance - will be initialized on first chat start
_graph_instance = None

async def ensure_graph():
    """Ensure the graph is initialized with checkpointer"""
    global _graph_instance
    if _graph_instance is None:
        _graph_instance = await get_graph()
    return _graph_instance

@cl.on_chat_start
async def start():
    thread_id = str(uuid.uuid4())
    cl.user_session.set("thread_id", thread_id)
    
    # Initialize graph with checkpointer
    graph = await ensure_graph()
    cl.user_session.set("graph", graph)
    
    await cl.Message(
        content="🚀 **Financial AI Agent Active.**\n\nEnter a stock ticker (e.g., AAPL) to begin research."
    ).send()

@cl.on_message
async def main(message: cl.Message):
    graph = cl.user_session.get("graph")
    thread_id = cl.user_session.get("thread_id")
    config = {"configurable": {"thread_id": thread_id}}
    
    # 1. Fetch current state and initialize final_state tracker
    current_state = await graph.aget_state(config)
    final_state = current_state.values or {} # Prevents NameError if stream fails
    
    is_paused = len(current_state.next) > 0
    
    async with cl.Step(name="AI Research Team"):
        if is_paused:
            # --- RESUME MODE ---
            # Command(resume=...) sends the user's text back to the 'interrupt' node
            async for event in graph.astream(
                Command(resume=message.content), 
                config=config, 
                stream_mode="values"
            ):
                final_state = event
        else:
            # --- START MODE ---
            ticker = message.content.upper().strip()
            initial_input = {
                "ticker": ticker,
                "research_notes": [],
                "feedback": "",
                "memo": "",
                "current_status": "started",
                "loop_count": 0
            }
            
            async for event in graph.astream(
                initial_input, 
                config=config, 
                stream_mode="values"
            ):
                final_state = event

    # 2. Check the NEW state for an Interrupt
    new_state = await graph.aget_state(config)
    
    if len(new_state.next) > 0:
        # The agent hit 'human_review' and is waiting for feedback
        await cl.Message(
            content=(
                f"### 🚦 Review Required for {final_state.get('ticker')}\n\n"
                f"{final_state.get('memo')}\n\n"
                "--- \n"
                "**Action Required:** Reply with **'Approved'** to finalize, "
                "or type your requested changes to send it back to the Analyst."
            )
        ).send()
    else:
        # The agent reached the END node (successfully finished)
        await cl.Message(
            content=f"## ✅ Final Investment Memo\n\n{final_state.get('memo')}"
        ).send()