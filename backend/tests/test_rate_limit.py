"""Tests for the chat rate limiter. The chat itself is faked, so no Gemini call is made."""

import pytest

from app.core.config import settings


@pytest.fixture(autouse=True)
def fake_assistant(monkeypatch):
    """Replace the real assistant so the tests never reach Gemini."""
    monkeypatch.setattr(
        "app.api.chat.ask_product_assistant",
        lambda **kwargs: {"reply": "ok", "sources": []},
    )


def send(client, headers=None):
    return client.post("/chat/", json={"message": "hello"}, headers=headers)


def test_message_within_limit_is_accepted(client):
    assert send(client).status_code == 200


def test_per_minute_limit_returns_429_with_retry_after(client):
    for _ in range(settings.CHAT_LIMIT_PER_MINUTE):
        assert send(client).status_code == 200

    response = send(client)
    assert response.status_code == 429
    assert "Too many messages" in response.json()["detail"]
    assert int(response.headers["Retry-After"]) >= 1


def test_per_day_limit_returns_429(client, monkeypatch):
    monkeypatch.setattr(settings, "CHAT_LIMIT_PER_MINUTE", 100)
    monkeypatch.setattr(settings, "CHAT_LIMIT_PER_DAY", 3)

    for _ in range(3):
        assert send(client).status_code == 200

    response = send(client)
    assert response.status_code == 429
    assert "daily chat limit" in response.json()["detail"]


def test_total_daily_limit_returns_429(client, monkeypatch):
    monkeypatch.setattr(settings, "CHAT_LIMIT_PER_MINUTE", 100)
    monkeypatch.setattr(settings, "CHAT_LIMIT_PER_DAY", 100)
    monkeypatch.setattr(settings, "CHAT_LIMIT_TOTAL_PER_DAY", 2)

    assert send(client).status_code == 200
    assert send(client).status_code == 200

    response = send(client)
    assert response.status_code == 429
    assert "assistant has reached its daily limit" in response.json()["detail"]


def test_visitors_are_counted_separately(client, monkeypatch):
    # Visitors are told apart by the proxy header, as on Render
    monkeypatch.setattr(settings, "CLIENT_IP_HEADER", "X-Forwarded-For")
    monkeypatch.setattr(settings, "CHAT_LIMIT_PER_MINUTE", 1)

    assert send(client, {"X-Forwarded-For": "1.1.1.1"}).status_code == 200
    assert send(client, {"X-Forwarded-For": "1.1.1.1"}).status_code == 429
    assert send(client, {"X-Forwarded-For": "2.2.2.2"}).status_code == 200


def test_invalid_message_does_not_use_up_the_limit(client, monkeypatch):
    monkeypatch.setattr(settings, "CHAT_LIMIT_PER_MINUTE", 1)

    # A request with no message fails validation before the limiter runs
    assert client.post("/chat/", json={}).status_code == 422
    assert send(client).status_code == 200


def test_limit_resets_after_a_minute(client, monkeypatch):
    # A fake clock, so the test does not have to wait a real minute
    now = [1000.0]
    monkeypatch.setattr("app.core.rate_limit.time.monotonic", lambda: now[0])
    monkeypatch.setattr(settings, "CHAT_LIMIT_PER_MINUTE", 1)

    assert send(client).status_code == 200
    assert send(client).status_code == 429

    now[0] += 61
    assert send(client).status_code == 200
