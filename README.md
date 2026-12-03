# DAILY BREW — AI-Powered Coffee E-Commerce & Customer Support Platform

Daily Brew is a full-stack coffee e-commerce website and AI customer support platform built with **FastAPI**, **SQLite**, and **HTML5/CSS3/Vanilla JavaScript**.

## Features
### Part A — E-Commerce Storefront
- **Responsive Mobile-First UI** tested across 375px, 768px, 1024px, and 1440px viewports.
- **JSON-Driven Product Catalog** (`data/products/classic-cold-brew.json` at ₹540 / MRP ₹600 and `data/products/hazelnut-cold-brew.json` at ₹590 / MRP ₹660).
- **Single Reusable Product Template** (`frontend/product.html` + `frontend/js/product.js`) supporting dynamic product switching, benefits, ingredients, serving steps, 4 FAQs, and customer reviews.
- **Date-Validated Promotional Banner** (`data/offers.json`) with automatic `enabled`, `start_date`, and `end_date` validation on the backend.

### Part B — Brew Buddy AI & Cost Optimization
- **Original Baseline (`baseline.py`):** Preserves the exact starter code structure, loading all `kb/*` files into the prompt for benchmarking.
- **17-Entry Knowledge Base (`kb/`):** Includes all 5 original entries (`kb-001` to `kb-005`) plus 12 additional entries covering products, offers, payments, shipping, returns, refunds, and support.
- **Optimized Assistant (`backend/assistant.py`):**
  1. **BM25 + Hinglish-aware Retrieval (`backend/retrieval.py`):** Sends only the top 2–3 relevant KB entries instead of the full KB, with a safe fallback when no entry matches.
  2. **SQLite Response Caching (`backend/cache.py`):** Normalizes questions and invalidates automatically via SHA-256 `kb_hash` when KB files change.
  3. **Order-Status Shortcut:** Detects order-tracking queries in English and Hinglish and returns the support handoff response with **0 LLM tokens**.
- **AI Safety:** Grounded strictly in KB excerpts, no medical advice (advises consulting a doctor for pregnancy/heart/medication), polite handling of angry customers, and safe error handling.
- **Live Analytics & Evaluation Dashboard (`frontend/dashboard.html`):** Real SQLite metrics, cache savings chart, and 15-question Baseline vs. Improved comparison.

---

## Tech Stack
- **Backend:** Python 3.12, FastAPI, Uvicorn, HTTPX, Pydantic, SQLite
- **Frontend:** HTML5, CSS3, Vanilla JavaScript
- **AI Providers:** Configurable Gemini API or Groq API (`backend/llm_provider.py`)
- **Testing:** Pytest + FastAPI TestClient

---

## Quick Start (Under 5 Minutes)

### 1. Install Dependencies
```bash
python -m pip install -r requirements.txt
```

### 2. Configure Environment
Copy `.env.example` to `.env` and add your Gemini or Groq API key:
```bash
copy .env.example .env
```
Edit `.env`:
```env
LLM_PROVIDER=gemini
LLM_MODEL=gemini-2.5-flash-lite
GEMINI_API_KEY=your_api_key_here
USD_TO_INR=86.5
```

### 3. Run the Application
```bash
uvicorn backend.main:app --reload
```
Open `http://127.0.0.1:8000` in your browser:
- Home: `http://127.0.0.1:8000/`
- Products: `http://127.0.0.1:8000/products.html`
- Product Details: `http://127.0.0.1:8000/product.html?id=classic-cold-brew`
- Brew Buddy AI: `http://127.0.0.1:8000/assistant.html`
- Analytics Dashboard: `http://127.0.0.1:8000/dashboard.html`

---

## API Endpoints
| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | Service health and LLM configuration status |
| `GET` | `/api/products` | List all products from `data/products/*.json` |
| `GET` | `/api/products/{product_id}` | Single product details |
| `GET` | `/api/offers` | Currently active offers validated against today's date |
| `POST` | `/api/chat` | Brew Buddy chat (`{"question": "...", "mode": "improved" \| "baseline"}`) |
| `GET` | `/api/analytics` | Live SQLite usage, token, latency, and cost metrics |
| `GET` | `/api/evaluation/results` | Saved 15-question evaluation results |
| `POST` | `/api/evaluation/run` | Run Baseline vs. Improved evaluation |

---

## Automated Testing
Run the full mocked test suite:
```bash
python -m pytest -v
```

---

## 15-Question Evaluation & Cost Formula
Run the real evaluation once your `.env` API key is configured:
```bash
python -m backend.evaluation
```
Results are saved to `results/results_baseline.json`, `results/results_improved.json`, and `results/comparison.json`.

### Cost Formula
$$\text{Cost (INR)} = \frac{(\text{Input Tokens} \times \text{Input Price per 1M}) + (\text{Output Tokens} \times \text{Output Price per 1M})}{1{,}000{,}000} \times \text{USD\_TO\_INR}$$

- Default Gemini Flash-Lite reference pricing: `$0.10 / 1M` input tokens, `$0.40 / 1M` output tokens, `USD_TO_INR = 86.5`.
- Cache hits and order-status shortcuts consume **0 LLM tokens** and are not counted as paid LLM calls.
- **Current Evaluation Status:** Pending real API key configuration in `.env` (no fabricated numbers are stored).

---

## Supporting Daily Brew's Dubai Launch (Multi-Region Architecture)
To expand Daily Brew to Dubai (UAE) while reusing the same backend and frontend templates:
1. **Country-Specific Configs:** Organize data under `data/regions/in/` and `data/regions/ae/` (selected via `REGION` env var or `?region=ae` query parameter).
2. **AED Pricing & Offers:** Store `currency: "AED"` and regional prices/offers in `data/regions/ae/products/*.json` and `offers.json`, with frontend currency formatting driven by `product.currency`.
3. **Regional Delivery & KB:** Add `kb/ae/` entries for UAE shipping timelines (e.g., next-day Dubai delivery) and local support hours, keeping `kb_hash` scoped per region.
4. **English & Arabic Support:** Add `lang` switcher (`en` / `ar`) with RTL CSS (`dir="rtl"`) and Arabic KB keywords/synonyms in `backend/retrieval.py`, while reusing the exact same FastAPI routes, cache, and analytics pipeline.

---

## Five-Minute Video Walkthrough Script
- **0:00–0:40:** Introduce Daily Brew, architecture (FastAPI + SQLite + JSON + Vanilla JS), and homepage.
- **0:40–1:30:** Show Products & Product Details pages loading Classic Cold Brew (₹540 / ₹600) and Hazelnut Cold Brew from JSON via one reusable template, plus the date-validated `BREW15` offer banner.
- **1:30–2:45:** Demo Brew Buddy AI: normal question, medical safety (pregnancy), Hinglish (*"Cold brew kitne din chalega?"*), and zero-token order-status shortcut (*"Where is my order?"*).
- **2:45–3:40:** Compare `baseline.py` (full KB) vs. `backend/assistant.py` (top-k retrieval + cache + shortcut) in `eval/questions.txt` and `results/comparison.json`.
- **3:40–4:30:** Show the Analytics Dashboard (`dashboard.html`) with live SQLite metrics, cache hit rate, and estimated INR cost.
- **4:30–5:00:** Explain one real AI/engineering mistake caught during development (e.g., Hinglish BM25 synonym expansion or narrowing order-shortcut regex so delivery-time questions still use retrieval).
