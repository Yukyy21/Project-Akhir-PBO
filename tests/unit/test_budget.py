"""Pengujian batas, reset, dan validasi Budget."""

from decimal import Decimal

import pytest

from finsmart.domain.budget import Budget
from finsmart.domain.category import Category
from finsmart.domain.enums import BudgetStatus
from finsmart.domain.exceptions import InvalidAmountError


def test_ambang_budget_delapan_puluh_dan_seratus_persen(
    food_category: Category,
) -> None:
    budget = Budget("budget-1", food_category, 100_000)
    assert budget.get_status() == BudgetStatus.NORMAL
    budget.record_expense(79_999)
    assert budget.get_status() == BudgetStatus.NORMAL
    budget.record_expense(1)
    assert budget.get_status() == BudgetStatus.WARNING
    assert budget.get_percentage_used() == 80.0
    budget.record_expense(20_000)
    assert budget.get_status() == BudgetStatus.EXCEEDED
    budget.record_expense(1)
    assert budget.get_remaining_budget() == Decimal("-1")
    assert budget.get_status() == BudgetStatus.EXCEEDED


def test_reset_budget(food_category: Category) -> None:
    budget = Budget("budget-1", food_category, 100_000, 90_000)
    budget.reset_budget()
    assert budget.current_expense == Decimal("0")
    assert budget.get_remaining_budget() == Decimal("100000")
    assert budget.get_status() == BudgetStatus.NORMAL


@pytest.mark.parametrize("limit", [0, -1, "NaN", "Infinity"])
def test_batas_tidak_valid_ditolak(food_category: Category, limit: object) -> None:
    with pytest.raises(InvalidAmountError):
        Budget("budget-1", food_category, limit)


@pytest.mark.parametrize("expense", [-1, "NaN", "Infinity"])
def test_pemakaian_awal_tidak_valid_ditolak(
    food_category: Category, expense: object
) -> None:
    with pytest.raises(InvalidAmountError):
        Budget("budget-1", food_category, 100_000, expense)


@pytest.mark.parametrize("amount", [0, -1, "NaN", "Infinity"])
def test_pencatatan_gagal_tidak_mengubah_budget(
    food_category: Category, amount: object
) -> None:
    budget = Budget("budget-1", food_category, 100_000, 1_000)
    with pytest.raises(InvalidAmountError):
        budget.record_expense(amount)
    assert budget.current_expense == Decimal("1000")
