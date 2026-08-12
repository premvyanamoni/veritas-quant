import pytest
from deepeval import assert_test
from deepeval.metrics import FaithfulnessMetric
from deepeval.test_case import LLMTestCase
from deepeval.models import GeminiModel
from veritas_quant.agents import app_graph # Import your actual graph

@pytest.mark.asyncio
async def test_neural_ring_faithfulness():
    # 1. Initialize the Gemini Judge
    # This tells DeepEval to use Gemini for the scoring logic
    gemini_judge = GeminiModel(
        # It will automatically find GOOGLE_API_KEY in your .env
    )

    # 1. SETUP: The input we'll send to the graph
    ticker = "AAPL"
    initial_state = {
        "ticker": ticker,
        "research_notes": [],
        "feedback": "",
        "memo": "",
        "current_status": "started",
        "loop_count": 0
    }

    # 2. EXECUTION: Run your actual production graph
    result = await app_graph.ainvoke(initial_state)
    actual_output = result["memo"] if isinstance(result["memo"], str) else str(result["memo"])

    # Flatten and convert research_notes to strings (keep as list)
    raw_notes = result["research_notes"] if isinstance(result["research_notes"], list) else []
    processed_notes = []
    for note in raw_notes:
        if isinstance(note, list):
            processed_notes.extend([str(n) for n in note])
        else:
            processed_notes.append(str(note))
    retrieval_context = processed_notes

    # 3. METRIC: Faithfulness (Did it hallucinate?)
    # Threshold 0.7 means it must be 70% factually grounded to pass
    metric = FaithfulnessMetric(threshold=0.7, model=gemini_judge)

    test_case = LLMTestCase(
        input=f"Financial research for {ticker}",
        actual_output=actual_output,
        retrieval_context=retrieval_context
    )

    # 4. ASSERT: This will fail if the AI hallucinates or ignores private data
    assert_test(test_case, [metric])
