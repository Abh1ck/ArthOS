from __future__ import annotations

import csv
from dataclasses import asdict
from datetime import date, timedelta
from io import StringIO
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.api.dependencies import AuthenticatedActor, get_current_actor, get_transactional_session
from app.api.v1.schemas import (
    CustomerResponse,
    DashboardResponse,
    ExpenseResponse,
    FinancialSummaryResponse,
    ForecastCreateRequest,
    ForecastResponse,
    GrowthAnalyticsResponse,
    InvoiceResponse,
    MerchantResponse,
    PageResponse,
    SettlementResponse,
    TransactionResponse,
)
from app.models import (
    Customer,
    Expense,
    Settlement,
    Transaction,
)
from app.services.common import (
    ServiceValidationError,
    business_day,
    current_business_day,
)
from app.services.dashboard import get_dashboard_summary
from app.services.finance import (
    create_cash_flow_forecast,
    get_financial_summary,
    get_invoice_balances,
)
from app.services.growth import get_growth_analytics

router = APIRouter(tags=["financial"])


def _page(items: list[object], total: int, page: int, page_size: int) -> dict[str, object]:
    return {
        "items": items,
        "total": total,
        "page": page,
        "page_size": page_size,
    }


def _canonical_invoice_status(
    *,
    paid_paise: int,
    outstanding_paise: int,
    days_overdue: int,
) -> str:
    if outstanding_paise == 0:
        return "paid"
    if days_overdue > 0:
        return "overdue"
    if paid_paise > 0:
        return "partially_paid"
    return "unpaid"


@router.get("/merchant", response_model=MerchantResponse)
def get_merchant(
    actor: AuthenticatedActor = Depends(get_current_actor),
) -> dict[str, object]:
    merchant = actor.merchant
    return {
        "id": merchant.id,
        "name": merchant.name,
        "owner_name": merchant.owner_name,
        "email": merchant.email,
        "phone": merchant.phone,
        "address": merchant.address,
        "currency": merchant.default_currency,
        "language": merchant.default_language,
        "timezone": merchant.timezone,
    }


