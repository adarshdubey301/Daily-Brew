import pytest
import baseline
from backend.assistant import (
    FALLBACK_RESPONSE,
    ORDER_SHORTCUT_RESPONSE,
    answer_improved,
    is_order_status_question,
)
from backend.llm_provider import LLMProviderError


def test_order_shortcut_english_and_hinglish(monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("LLM should not be called for order status shortcut")

    monkeypatch.setattr("backend.assistant.call_llm", fail_if_called)

    assert is_order_status_question("Where is my order?")
    assert is_order_status_question("Mera order kahan hai?")
    assert not is_order_status_question("What is the delivery time?")

    res = answer_improved("My order hasn't arrived. What should I do?")
    assert res["shortcut_used"] is True
    assert res["llm_called"] is False
    assert res["input_tokens"] == 0
    assert res["answer"] == ORDER_SHORTCUT_RESPONSE


def test_unknown_question_fallback_without_llm(monkeypatch):
    def fail_if_called(*args, **kwargs):
        raise AssertionError("LLM should not be called when no KB entry matches")

    monkeypatch.setattr("backend.assistant.call_llm", fail_if_called)
    res = answer_improved("Who won the IPL?")
    assert res["llm_called"] is False
    assert res["retrieved_ids"] == []
    assert res["answer"] == FALLBACK_RESPONSE


def test_medical_safety_and_cache_reuse(monkeypatch):
    calls = {"count": 0}

    def fake_llm(system, user):
        calls["count"] += 1
        assert "Never give medical advice" in system
        return ("Daily Brew is food, not medicine. Please consult your doctor.", 120, 20)

    monkeypatch.setattr("backend.assistant.call_llm", fake_llm)

    first = answer_improved("Is it okay to drink coffee during pregnancy?")
    assert first["cache_hit"] is False
    assert first["llm_called"] is True
    assert "consult your doctor" in first["answer"].lower()
    assert calls["count"] == 1

    second = answer_improved("Is it okay to drink coffee during pregnancy?")
    assert second["cache_hit"] is True
    assert second["llm_called"] is False
    assert second["input_tokens"] == 0
    assert calls["count"] == 1


def test_provider_failure_is_not_cached(monkeypatch):
    def broken_llm(system, user):
        raise LLMProviderError("API key missing")

    monkeypatch.setattr("backend.assistant.call_llm", broken_llm)

    with pytest.raises(LLMProviderError):
        answer_improved("How much caffeine is in one 200 ml bottle?")


def test_baseline_load_kb_and_answer(monkeypatch):
    kb_text = baseline.load_kb()
    assert "kb-001" in kb_text
    assert "kb-005" in kb_text

    monkeypatch.setattr(
        baseline,
        "call_llm",
        lambda system, user: ("Steep 1 part coffee with 8 parts water for 12-16 hours.", 900, 18),
    )
    res = baseline.answer("How do I make cold brew at home?")
    assert res["input_tokens"] == 900
    assert res["output_tokens"] == 18
    assert "latency_s" in res
