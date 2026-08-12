# Veritas-Quant

Veritas-Quant is a multi-agent financial research assistant that turns a stock ticker into a structured, human-reviewed investment memo. Investment research is usually slow and fragmented — analysts manually piece together public news, internal notes, and market context before writing anything up. This project automates that pipeline end to end while keeping a human in the loop for final approval, aimed at equity research analysts, investment teams, and anyone who needs a fast, reviewable research brief.

The workflow is a small multi-agent graph rather than a single prompt, with each agent responsible for one step:

- **Researcher** — gathers public market news (Tavily) and private/internal context (LanceDB)
- **Analyst** — synthesizes findings into a structured investment memo
- **Critic** — reviews the memo for quality and factual grounding, sending it back to the Researcher on rejection
- **Human reviewer** — approves the final memo, or sends feedback back into the loop

## Current implementation status

This repository is in an early-stage prototype / demo stage.

What is implemented:

- LangGraph workflow for research, analysis, critique, and human review
- Chainlit chat UI for interactive user sessions
- FastAPI endpoint for research service access
- Tavily-powered public search integration
- LanceDB vector store for private/internal research data, embedded with Voyage AI
- Postgres + Redis setup for LangGraph checkpointing and caching
- Anthropic Claude (Haiku) as the production LLM for research, analysis, and critique
- DeepEval faithfulness test for output grounding

What is still demo-oriented:

- the private data is seeded with sample internal memos, not a real enterprise knowledge base
- the workflow is designed for demonstration and internal experimentation rather than hardened production deployment
- authentication, user roles, observability, monitoring, and governance are not yet implemented

## High-level architecture

```mermaid
flowchart TD
    A[User / Analyst] --> B[Chainlit UI]
    B --> C[LangGraph Agent Workflow]

    C --> D[Researcher Node]
    D --> E[Public News Search via Tavily]
    D --> F[Private Data Retrieval via LanceDB]

    D --> G[Analyst Node]
    G --> H[Investment Memo Draft]

    H --> I[Critic Node]
    I --> J{Memo quality check}
    J -->|Reject| K[Researcher Re-runs with feedback]
    J -->|Accept| L[Human Review Gate]
    L --> M{Approved?}
    M -->|No| K
    M -->|Yes| N[Final Memo Output]

    O[Postgres Checkpointer] --> C
    P[Redis Cache] --> D
    Q[Anthropic Claude Haiku] --> C
```

## System components

### Agent workflow

The core workflow is defined in [src/veritas_quant/agents.py](src/veritas_quant/agents.py) and uses a stateful graph:

- researcher: collects public and private context
- analyst: produces the draft investment memo
- critic: evaluates memo quality and requests revision if needed
- human_review: pauses for approval or feedback

### UI layer

The interactive chat interface is implemented in [src/veritas_quant/ui.py](src/veritas_quant/ui.py) with Chainlit. This lets a user ask for a company memo and continue the workflow through a human review loop.

### API layer

The FastAPI service in [src/veritas_quant/api.py](src/veritas_quant/api.py) exposes the research workflow as an API endpoint.

### Data layer

The project stores and retrieves private knowledge using [src/veritas_quant/vector_store.py](src/veritas_quant/vector_store.py) and [src/veritas_quant/ingest.py](src/veritas_quant/ingest.py).

- LanceDB is used for vector-based private document search
- sample confidential documents are preloaded for demo research

### Persistence and cache

The architecture includes:

- PostgreSQL for LangGraph checkpoints
- Redis for semantic caching
- Docker orchestration for the full stack in [docker-compose.yaml](docker-compose.yaml)

### Evaluation

The project includes a DeepEval faithfulness test in [tests/test_finance_agent.py](tests/test_finance_agent.py) to check whether final outputs are grounded in the research context.

## Tech stack

- Python 3.11+
- LangGraph
- LangChain
- FastAPI
- Chainlit
- Tavily
- LanceDB
- PostgreSQL
- Redis
- Anthropic Claude
- Voyage AI (embeddings)
- DeepEval
- Docker / Docker Compose

## Repository structure

- [src/veritas_quant/agents.py](src/veritas_quant/agents.py) — main LangGraph agent orchestration
- [src/veritas_quant/ui.py](src/veritas_quant/ui.py) — Chainlit user interface
- [src/veritas_quant/api.py](src/veritas_quant/api.py) — FastAPI app and health endpoint
- [src/veritas_quant/state.py](src/veritas_quant/state.py) — typed graph state definition
- [src/veritas_quant/vector_store.py](src/veritas_quant/vector_store.py) — vector database retrieval layer
- [src/veritas_quant/ingest.py](src/veritas_quant/ingest.py) — ingestion of sample private data
- [tests/test_finance_agent.py](tests/test_finance_agent.py) — evaluation test
- [docker-compose.yaml](docker-compose.yaml) — local service orchestration
- [pyproject.toml](pyproject.toml) — Python dependencies, packaged as an installable `veritas_quant` package (`src/` layout)

## Getting started

### Prerequisites

- Docker and Docker Compose
- Python 3.11+
- API keys for Anthropic, Voyage AI, and Tavily (set in `.env`)

### Run locally with Docker

```bash
docker compose up --build
```

This spins up Postgres, Redis, the FastAPI backend (port 8000), and the Chainlit UI (port 8080).

