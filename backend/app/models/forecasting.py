from __future__ import annotations

from datetime import date, datetime
from typing import Any, TYPE_CHECKING
from uuid import UUID

from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    Date,
    ForeignKeyConstraint,
    Index,
    JSON,
    String,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TenantRecordMixin, UTCDateTime, tenant_table_args

if TYPE_CHECKING:
    from app.models.business import Merchant
    from app.models.conversations import AgentRun


class CashFlowForecast(TenantRecordMixin, Base):
    __tablename__ = "cash_flow_forecasts"
    __table_args__ = tenant_table_args(
        "cash_flow_forecasts",
        ForeignKeyConstraint(
            ["merchant_id", "generated_by_agent_run_id"],
            ["agent_runs.merchant_id", "agent_runs.id"],
            name="fk_cash_flow_forecasts_agent_run_tenant",
            ondelete="RESTRICT",
        ),
        CheckConstraint("period_end >= period_start", name="valid_period"),
        CheckConstraint("opening_balance_paise >= 0", name="nonnegative_opening_balance"),
        CheckConstraint("expected_inflow_paise >= 0", name="nonnegative_expected_inflow"),
        CheckConstraint("expected_outflow_paise >= 0", name="nonnegative_expected_outflow"),
        CheckConstraint(
            "projected_closing_balance_paise = opening_balance_paise "
            "+ expected_inflow_paise - expected_outflow_paise",
            name="closing_balance_formula",
        ),
        CheckConstraint("length(currency) = 3", name="currency_code_length"),
        Index("ix_cash_flow_forecasts_merchant_period", "merchant_id", "period_start", "period_end"),
    )

    period_start: Mapped[date] = mapped_column(Date, nullable=False)
    period_end: Mapped[date] = mapped_column(Date, nullable=False)
    opening_balance_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    expected_inflow_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    expected_outflow_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    projected_closing_balance_paise: Mapped[int] = mapped_column(BigInteger, nullable=False)
    currency: Mapped[str] = mapped_column(String(3), nullable=False, default="INR")
    scenario_name: Mapped[str] = mapped_column(String(80), nullable=False, default="baseline")
    assumptions: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    generated_by_agent_run_id: Mapped[UUID | None] = mapped_column()
    generated_at: Mapped[datetime] = mapped_column(UTCDateTime(), nullable=False)

    merchant: Mapped[Merchant] = relationship(foreign_keys="CashFlowForecast.merchant_id")
    generated_by_agent_run: Mapped[AgentRun | None] = relationship(
        foreign_keys=[generated_by_agent_run_id],
    )
