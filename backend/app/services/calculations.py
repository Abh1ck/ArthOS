from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP


class FinancialInvariantError(ValueError):
    """Raised when persisted financial records cannot produce a valid amount."""


@dataclass(frozen=True, slots=True)
class InvoiceLineAmounts:
    subtotal_paise: int
    net_sales_paise: int
    tax_paise: int
    total_paise: int


@dataclass(frozen=True, slots=True)
class CashProjection:
    opening_balance_paise: int
    expected_inflow_paise: int
    expected_outflow_paise: int
    closing_balance_paise: int
    shortage_paise: int


def ensure_inr_currency(currency: str) -> None:
    if currency != "INR":
        raise FinancialInvariantError(
            "Financial calculations currently support INR only; currency conversion is unavailable"
        )


def round_paise(value: Decimal) -> int:
    if not value.is_finite():
        raise ValueError("Money calculation input must be finite")
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def calculate_invoice_line(
    quantity: Decimal,
    unit_price_paise: int,
    tax_rate_basis_points: int,
    discount_paise: int,
) -> InvoiceLineAmounts:
    if not quantity.is_finite() or quantity <= 0:
        raise ValueError("Invoice quantity must be finite and greater than zero")
    if unit_price_paise < 0:
        raise ValueError("Unit price cannot be negative")
    if not 0 <= tax_rate_basis_points <= 10_000:
        raise ValueError("Tax rate must be between 0 and 10000 basis points")
    if discount_paise < 0:
        raise ValueError("Discount cannot be negative")

    subtotal = round_paise(quantity * Decimal(unit_price_paise))
    if discount_paise > subtotal:
        raise ValueError("Discount cannot exceed the line subtotal")

    net_sales = subtotal - discount_paise
    tax = round_paise(Decimal(net_sales) * Decimal(tax_rate_basis_points) / Decimal(10_000))
    return InvoiceLineAmounts(
        subtotal_paise=subtotal,
        net_sales_paise=net_sales,
        tax_paise=tax,
        total_paise=net_sales + tax,
    )


def calculate_line_amounts(
    quantity: Decimal,
    unit_price_paise: int,
    tax_rate_basis_points: int,
    discount_paise: int,
) -> tuple[int, int, int]:
    amounts = calculate_invoice_line(
        quantity,
        unit_price_paise,
        tax_rate_basis_points,
        discount_paise,
    )
    return amounts.net_sales_paise, amounts.tax_paise, amounts.total_paise


def calculate_invoice_balance(total_paise: int, paid_paise: int) -> int:
    if total_paise < 0 or paid_paise < 0 or paid_paise > total_paise:
        raise FinancialInvariantError(
            "Invoice total and successful allocations must satisfy 0 <= paid <= total"
        )
    return total_paise - paid_paise


def project_cash(
    opening_balance_paise: int,
    expected_inflow_paise: int,
    expected_outflow_paise: int,
) -> CashProjection:
    if opening_balance_paise < 0 or expected_inflow_paise < 0 or expected_outflow_paise < 0:
        raise ValueError("Cash balances and forecast flows cannot be negative")
    closing_balance = (
        opening_balance_paise + expected_inflow_paise - expected_outflow_paise
    )
    return CashProjection(
        opening_balance_paise=opening_balance_paise,
        expected_inflow_paise=expected_inflow_paise,
        expected_outflow_paise=expected_outflow_paise,
        closing_balance_paise=closing_balance,
        shortage_paise=max(0, -closing_balance),
    )
