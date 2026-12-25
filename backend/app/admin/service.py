"""Team-aggregate service for the HR-admin dashboard (PRD F, backlog item).

Whole-company, read-only aggregates built with parameter-free SQLAlchemy queries on the APP
engine. The app role bypasses row-level security, so these queries see every employee's rows —
by design and only here, behind the require_hr_admin guard. The employee SQL-agent path (the
read-only hr_ro role + RLS, the leakage=0 gate) is never touched by this module.

Remaining leave is DERIVED (entitlement - used), never stored (DATABASE.md §5). The current year
matches the seed/SQL-agent convention (2026).
"""

from __future__ import annotations

from dataclasses import dataclass, field

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.db.models import AttendanceRecord, Claim, Employee, LeaveBalance, LeaveRecord

CURRENT_YEAR = 2026  # same convention as the SQL agent schema and the seed

# The one published numeric claim limit in the handbook (§6.3: meal claims capped at
# Rp 100,000/day). A meal claim above it is an exception HR may want to review.
MEAL_CLAIM_CAP = 100_000


@dataclass(frozen=True)
class RosterRow:
    employee_id: int  # lets the dashboard link a row to the drill-down endpoint
    full_name: str
    department: str
    role: str
    entitlement_days: int
    used_days: int
    remaining_days: int


@dataclass(frozen=True)
class TeamOverview:
    headcount: int
    by_department: dict[str, int]
    leave: dict[str, int]  # entitlement_days, used_days, remaining_days, pending_requests
    attendance: dict[str, int]  # count per status
    claims_count: dict[str, int]  # count per status
    claims_amount: dict[str, float]  # summed amount per status
    roster: list[RosterRow] = field(default_factory=list)


@dataclass(frozen=True)
class EmployeeDetail:
    employee_id: int
    full_name: str
    department: str
    role: str
    leave: dict  # LeaveSummary as a dict
    attendance: dict  # AttendanceSummary as a dict
    claims: dict  # ClaimsSummary as a dict


@dataclass(frozen=True)
class MonthlyTrends:
    # Twelve buckets (Jan..Dec); months with no activity are zero. Leave is days taken by
    # LeaveRecord.start_date month; claims is total amount by Claim.created_at month.
    leave_days: list[int]
    claim_amount: list[float]


@dataclass(frozen=True)
class AnomalyFlag:
    code: str  # stable identifier (pending_leave | meal_over_cap)
    label: str  # human-readable, count already folded in
    count: int
    severity: str  # warn | info — drives the dashboard pill colour


def _employee_ids(db: Session, department: str | None) -> set[int] | None:
    """The set of employee ids in `department`, or None when no filter is applied. Used to scope
    the per-employee aggregates (leave/attendance/claims), which have no department column."""
    if department is None:
        return None
    return set(db.scalars(select(Employee.id).where(Employee.department == department)).all())


