"""Lightweight BM25 / keyword retrieval over the Daily Brew JSON knowledge base."""

import hashlib
import json
import math
import re
from pathlib import Path
from typing import List, Tuple

BASE_DIR = Path(__file__).resolve().parent.parent
KB_DIR = BASE_DIR / "kb"

HINGLISH_SYNONYMS = {
    "kitne": ["how", "many", "days", "long"],
    "din": ["days", "day", "shelf", "life"],
    "chalega": ["last", "fresh", "days", "opened"],
    "kaise": ["how", "store", "make"],
    "kahan": ["where", "status", "order"],
    "mein": ["in"],
    "ko": ["to"],
    "karein": ["do", "store"],
    "karna": ["do"],
    "paise": ["refund", "payment"],
    "paisa": ["refund", "payment"],
    "wapas": ["refund", "return"],
    "nahi": ["not"],
    "aaya": ["arrived", "delivery"],
    "kab": ["when", "delivery"],
    "fridge": ["refrigerated", "refrigerate", "2-6", "cold"],
}

STOPWORDS = {
    "a", "an", "the", "is", "are", "was", "were", "in", "on", "at", "to",
    "for", "of", "and", "or", "it", "this", "that", "do", "does", "did",
    "i", "my", "me", "we", "you", "your", "can", "how", "what", "when",
    "where", "should", "with", "be", "have", "has", "if",
}


def _tokenize(text: str, expand_hinglish: bool = False) -> List[str]:
    tokens = re.findall(r"[a-z0-9]+", text.lower())
    expanded: List[str] = []
    for tok in tokens:
        if tok not in STOPWORDS:
            expanded.append(tok)
        if expand_hinglish and tok in HINGLISH_SYNONYMS:
            expanded.extend(HINGLISH_SYNONYMS[tok])
    return expanded


def load_kb_entries(kb_dir: Path = KB_DIR) -> Tuple[List[dict], str]:
    """Load all JSON KB entries and compute a deterministic SHA-256 hash."""
    entries: List[dict] = []
    hasher = hashlib.sha256()

    if not kb_dir.exists():
        return entries, hasher.hexdigest()

    for path in sorted(kb_dir.glob("*.json")):
        raw = path.read_text(encoding="utf-8")
        hasher.update(path.name.encode("utf-8"))
        hasher.update(raw.encode("utf-8"))
        try:
            data = json.loads(raw)
            if isinstance(data, dict) and "id" in data and "text" in data:
                entries.append(data)
        except json.JSONDecodeError:
            continue

    return entries, hasher.hexdigest()


def retrieve_relevant_entries(
    query: str, top_k: int = 3, kb_dir: Path = KB_DIR
) -> List[dict]:
    """Return top_k most relevant KB entries using BM25 + keyword matching."""
    entries, _ = load_kb_entries(kb_dir)
    if not entries:
        return []

    query_tokens = _tokenize(query, expand_hinglish=True)
    if not query_tokens:
        return []

    docs_tokens: List[List[str]] = []
    keyword_sets: List[set] = []
    for entry in entries:
        kw_text = " ".join(entry.get("keywords", []))
        combined = f"{entry.get('topic', '')} {kw_text} {entry.get('text', '')}"
        docs_tokens.append(_tokenize(combined, expand_hinglish=False))
        keyword_sets.append(set(_tokenize(f"{entry.get('topic', '')} {kw_text}")))

    num_docs = len(docs_tokens)
    avg_dl = sum(len(d) for d in docs_tokens) / max(num_docs, 1)
    k1 = 1.5
    b = 0.75

    df = {}
    for doc in docs_tokens:
        for term in set(doc):
            df[term] = df.get(term, 0) + 1

    scored: List[Tuple[float, dict]] = []
    unique_query_tokens = set(query_tokens)

    for idx, entry in enumerate(entries):
        doc = docs_tokens[idx]
        dl = len(doc)
        score = 0.0
        tf_map = {}
        for t in doc:
            tf_map[t] = tf_map.get(t, 0) + 1

        for term in unique_query_tokens:
            tf = tf_map.get(term, 0)
            if tf == 0:
                continue
            idf = math.log(1 + (num_docs - df.get(term, 0) + 0.5) / (df.get(term, 0) + 0.5))
            denom = tf + k1 * (1 - b + b * (dl / max(avg_dl, 1.0)))
            score += idf * ((tf * (k1 + 1)) / denom)
            if term in keyword_sets[idx]:
                score += 0.6

        if score > 0.4:
            scored.append((score, entry))

    scored.sort(key=lambda item: item[0], reverse=True)
    return [entry for _, entry in scored[:top_k]]
