"""HR-admin team dashboard: authorization and aggregate correctness (PRD F).

Runs against the seeded production engine (`make up && make seed`). The admin surface reads
whole-company aggregates on the app role; the employee isolation path (test_isolation.py) is
unchanged and must still pass — that is the leakage=0 gate.
"""

from __future__ import annotations

from fastapi.testclient import TestClient

from app.main import app
from tests.conftest import requires_db

ADMIN = {"email": "hr@example.com", "password": "demo-hr"}
MAYA = {"email": "maya@example.com", "password": "demo-maya"}

TEAM_URL = "/api/v1/admin/team"


def _client_for(creds: dict) -> TestClient:
    c = TestClient(app)
    r = c.post("/api/v1/auth/login", json=creds)
    assert r.status_code == 200, r.text
    return c


@requires_db
def test_admin_sees_team_overview() -> None:
    c = _client_for(ADMIN)
    r = c.get(TEAM_URL)
    assert r.status_code == 200, r.text
    data = r.json()["data"]

    # Headcount and departments (five seeded employees across three departments).
    assert data["headcount"] == 5
    assert data["by_department"] == {"Engineering": 2, "People": 2, "Finance": 1}

    # Leave totals: 5×12 entitlement = 60; used 5+2+0+8+4 = 19 → 41 remaining; one pending (Maya).
    assert data["leave"] == {
        "entitlement_days": 60,
        "used_days": 19,
        "remaining_days": 41,
        "pending_requests": 1,
    }

    # Attendance and claims grouped by status (hand-worked from seed).
    assert data["attendance"] == {"present": 3, "late": 1}
    assert data["claims_count"] == {"paid": 3, "approved": 2, "submitted": 2}

    # Roster: one row per employee, sorted by name, with derived remaining leave.
    roster = data["roster"]
    assert [row["full_name"] for row in roster] == [
        "Adi Santoso",
        "Budi Wijaya",
        "Maya Putri",
        "Rina Hartono",
        "Sari Lestari",
    ]
    maya_row = next(row for row in roster if row["full_name"] == "Maya Putri")
    assert maya_row["remaining_days"] == 7  # 12 − 5, derived not stored (Maya unchanged)


@requires_db
def test_normal_employee_is_forbidden() -> None:
    c = _client_for(MAYA)
    r = c.get(TEAM_URL)
    assert r.status_code == 403
    assert r.json()["detail"]["code"] == "FORBIDDEN"


@requires_db
def test_unauthenticated_is_rejected() -> None:
    r = TestClient(app).get(TEAM_URL)
    assert r.status_code == 401
    assert r.json()["detail"]["code"] == "UNAUTHENTICATED"
