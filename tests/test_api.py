from fastapi.testclient import TestClient

from backend.llm_provider import LLMProviderError
from backend.main import app

client = TestClient(app)


def test_health_endpoint():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["service"] == "daily-brew"


def test_empty_chat_rejected():
    resp = client.post("/api/chat", json={"question": "   "})
    assert resp.status_code in (400, 422)


def test_chat_provider_failure_returns_503(monkeypatch):
    def fail_llm(system, user):
        raise LLMProviderError("Test provider failure")

    monkeypatch.setattr("backend.assistant.call_llm", fail_llm)
    resp = client.post("/api/chat", json={"question": "How much caffeine is in one bottle?"})
    assert resp.status_code == 503
    assert "Test provider failure" in resp.json()["detail"]


def test_chat_and_analytics_flow(monkeypatch):
    monkeypatch.setattr(
        "backend.assistant.call_llm",
        lambda system, user: ("One 200 ml bottle has about 150 mg caffeine.", 110, 15),
    )

    r1 = client.post("/api/chat", json={"question": "How much caffeine is in one 200 ml bottle?"})
    assert r1.status_code == 200
    assert r1.json()["cache_hit"] is False

    r2 = client.post("/api/chat", json={"question": "How much caffeine is in one 200 ml bottle?"})
    assert r2.status_code == 200
    assert r2.json()["cache_hit"] is True

    r3 = client.post("/api/chat", json={"question": "Where is my order?"})
    assert r3.status_code == 200
    assert r3.json()["shortcut_used"] is True

    analytics = client.get("/api/analytics")
    assert analytics.status_code == 200
    a = analytics.json()
    assert a["total_questions"] == 3
    assert a["total_llm_calls"] == 1
    assert a["cache_hits"] == 1
    assert a["order_shortcuts"] == 1
    assert a["total_input_tokens"] == 110
    assert a["total_output_tokens"] == 15


def test_evaluation_results_endpoint():
    resp = client.get("/api/evaluation/results")
    assert resp.status_code == 200
    assert "available" in resp.json()
