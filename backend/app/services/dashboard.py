from __future__ import annotations

from dataclasses import dataclass
from datetime import date, timedelta
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models import ApprovalRequest
from app.services.common import require_merchant
from app.services.finance import (
    FinancialSummary,
    get_financial_summary,
    get_invoice_balances,
)
from app.services.growth import GrowthAnalytics, get_growth_analytics
from app.services.reconciliation import ReconciliationSummary, get_reconciliation_summary
from app.services.recovery import list_recovery_candidates
from app.services.security import SecuritySummary, get_security_summary


@dataclass(frozen=True, slots=True)
class DashboardSummary:
    financials: FinancialSummary
    growth: GrowthAnalytics
    reconciliation: ReconciliationSummary
    security: SecuritySummary
    overdue_invoice_count: int
    recovery_priority_count: int
    pending_approval_count: int


def get_dashboard_summary(
    session: Session,
    merchant_id: UUID,
    *,
    as_of: date,
    forecast_days: int = 7,
) -> DashboardSummary:
    require_merchant(session, merchant_id)
    period_start = as_of - timedelta(days=29)
    financials = get_financial_summary(
        session,
        merchant_id,
        period_start=period_start,
        period_end=as_of,
        as_of=as_of,
        forecast_days=forecast_days,
    )
    growth = get_growth_analytics(
        session,
        merchant_id,
        period_start=period_start,
        period_end=as_of,
    )
    reconciliation = get_reconciliation_summary(session, merchant_id)
    security = get_security_summary(session, merchant_id)
    recovery_candidates = list_recovery_candidates(
        session,
        merchant_id,
        as_of=as_of,
    )
    pending_approval_count = session.scalar(
        select(func.count())
        .select_from(ApprovalRequest)
        .where(
            ApprovalRequest.merchant_id == merchant_id,
            ApprovalRequest.status == "pending",
        )
    ) or 0
    overdue_invoice_count = sum(
        row.outstanding_paise > 0 and row.days_overdue > 0
        for row in get_invoice_balances(session, merchant_id, as_of=as_of)
    )
    return DashboardSummary(
        financials=financials,
        growth=growth,
        reconciliation=reconciliation,
        security=security,
        overdue_invoice_count=overdue_invoice_count,
        recovery_priority_count=len(recovery_candidates),
        pending_approval_count=pending_approval_count,
    )
