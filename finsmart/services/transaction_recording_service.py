"""Pencatatan transaksi yang menyatukan saldo, transaksi, item, dan budget."""

from __future__ import annotations

from finsmart.domain.budget import Budget
from finsmart.domain.enums import TransactionType
from finsmart.domain.exceptions import ValidationError
from finsmart.domain.transaction import (
    ExpenseTransaction,
    Transaction,
    TransferTransaction,
)
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.budget_repository import BudgetRepository
from finsmart.persistence.database import DatabaseConnection
from finsmart.persistence.transaction_repository import TransactionRepository
from finsmart.services.budget_engine import BudgetAlert, BudgetEngine


class TransactionRecordingService:
    """Mengeksekusi dan mempersistenkan satu transaksi secara atomik."""

    def __init__(
        self,
        database: DatabaseConnection,
        accounts: AccountRepository,
        transactions: TransactionRepository,
        budgets: BudgetRepository,
        budget_engine: BudgetEngine | None = None,
    ) -> None:
        self.database = database
        self.accounts = accounts
        self.transactions = transactions
        self.budgets = budgets
        self.budget_engine = budget_engine or BudgetEngine()

    def record(
        self, transaction: Transaction, budget: Budget | None = None
    ) -> BudgetAlert | None:
        """Mencatat transaksi; perubahan objek domain dipulihkan jika DB gagal."""
        if budget is not None and (
            not isinstance(transaction, ExpenseTransaction)
            or transaction.category is None
            or transaction.category.category_id != budget.category.category_id
        ):
            raise ValidationError("Budget harus sesuai kategori pengeluaran.")
        if (
            budget is not None
            and budget.current_expense
            != (self.budgets.get_by_id(budget.budget_id) or budget).current_expense
        ):
            raise ValidationError("Anggaran berubah; muat ulang sebelum mencatat.")

        prior_expense = budget.current_expense if budget is not None else None
        executed = False
        alert: BudgetAlert | None = None
        try:
            with self.database.transaction():
                transaction.execute()
                executed = True
                account = transaction.account
                if account is None:
                    raise ValidationError("Transaksi belum memiliki akun.")
                self.accounts.update(account)
                if isinstance(transaction, TransferTransaction):
                    self.accounts.update(transaction.destination_account)
                self.transactions.add(transaction)
                if budget is not None:
                    budget.record_expense(transaction.amount)
                    self.budgets.update(budget)
                    alert = self.budget_engine.evaluate(budget)
            return alert
        except Exception:
            if executed:
                transaction.rollback()
            if budget is not None and prior_expense is not None:
                budget.reset_budget()
                if prior_expense > 0:
                    budget.record_expense(prior_expense)
            raise

    def record_expense(
        self, transaction: ExpenseTransaction, budget: Budget | None = None
    ) -> BudgetAlert | None:
        """API eksplisit untuk alur pengeluaran UC-03."""
        return self.record(transaction, budget)
