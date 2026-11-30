"""Nilai ringkasan laporan yang tidak dapat diubah setelah dibuat."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal
from types import MappingProxyType

from finsmart.domain.money import ZERO


@dataclass(frozen=True)
class PeriodicSummary:
    """Hasil agregasi transaksi untuk satu periode.

    Seluruh nominal memakai :class:`~decimal.Decimal`. Peta hasil dibungkus
    ``MappingProxyType`` agar tetap bersifat hanya-baca.
    """

    label: str = ""
    start: datetime | None = None
    end: datetime | None = None
    total_income: Decimal = ZERO
    total_expense: Decimal = ZERO
    food_total: Decimal = ZERO
    beverage_total: Decimal = ZERO
    by_category: Mapping[str, Decimal] = field(default_factory=dict)
    by_day: Mapping[date, Decimal] = field(default_factory=dict)
    by_month: Mapping[int, Decimal] = field(default_factory=dict)
    transaction_count: int = 0
    day_count: int = 0
    net_worth: Decimal = ZERO

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "by_category", MappingProxyType(dict(self.by_category))
        )
        object.__setattr__(self, "by_day", MappingProxyType(dict(self.by_day)))
        object.__setattr__(self, "by_month", MappingProxyType(dict(self.by_month)))

    @property
    def net_cash_flow(self) -> Decimal:
        """Arus kas bersih = pemasukan dikurangi pengeluaran."""
        return self.total_income - self.total_expense

    @property
    def average_daily_expense(self) -> Decimal:
        """Rata-rata pengeluaran per hari; nol bila jumlah hari tidak diketahui."""
        if self.day_count <= 0:
            return ZERO
        return self.total_expense / Decimal(self.day_count)

    @property
    def savings_rate(self) -> Decimal:
        """Persentase tabungan dari pemasukan; nol bila tidak ada pemasukan."""
        if self.total_income <= ZERO:
            return ZERO
        return self.net_cash_flow / self.total_income * Decimal("100")

    @property
    def category_shares(self) -> Mapping[str, Decimal]:
        """Proporsi pengeluaran tiap kategori dalam persentase."""
        if self.total_expense <= ZERO:
            return MappingProxyType({})
        return MappingProxyType(
            {
                kategori: nominal / self.total_expense * Decimal("100")
                for kategori, nominal in self.by_category.items()
            }
        )