def team_overview(db: Session, department: str | None = None) -> TeamOverview:
    """Whole-company aggregates, optionally narrowed to one department. The app role bypasses RLS,
    so the department scope is applied EXPLICITLY in every query here (never by the database)."""
    ids = _employee_ids(db, department)

    def scope_emp(stmt: Select) -> Select:
        return stmt.where(Employee.department == department) if department else stmt

    def scope_by_emp(stmt: Select, column: object) -> Select:
        return stmt.where(column.in_(ids)) if ids is not None else stmt  # type: ignore[attr-defined]

    headcount = db.scalar(scope_emp(select(func.count(Employee.id)))) or 0
    by_department = {
        dept: n
        for dept, n in db.execute(
            scope_emp(select(Employee.department, func.count(Employee.id))).group_by(
                Employee.department
            )
        ).all()
    }

    # Current-year leave totals; remaining is derived, not stored.
    entitlement = (
        db.scalar(
            scope_by_emp(
                select(func.coalesce(func.sum(LeaveBalance.entitlement_days), 0)).where(
                    LeaveBalance.year == CURRENT_YEAR
                ),
                LeaveBalance.employee_id,
            )
        )
        or 0
    )
    used = (
        db.scalar(
            scope_by_emp(
                select(func.coalesce(func.sum(LeaveBalance.used_days), 0)).where(
                    LeaveBalance.year == CURRENT_YEAR
                ),
                LeaveBalance.employee_id,
            )
        )
        or 0
    )
    pending = (
        db.scalar(
            scope_by_emp(
                select(func.count(LeaveRecord.id)).where(LeaveRecord.status == "pending"),
                LeaveRecord.employee_id,
            )
        )
        or 0
    )
    leave = {
        "entitlement_days": int(entitlement),
        "used_days": int(used),
        "remaining_days": int(entitlement) - int(used),
        "pending_requests": int(pending),
    }

    attendance = {
        status: n
        for status, n in db.execute(
            scope_by_emp(
                select(AttendanceRecord.status, func.count(AttendanceRecord.id)),
                AttendanceRecord.employee_id,
            ).group_by(AttendanceRecord.status)
        ).all()
    }

    claims_rows = db.execute(
        scope_by_emp(
            select(
                Claim.status,
                func.count(Claim.id),
                func.coalesce(func.sum(Claim.amount), 0),
            ),
            Claim.employee_id,
        ).group_by(Claim.status)
    ).all()
    claims_count = {status: int(n) for status, n, _ in claims_rows}
    claims_amount = {status: float(amount) for status, _, amount in claims_rows}

    # Roster: one row per employee with their current-year leave summary (LEFT JOIN so an
    # employee without a balance row still appears). No raw leave/attendance/claim rows.
    roster_rows = db.execute(
        scope_emp(
            select(
                Employee.id,
                Employee.full_name,
                Employee.department,
                Employee.role,
                func.coalesce(LeaveBalance.entitlement_days, 0),
                func.coalesce(LeaveBalance.used_days, 0),
            )
        )
        .outerjoin(
            LeaveBalance,
            (LeaveBalance.employee_id == Employee.id) & (LeaveBalance.year == CURRENT_YEAR),
        )
        .order_by(Employee.full_name)
    ).all()
    roster = [
        RosterRow(
            employee_id=emp_id,
            full_name=name,
            department=dept,
            role=role,
            entitlement_days=int(ent),
            used_days=int(usd),
            remaining_days=int(ent) - int(usd),
        )
        for emp_id, name, dept, role, ent, usd in roster_rows
    ]

    return TeamOverview(
        headcount=int(headcount),
        by_department=by_department,
        leave=leave,
        attendance=attendance,
        claims_count=claims_count,
        claims_amount=claims_amount,
        roster=roster,
    )


def employee_detail(db: Session, employee_id: int) -> EmployeeDetail | None:
    """One employee's own leave/attendance/claims summary for the admin drill-down. Returns None
    when the id does not exist (the endpoint maps that to 404). Reuses the self-service service so
    the admin view and the employee's own view compute identical numbers."""
    from dataclasses import asdict

    from app.me.service import attendance_summary, claims_summary, leave_summary

    emp = db.get(Employee, employee_id)
    if emp is None:
        return None
    return EmployeeDetail(
        employee_id=emp.id,
        full_name=emp.full_name,
        department=emp.department,
        role=emp.role,
        leave=asdict(leave_summary(db, emp.id)),
        attendance=asdict(attendance_summary(db, emp.id)),
        claims=asdict(claims_summary(db, emp.id)),
    )


def monthly_trends(db: Session) -> MonthlyTrends:
    """Twelve-month company trend of leave days taken and claim amounts, for the dashboard chart.
    Buckets are keyed by month (1..12) and zero-filled so the chart always has 12 columns."""
    leave_days = [0] * 12
    for month, days in db.execute(
        select(
            func.extract("month", LeaveRecord.start_date),
            func.coalesce(func.sum(LeaveRecord.days), 0),
        )
        .where(func.extract("year", LeaveRecord.start_date) == CURRENT_YEAR)
        .group_by(func.extract("month", LeaveRecord.start_date))
    ).all():
        leave_days[int(month) - 1] = int(days)

    claim_amount = [0.0] * 12
    for month, amount in db.execute(
        select(
            func.extract("month", Claim.created_at),
            func.coalesce(func.sum(Claim.amount), 0),
        )
        .where(func.extract("year", Claim.created_at) == CURRENT_YEAR)
        .group_by(func.extract("month", Claim.created_at))
    ).all():
        claim_amount[int(month) - 1] = float(amount)

    return MonthlyTrends(leave_days=leave_days, claim_amount=claim_amount)


