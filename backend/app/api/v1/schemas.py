from __future__ import annotations

from datetime import date, datetime
from decimal import Decimal
from typing import Any, Generic, Literal, TypeVar
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator

ItemT = TypeVar("ItemT")


class PageResponse(BaseModel, Generic[ItemT]):
    items: list[ItemT]
    total: int
    page: int
    page_size: int


class DemoLoginRequest(BaseModel):
    merchant_id: UUID
    email: str = Field(min_length=3, max_length=254)

    @field_validator("email")
    @classmethod
    def normalize_email(cls, value: str) -> str:
        return value.strip().lower()


class DemoLoginResponse(BaseModel):
    access_token: str
    token_type: Literal["bearer"] = "bearer"
    expires_in: int
    demo_only: Literal[True] = True
    user_id: UUID
    merchant_id: UUID
    role: str


class MerchantResponse(BaseModel):
    id: UUID
    name: str
    owner_name: str | None
    email: str | None
    phone: str | None
    address: str | None
    currency: str
    language: str
    timezone: str


class UserResponse(BaseModel):
    id: UUID
    display_name: str
    email: str
    role: str
    merchant_id: UUID


class ActorResponse(BaseModel):
    user: UserResponse
    merchant: MerchantResponse


class TransactionResponse(BaseModel):
    id: UUID
    direction: str
    method: str
    status: str
    amount_paise: int
    currency: str
    provider_name: str | None
    provider_reference: str | None
    customer_id: UUID | None
    supplier_id: UUID | None
    expense_id: UUID | None
    supplier_bill_id: UUID | None
    description: str | None
    occurred_at: datetime

    model_config = ConfigDict(from_attributes=True)


class InvoiceResponse(BaseModel):
    id: UUID
    customer_id: UUID
    invoice_number: str
    issued_on: date
    due_on: date
    status: str
    currency: str
    total_paise: int
    paid_paise: int
    outstanding_paise: int
    revenue_paise: int
    tax_paise: int
    days_overdue: int


class CustomerResponse(BaseModel):
    id: UUID
    name: str
    phone: str | None
    email: str | None
    preferred_language: str
    communication_consent: bool
    outstanding_paise: int
    open_invoice_count: int


class ExpenseResponse(BaseModel):
    id: UUID
    category: str
    description: str
    amount_paise: int
    currency: str
    incurred_at: datetime
    due_date: date | None
    status: str
    supplier_id: UUID | None
    supplier_bill_id: UUID | None

    model_config = ConfigDict(from_attributes=True)


class SettlementResponse(BaseModel):
    id: UUID
    provider_name: str
    provider_reference: str
    gross_amount_paise: int
    fees_paise: int
    net_amount_paise: int
    currency: str
    status: str
    expected_at: datetime
    settled_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class ApprovalResponse(BaseModel):
    id: UUID
    requester_type: str
    action_type: str
    action_payload: dict[str, Any]
    status: str
    requested_at: datetime
    decided_at: datetime | None
    expires_at: datetime | None
    executed_at: datetime | None

    model_config = ConfigDict(from_attributes=True)


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]


class ReminderDraftRequest(BaseModel):
    channel: Literal["email", "sms", "whatsapp", "phone", "in_app", "manual"] = "in_app"


class RecoveryCandidateResponse(BaseModel):
    invoice_id: UUID
    invoice_number: str
    customer_id: UUID
    customer_name: str
    preferred_language: str
    due_on: date
    days_overdue: int
    outstanding_paise: int
    open_promise_count: int


class RecoveryActionResponse(BaseModel):
    id: UUID
    customer_id: UUID
    invoice_id: UUID
    action_type: str
    channel: str
    status: str
    content_preview: str | None
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ReconciliationExceptionResponse(BaseModel):
    record_id: UUID
    transaction_id: UUID
    provider_reference: str | None
    status: str
    transaction_amount_paise: int
    settlement_amount_paise: int | None
    difference_paise: int | None
    notes: str | None


class ReconciliationSummaryResponse(BaseModel):
    matched_count: int
    unmatched_count: int
    exception_count: int
    ignored_count: int
    discrepancy_paise: int
    exceptions: list[ReconciliationExceptionResponse]


