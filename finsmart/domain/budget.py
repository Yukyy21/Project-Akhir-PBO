"""Entitas :class:`Budget` beserta logika ambang peringatan 80% dan 100%."""

from __future__ import annotations

from decimal import Decimal

from finsmart.domain.category import Category
from finsmart.domain.enums import BudgetStatus
from finsmart.domain.exceptions import ValidationError
from finsmart.domain.money import (
    ZERO,
    require_non_negative,
    require_positive,
    to_decimal,
)


class Budget:
    """Batas pengeluaran bulanan untuk satu kategori."""

    WARNING_THRESHOLD = Decimal("80")
    EXCEEDED_THRESHOLD = Decimal("100")

    def __init__(
        self,
        budget_id: str,
        category: Category,
        monthly_limit: object,
        current_expense: object = 0,
    ) -> None:
        if not str(budget_id).strip():
            raise ValidationError("ID budget tidak boleh kosong.")
        if not isinstance(category, Category):
            raise ValidationError("Budget harus memiliki kategori yang valid.")

        self._budget_id = str(budget_id).strip()
        self._category = category
        self._monthly_limit = require_positive(monthly_limit, "Batas bulanan")
        self._current_expense = require_non_negative(
            current_expense, "Pengeluaran tercatat"  # type: ignore[arg-type]
        )

    @property
    def budget_id(self) -> str:
        """ID unik budget."""
        return self._budget_id

    @property
    def category(self) -> Category:
        """Kategori yang dianggarkan."""
        return self._category

    @property
    def monthly_limit(self) -> Decimal:
        """Batas pengeluaran bulanan."""
        return self._monthly_limit

    @property
    def current_expense(self) -> Decimal:
        """Total pengeluaran yang sudah tercatat pada periode berjalan."""
        return self._current_expense

    def record_expense(self, amount: object) -> Decimal:
        """Mencatat pemakaian budget dan mengembalikan total terpakai."""
        nominal = require_positive(amount, "Nominal pengeluaran")  # type: ignore[arg-type]
        self._current_expense += nominal
        return self._current_expense

    def reset_budget(self) -> None:
        """Mengosongkan pemakaian budget untuk periode baru."""
        self._current_expense = ZERO

    def set_monthly_limit(self, monthly_limit: object) -> None:
        """Mengubah batas bulanan dengan validasi tetap positif."""
        self._monthly_limit = require_positive(monthly_limit, "Batas bulanan")  # type: ignore[arg-type]

    def get_remaining_budget(self) -> Decimal:
        """Sisa budget; negatif berarti sudah melewati batas."""
        return self._monthly_limit - self._current_expense

    def get_percentage_used(self) -> float:
        """Persentase pemakaian budget terhadap batas bulanan."""
        return float(self._current_expense / self._monthly_limit * Decimal("100"))

    def get_status(self) -> BudgetStatus:
        """Status pemakaian: ``NORMAL``, ``WARNING`` (>=80%), ``EXCEEDED`` (>=100%)."""
        persentase = to_decimal(self.get_percentage_used())
        if persentase >= self.EXCEEDED_THRESHOLD:
            return BudgetStatus.EXCEEDED
        if persentase >= self.WARNING_THRESHOLD:
            return BudgetStatus.WARNING
        return BudgetStatus.NORMAL

    def __repr__(self) -> str:
        return (
            f"Budget(id={self._budget_id!r}, kategori={self._category.name!r}, "
            f"batas={self._monthly_limit}, terpakai={self._current_expense})"
        )
