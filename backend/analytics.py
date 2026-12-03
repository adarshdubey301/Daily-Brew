"""Analytics aggregation from SQLite chat_logs and provider pricing."""

from backend.database import get_connection, init_db
from backend.llm_provider import calculate_cost_inr, get_provider_config


def get_analytics_summary() -> dict:
    """Compute real usage metrics from SQLite chat_logs without fabricated values."""
    init_db()
    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT
                COUNT(*) AS total_questions,
                COALESCE(SUM(CASE WHEN llm_called = 1 THEN 1 ELSE 0 END), 0) AS total_llm_calls,
                COALESCE(SUM(CASE WHEN cache_hit = 1 THEN 1 ELSE 0 END), 0) AS cache_hits,
                COALESCE(SUM(CASE WHEN cache_hit = 0 AND shortcut_used = 0 AND llm_called = 1 THEN 1 ELSE 0 END), 0) AS cache_misses,
                COALESCE(SUM(CASE WHEN shortcut_used = 1 THEN 1 ELSE 0 END), 0) AS order_shortcuts,
                COALESCE(SUM(input_tokens), 0) AS total_input_tokens,
                COALESCE(SUM(output_tokens), 0) AS total_output_tokens,
                COALESCE(AVG(latency_s), 0.0) AS avg_latency_s
            FROM chat_logs
            """
        ).fetchone()

    total_questions = int(row["total_questions"])
    total_llm_calls = int(row["total_llm_calls"])
    cache_hits = int(row["cache_hits"])
    cache_misses = int(row["cache_misses"])
    order_shortcuts = int(row["order_shortcuts"])
    total_input_tokens = int(row["total_input_tokens"])
    total_output_tokens = int(row["total_output_tokens"])
    avg_latency_s = round(float(row["avg_latency_s"]), 3) if total_questions > 0 else 0.0

    cache_denominator = cache_hits + cache_misses
    cache_hit_rate = round((cache_hits / cache_denominator) * 100, 1) if cache_denominator > 0 else 0.0

    avg_input_tokens = round(total_input_tokens / total_questions, 1) if total_questions > 0 else 0.0
    avg_output_tokens = round(total_output_tokens / total_questions, 1) if total_questions > 0 else 0.0
    estimated_cost_inr = calculate_cost_inr(total_input_tokens, total_output_tokens)

    return {
        "total_questions": total_questions,
        "total_llm_calls": total_llm_calls,
        "cache_hits": cache_hits,
        "cache_misses": cache_misses,
        "cache_hit_rate_percent": cache_hit_rate,
        "order_shortcuts": order_shortcuts,
        "total_input_tokens": total_input_tokens,
        "total_output_tokens": total_output_tokens,
        "avg_input_tokens": avg_input_tokens,
        "avg_output_tokens": avg_output_tokens,
        "avg_latency_s": avg_latency_s,
        "estimated_cost_inr": estimated_cost_inr,
        "provider_config": get_provider_config(),
    }
