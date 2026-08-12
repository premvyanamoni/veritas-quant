# Veritas-Quant

Veritas-Quant is an AI-powered financial research assistant designed to help analysts and investors turn fragmented public and private information into a usable investment memo. The project combines a LangGraph workflow, semantic retrieval, and a human review loop to produce research summaries with a clear review gate before finalization.

## Problem we are solving

Investment research is still slow, noisy, and fragmented.

Analysts typically spend hours pulling together:

- public market news and earning coverage
- internal company notes and confidential memos
- product pipeline updates and strategic signals
- macro and competitive context

The main issue is not a lack of information; it is the lack of a structured system that can:

- gather relevant sources quickly
- synthesize them into a research narrative
- maintain traceability to source material
- add a review step before a final memo is delivered

This project aims to reduce that research overhead while keeping a human in the loop for final approval.

## Who this is for

This project is aimed at:

- equity research analysts
- investment teams and PMs
- venture and private-market researchers
- fintech and business intelligence teams
- operators who need a faster way to synthesize company signals

The primary audience is anyone who needs a fast, structured, and reviewable investment brief that blends internal and external context.

## What the product does

Veritas-Quant creates a research workflow that:

1. accepts a ticker or company symbol
2. searches public financial data and news
3. retrieves relevant private/internal data from a vector database
4. synthesizes the findings into a memo
5. critiques the memo for quality and factual alignment
6. pauses for human approval or revision
7. returns a final memo for review

This is designed to act like a research analyst assistant, not a fully autonomous trading system.

## Multi-agent design

The project is intentionally structured as a small multi-agent workflow rather than a single monolithic prompt. Each agent has a specific responsibility:

- Researcher agent: gathers public market information and private/internal context.
- Analyst agent: synthesizes evidence into a structured investment memo.
- Critic agent: reviews the memo for quality, clarity, and factual fit.
- Human reviewer: approves the final output or sends feedback back into the cycle.

This setup mirrors the design intuition behind modern agentic systems: break the problem into specialized roles, allow tool use, persist state across steps, and introduce review gates for reliability.

## Why this matters for agentic engineering

This project is relevant to teams building systems like Claude Code because it demonstrates the difference between a single LLM response and an orchestrated agent workflow.

The value is not in the raw model output alone; it is in the surrounding system design:

- stateful execution across multiple steps
- tool use for search and retrieval
- memory and checkpointing for continuity
- role specialization to improve output quality
- human-in-the-loop review for safety and governance
- evaluation patterns to detect hallucination or weak reasoning

In other words, this project shows that I understand agentic systems as software architecture problems, not just prompt engineering exercises.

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

In short: the project is a working research-agent prototype with a realistic architecture, but it should still be treated as an early product iteration.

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

In the UI, enter a company ticker such as AAPL, and the system will attempt to:

- gather research context
- draft the memo
- run critique and review flow
- require human approval before finalizing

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

## What comes next

To move from a compelling prototype to a stronger multi-agent platform, the next logical improvements are:

- add support for additional model providers via a gateway/abstraction layer
- add true tool execution for files, commands, and structured external APIs
- introduce planner/executor/verifier agent patterns for more complex tasks
- add more rigorous evaluation frameworks for reasoning quality and groundedness
- add provenance, audit trails, and human approval policies for enterprise use
- include memory abstraction, task queues, cost controls, and observability

This roadmap is important because it shows how the project could evolve from a research assistant into a more general agentic system with stronger reliability and operational maturity.

## Risk and maturity notes

This is a strong proof-of-concept for AI-assisted financial research, but it is not yet a production-grade system for regulated investment workflows. Recommended next steps include:

- integrating secure enterprise data sources
- adding user auth and role-based access
- adding audit logging and provenance tracking
- implementing stronger evaluation and hallucination controls
- adding memory management, rate limiting, and production deployment config

## Summary

Veritas-Quant is best understood as a research copilot for financial intelligence work: it turns noisy public and private information into a structured investment memo while preserving a human approval step. The implementation is promising and clearly structured around a real agent workflow, but it remains an early demo-grade product rather than a production enterprise deployment.

For a hiring audience, the most important story is that this project demonstrates practical agentic system design: specialized roles, tool use, stateful execution, retrieval, and review loops. That makes it a strong portfolio project for teams building multi-agent systems similar to Claude Code or other agentic software tooling.
