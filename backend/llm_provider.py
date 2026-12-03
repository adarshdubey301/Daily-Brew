"""Configurable LLM provider supporting Gemini and Groq APIs."""

import os
import time
from typing import Tuple
import httpx
from dotenv import load_dotenv

load_dotenv(override=True)

DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash-lite",
    "groq": "openai/gpt-oss-20b",
}

DEFAULT_PRICING_USD_PER_M = {
    "gemini": (0.10, 0.40),
    "groq": (0.05, 0.08),
}


class LLMProviderError(Exception):
    """Safe, user-facing exception for LLM provider failures."""


def _get_float_env(name: str, default: float) -> float:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    try:
        return float(raw)
    except ValueError:
        return default


def get_provider_config() -> dict:
    """Return non-sensitive LLM provider and pricing configuration."""
    provider = os.getenv("LLM_PROVIDER", "gemini").strip().lower() or "gemini"
    if provider not in ("gemini", "groq"):
        provider = "gemini"

    model = os.getenv("LLM_MODEL", "").strip() or DEFAULT_MODELS[provider]
    default_in, default_out = DEFAULT_PRICING_USD_PER_M[provider]
    input_price = _get_float_env("INPUT_PRICE_PER_M_USD", default_in)
    output_price = _get_float_env("OUTPUT_PRICE_PER_M_USD", default_out)
    usd_to_inr = _get_float_env("USD_TO_INR", 86.5)

    api_key = (
        os.getenv("GEMINI_API_KEY", "").strip()
        if provider == "gemini"
        else os.getenv("GROQ_API_KEY", "").strip()
    )

    return {
        "provider": provider,
        "model": model,
        "configured": bool(api_key),
        "usd_to_inr": usd_to_inr,
        "input_price_per_m_usd": input_price,
        "output_price_per_m_usd": output_price,
    }


def calculate_cost_inr(input_tokens: int, output_tokens: int) -> float:
    """Calculate API cost in INR from token counts and configured pricing."""
    cfg = get_provider_config()
    usd_cost = (
        (input_tokens * cfg["input_price_per_m_usd"])
        + (output_tokens * cfg["output_price_per_m_usd"])
    ) / 1_000_000
    return round(usd_cost * cfg["usd_to_inr"], 6)


def _call_gemini(system: str, user: str, model: str, api_key: str) -> Tuple[str, int, int]:
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/"
        f"{model}:generateContent?key={api_key}"
    )
    payload = {
        "system_instruction": {"parts": [{"text": system}]},
        "contents": [{"role": "user", "parts": [{"text": user}]}],
        "generationConfig": {
            "temperature": 0.2,
            "maxOutputTokens": 700,
        },
    }
    for attempt in range(2):
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(url, json=payload)
        except httpx.TimeoutException as exc:
            raise LLMProviderError("AI service timed out. Please try again.") from exc
        except httpx.RequestError as exc:
            raise LLMProviderError("Network error while contacting AI service.") from exc

        if resp.status_code == 429 and attempt == 0:
            time.sleep(2.5)
            continue
        break

    if resp.status_code in (401, 403):
        raise LLMProviderError("Invalid Gemini API key configured.")
    if resp.status_code == 429:
        raise LLMProviderError("AI service rate limit reached. Please try again shortly.")
    if resp.status_code >= 400:
        raise LLMProviderError(f"AI provider returned an error (HTTP {resp.status_code}).")

    try:
        data = resp.json()
        candidates = data.get("candidates") or []
        parts = candidates[0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts).strip()
        usage = data.get("usageMetadata") or {}
        tok_in = int(usage.get("promptTokenCount", 0))
        tok_out = int(usage.get("candidatesTokenCount", 0))
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise LLMProviderError("Unexpected response format from Gemini API.") from exc

    if not text:
        raise LLMProviderError("AI provider returned an empty response.")

    return text, tok_in, tok_out


def _call_groq(system: str, user: str, model: str, api_key: str) -> Tuple[str, int, int]:
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
        "temperature": 0.2,
        "max_tokens": 700,
    }
    for attempt in range(2):
        try:
            with httpx.Client(timeout=20.0) as client:
                resp = client.post(url, headers=headers, json=payload)
        except httpx.TimeoutException as exc:
            raise LLMProviderError("AI service timed out. Please try again.") from exc
        except httpx.RequestError as exc:
            raise LLMProviderError("Network error while contacting AI service.") from exc

        if resp.status_code == 429 and attempt == 0:
            time.sleep(2.5)
            continue
        break

    if resp.status_code in (401, 403):
        raise LLMProviderError("Invalid Groq API key configured.")
    if resp.status_code == 429:
        raise LLMProviderError("AI service rate limit reached. Please try again shortly.")
    if resp.status_code >= 400:
        raise LLMProviderError(f"AI provider returned an error (HTTP {resp.status_code}).")

    try:
        data = resp.json()
        text = data["choices"][0]["message"]["content"].strip()
        usage = data.get("usage") or {}
        tok_in = int(usage.get("prompt_tokens", 0))
        tok_out = int(usage.get("completion_tokens", 0))
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        raise LLMProviderError("Unexpected response format from Groq API.") from exc

    if not text:
        raise LLMProviderError("AI provider returned an empty response.")

    return text, tok_in, tok_out


def call_llm(system: str, user: str) -> Tuple[str, int, int]:
    """Call configured LLM provider and return (answer_text, input_tokens, output_tokens)."""
    cfg = get_provider_config()
    provider = cfg["provider"]
    model = cfg["model"]

    if provider == "gemini":
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise LLMProviderError(
                "GEMINI_API_KEY is not configured. Add it to your .env file."
            )
        return _call_gemini(system, user, model, api_key)

    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise LLMProviderError(
            "GROQ_API_KEY is not configured. Add it to your .env file."
        )
    return _call_groq(system, user, model, api_key)