@router.get("/dashboard", response_model=DashboardResponse)
def dashboard(
    as_of: date | None = None,
    forecast_days: int = Query(default=7, ge=0, le=90),
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    current_day = current_business_day(actor.merchant, as_of)
    return asdict(
        get_dashboard_summary(
            session,
            actor.merchant_id,
            as_of=current_day,
            forecast_days=forecast_days,
        )
    )


@router.get("/financial-summary", response_model=FinancialSummaryResponse)
def financial_summary(
    period_start: date | None = None,
    period_end: date | None = None,
    as_of: date | None = None,
    forecast_days: int = Query(default=7, ge=0, le=90),
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    current_day = current_business_day(actor.merchant, as_of)
    start = period_start or current_day - timedelta(days=29)
    end = period_end or current_day
    if end < start:
        raise ServiceValidationError("Period end must be on or after period start")
    return asdict(
        get_financial_summary(
            session,
            actor.merchant_id,
            period_start=start,
            period_end=end,
            as_of=current_day,
            forecast_days=forecast_days,
        )
    )


@router.get("/transactions", response_model=PageResponse[TransactionResponse])
def transactions(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    search: str | None = Query(default=None, max_length=160),
    status: Literal["pending", "successful", "failed", "refunded"] | None = None,
    direction: Literal["incoming", "outgoing"] | None = None,
    method: Literal["upi", "cash", "card", "bank_transfer"] | None = None,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    filters = [Transaction.merchant_id == actor.merchant_id]
    if status is not None:
        filters.append(Transaction.status == status)
    if direction is not None:
        filters.append(Transaction.direction == direction)
    if method is not None:
        filters.append(Transaction.method == method)
    if search:
        pattern = f"%{search.strip()}%"
        filters.append(
            or_(
                Transaction.provider_reference.ilike(pattern),
                Transaction.description.ilike(pattern),
            )
        )
    total = session.scalar(
        select(func.count()).select_from(Transaction).where(*filters)
    ) or 0
    rows = session.scalars(
        select(Transaction)
        .where(*filters)
        .order_by(Transaction.occurred_at.desc(), Transaction.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return _page(
        [TransactionResponse.model_validate(row) for row in rows],
        total,
        page,
        page_size,
    )


@router.get("/invoices", response_model=PageResponse[InvoiceResponse])
def invoices(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    search: str | None = Query(default=None, max_length=80),
    as_of: date | None = None,
    status: Literal["unpaid", "partially_paid", "paid", "overdue"] | None = None,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    balances = get_invoice_balances(session, actor.merchant_id, as_of=as_of)
    selected = [
        row
        for row in balances
        if (search is None or search.casefold() in row.invoice_number.casefold())
        and (
            status is None
            or status
            == _canonical_invoice_status(
                paid_paise=row.paid_paise,
                outstanding_paise=row.outstanding_paise,
                days_overdue=row.days_overdue,
            )
        )
    ]
    offset = (page - 1) * page_size
    items = [
        InvoiceResponse(
            id=row.invoice_id,
            customer_id=row.customer_id,
            invoice_number=row.invoice_number,
            issued_on=row.issued_on,
            due_on=row.due_on,
            status=_canonical_invoice_status(
                paid_paise=row.paid_paise,
                outstanding_paise=row.outstanding_paise,
                days_overdue=row.days_overdue,
            ),
            currency=actor.merchant.default_currency,
            total_paise=row.total_paise,
            paid_paise=row.paid_paise,
            outstanding_paise=row.outstanding_paise,
            revenue_paise=row.revenue_paise,
            tax_paise=row.tax_paise,
            days_overdue=row.days_overdue,
        )
        for row in selected[offset : offset + page_size]
    ]
    return _page(items, len(selected), page, page_size)


@router.get("/customers", response_model=PageResponse[CustomerResponse])
def customers(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    search: str | None = Query(default=None, max_length=160),
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    customer_rows = session.scalars(
        select(Customer)
        .where(Customer.merchant_id == actor.merchant_id)
        .order_by(Customer.name, Customer.id)
    ).all()
    balances_by_customer: dict[UUID, list[int]] = {}
    for balance in get_invoice_balances(session, actor.merchant_id):
        if balance.outstanding_paise <= 0:
            continue
        values = balances_by_customer.setdefault(balance.customer_id, [0, 0])
        values[0] += balance.outstanding_paise
        values[1] += 1
    needle = search.casefold().strip() if search else None
    selected = [
        customer
        for customer in customer_rows
        if needle is None
        or needle in customer.name.casefold()
        or needle in (customer.email or "").casefold()
        or needle in (customer.phone or "").casefold()
    ]
    offset = (page - 1) * page_size
    items = [
        CustomerResponse(
            id=customer.id,
            name=customer.name,
            phone=customer.phone,
            email=customer.email,
            preferred_language=customer.preferred_language,
            communication_consent=customer.communication_consent,
            outstanding_paise=balances_by_customer.get(customer.id, [0, 0])[0],
            open_invoice_count=balances_by_customer.get(customer.id, [0, 0])[1],
        )
        for customer in selected[offset : offset + page_size]
    ]
    return _page(items, len(selected), page, page_size)


@router.get("/expenses", response_model=PageResponse[ExpenseResponse])
def expenses(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    status: Literal["draft", "accrued", "due", "partially_paid", "paid", "cancelled"] | None = None,
    category: str | None = Query(default=None, max_length=32),
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    filters = [Expense.merchant_id == actor.merchant_id]
    if status is not None:
        filters.append(Expense.status == status)
    if category is not None:
        filters.append(Expense.category == category)
    total = session.scalar(select(func.count()).select_from(Expense).where(*filters)) or 0
    rows = session.scalars(
        select(Expense)
        .where(*filters)
        .order_by(Expense.incurred_at.desc(), Expense.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return _page(
        [ExpenseResponse.model_validate(row) for row in rows],
        total,
        page,
        page_size,
    )


@router.get("/settlements", response_model=PageResponse[SettlementResponse])
def settlements(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    status: Literal["pending", "completed", "failed"] | None = None,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    filters = [Settlement.merchant_id == actor.merchant_id]
    if status is not None:
        filters.append(Settlement.status == status)
    total = session.scalar(
        select(func.count()).select_from(Settlement).where(*filters)
    ) or 0
    rows = session.scalars(
        select(Settlement)
        .where(*filters)
        .order_by(Settlement.expected_at.desc(), Settlement.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return _page(
        [SettlementResponse.model_validate(row) for row in rows],
        total,
        page,
        page_size,
    )


@router.get("/growth", response_model=GrowthAnalyticsResponse)
def growth(
    period_start: date | None = None,
    period_end: date | None = None,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> dict[str, object]:
    as_of = current_business_day(actor.merchant, None)
    start = period_start or as_of - timedelta(days=29)
    end = period_end or as_of
    if end < start:
        raise ServiceValidationError("Period end must be on or after period start")
    return asdict(
        get_growth_analytics(
            session,
            actor.merchant_id,
            period_start=start,
            period_end=end,
        )
    )


@router.post("/forecasts", response_model=ForecastResponse, status_code=201)
def create_forecast(
    payload: ForecastCreateRequest,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> object:
    return create_cash_flow_forecast(
        session,
        actor.merchant_id,
        as_of=payload.as_of,
        forecast_days=payload.forecast_days,
        scenario_name=payload.scenario_name,
    )


@router.get("/reports/transactions.csv")
def export_transactions_csv(
    period_start: date | None = None,
    period_end: date | None = None,
    actor: AuthenticatedActor = Depends(get_current_actor),
    session: Session = Depends(get_transactional_session),
) -> StreamingResponse:
    if period_start is not None and period_end is not None and period_end < period_start:
        raise ServiceValidationError("Period end must be on or after period start")
    statement = select(Transaction).where(
        Transaction.merchant_id == actor.merchant_id
    )
    if period_start is not None or period_end is not None:
        rows = session.scalars(statement.order_by(Transaction.occurred_at, Transaction.id)).all()
        rows = [
            row
            for row in rows
            if (period_start is None or business_day(row.occurred_at, actor.merchant.timezone) >= period_start)
            and (period_end is None or business_day(row.occurred_at, actor.merchant.timezone) <= period_end)
        ]
    else:
        rows = session.scalars(
            statement.order_by(Transaction.occurred_at, Transaction.id)
        ).all()

    output = StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "transaction_id",
            "occurred_at",
            "direction",
            "status",
            "method",
            "amount_paise",
            "currency",
            "provider_reference",
            "description",
        ]
    )
    for row in rows:
        writer.writerow(
            [
                row.id,
                row.occurred_at.isoformat(),
                row.direction,
                row.status,
                row.method,
                row.amount_paise,
                row.currency,
                row.provider_reference or "",
                row.description or "",
            ]
        )
    output.seek(0)
    filename = "arthos-synthetic-transactions.csv"
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
