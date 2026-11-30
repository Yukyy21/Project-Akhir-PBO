"""Mesin evaluasi ambang peringatan anggaran 80% dan 100%."""

from __future__ import annotations

from dataclasses import dataclass
from decimal import Decimal

from finsmart.domain.budget import Budget
from finsmart.domain.enums import BudgetStatus
from finsmart.domain.money import format_rupiah


@dataclass(frozen=True)
class BudgetAlert:
    """Hasil evaluasi anggaran yang siap ditampilkan ke pengguna."""

    status: BudgetStatus
    percentage: float
    message: str
    remaining: Decimal


class BudgetEngine:
    """Mengubah status anggaran menjadi pesan peringatan yang konsisten."""

    def evaluate(self, budget: Budget) -> BudgetAlert:
        """Mengevaluasi anggaran setelah pemakaian tercatat."""
        status = budget.get_status()
        persentase = budget.get_percentage_used()
        sisa = budget.get_remaining_budget()
        nama = budget.category.name

        if status is BudgetStatus.EXCEEDED:
            pesan = (
                f"Anggaran {nama} melewati batas: {persentase:.0f}% "
                f"(melebihi {format_rupiah(abs(sisa))})."
            )
        elif status is BudgetStatus.WARNING:
            pesan = (
                f"Peringatan: anggaran {nama} mencapai {persentase:.0f}% "
                f"(sisa {format_rupiah(sisa)})."
            )
        else:
            pesan = f"Anggaran {nama} masih aman ({persentase:.1f}%)."

        return BudgetAlert(
            status=status,
            percentage=persentase,
            message=pesan,
            remaining=sisa,
        )

    def record_expense(self, budget: Budget, amount: object) -> BudgetAlert:
        """Mencatat pengeluaran lalu mengevaluasi anggaran yang bersangkutan."""
        budget.record_expense(amount)
        return self.evaluate(budget)