> **Status:** `docker-compose.yaml`/`dockerfile` are implemented, and Postgres/Redis have been verified starting healthy under this config. A full `--build` of the api/ui images has not yet completed end-to-end on the dev machine due to local disk constraints — re-run `docker compose up --build` once you have ~15GB+ free disk to finish verifying.

### Run the app locally without Docker

The FastAPI backend runs standalone (no external services required):

```bash
uv run uvicorn veritas_quant.api:app --host 0.0.0.0 --port 8000
```

The Chainlit UI additionally needs Postgres and Redis for checkpointing/caching, at the hostnames and ports hardcoded in `agents.py` (`postgres:5432`, `redis:6379`) — those only resolve inside the Docker Compose network. To run the UI outside Docker, either point `DB_URI`/`REDIS_URL` in `agents.py` at a local Postgres/Redis (e.g. via Homebrew), or use the full Docker Compose path above, which wires the networking up automatically.

```bash
uv run chainlit run src/veritas_quant/ui.py --host 0.0.0.0 --port 8080
```

### Access the app

- UI: http://localhost:8080
- API health check: http://localhost:8000/
- research endpoint: http://localhost:8000/research/{ticker}

## Example use

Enter a ticker in the UI (e.g. `AAPL`) and the graph runs researcher → analyst → critic, then pauses for approval. This is a real excerpt from an actual run:

> ## INVESTMENT MEMO
> **TO:** Investment Committee **FROM:** Senior Equity Analyst **RE:** Apple Inc. (AAPL) — Investment Recommendation
> **PRICE TARGET:** $335 (12-month) | **RATING:** BUY
>
> ### 1. Executive Summary
> Apple delivered a strong Q3 2026 with 16% revenue growth and 29% EPS growth, beating consensus estimates... At current levels (~$305), the stock offers attractive risk/reward for investors with a 2-3 year horizon, though near-term volatility is likely given mixed analyst sentiment and macro uncertainty.
>
> ### 2. Key Bull Case
> **A. Diversification Away from iPhone Dependency** — Mac revenue surged 29% to $10.35B... Services grew to $30.74B, representing 28% of total revenue — a high-margin, recurring revenue stream with secular tailwinds...
>
> ---
> **🚦 Review Required for AAPL** — Reply with **'Approved'** to finalize, or type your requested changes to send it back to the Analyst.

## Concepts & learning resources

If you're studying multi-agent systems, this repo is a small, self-contained place to see these patterns in real (not toy) code:

| Concept | Where it lives | Learn more |
|---|---|---|
| Stateful multi-agent orchestration (`StateGraph`) | [src/veritas_quant/agents.py](src/veritas_quant/agents.py) — researcher/analyst/critic/human_review nodes | [LangGraph docs](https://langchain-ai.github.io/langgraph/) |
| Human-in-the-loop via `interrupt`/`Command` | `human_review_node` in [agents.py](src/veritas_quant/agents.py) — pauses execution, resumes with user input | [LangGraph docs](https://langchain-ai.github.io/langgraph/) |
| Self-correcting critique loop | `should_continue` conditional edge — routes back to the researcher on a "REJECT" verdict | [agents.py](src/veritas_quant/agents.py) |
| Durable checkpointing (Postgres) | `AsyncPostgresSaver`/`PostgresSaver` in [agents.py](src/veritas_quant/agents.py) — persists graph state across turns | [LangGraph persistence docs](https://langchain-ai.github.io/langgraph/) |
| Semantic LLM caching (Redis) | `RedisSemanticCache` in [agents.py](src/veritas_quant/agents.py) | [LangChain caching docs](https://python.langchain.com/) |
| Retrieval-augmented generation | [src/veritas_quant/vector_store.py](src/veritas_quant/vector_store.py) — LanceDB + Voyage AI embeddings | [LanceDB docs](https://lancedb.github.io/lancedb/), [Voyage AI docs](https://docs.voyageai.com/) |

### Lessons learned (the honest version)

Real bugs found and fixed while building this, kept here because the "why it broke" is usually more useful than the working code alone:

- **Hardcoded infra hostnames break outside their intended network.** `agents.py` originally hardcoded `postgres`/`redis` as connection hostnames, which only resolve inside the Docker Compose network. The API route worked (it doesn't use the checkpointer), but the Chainlit UI silently failed outside Docker. Fix: make them env-overridable, defaulting to the Docker values.
- **A hand-rolled schema can drift from what a library actually expects.** The Postgres checkpoint tables were originally created with raw, hand-written SQL — which was missing a table the installed `langgraph-checkpoint-postgres` version actually required. Once a library owns its own schema, let its own setup/migration method create it (`PostgresSaver(conn).setup()`) rather than reimplementing it.
- **"It imports fine" isn't "it works."** Both bugs above passed every import-level check. They only surfaced by actually driving the UI end-to-end in a browser against real services — a reminder that testing the entrypoint matters as much as testing the units underneath it.

## Roadmap & known limitations

This is a strong proof-of-concept, not yet a production-grade system for regulated investment workflows. Open items:

- integrate real enterprise data sources (the seeded private data is a demo stand-in)
- add user auth and role-based access
- add support for additional model providers via a gateway/abstraction layer
- add true tool execution for files, commands, and structured external APIs
- introduce planner/executor/verifier patterns for more complex tasks
- add more rigorous evaluation frameworks and stronger hallucination controls
- add audit trails, provenance tracking, and human approval policies for enterprise use
- add memory abstraction, task queues, rate limiting, and cost controls
- add observability/monitoring and a production deployment config
