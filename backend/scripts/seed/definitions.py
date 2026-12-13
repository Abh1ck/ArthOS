from __future__ import annotations

import random
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal, ROUND_HALF_UP
from uuid import UUID, uuid5
from zoneinfo import ZoneInfo

from faker import Faker

DATASET_VERSION = "arthos-synthetic-v1"
ALEMBIC_HEAD = "437f4a77da22"
BUSINESS_TIMEZONE = ZoneInfo("Asia/Kolkata")
INR_CURRENCY = "INR"
MERCHANT_NAMESPACE = UUID("f88a3a0c-50ea-40e2-90cf-612beea7b80f")
RECORD_NAMESPACE = UUID("2f05af7e-3c2b-44fc-b638-bd4980100b74")
PAISE_PER_RUPEE = 100


@dataclass(frozen=True, slots=True)
class MerchantProfile:
    slug: str
    code: str
    name: str
    city: str
    state: str
    category: str
    language: str
    customer_count: int
    product_count: int
    supplier_count: int
    invoice_count: int
    open_invoice_count: int
    cancelled_invoice_count: int
    target_cash_paise: int
    product_categories: tuple[str, ...]
    product_price_range_rupees: tuple[int, int]

    @property
    def merchant_id(self) -> UUID:
        return uuid5(MERCHANT_NAMESPACE, self.slug)


MERCHANT_PROFILES = (
    MerchantProfile(
        slug="sharma-electronics",
        code="SH",
        name="Sharma Electronics",
        city="Bengaluru",
        state="Karnataka",
        category="Electronics retail",
        language="English",
        customer_count=84,
        product_count=50,
        supplier_count=7,
        invoice_count=1_100,
        open_invoice_count=40,
        cancelled_invoice_count=10,
        target_cash_paise=5_000_000,
        product_categories=("Audio", "Mobile", "Accessories", "Appliances", "Cables"),
        product_price_range_rupees=(250, 12_000),
    ),
    MerchantProfile(
        slug="gupta-fashion",
        code="GF",
        name="Gupta Fashion Store",
        city="Patna",
        state="Bihar",
        category="Clothing and fashion retail",
        language="Hindi",
        customer_count=83,
        product_count=50,
        supplier_count=7,
        invoice_count=1_000,
        open_invoice_count=30,
        cancelled_invoice_count=8,
        target_cash_paise=3_500_000,
        product_categories=("Ethnicwear", "Casualwear", "Accessories", "Footwear", "Seasonal"),
        product_price_range_rupees=(180, 7_500),
    ),
    MerchantProfile(
        slug="namma-cafe",
        code="NC",
        name="Namma Cafe",
        city="Bengaluru",
        state="Karnataka",
        category="Food and beverages",
        language="Kannada",
        customer_count=83,
        product_count=50,
        supplier_count=6,
        invoice_count=900,
        open_invoice_count=30,
        cancelled_invoice_count=7,
        target_cash_paise=2_500_000,
        product_categories=("Beverages", "Snacks", "Meals", "Bakery", "Desserts"),
        product_price_range_rupees=(60, 2_400),
    ),
)

SEED_MARKER_PREFIX = f"SYNTHETIC DEMO FIXTURE | {DATASET_VERSION}"


@dataclass(slots=True)
class SeedContext:
    seed: int
    as_of: date
    rng: random.Random
    faker: Faker

    @classmethod
    def create(cls, seed: int, as_of: date) -> SeedContext:
        rng = random.Random(seed)
        faker = Faker("en_IN")
        faker.seed_instance(seed)
        return cls(seed=seed, as_of=as_of, rng=rng, faker=faker)

    @property
    def start_date(self) -> date:
        return self.as_of - timedelta(days=89)

    @property
    def as_of_end(self) -> datetime:
        return datetime.combine(self.as_of, time(23, 59, 59), BUSINESS_TIMEZONE).astimezone(UTC)

    def merchant_id(self, profile: MerchantProfile) -> UUID:
        return profile.merchant_id

    def record_id(self, profile: MerchantProfile, table: str, key: str | int) -> UUID:
        return uuid5(
            RECORD_NAMESPACE,
            f"{DATASET_VERSION}:{self.seed}:{self.as_of.isoformat()}:{profile.slug}:{table}:{key}",
        )

    def tenant_fields(
        self,
        profile: MerchantProfile,
        table: str,
        key: str | int,
        created_at: datetime,
    ) -> dict[str, object]:
        return {
            "id": self.record_id(profile, table, key),
            "merchant_id": profile.merchant_id,
            "created_at": created_at,
            "updated_at": self.as_of_end,
        }

    def marker(self) -> str:
        return (
            f"{SEED_MARKER_PREFIX} | seed={self.seed} | "
            f"as_of={self.as_of.isoformat()}"
        )


def local_datetime(day: date, hour: int = 12, minute: int = 0) -> datetime:
    return datetime.combine(day, time(hour, minute), BUSINESS_TIMEZONE).astimezone(UTC)


def round_paise(value: Decimal) -> int:
    return int(value.quantize(Decimal("1"), rounding=ROUND_HALF_UP))


def calculate_line_amounts(
    quantity: Decimal,
    unit_price_paise: int,
    tax_rate_basis_points: int,
    discount_paise: int,
) -> tuple[int, int, int]:
    subtotal = round_paise(quantity * Decimal(unit_price_paise))
    net_sales = subtotal - discount_paise
    tax = round_paise(Decimal(net_sales) * Decimal(tax_rate_basis_points) / Decimal(10_000))
    return net_sales, tax, net_sales + tax


def seed_marker(seed: int, as_of: date) -> str:
    return f"{SEED_MARKER_PREFIX} | seed={seed} | as_of={as_of.isoformat()}"
