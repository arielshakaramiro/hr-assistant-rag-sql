"""HR-admin endpoints: whole-company team aggregates for the admin dashboard (PRD F).

Read-only. Gated by require_hr_admin, so only a signed-in hr_admin (role resolved from the
server-side session) reaches it; a normal employee gets 403. No LLM calls, no cost.
"""

from __future__ import annotations

from dataclasses import asdict

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.admin.service import (
    CURRENT_YEAR,
    anomaly_flags,
    company_report,
    employee_detail,
    monthly_trends,
    team_overview,
)
from app.api.deps import get_db, require_hr_admin
from app.core.reason_codes import ErrorCode
from app.db.models import Employee
from app.obs.metrics import handbook_gaps

router = APIRouter(prefix="/api/v1/admin", tags=["admin"])


@router.get("/team")
def team(
    department: str | None = None,
    _: Employee = Depends(require_hr_admin),
    db: Session = Depends(get_db),
) -> dict:
    # `department` optionally narrows every aggregate; absent means whole-company.
    overview = team_overview(db, department=department)
    return {"success": True, "data": asdict(overview)}


@router.get("/employee/{employee_id}")
def employee(
    employee_id: int,
    _: Employee = Depends(require_hr_admin),
    db: Session = Depends(get_db),
) -> dict:
    detail = employee_detail(db, employee_id)
    if detail is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={"code": ErrorCode.NOT_FOUND.value, "message": "Employee not found."},
        )
    return {"success": True, "data": asdict(detail)}


@router.get("/trends")
def trends(
    _: Employee = Depends(require_hr_admin),
    db: Session = Depends(get_db),
) -> dict:
    return {"success": True, "data": asdict(monthly_trends(db))}


@router.get("/gaps")
def gaps(
    _: Employee = Depends(require_hr_admin),
    db: Session = Depends(get_db),
) -> dict:
    # Handbook-coverage gaps from QueryMetric metadata only (no stored question text).
    return {"success": True, "data": asdict(handbook_gaps(db))}


@router.get("/anomalies")
def anomalies(
    _: Employee = Depends(require_hr_admin),
    db: Session = Depends(get_db),
) -> dict:
    # Read-only "needs attention" flags from aggregates (pending leave, meal claims over cap).
    return {"success": True, "data": [asdict(f) for f in anomaly_flags(db)]}


@router.get("/report")
def report(
    _: Employee = Depends(require_hr_admin),
    db: Session = Depends(get_db),
) -> dict:
    # A downloadable plain-text company summary of the same aggregates shown on the dashboard.
    content = company_report(db)
    return {
        "success": True,
        "data": {"filename": f"hr-company-report-{CURRENT_YEAR}.txt", "content": content},
    }
