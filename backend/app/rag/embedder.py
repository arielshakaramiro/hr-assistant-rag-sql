"""Embeddings via an OpenAI-compatible /v1/embeddings endpoint (ADR-8).

Hosted by env (EMBED_BASE_URL / EMBED_API_KEY / EMBED_MODEL / EMBED_DIM), exactly like the chat
client — so the production image carries no torch/sentence-transformers and stays well inside a
512 MB host. A local Ollama embedding model (e.g. nomic-embed-text) speaks the same protocol, so
dev/CI can run $0 with nothing leaving the machine.

Privacy note: unlike the old in-process model, text sent here LEAVES the backend to the embedding
provider — the handbook chunks at ingest time and the employee's question at query time. See
SECURITY.md / ADR-8. Pick a provider whose terms suit; the handbook is synthetic here.
"""

from __future__ import annotations

import httpx

from app.core.config import settings
from app.core.llm import LLMError


class EmbeddingError(LLMError):
    """Raised when the embedding provider is unreachable or returns an unexpected response.

    Subclasses LLMError so the existing provider-failure handling (recoverable error surfaced to
    the user, never a crash) covers a failed embedding call too — e.g. retrieval at query time.
    """


def embed(texts: list[str]) -> list[list[float]]:
    """Return one embedding vector per input text, via the configured endpoint.

    Validates the vector dimension against EMBED_DIM so a provider/model mismatch fails loudly
    here rather than surfacing later as a pgvector dimension error on insert or query.
    """
    if not texts:
        return []
    url = settings.embed_base_url.rstrip("/") + "/embeddings"
    payload = {"model": settings.embed_model, "input": texts}
    headers = {"Authorization": f"Bearer {settings.embed_api_key}"}
    try:
        resp = httpx.post(url, json=payload, headers=headers, timeout=60.0)
        resp.raise_for_status()
    except httpx.HTTPError as exc:  # network error, 4xx/5xx, timeout
        raise EmbeddingError(str(exc)) from exc
    data = resp.json()
    try:
        # OpenAI shape: {"data": [{"embedding": [...], "index": i}]}; order by index to be safe.
        items = sorted(data["data"], key=lambda d: d["index"])
        vectors = [[float(x) for x in item["embedding"]] for item in items]
    except (KeyError, IndexError, TypeError) as exc:
        raise EmbeddingError(f"unexpected response shape: {data}") from exc
    if len(vectors) != len(texts):
        raise EmbeddingError(f"expected {len(texts)} vectors, got {len(vectors)}")
    for v in vectors:
        if len(v) != settings.embed_dim:
            raise EmbeddingError(
                f"embedding dim {len(v)} != configured EMBED_DIM {settings.embed_dim} "
                f"(model {settings.embed_model}) — update EMBED_DIM and re-ingest"
            )
    return vectors


def embed_one(text: str) -> list[float]:
    return embed([text])[0]
