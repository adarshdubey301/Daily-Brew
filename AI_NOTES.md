# AI_NOTES.md — Engineering Observations & Decisions

This document records genuine implementation issues identified during development and testing, along with one architectural decision made to keep the system simple and reliable.

## 1. Hinglish Query Mismatch in Standard BM25 Retrieval
- **Issue:** Standard English BM25 tokenization failed to match Hinglish evaluation questions such as *"Cold brew kitne din chalega?"* and *"Coffee ko fridge mein kaise store karein?"* against `kb-001.json` (`storage`).
- **How Identified:** Reviewing `eval/questions.txt` (questions 11 and 12) against the retrieval tokenizer showed that Hinglish tokens (`kitne`, `din`, `chalega`, `kaise`, `kahan`) had zero overlap with English KB text.
- **How Corrected:** Added `HINGLISH_SYNONYMS` query expansion in `backend/retrieval.py` and Hinglish keywords in `kb/kb-001.json` and `kb/kb-004.json`, verified by `tests/test_retrieval.py`.

## 2. Overly Broad Order-Status Shortcut Risk
- **Issue:** A naive keyword check for words like `"order"` or `"delivery"` in the order-status shortcut would incorrectly intercept general policy questions such as *"What is the delivery time?"* instead of letting them retrieve `kb-004`.
- **How Identified:** Checking `eval/questions.txt` question 6 (*"What is the delivery time?"*) versus question 14 (*"My order hasn't arrived. What should I do?"*).
- **How Corrected:** Implemented targeted regex patterns in `is_order_status_question()` (`backend/assistant.py`) that match tracking/non-arrival/status phrases and explicitly tested both positive and negative cases in `tests/test_assistant.py`.

## 3. Stale Cache Risk When Knowledge Base Updates
- **Issue:** Keying the SQLite cache solely on the normalized question text would continue serving outdated answers if a KB entry (e.g., pricing, offers, or shipping timelines) was edited.
- **How Identified:** Designing `backend/cache.py` for long-lived SQLite persistence.
- **How Corrected:** Computed a deterministic SHA-256 `kb_hash` across all `kb/*.json` files in `load_kb_entries()` (`backend/retrieval.py`) and required `(cache_key, kb_hash)` to match on cache lookup (`backend/cache.py`), verified by `tests/test_cache.py`.

## 4. Developer Decision Against Over-Engineering
- **Decision:** Rejected adding vector databases, embedding API calls, or a React/Next.js frontend build pipeline.
- **Why:** For a 17-entry knowledge base and a 5-page e-commerce + support app, local BM25 + keyword retrieval and SQLite caching run in milliseconds with zero embedding cost, and Vanilla JS + FastAPI lets the entire project run with a single `uvicorn` command in under five minutes.
