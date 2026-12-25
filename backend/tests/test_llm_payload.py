"""Request shape per model family: reasoning models get low effort and extra token headroom."""

from __future__ import annotations

from app.core import llm

MESSAGES = [{"role": "user", "content": "hi"}]


def test_reasoning_model_gets_headroom() -> None:
    payload = llm._payload(MESSAGES, "openai/gpt-oss-120b", None, 80)
    assert payload["reasoning_effort"] == "low"
    assert payload["include_reasoning"] is False
    assert payload["max_tokens"] == 80 + llm._REASONING_HEADROOM


def test_other_models_are_unchanged() -> None:
    payload = llm._payload(MESSAGES, "qwen2.5:7b", 0.2, 80)
    assert payload == {
        "model": "qwen2.5:7b",
        "messages": MESSAGES,
        "temperature": 0.2,
        "max_tokens": 80,
    }
