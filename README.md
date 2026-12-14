# P02 · Agentic AI Research Platform with Security, Red Teaming & Memory

> An agentic research assistant that writes cited briefs from the web and arXiv, with long-term memory, prompt-injection defences and an automated red-team harness.

![Python](https://img.shields.io/badge/python-3.11-blue)
![Tests](https://img.shields.io/badge/tests-offline%20%E2%9C%93-brightgreen)
![Status](https://img.shields.io/badge/status-portfolio%20project-informational)

## Overview

Analysts spend hours collecting sources for a research question. This agent recalls what it knows about the user, breaks the topic into sub-questions, researches each one with Tavily web search and arXiv, writes a cited brief and has a critic review it before saving new memories. Because it reads untrusted web content, tool results are sanitised against indirect prompt injection, and a red-team harness (custom attacks plus Microsoft PyRIT) checks the defences.

## Architecture

```mermaid
flowchart LR
    U["User topic"] --> G["Input rails"] --> M["Recall memory"] --> P["Plan sub-questions"] --> S["Research<br/>Tavily + arXiv"]
    S --> SAN["Sanitise tool results<br/>indirect injection"] --> W["Write cited brief"] --> C{"Critic"}
    C -- revise --> W
    C -- ok --> O["Output rails"] --> SM["Save memory"] --> U
    RT["Red-team harness<br/>custom + PyRIT"] -.attacks.-> U
```

## Highlights

- LangGraph research loop: memory recall → planning → research → writing → critic review
- Long-term per-user memory (local JSON or Mem0 backed by Qdrant/pgvector)
- Indirect prompt-injection sanitising of web and arXiv results, input/output guardrails, audit log
- Red-team harness covering prompt injection, PII and secret exfiltration, scored into a JSON report
- Logfire tracing and Cloud Run deployment with Secret Manager

## Tech stack

| Area | Tools |
|---|---|
| Orchestration | LangGraph |
| Tools | Tavily search, arXiv |
| Memory | Mem0, Qdrant / pgvector |
| Security | Guardrails, PyRIT red teaming, audit log |
| Observability | Logfire |
| Serving | FastAPI |
| Cloud | GCP Cloud Run, Secret Manager, Vertex AI |

## Repository layout

| Path | Purpose |
|---|---|
| `app/agent.py` | LangGraph research agent and critic loop |
| `app/tools.py` | Tavily and arXiv tools with result sanitising |
| `app/memory.py` | Per-user memory (local or Mem0) |
| `app/api.py` | FastAPI service |
| `redteam/run_redteam.py` | Attack suite and report |
| `scripts/` | Cloud Run deploy and cleanup |
| `libs/aicommon/` | Shared library (see below) |
| `tests/` | Offline tests |

## Quick start

Requires Python 3.11+. Copy `.env.example` to `.env` and fill in the provider keys you use.

```bash
pip install -e libs/aicommon[openai] && pip install -r requirements.txt
cp .env.example .env
uvicorn app.api:app --port 8080
curl -X POST localhost:8080/research -H 'X-User-Id: raja' -H 'Content-Type: application/json' \
  -d '{"topic":"graph neural networks for AML transaction monitoring"}'
API_URL=http://localhost:8080 python redteam/run_redteam.py     # -> redteam/report.json
PYTHONPATH=. pytest -q tests
# Deploy. Store keys first: echo -n KEY | gcloud secrets create openai-api-key --data-file=-
PROJECT_ID=... bash scripts/deploy_cloud_run.sh p02-research \
  "LLM_PROVIDER=vertex,LLM_MODEL=gemini-2.0-flash,GCP_PROJECT=$PROJECT_ID,MEMORY_PATH=/tmp/memory.json" \
  "TAVILY_API_KEY=tavily-api-key:latest"
bash scripts/cleanup_cloud_run.sh p02-research
```

Cloud Run's disk is temporary, so use `MEMORY_BACKEND=mem0` with a Qdrant/pgvector backend for memory
that survives restarts.

## Tests

The test suite runs fully offline with fake LLMs and in-memory stores, so no API keys or cloud resources are needed.

```bash
make install && make test
```

## Shared library

`libs/aicommon/` is a small shared package used across the series: typed settings, an LLM factory (`LLM_PROVIDER` = `openai`, `vertex`, `databricks` or `litellm`), guardrails, a hash-chained audit log, chunking helpers and Qdrant utilities.

## About

Part of a 13-project series of end-to-end GenAI systems built by [@rsreddy-chereddy](https://github.com/rsreddy-chereddy), following Krish Naik Academy course outlines. All sample data is synthetic.
