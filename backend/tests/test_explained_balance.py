"""B1 explained balances: the annual-leave-balance detector and the explanation sentence.

The detector is pure string logic (no DB, no model), so its truth table is pinned here directly.
The explanation sentence is computed from the scoped leave summary, so that assertion needs the
seeded DB (Maya: 12 entitlement − 5 used = 7 remaining, the frozen golden number).
"""

from __future__ import annotations

from sqlalchemy import select

from app.db.models import Employee
from app.db.session import SessionLocal
from app.router.orchestrator import _explain_balance, _is_annual_balance_question
from tests.conftest import requires_db


def test_detector_matches_only_annual_balance_questions() -> None:
    # True: asks for the annual-leave balance (r3's BOTH question and the plain DATA phrasing).
    r3 = "What is my leave balance and what is the annual leave rule?"
    assert _is_annual_balance_question(r3)
    assert _is_annual_balance_question("How many annual leave days do I have left?")
    # False: other BOTH questions must keep the plain merge (sick days r11, remote days r15),
    # and non-leave questions never match.
    assert not _is_annual_balance_question(
        "What is the sick leave policy and how many sick days have I taken?"
    )
    assert not _is_annual_balance_question(
        "Can I work remotely and how many remote days have I logged?"
    )
    assert not _is_annual_balance_question("What is the overtime policy?")


@requires_db
def test_explanation_shows_derivation_for_maya() -> None:
    db = SessionLocal()
    maya_id = db.scalar(select(Employee.id).where(Employee.email == "maya@example.com"))
    assert maya_id is not None
    text = _explain_balance(db, maya_id)
    # Derivation made explicit: remaining 7, of entitlement 12, used 5 (hand-worked, frozen).
    assert "7 of 12" in text
    assert "used 5" in text
