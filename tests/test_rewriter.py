"""Tests for the two pass rewriter."""
import pytest

from grok_tw import grok, rewriter


def test_offline_mode_never_calls_the_model(monkeypatch):
    def boom(*args, **kwargs):
        raise AssertionError("offline mode must not call the model")

    monkeypatch.setattr(grok, "chat", boom)
    monkeypatch.setenv("XAI_API_KEY", "test-key")
    result = rewriter.rewrite("這個視頻不錯", use_api=False)
    assert result["mode"] == "offline"
    assert result["text"] == "這個影片不錯"


def test_without_a_key_the_result_is_marked_as_offline(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    result = rewriter.rewrite("這個視頻不錯")
    assert result["mode"] == "offline"
    assert result["text"] == "這個影片不錯"
    assert any("離線" in note for note in result["notes"])


def test_with_a_key_the_mock_client_is_used(monkeypatch):
    calls = []

    def fake_chat(messages, **kwargs):
        calls.append(messages)
        return "改好的句子"

    monkeypatch.setenv("XAI_API_KEY", "test-key")
    result = rewriter.rewrite("這個視頻不錯", chat_fn=fake_chat)
    assert result["mode"] == "api"
    assert result["text"] == "改好的句子"
    assert calls and calls[0][0]["role"] == "system"


def test_a_failing_model_falls_back_to_the_offline_text(monkeypatch):
    def broken(messages, **kwargs):
        raise grok.ApiError("boom")

    monkeypatch.setenv("XAI_API_KEY", "test-key")
    result = rewriter.rewrite("這個視頻不錯", chat_fn=broken)
    assert result["mode"] == "offline"
    assert result["text"] == "這個影片不錯"
    assert "boom" in result["error"]


def test_the_client_refuses_to_work_without_a_key(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)
    with pytest.raises(grok.MissingApiKeyError):
        grok.chat([{"role": "user", "content": "hi"}])


def test_the_client_does_not_call_out_without_a_key(monkeypatch):
    monkeypatch.delenv("XAI_API_KEY", raising=False)

    def boom(*args, **kwargs):
        raise AssertionError("the client must not reach the network")

    monkeypatch.setattr("urllib.request.urlopen", boom)
    with pytest.raises(grok.MissingApiKeyError):
        grok.chat([{"role": "user", "content": "hi"}])


def test_defaults_follow_the_public_documentation(monkeypatch):
    monkeypatch.delenv("XAI_BASE_URL", raising=False)
    monkeypatch.delenv("XAI_MODEL", raising=False)
    assert grok.base_url() == "https://api.x.ai/v1"
    assert grok.model() == "grok-4"