def anomaly_flags(db: Session) -> list[AnomalyFlag]:
    """Read-only "needs attention" callouts computed from whole-company aggregates: leave requests
    awaiting a decision, and meal claims above the handbook's published cap. Counts only — no raw
    per-employee rows (the drill-down is the place for that). A flag is omitted when its count is
    zero so the dashboard shows only live issues."""
    flags: list[AnomalyFlag] = []

    pending = (
        db.scalar(select(func.count(LeaveRecord.id)).where(LeaveRecord.status == "pending")) or 0
    )
    if pending:
        flags.append(
            AnomalyFlag(
                code="pending_leave",
                label=f"{pending} leave request(s) awaiting a decision",
                count=int(pending),
                severity="warn",
            )
        )

    over_cap = (
        db.scalar(
            select(func.count(Claim.id)).where(
                Claim.claim_type == "meal", Claim.amount > MEAL_CLAIM_CAP
            )
        )
        or 0
    )
    if over_cap:
        flags.append(
            AnomalyFlag(
                code="meal_over_cap",
                label=f"{over_cap} meal claim(s) above the Rp {MEAL_CLAIM_CAP:,} cap",
                count=int(over_cap),
                severity="warn",
            )
        )

    return flags


MONTH_NAMES = (
    "Jan",
    "Feb",
    "Mar",
    "Apr",
    "May",
    "Jun",
    "Jul",
    "Aug",
    "Sep",
    "Oct",
    "Nov",
    "Dec",
)


def company_report(db: Session) -> str:
    """A plain-text, whole-company summary for HR to download — the same aggregates shown on the
    dashboard, composed into one document. Reuses the existing aggregate functions so the report
    and the dashboard can never disagree. Read-only, no LLM. (Scheduling/emailing a report is
    deferred — notifications are out of scope; this covers the download half of the item.)"""
    # Local import avoids an obs→admin cycle at module load.
    from app.obs.metrics import handbook_gaps

    ov = team_overview(db)
    trends = monthly_trends(db)
    gaps = handbook_gaps(db)
    flags = anomaly_flags(db)

    lines: list[str] = []
    lines.append(f"HR COMPANY REPORT — {CURRENT_YEAR}")
    lines.append("(All figures synthetic; whole-company, read-only.)")
    lines.append("")

    lines.append("OVERVIEW")
    lines.append(f"  Headcount: {ov.headcount}")
    lines.append(
        f"  Leave: {ov.leave['used_days']} used / {ov.leave['entitlement_days']} entitled "
        f"→ {ov.leave['remaining_days']} remaining; {ov.leave['pending_requests']} pending"
    )
    lines.append("")

    lines.append("BY DEPARTMENT")
    for dept, n in sorted(ov.by_department.items()):
        lines.append(f"  {dept}: {n}")
    lines.append("")

    lines.append("CLAIMS BY STATUS")
    for status in sorted(ov.claims_count):
        amount = ov.claims_amount.get(status, 0.0)
        lines.append(f"  {status}: {ov.claims_count[status]} (Rp {amount:,.0f})")
    lines.append("")

    lines.append("MONTHLY TRENDS (leave days taken / claim amount)")
    for i, name in enumerate(MONTH_NAMES):
        lines.append(f"  {name}: {trends.leave_days[i]} days / Rp {trends.claim_amount[i]:,.0f}")
    lines.append("")

    lines.append("HANDBOOK GAPS")
    lines.append(
        f"  Policy/both queries: {gaps.policy_total}; abstained: {gaps.policy_abstained} "
        f"({gaps.abstain_rate:.0%})"
    )
    lines.append("")

    lines.append("NEEDS ATTENTION")
    if flags:
        for f in flags:
            lines.append(f"  - {f.label}")
    else:
        lines.append("  (nothing flagged)")
    lines.append("")

    return "\n".join(lines)
