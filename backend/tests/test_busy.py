"""A failed model call says the service is busy instead of blaming the question."""

from __future__ import annotations

import app.router.classifier as classifier
import app.sql_agent.agent as agent
from app.core.llm import LLMError
from app.router.orchestrator import BUSY_MESSAGE, _data_part, answer_stream


def _down(*args: object, **kwargs: object) -> str:
    raise LLMError("429")


def test_router_failure_says_busy(monkeypatch) -> None:
    monkeypatch.setattr(classifier, "chat", _down)
    handle = answer_stream(None, 1, "What is the overtime policy?")  # type: ignore[arg-type]
    assert "".join(handle.tokens) == BUSY_MESSAGE
    assert handle.final_outcome() == "error"


def test_sql_model_failure_is_not_reported_as_blocked(monkeypatch) -> None:
    monkeypatch.setattr(agent, "chat", _down)
    text, sources, _, outcome = _data_part(1, "How many leave days do I have left?")
    assert text == BUSY_MESSAGE
    assert sources == {}
    assert outcome.value == "error"
