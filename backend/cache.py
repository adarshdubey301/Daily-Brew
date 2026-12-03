"""SQLite-backed question/answer cache with KB-hash invalidation."""

import json
import re
from datetime import datetime, timezone
from typing import List, Optional, Tuple

from backend.database import get_connection, init_db


def normalize_question(question: str) -> str:
    """Normalize a question string into a deterministic cache key."""
    cleaned = re.sub(r"[^\w\s]", "", question.lower())
    return re.sub(r"\s+", " ", cleaned).strip()


def get_cached_answer(question: str, kb_hash: str) -> Optional[Tuple[str, List[str]]]:
    """Return (answer, retrieved_ids) on cache hit for current kb_hash, else None."""
    init_db()
    key = normalize_question(question)
    if not key:
        return None

    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT answer, retrieved_ids
            FROM response_cache
            WHERE cache_key = ? AND kb_hash = ?
            """,
            (key, kb_hash),
        ).fetchone()

    if not row:
        return None

    try:
        retrieved_ids = json.loads(row["retrieved_ids"])
    except (json.JSONDecodeError, TypeError):
        retrieved_ids = []
    return row["answer"], retrieved_ids


def set_cached_answer(
    question: str, kb_hash: str, answer: str, retrieved_ids: List[str]
) -> None:
    """Store a successful answer in the SQLite cache."""
    init_db()
    key = normalize_question(question)
    if not key or not answer:
        return

    now = datetime.now(timezone.utc).isoformat()
    with get_connection() as conn:
        conn.execute(
            """
            INSERT INTO response_cache (cache_key, kb_hash, question, answer, retrieved_ids, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(cache_key) DO UPDATE SET
                kb_hash = excluded.kb_hash,
                question = excluded.question,
                answer = excluded.answer,
                retrieved_ids = excluded.retrieved_ids,
                created_at = excluded.created_at
            """,
            (key, kb_hash, question.strip(), answer, json.dumps(retrieved_ids), now),
        )
        conn.commit()


def invalidate_cache() -> int:
    """Clear all cached responses and return the number of deleted rows."""
    init_db()
    with get_connection() as conn:
        cur = conn.execute("DELETE FROM response_cache")
        conn.commit()
        return cur.rowcount
