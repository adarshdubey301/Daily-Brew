"""Evaluation runner and comparison helper for Baseline vs Improved Brew Buddy."""

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, List

import baseline
from backend.assistant import answer_improved
from backend.llm_provider import LLMProviderError, calculate_cost_inr, get_provider_config

BASE_DIR = Path(__file__).resolve().parent.parent
QUESTIONS_PATH = BASE_DIR / "eval" / "questions.txt"
RESULTS_DIR = BASE_DIR / "results"
BASELINE_RESULTS_PATH = RESULTS_DIR / "results_baseline.json"
IMPROVED_RESULTS_PATH = RESULTS_DIR / "results_improved.json"
COMPARISON_PATH = RESULTS_DIR / "comparison.json"


def load_eval_questions(path: Path = QUESTIONS_PATH) -> List[str]:
    if not path.exists():
        return []
    return [q.strip() for q in path.read_text(encoding="utf-8").splitlines() if q.strip()]


def _summarize_runs(rows: List[dict], version_label: str) -> dict:
    n = len(rows)
    if n == 0:
        return {
            "version": version_label,
            "total_questions": 0,
            "llm_calls": 0,
            "avg_input_tokens": 0.0,
            "avg_output_tokens": 0.0,
            "estimated_cost_per_1000_inr": 0.0,
            "avg_latency_s": 0.0,
            "good_answers": None,
            "errors": 0,
        }

    total_in = sum(int(r.get("input_tokens", 0)) for r in rows)
    total_out = sum(int(r.get("output_tokens", 0)) for r in rows)
    total_lat = sum(float(r.get("latency_s", 0.0)) for r in rows)
    errors = sum(1 for r in rows if r.get("error"))
    llm_calls = sum(1 for r in rows if r.get("llm_called", True) and not r.get("error"))

    avg_in = round(total_in / n, 1)
    avg_out = round(total_out / n, 1)
    avg_lat = round(total_lat / n, 2)
    cost_for_n = calculate_cost_inr(total_in, total_out)
    cost_per_1000 = round((cost_for_n / n) * 1000, 2)

    return {
        "version": version_label,
        "total_questions": n,
        "llm_calls": llm_calls,
        "avg_input_tokens": avg_in,
        "avg_output_tokens": avg_out,
        "estimated_cost_per_1000_inr": cost_per_1000,
        "avg_latency_s": avg_lat,
        "good_answers": None,
        "errors": errors,
    }


def _call_with_rate_limit_retry(fn: Callable[[], dict], max_retries: int = 2) -> dict:
    """Retry batch evaluation calls briefly if the free-tier provider rate-limits."""
    for attempt in range(max_retries + 1):
        try:
            return fn()
        except LLMProviderError as exc:
            if "rate limit" in str(exc).lower() and attempt < max_retries:
                time.sleep(10.0 * (attempt + 1))
                continue
            raise


def run_full_evaluation() -> dict:
    """Run all 15 questions through baseline and improved modes and save results."""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    questions = load_eval_questions()
    cfg = get_provider_config()

    baseline_results = []
    for idx, q in enumerate(questions):
        try:
            res = _call_with_rate_limit_retry(lambda q=q: baseline.answer(q))
            res["retrieved_ids"] = []
            res["cache_hit"] = False
            res["shortcut_used"] = False
            res["llm_called"] = True
            res["error"] = None
        except LLMProviderError as exc:
            res = {
                "question": q,
                "answer": "",
                "input_tokens": 0,
                "output_tokens": 0,
                "latency_s": 0.0,
                "retrieved_ids": [],
                "cache_hit": False,
                "shortcut_used": False,
                "llm_called": False,
                "error": str(exc),
            }
        baseline_results.append(res)
        if idx < len(questions) - 1:
            time.sleep(1.5)

    improved_results = []
    for idx, q in enumerate(questions):
        try:
            res = _call_with_rate_limit_retry(
                lambda q=q: answer_improved(q, use_cache=False, log_event=False)
            )
        except LLMProviderError as exc:
            res = {
                "question": q,
                "answer": "",
                "input_tokens": 0,
                "output_tokens": 0,
                "latency_s": 0.0,
                "retrieved_ids": [],
                "cache_hit": False,
                "shortcut_used": False,
                "llm_called": False,
                "error": str(exc),
            }
        improved_results.append(res)
        if res.get("llm_called") and idx < len(questions) - 1:
            time.sleep(1.5)

    BASELINE_RESULTS_PATH.write_text(
        json.dumps(baseline_results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    IMPROVED_RESULTS_PATH.write_text(
        json.dumps(improved_results, indent=2, ensure_ascii=False), encoding="utf-8"
    )

    baseline_summary = _summarize_runs(baseline_results, "Baseline")
    improved_summary = _summarize_runs(improved_results, "Improved")

    status = (
        "completed"
        if baseline_summary["errors"] == 0 and improved_summary["errors"] == 0
        else "partial_or_pending_credentials"
    )

    comparison = {
        "status": status,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "provider": cfg["provider"],
        "model": cfg["model"],
        "pricing": {
            "input_price_per_m_usd": cfg["input_price_per_m_usd"],
            "output_price_per_m_usd": cfg["output_price_per_m_usd"],
            "usd_to_inr": cfg["usd_to_inr"],
        },
        "rows": [baseline_summary, improved_summary],
    }
    COMPARISON_PATH.write_text(
        json.dumps(comparison, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    return comparison


def get_saved_evaluation() -> dict:
    """Return saved evaluation comparison and per-question results if available."""
    comparison = None
    baseline_rows = []
    improved_rows = []

    if COMPARISON_PATH.exists():
        try:
            comparison = json.loads(COMPARISON_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            comparison = None

    if BASELINE_RESULTS_PATH.exists():
        try:
            baseline_rows = json.loads(BASELINE_RESULTS_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            baseline_rows = []

    if IMPROVED_RESULTS_PATH.exists():
        try:
            improved_rows = json.loads(IMPROVED_RESULTS_PATH.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            improved_rows = []

    return {
        "available": comparison is not None,
        "comparison": comparison,
        "baseline_results": baseline_rows,
        "improved_results": improved_rows,
    }


if __name__ == "__main__":
    summary = run_full_evaluation()
    print(json.dumps(summary, indent=2))
