"""Startup ingestion of the handbook: fills an empty table once, leaves a filled one alone."""

from __future__ import annotations

import pytest
from sqlalchemy import func, select, text

from app.core.config import settings
from app.db import seed
from app.db.models import Employee, PolicyChunk
from app.db.session import SessionLocal
from tests.conftest import requires_db


def _count(model: type) -> int:
    with SessionLocal() as db:
        return db.scalar(select(func.count()).select_from(model)) or 0


@requires_db
def test_ingests_only_when_empty(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(seed, "embed", lambda ts: [[0.1] * settings.embed_dim for _ in ts])
    with SessionLocal() as db:
        db.execute(text("DELETE FROM policy_chunk"))
        db.commit()
    employees = _count(Employee)

    n = seed.ingest_policies_if_empty()
    assert n > 0
    assert _count(PolicyChunk) == n
    assert seed.ingest_policies_if_empty() == 0
    assert _count(PolicyChunk) == n
    assert _count(Employee) == employees

    # Leave the table as CI's --no-policies seed made it.
    with SessionLocal() as db:
        db.execute(text("DELETE FROM policy_chunk"))
        db.execute(text("DELETE FROM policy_doc"))
        db.commit()
