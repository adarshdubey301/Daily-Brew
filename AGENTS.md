# AGENTS.md — Daily Brew Developer & Agent Guide

## Project Purpose
**Daily Brew** is an AI-powered coffee e-commerce and customer support platform built for the Associate Software Engineer take-home assignment. It combines:
- **Part A:** A responsive, JSON-driven coffee e-commerce website with a reusable product template and date-validated promotional offer banner.
- **Part B:** **Brew Buddy**, an AI customer support assistant with an unoptimized `baseline.py` implementation and an optimized `backend/assistant.py` implementation (top-k BM25 retrieval, SQLite caching, and zero-LLM order-status shortcuts), plus a live analytics and evaluation dashboard.

## Architecture
- **Frontend:** Vanilla HTML5, CSS3, and JavaScript served directly by FastAPI (`frontend/`).
- **Backend:** FastAPI + Uvicorn (`backend/main.py`).
- **Database:** SQLite (`daily_brew.db`) storing `response_cache` and `chat_logs`.
- **Data:** JSON files in `data/products/`, `data/offers.json`, and `kb/*.json`.
- **LLM Provider:** Configurable Gemini or Groq REST API via `httpx` in `backend/llm_provider.py`.

## Folder Structure
- `baseline.py` — Original PDF baseline code (loads full `kb/*`, no retrieval/cache/shortcut).
- `backend/` — Modular FastAPI app, retrieval, cache, LLM provider, analytics, and evaluation runner.
- `frontend/` — 5 responsive pages (`index.html`, `products.html`, `product.html`, `assistant.html`, `dashboard.html`).
- `data/` — Product JSONs and offer configuration.
- `kb/` — 17 JSON knowledge base entries (`kb-001.json`–`kb-005.json` original + 12 additional).
- `eval/` — 15 evaluation questions and expected answer criteria.
- `results/` — Saved baseline, improved, and comparison JSON files.
- `tests/` — Pytest suite using mocked LLM calls and an isolated temporary SQLite DB.

## Coding Conventions & Rules
1. **Never modify `baseline.py` to add retrieval, caching, or shortcuts.** Keep it faithful to the assignment starter code.
2. **Never hardcode product data or offer dates in HTML/JS.** Always load from `/api/products` and `/api/offers`.
3. **Never commit `.env` or expose API keys** in frontend JS, logs, or API error responses.
4. **Keep dependencies minimal** (FastAPI, Uvicorn, httpx, python-dotenv, pydantic, pytest).

## Running & Testing
```bash
python -m pip install -r requirements.txt
uvicorn backend.main:app --reload
python -m pytest -v
python -m backend.evaluation
```

## Instructions for Future AI Agents
- Run `python -m pytest -v` after any backend or data change.
- Do not fabricate token counts, latency, or evaluation results.
- Keep `kb/` at the project root so `baseline.py`'s `glob.glob("kb/*")` continues to work.
