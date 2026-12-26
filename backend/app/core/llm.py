"""Minimal OpenAI-compatible chat client over httpx.

One client serves both local Ollama (qwen2.5, $0, nothing leaves) and hosted Groq
(gpt-oss-120b, free tier) — both speak the OpenAI /chat/completions shape. Provider is
chosen entirely by env (LLM_BASE_URL / LLM_API_KEY / LLM_MODEL), so swapping is config-only.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator

import httpx

from app.core.config import settings

_REASONING_HEADROOM = 1024

logger = logging.getLogger("hr.llm")


class LLMError(RuntimeError):
    """Raised when the provider is unreachable or returns an error (mapped to LLM_UNAVAILABLE)."""


def _payload(
    messages: list[dict[str, str]],
    model: str | None,
    temperature: float | None,
    max_tokens: int,
) -> dict[str, object]:
    name = model or settings.llm_model
    payload: dict[str, object] = {
        "model": name,
        "messages": messages,
        "temperature": settings.llm_temperature if temperature is None else temperature,
        "max_tokens": max_tokens,
    }
    if name.startswith("openai/gpt-oss"):
        # Reasoning tokens come out of the same budget as the answer. Without headroom the
        # small caps used by the router and contextualizer can leave the content empty.
        payload |= {
            "reasoning_effort": "low",
            "include_reasoning": False,
            "max_tokens": max_tokens + _REASONING_HEADROOM,
        }
    return payload


def chat(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    temperature: float | None = None,
    max_tokens: int = 512,
    timeout: float = 60.0,
) -> str:
    """Return the assistant message content for a chat completion."""
    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    payload = _payload(messages, model, temperature, max_tokens)
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    try:
        resp = httpx.post(url, json=payload, headers=headers, timeout=timeout)
        resp.raise_for_status()
    except httpx.HTTPError as exc:  # network error, 4xx/5xx, timeout
        logger.warning("model call failed: %s", exc)
        raise LLMError(str(exc)) from exc
    data = resp.json()
    try:
        return str(data["choices"][0]["message"]["content"])
    except (KeyError, IndexError) as exc:
        raise LLMError(f"unexpected response shape: {data}") from exc


def chat_stream(
    messages: list[dict[str, str]],
    *,
    model: str | None = None,
    temperature: float | None = None,
    max_tokens: int = 512,
    timeout: float = 60.0,
) -> Iterator[str]:
    """Yield assistant content deltas as they arrive (OpenAI-compatible SSE stream).

    Same providers and shape as `chat`, but with `stream: true`: the response is a sequence of
    `data: {...}` lines whose `choices[0].delta.content` carry the incremental text, terminated
    by `data: [DONE]`. Transport errors map to LLMError, exactly as `chat` does.
    """
    url = settings.llm_base_url.rstrip("/") + "/chat/completions"
    payload = _payload(messages, model, temperature, max_tokens) | {"stream": True}
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"}
    try:
        with httpx.stream("POST", url, json=payload, headers=headers, timeout=timeout) as resp:
            resp.raise_for_status()
            for line in resp.iter_lines():
                if not line or not line.startswith("data:"):
                    continue
                data = line[len("data:") :].strip()
                if data == "[DONE]":
                    break
                try:
                    delta = json.loads(data)["choices"][0]["delta"].get("content")
                except (json.JSONDecodeError, KeyError, IndexError):
                    continue  # tolerate keep-alive/role-only chunks
                if delta:
                    yield delta
    except httpx.HTTPError as exc:  # network error, 4xx/5xx, timeout
        logger.warning("model stream failed: %s", exc)
        raise LLMError(str(exc)) from exc
