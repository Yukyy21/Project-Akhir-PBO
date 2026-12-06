"""Tes repository SQLite, rekonstruksi domain, dan pencatatan UC-03."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal

import pytest
import sqlite3

from finsmart.domain.account import BankAccount, CashAccount
from finsmart.domain.budget import Budget
from finsmart.domain.category import Category
from finsmart.domain.enums import BudgetStatus, ItemType
from finsmart.domain.exceptions import (
    CategoryInUseError,
    InsufficientBalanceError,
    RepositoryError,
)
from finsmart.domain.transaction import (
    ExpenseTransaction,
    IncomeTransaction,
    TransferTransaction,
)
from finsmart.domain.transaction_item import TransactionItem
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.budget_repository import BudgetRepository
from finsmart.persistence.category_repository import CategoryRepository
from finsmart.persistence.database import DatabaseConnection
from finsmart.persistence.transaction_repository import TransactionRepository
from finsmart.services.transaction_recording_service import TransactionRecordingService


@pytest.fixture
def store():
    database = DatabaseConnection(":memory:")
    accounts = AccountRepository(database)
    categories = CategoryRepository(database)
    budgets = BudgetRepository(database, categories)
    transactions = TransactionRepository(database, accounts, categories)
    recorder = TransactionRecordingService(database, accounts, transactions, budgets)
    yield database, accounts, categories, budgets, transactions, recorder
    database.close()


def test_schema_fk_crud_dan_hapus_kategori_yang_digunakan(store) -> None:
    database, accounts, categories, budgets, transactions, _ = store
    assert database.connection.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert database.connection.execute("PRAGMA user_version").fetchone()[0] == 1
    cash = CashAccount("cash", "Dompet", "Saku", 10_000)
    category = Category("food", "Makanan", "Makan harian")
    accounts.add(cash)
    categories.add(category)
    budget = Budget("food-budget", category, 20_000)
    budgets.add(budget)
    assert isinstance(accounts.get_by_id("cash"), CashAccount)
    assert categories.get_by_id("food") == category
    assert budgets.get_by_id("food-budget").monthly_limit == Decimal("20000")

    cash.deposit(1_000)
    accounts.update(cash)
    assert accounts.get_by_id("cash").balance == Decimal("11000")
    budget.record_expense(5_000)
    budgets.update(budget)
    assert budgets.get_by_id("food-budget").current_expense == Decimal("5000")
    updated = Category("food", "Konsumsi", "Updated")
    categories.update(updated)
    assert categories.get_by_id("food").name == "Konsumsi"
    with pytest.raises(CategoryInUseError):
        categories.delete("food")

    budgets.delete("food-budget")
    categories.delete("food")
    accounts.delete("cash")
    assert categories.list_all() == []
    assert accounts.list_all() == []
    assert transactions.list_all() == []


def test_check_constraints_menolak_nilai_dan_foreign_key_tidak_valid(store) -> None:
    database, *_ = store
    with pytest.raises(sqlite3.IntegrityError):
        database.connection.execute(
            """INSERT INTO accounts
               (account_id, account_name, account_type, balance)
               VALUES (?, ?, ?, ?)""",
            ("invalid", "Akun", "CASH", "-1"),
        )
    with pytest.raises(sqlite3.IntegrityError):
        database.connection.execute(
            """INSERT INTO transactions
               (transaction_id, transaction_type, amount, timestamp, account_id)
               VALUES (?, ?, ?, ?, ?)""",
            ("invalid", "INCOME", "1", datetime.now().isoformat(), "missing"),
        )


def test_rekonstruksi_tiga_subclass_transaksi_dan_crud(store) -> None:
    _, accounts, categories, _, transactions, _ = store
    source = BankAccount("bank", "Bank", "BRI", "123", 100_000)
    target = CashAccount("cash", "Dompet", initial_balance=5_000)
    category = Category("food", "Makanan")
    accounts.add(source)
    accounts.add(target)
    categories.add(category)
    objects = [
        ExpenseTransaction(
            "expense",
            account=target,
            category=category,
            merchant_name="Warung",
            timestamp=datetime(2024, 2, 1, 10),
            items=[TransactionItem("item", "Nasi", ItemType.FOOD, 2, "5000.25")],
        ),
        IncomeTransaction(
            "income", 25_000, account=source, source="Gaji", is_recurring=True
        ),
        TransferTransaction("transfer", 10_000, source, target, admin_fee=1_000),
    ]
    for transaction in objects:
        transactions.add(transaction)
    loaded = {type(item).__name__: item for item in transactions.list_all()}
    assert isinstance(loaded["ExpenseTransaction"], ExpenseTransaction)
    assert loaded["ExpenseTransaction"].amount == Decimal("10000.50")
    assert loaded["ExpenseTransaction"].items[0].item_name == "Nasi"
    assert isinstance(loaded["IncomeTransaction"], IncomeTransaction)
    assert loaded["IncomeTransaction"].is_recurring is True
    assert isinstance(loaded["TransferTransaction"], TransferTransaction)
    assert loaded["TransferTransaction"].admin_fee == Decimal("1000")
    assert isinstance(accounts.get_by_id("bank"), BankAccount)
    assert (
        len(transactions.list_between(datetime(2024, 2, 1), datetime(2024, 2, 2))) == 1
    )
    with pytest.raises(CategoryInUseError):
        categories.delete("food")

    changed = IncomeTransaction("income", 30_000, account=source, source="Bonus")
    transactions.update(changed)
    assert transactions.get_by_id("income").amount == Decimal("30000")
    transactions.delete("income")
    assert transactions.get_by_id("income") is None
    transactions.delete("expense")
    categories.delete("food")
    assert transactions.get_by_id("expense") is None


def test_uc03_pencatatan_pengeluaran_memperbarui_saldo_item_dan_budget(store) -> None:
    _, accounts, categories, budgets, transactions, recorder = store
    account = CashAccount("cash", "Dompet", initial_balance=100_000)
    category = Category("food", "Makanan")
    accounts.add(account)
    categories.add(category)
    budget = Budget("food-budget", category, 25_000)
    budgets.add(budget)
    expense = ExpenseTransaction(
        "uc03-expense",
        account=account,
        category=category,
        merchant_name="Warung",
        timestamp=datetime(2024, 5, 1, 12),
        items=[TransactionItem("nasi", "Nasi", ItemType.FOOD, 1, 20_000)],
    )

    alert = recorder.record_expense(expense, budget)

    assert alert is not None
    assert alert.status is BudgetStatus.WARNING
    assert accounts.get_by_id("cash").balance == Decimal("80000")
    assert budgets.get_by_id("food-budget").current_expense == Decimal("20000")
    saved = transactions.get_by_id("uc03-expense")
    assert isinstance(saved, ExpenseTransaction)
    assert saved.items[0].item_id == "nasi"


@pytest.mark.parametrize("failure_point", ["account", "transaction", "budget"])
def test_kegagalan_di_setiap_tahap_mengembalikan_semua_perubahan(
    store, monkeypatch, failure_point
) -> None:
    _, accounts, categories, budgets, transactions, recorder = store
    account = CashAccount("cash", "Dompet", initial_balance=100_000)
    category = Category("food", "Makanan")
    accounts.add(account)
    categories.add(category)
    budget = Budget("food-budget", category, 25_000, 2_000)
    budgets.add(budget)
    expense = ExpenseTransaction(
        f"failed-{failure_point}",
        account=account,
        category=category,
        items=[
            TransactionItem(f"item-{failure_point}", "Roti", ItemType.FOOD, 1, 10_000)
        ],
    )

    def fail(*_args, **_kwargs):
        raise RepositoryError("simulated write failure")

    target, method = {
        "account": (accounts, "update"),
        "transaction": (transactions, "add"),
        "budget": (budgets, "update"),
    }[failure_point]
    monkeypatch.setattr(target, method, fail)
    with pytest.raises(RepositoryError, match="simulated"):
        recorder.record_expense(expense, budget)

    assert account.balance == Decimal("100000")
    assert budget.current_expense == Decimal("2000")
    assert accounts.get_by_id("cash").balance == Decimal("100000")
    assert budgets.get_by_id("food-budget").current_expense == Decimal("2000")
    assert transactions.get_by_id(expense.get_id()) is None


def test_saldo_tidak_cukup_tidak_menyimpan_transaksi_atau_mengubah_budget(
    store,
) -> None:
    _, accounts, categories, budgets, transactions, recorder = store
    account = CashAccount("cash", "Dompet", initial_balance=5_000)
    category = Category("food", "Makanan")
    accounts.add(account)
    categories.add(category)
    budget = Budget("food-budget", category, 20_000)
    budgets.add(budget)
    expense = ExpenseTransaction(
        "too-expensive",
        account=account,
        category=category,
        items=[TransactionItem("item", "Makan", ItemType.FOOD, 1, 10_000)],
    )

    with pytest.raises(InsufficientBalanceError):
        recorder.record_expense(expense, budget)

    assert account.balance == Decimal("5000")
    assert budgets.get_by_id("food-budget").current_expense == Decimal("0")
    assert transactions.get_by_id("too-expensive") is None
