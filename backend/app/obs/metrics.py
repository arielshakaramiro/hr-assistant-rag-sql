"""Per-query observability. Records metadata ONLY — never question/answer text (privacy, by
design: text is stored only for feedback-tagged items, see app.api.feedback).

Each handled chat request writes one QueryMetric row with the route, latency, estimated cost
and outcome. The /metrics endpoint aggregates these for the dashboard and the README.
"""

from __future__ import annotations

import json
import logging
import time
from contextlib import contextmanager
from dataclasses import dataclass

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import QueryMetric

logger = logging.getLogger("hr.metrics")


@dataclass
class MetricsSummary:
    count: int
    p95_latency_ms: int
    mean_cost_usd: float
    failure_rate: float
    by_route: dict[str, int]
    p95_ttft_ms: int  # p95 time-to-first-token over streamed answers (0 if none yet)


@dataclass
class HandbookGaps:
    """Where the handbook is thin, from metadata ONLY (no question text is stored anywhere but
    feedback). A POLICY query that abstained means retrieval/grounding couldn't answer it from the
    handbook — a coverage gap. We report the POLICY abstain count and rate, plus the per-route
    totals so the rate has context. BOTH is included because its policy half can also abstain."""

    policy_total: int  # POLICY + BOTH queries (the routes that read the handbook)
    policy_abstained: int
    abstain_rate: float  # policy_abstained / policy_total (0.0 when none yet)
    by_route: dict[str, dict[str, int]]  # route -> {"total", "abstained"}


def record(
    db: Session,
    route: str,
    latency_ms: int,
    outcome: str,
    est_cost_usd: float = 0.0,
    ttft_ms: int | None = None,
) -> None:
    db.add(
        QueryMetric(
            route=route,
            latency_ms=latency_ms,
            outcome=outcome,
            est_cost_usd=est_cost_usd,
            ttft_ms=ttft_ms,
        )
    )
    db.commit()
    # Structured log line (no Q/A text) for external aggregation if wired later.
    logger.info(
        json.dumps(
            {
                "route": route,
                "latency_ms": latency_ms,
                "outcome": outcome,
                "cost": est_cost_usd,
                "ttft_ms": ttft_ms,
            }
        )
    )


@contextmanager
def timed():
    """Measure wall-clock latency of the enclosed block in milliseconds."""
    start = time.monotonic()
    holder = {"ms": 0}
    try:
        yield holder
    finally:
        holder["ms"] = int((time.monotonic() - start) * 1000)


def summary(db: Session) -> MetricsSummary:
    total = db.scalar(select(func.count(QueryMetric.id))) or 0
    if total == 0:
        return MetricsSummary(
            0, 0, 0.0, 0.0, {r: 0 for r in ("POLICY", "DATA", "BOTH", "CLARIFY")}, 0
        )

    # p95 latency via percentile_cont (Postgres).
    p95 = db.scalar(select(func.percentile_cont(0.95).within_group(QueryMetric.latency_ms.asc())))
    # p95 time-to-first-token over streamed rows only (ttft_ms is null for /ask and blocked).
    p95_ttft = db.scalar(
        select(func.percentile_cont(0.95).within_group(QueryMetric.ttft_ms.asc())).where(
            QueryMetric.ttft_ms.is_not(None)
        )
    )
    mean_cost = db.scalar(select(func.avg(QueryMetric.est_cost_usd))) or 0
    failures = (
        db.scalar(select(func.count(QueryMetric.id)).where(QueryMetric.outcome == "error")) or 0
    )
    rows = db.execute(
        select(QueryMetric.route, func.count(QueryMetric.id)).group_by(QueryMetric.route)
    ).all()
    by_route = {r: 0 for r in ("POLICY", "DATA", "BOTH", "CLARIFY")}
    for route, n in rows:
        by_route[route] = n
    return MetricsSummary(
        count=total,
        p95_latency_ms=int(p95 or 0),
        mean_cost_usd=round(float(mean_cost), 6),
        failure_rate=round(failures / total, 4),
        by_route=by_route,
        p95_ttft_ms=int(p95_ttft or 0),
    )


# The handbook-reading routes. A DATA/CLARIFY abstain is not a handbook gap, so they are excluded.
_HANDBOOK_ROUTES = ("POLICY", "BOTH")


def handbook_gaps(db: Session) -> HandbookGaps:
    """Coverage gaps inferred from QueryMetric metadata only. An abstained POLICY/BOTH query is
    one the handbook couldn't answer — a signal of where to improve it, with no stored text."""
    rows = db.execute(
        select(
            QueryMetric.route,
            func.count(QueryMetric.id),
            func.count(QueryMetric.id).filter(QueryMetric.outcome == "abstained"),
        )
        .where(QueryMetric.route.in_(_HANDBOOK_ROUTES))
        .group_by(QueryMetric.route)
    ).all()

    by_route = {r: {"total": 0, "abstained": 0} for r in _HANDBOOK_ROUTES}
    for route, total, abstained in rows:
        by_route[route] = {"total": int(total), "abstained": int(abstained)}

    policy_total = sum(v["total"] for v in by_route.values())
    policy_abstained = sum(v["abstained"] for v in by_route.values())
    rate = round(policy_abstained / policy_total, 4) if policy_total else 0.0
    return HandbookGaps(
        policy_total=policy_total,
        policy_abstained=policy_abstained,
        abstain_rate=rate,
        by_route=by_route,
    )
