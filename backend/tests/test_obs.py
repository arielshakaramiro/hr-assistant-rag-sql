"""Observability + feedback tests.

Key privacy property: a chat query writes a metric row with NO question/answer text;
text is persisted only when the user submits feedback.
"""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy import select, text

from app.db.models import Feedback, QueryMetric
from app.db.session import SessionLocal
from app.main import app
from tests.conftest import requires_db

MAYA = {"email": "maya@example.com", "password": "demo-maya"}
ADMIN = {"email": "hr@example.com", "password": "demo-hr"}


def _client(creds: dict = MAYA) -> TestClient:
    c = TestClient(app)
    c.post("/api/v1/auth/login", json=creds)
    return c


@requires_db
def test_query_records_metric_without_text() -> None:
    c = _client()
    with SessionLocal() as db:
        before = db.scalar(select(QueryMetric.id).order_by(QueryMetric.id.desc())) or 0
    c.post("/api/v1/chat/ask", json={"question": "What is the overtime policy?"})
    with SessionLocal() as db:
        row = db.scalar(
            select(QueryMetric).where(QueryMetric.id > before).order_by(QueryMetric.id.desc())
        )
    assert row is not None
    assert row.route in ("POLICY", "DATA", "BOTH", "CLARIFY")
    # QueryMetric has no text columns at all — the model cannot store Q/A text.
    assert not any("text" in col.name for col in QueryMetric.__table__.columns)


@requires_db
def test_metrics_endpoint_aggregates() -> None:
    c = _client()
    c.post("/api/v1/chat/ask", json={"question": "What is the overtime policy?"})
    r = c.get("/api/v1/metrics")
    assert r.status_code == 200
    data = r.json()["data"]
    assert data["count"] >= 1
    assert set(data["by_route"]) == {"POLICY", "DATA", "BOTH", "CLARIFY"}


@requires_db
def test_feedback_stores_text_only_on_submit() -> None:
    c = _client()
    with SessionLocal() as db:
        before = db.scalar(select(Feedback.id).order_by(Feedback.id.desc())) or 0
    c.post(
        "/api/v1/feedback",
        json={"question": "q?", "answer": "a.", "route": "POLICY", "rating": "up"},
    )
    with SessionLocal() as db:
        row = db.scalar(select(Feedback).where(Feedback.id > before))
    assert row is not None
    assert row.question_text == "q?"
    assert row.rating == "up"


@requires_db
def test_metrics_requires_auth() -> None:
    assert TestClient(app).get("/api/v1/metrics").status_code == 401


@requires_db
def test_handbook_gaps_counts_policy_abstains_only() -> None:
    # Seed a known metric mix: handbook routes (POLICY/BOTH) with some abstains, plus DATA/CLARIFY
    # rows that must NOT count as handbook gaps.
    with SessionLocal() as db:
        db.execute(text("DELETE FROM query_metric"))
        for route, outcome in [
            ("POLICY", "success"),
            ("POLICY", "success"),
            ("POLICY", "abstained"),
            ("BOTH", "success"),
            ("BOTH", "abstained"),
            ("DATA", "success"),
            ("CLARIFY", "abstained"),
        ]:
            db.add(QueryMetric(route=route, latency_ms=100, outcome=outcome))
        db.commit()

    data = _client(ADMIN).get("/api/v1/admin/gaps").json()["data"]
    # POLICY+BOTH only: 5 total, 2 abstained → 0.4; DATA/CLARIFY excluded.
    assert data["policy_total"] == 5
    assert data["policy_abstained"] == 2
    assert data["abstain_rate"] == 0.4
    assert data["by_route"]["POLICY"] == {"total": 3, "abstained": 1}
    assert data["by_route"]["BOTH"] == {"total": 2, "abstained": 1}


@requires_db
def test_handbook_gaps_requires_admin() -> None:
    assert _client(MAYA).get("/api/v1/admin/gaps").status_code == 403
    assert TestClient(app).get("/api/v1/admin/gaps").status_code == 401
