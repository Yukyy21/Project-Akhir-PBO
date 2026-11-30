"""Pengujian pesan peringatan anggaran pada ambang 80% dan 100%."""

from __future__ import annotations

from decimal import Decimal

import pytest

from finsmart.domain.budget import Budget
from finsmart.domain.category import Category
from finsmart.domain.enums import BudgetStatus
from finsmart.domain.exceptions import InvalidAmountError
from finsmart.services.budget_engine import BudgetEngine


def test_evaluasi_status_normal_warning_dan_exceeded(
    food_category: Category,
) -> None:
    mesin = BudgetEngine()
    anggaran = Budget("budget-1", food_category, 100_000)

    normal = mesin.evaluate(anggaran)
    assert normal.status is BudgetStatus.NORMAL
    assert "aman" in normal.message

    anggaran.record_expense(80_000)
    warning = mesin.evaluate(anggaran)
    assert warning.status is BudgetStatus.WARNING
    assert warning.percentage == 80.0
    assert "Peringatan" in warning.message

    anggaran.record_expense(20_000)
    exceeded = mesin.evaluate(anggaran)
    assert exceeded.status is BudgetStatus.EXCEEDED
    assert exceeded.remaining == Decimal("0")
    assert "melewati batas" in exceeded.message


def test_catatan_pengeluaran_langsung_dievaluasi(food_category: Category) -> None:
    anggaran = Budget("budget-1", food_category, 100_000, 1_000)
    alert = BudgetEngine().record_expense(anggaran, 79_000)
    assert alert.status is BudgetStatus.WARNING
    assert anggaran.current_expense == Decimal("80000")


def test_pengeluaran_tidak_valid_tidak_mengubah_anggaran(
    food_category: Category,
) -> None:
    anggaran = Budget("budget-1", food_category, 100_000, 1_000)
    with pytest.raises(InvalidAmountError):
        BudgetEngine().record_expense(anggaran, "NaN")
    assert anggaran.current_expense == Decimal("1000")