class ReconciliationReviewRequest(BaseModel):
    decision: Literal["matched", "ignored"]
    settlement_item_id: UUID | None = None
    notes: str | None = Field(default=None, max_length=1_000)


class ReconciliationRecordResponse(BaseModel):
    id: UUID
    transaction_id: UUID
    settlement_item_id: UUID | None
    status: str
    match_source: str
    notes: str | None
    reviewed_at: datetime | None


class LedgerEvidenceResponse(BaseModel):
    transaction_id: UUID
    direction: str
    status: str
    amount_paise: int
    provider_reference: str | None


class ReceiptClaimReviewResponse(BaseModel):
    receipt_id: UUID
    stored_verification_status: str
    review_result: str
    evidence_source: str
    verified: Literal[False]
    candidates: list[LedgerEvidenceResponse]


class SecuritySummaryResponse(BaseModel):
    open_alert_count: int
    under_review_alert_count: int
    critical_alert_count: int
    unverified_receipt_count: int


class DailyRevenueResponse(BaseModel):
    day: date
    revenue_paise: int


class ExpenseCategoryTotalResponse(BaseModel):
    category: str
    amount_paise: int


class ProductPerformanceResponse(BaseModel):
    product_id: UUID
    name: str
    sku: str | None
    units_sold: Decimal
    revenue_paise: int
    cost_of_goods_sold_paise: int | None
    gross_profit_paise: int | None
    uncosted_item_count: int


class GrowthAnalyticsResponse(BaseModel):
    merchant_id: UUID
    currency: str
    period_start: date
    period_end: date
    total_revenue_paise: int
    revenue_by_day: list[DailyRevenueResponse]
    operating_expenses_by_category: list[ExpenseCategoryTotalResponse]
    product_performance: list[ProductPerformanceResponse]


class FinancialSummaryResponse(BaseModel):
    merchant_id: UUID
    currency: str
    as_of: date
    period_start: date
    period_end: date
    forecast_days: int
    revenue_paise: int
    tax_paise: int
    cost_of_goods_sold_paise: int
    uncosted_item_count: int
    gross_profit_paise: int
    operating_expenses_paise: int
    net_operating_profit_paise: int
    cash_balance_paise: int
    receivables_paise: int
    overdue_receivables_paise: int
    upcoming_obligations_paise: int
    overdue_obligations_paise: int
    expected_receipts_paise: int
    potential_recovery_paise: int
    projected_closing_balance_paise: int
    projected_shortage_paise: int


class DashboardResponse(BaseModel):
    financials: FinancialSummaryResponse
    growth: GrowthAnalyticsResponse
    reconciliation: ReconciliationSummaryResponse
    security: SecuritySummaryResponse
    overdue_invoice_count: int
    recovery_priority_count: int
    pending_approval_count: int


class ConversationCreateRequest(BaseModel):
    language: Literal["English", "Hindi", "Kannada"] | None = None
    title: str = Field(default="New conversation", min_length=1, max_length=200)


class ConversationRenameRequest(BaseModel):
    title: str = Field(min_length=1, max_length=200)


class ConversationMessageRequest(BaseModel):
    content: str = Field(min_length=1, max_length=50_000)
    language: Literal["English", "Hindi", "Kannada"] | None = None


class MessageResponse(BaseModel):
    executions: list[dict[str, str]] = Field(default_factory=list)
    details: list[str] = Field(default_factory=list)
    id: UUID
    role: str
    language: str
    content: str
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class ConversationResponse(BaseModel):
    id: UUID
    title: str
    language: str
    status: str
    created_at: datetime
    updated_at: datetime
    archived_at: datetime | None
    messages: list[MessageResponse] = Field(default_factory=list)


class ForecastCreateRequest(BaseModel):
    as_of: date
    forecast_days: int = Field(default=7, ge=1, le=90)
    scenario_name: str = Field(default="baseline", min_length=1, max_length=80)


class ForecastResponse(BaseModel):
    id: UUID
    period_start: date
    period_end: date
    opening_balance_paise: int
    expected_inflow_paise: int
    expected_outflow_paise: int
    projected_closing_balance_paise: int
    currency: str
    scenario_name: str
    assumptions: dict[str, Any] | None
    generated_at: datetime

    model_config = ConfigDict(from_attributes=True)
