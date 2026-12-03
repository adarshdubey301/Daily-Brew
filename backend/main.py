"""FastAPI application serving the Daily Brew API and frontend."""

import json
import time
from datetime import date
from pathlib import Path
from typing import Literal, Optional

from fastapi import FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

import baseline
from backend.analytics import get_analytics_summary
from backend.assistant import MAX_QUESTION_LENGTH, answer_improved, log_chat_event
from backend.database import init_db
from backend.evaluation import get_saved_evaluation, run_full_evaluation
from backend.llm_provider import LLMProviderError, get_provider_config

BASE_DIR = Path(__file__).resolve().parent.parent
PRODUCTS_DIR = BASE_DIR / "data" / "products"
OFFERS_PATH = BASE_DIR / "data" / "offers.json"
FRONTEND_DIR = BASE_DIR / "frontend"

app = FastAPI(title="Daily Brew API", version="1.0.0")


class ChatRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=MAX_QUESTION_LENGTH)
    mode: Literal["improved", "baseline"] = "improved"


@app.on_event("startup")
def on_startup() -> None:
    init_db()


def load_all_products() -> list:
    if not PRODUCTS_DIR.exists():
        return []
    products = []
    for path in sorted(PRODUCTS_DIR.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "id" in data:
                products.append(data)
        except json.JSONDecodeError:
            continue
    return products


def load_active_offers(today: Optional[date] = None) -> list:
    """Return offers that are enabled and valid for today's date."""
    if not OFFERS_PATH.exists():
        return []
    try:
        raw = json.loads(OFFERS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []

    check_date = today or date.today()
    active = []
    for offer in raw.get("offers", []):
        if not isinstance(offer, dict) or not offer.get("enabled", False):
            continue
        try:
            start = date.fromisoformat(str(offer.get("start_date", "")))
            end = date.fromisoformat(str(offer.get("end_date", "")))
        except ValueError:
            continue
        if start <= check_date <= end:
            active.append(offer)
    return active


@app.get("/api/health")
def health_check() -> dict:
    cfg = get_provider_config()
    return {
        "status": "ok",
        "service": "daily-brew",
        "llm_provider": cfg["provider"],
        "llm_model": cfg["model"],
        "llm_configured": cfg["configured"],
    }


@app.get("/api/products")
def list_products() -> dict:
    return {"products": load_all_products()}


@app.get("/api/products/{product_id}")
def get_product(product_id: str) -> dict:
    for product in load_all_products():
        if product.get("id") == product_id:
            return product
    raise HTTPException(status_code=404, detail="Product not found.")


@app.get("/api/offers")
def get_offers(as_of: Optional[str] = Query(default=None, description="YYYY-MM-DD override")) -> dict:
    check_date: Optional[date] = None
    if as_of:
        try:
            check_date = date.fromisoformat(as_of)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Invalid date format. Use YYYY-MM-DD.") from exc
    return {"offers": load_active_offers(today=check_date)}


@app.post("/api/chat")
def chat(req: ChatRequest) -> dict:
    question = req.question.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Question cannot be empty.")

    if req.mode == "baseline":
        start = time.time()
        try:
            res = baseline.answer(question)
        except LLMProviderError as exc:
            latency_s = round(time.time() - start, 3)
            log_chat_event(
                mode="baseline",
                question=question,
                cache_hit=False,
                shortcut_used=False,
                llm_called=True,
                input_tokens=0,
                output_tokens=0,
                latency_s=latency_s,
                retrieved_ids=[],
                error=str(exc),
            )
            raise HTTPException(status_code=503, detail=str(exc)) from exc

        log_chat_event(
            mode="baseline",
            question=question,
            cache_hit=False,
            shortcut_used=False,
            llm_called=True,
            input_tokens=res["input_tokens"],
            output_tokens=res["output_tokens"],
            latency_s=res["latency_s"],
            retrieved_ids=[],
        )
        return {
            "mode": "baseline",
            **res,
            "retrieved_ids": [],
            "cache_hit": False,
            "shortcut_used": False,
            "llm_called": True,
        }

    try:
        return answer_improved(question)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except LLMProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@app.get("/api/analytics")
def analytics() -> dict:
    return get_analytics_summary()


@app.get("/api/evaluation/results")
def evaluation_results() -> dict:
    return get_saved_evaluation()


@app.post("/api/evaluation/run")
def evaluation_run() -> dict:
    return run_full_evaluation()


def _serve_page(filename: str) -> FileResponse:
    path = FRONTEND_DIR / filename
    if not path.exists():
        raise HTTPException(status_code=404, detail="Page not found.")
    return FileResponse(path)


@app.get("/")
@app.get("/index.html")
def page_home() -> FileResponse:
    return _serve_page("index.html")


@app.get("/products")
@app.get("/products.html")
def page_products() -> FileResponse:
    return _serve_page("products.html")


@app.get("/product")
@app.get("/product.html")
def page_product_detail() -> FileResponse:
    return _serve_page("product.html")


@app.get("/assistant")
@app.get("/assistant.html")
def page_assistant() -> FileResponse:
    return _serve_page("assistant.html")


@app.get("/dashboard")
@app.get("/dashboard.html")
def page_dashboard() -> FileResponse:
    return _serve_page("dashboard.html")


if (FRONTEND_DIR / "css").exists():
    app.mount("/css", StaticFiles(directory=str(FRONTEND_DIR / "css")), name="css")
if (FRONTEND_DIR / "js").exists():
    app.mount("/js", StaticFiles(directory=str(FRONTEND_DIR / "js")), name="js")
if (FRONTEND_DIR / "assets").exists():
    app.mount("/assets", StaticFiles(directory=str(FRONTEND_DIR / "assets")), name="assets")
