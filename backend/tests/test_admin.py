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
def test_department_filter_narrows_every_aggregate() -> None:
    # Engineering = Maya + Budi. The filter must scope the per-employee aggregates too (leave/
    # attendance/claims), not just headcount — the app role bypasses RLS, so scope is explicit.
    c = _client_for(ADMIN)
    data = c.get(TEAM_URL, params={"department": "Engineering"}).json()["data"]
    assert data["headcount"] == 2
    assert data["by_department"] == {"Engineering": 2}
    # entitlement 2×12 = 24; used 5 (Maya) + 8 (Budi) = 13 → 11 remaining; one pending (Maya).
    assert data["leave"] == {
        "entitlement_days": 24,
        "used_days": 13,
        "remaining_days": 11,
        "pending_requests": 1,
    }
    assert data["attendance"] == {"present": 2, "late": 1}  # Adi's present row excluded
    assert data["claims_count"] == {"paid": 2, "approved": 2}  # Adi's submitted meal excluded
    assert [row["full_name"] for row in data["roster"]] == ["Budi Wijaya", "Maya Putri"]


@requires_db
def test_employee_drill_down_matches_self_service() -> None:
    c = _client_for(ADMIN)
    roster = c.get(TEAM_URL).json()["data"]["roster"]
    budi_id = next(row["employee_id"] for row in roster if row["full_name"] == "Budi Wijaya")
    data = c.get(f"/api/v1/admin/employee/{budi_id}").json()["data"]
    assert data["full_name"] == "Budi Wijaya"
    assert data["department"] == "Engineering"
    # Budi: entitlement 12, used 8 → 4 remaining (derived); two leave records; two claims.
    assert data["leave"]["used_days"] == 8
    assert data["leave"]["remaining_days"] == 4
    assert len(data["leave"]["records"]) == 2
    assert len(data["claims"]["claims"]) == 2


@requires_db
def test_employee_drill_down_unknown_id_is_404() -> None:
    c = _client_for(ADMIN)
    r = c.get("/api/v1/admin/employee/999999")
    assert r.status_code == 404
    assert r.json()["detail"]["code"] == "NOT_FOUND"


@requires_db
def test_monthly_trends_has_twelve_zero_filled_buckets() -> None:
    c = _client_for(ADMIN)
    data = c.get("/api/v1/admin/trends").json()["data"]
    # Leave days by start_date month (deterministic from seed): Feb 4, Mar 3, Apr 2, May 1,
    # Jun 1, Jul 4, Sep 2; other months 0.
    assert data["leave_days"] == [0, 4, 3, 2, 1, 1, 4, 0, 2, 0, 0, 0]
    # Claim amount by created_at month — assert only the explicitly-dated Budi/Sari claims
    # (Maya/Adi claims use the seed-time default, so their month is not deterministic).
    amount = data["claim_amount"]
    assert len(amount) == 12
    assert amount[1] == 200000  # Feb — Budi transport
    assert amount[3] == 150000  # Apr — Sari meal
    assert amount[6] == 600000  # Jul — Budi medical
    assert amount[9] == 90000  # Oct — Sari transport


@requires_db
def test_anomaly_flags_from_seed() -> None:
    c = _client_for(ADMIN)
    flags = c.get("/api/v1/admin/anomalies").json()["data"]
    by_code = {f["code"]: f for f in flags}
    # Seed has one pending leave request (Maya) and one meal claim over the Rp 100,000 cap
    # (Sari, 150,000). Each surfaces as a warn flag with its count.
    assert by_code["pending_leave"]["count"] == 1
    assert by_code["pending_leave"]["severity"] == "warn"
    assert by_code["meal_over_cap"]["count"] == 1
    assert "100,000" in by_code["meal_over_cap"]["label"]


@requires_db
def test_anomalies_require_admin() -> None:
    assert _client_for(MAYA).get("/api/v1/admin/anomalies").status_code == 403
    assert TestClient(app).get("/api/v1/admin/anomalies").status_code == 401


@requires_db
def test_company_report_composes_the_aggregates() -> None:
    c = _client_for(ADMIN)
    data = c.get("/api/v1/admin/report").json()["data"]
    assert data["filename"] == "hr-company-report-2026.txt"
    text = data["content"]
    # Key sections and hand-worked seed figures are present (same numbers as the dashboard).
    assert "HR COMPANY REPORT" in text
    assert "Headcount: 5" in text
    assert "19 used / 60 entitled" in text
    assert "leave request(s) awaiting a decision" in text
    assert "above the Rp 100,000 cap" in text


@requires_db
def test_report_requires_admin() -> None:
    assert _client_for(MAYA).get("/api/v1/admin/report").status_code == 403
    assert TestClient(app).get("/api/v1/admin/report").status_code == 401


@requires_db
def test_drill_down_requires_admin() -> None:
    c = _client_for(MAYA)
    assert c.get("/api/v1/admin/employee/1").status_code == 403
    assert c.get("/api/v1/admin/trends").status_code == 403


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
