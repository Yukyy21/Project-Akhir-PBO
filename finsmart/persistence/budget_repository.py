"""Repository CRUD anggaran bulanan."""

from __future__ import annotations

import sqlite3

from finsmart.domain.budget import Budget
from finsmart.domain.exceptions import RepositoryError
from finsmart.persistence.category_repository import CategoryRepository
from finsmart.persistence.database import DatabaseConnection


class BudgetRepository:
    """Menyimpan anggaran beserta pemakaian periode saat ini."""

    def __init__(
        self,
        database: DatabaseConnection,
        categories: CategoryRepository | None = None,
    ) -> None:
        self.database = database
        self.categories = categories or CategoryRepository(database)

    def add(self, budget: Budget) -> None:
        try:
            self.database.connection.execute(
                """INSERT INTO budgets
                   (budget_id, category_id, monthly_limit, current_expense)
                   VALUES (?, ?, ?, ?)""",
                (
                    budget.budget_id,
                    budget.category.category_id,
                    str(budget.monthly_limit),
                    str(budget.current_expense),
                ),
            )
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal menyimpan anggaran: {exc}") from exc

    def get_by_id(self, budget_id: str) -> Budget | None:
        row = self.database.connection.execute(
            "SELECT * FROM budgets WHERE budget_id = ?", (budget_id,)
        ).fetchone()
        return self._from_row(row) if row else None

    def get_by_category(self, category_id: str) -> Budget | None:
        row = self.database.connection.execute(
            "SELECT * FROM budgets WHERE category_id = ?", (category_id,)
        ).fetchone()
        return self._from_row(row) if row else None

    def list_all(self) -> list[Budget]:
        rows = self.database.connection.execute(
            "SELECT * FROM budgets ORDER BY budget_id"
        ).fetchall()
        return [self._from_row(row) for row in rows]

    def update(self, budget: Budget) -> None:
        try:
            cursor = self.database.connection.execute(
                """UPDATE budgets SET category_id = ?, monthly_limit = ?,
                   current_expense = ? WHERE budget_id = ?""",
                (
                    budget.category.category_id,
                    str(budget.monthly_limit),
                    str(budget.current_expense),
                    budget.budget_id,
                ),
            )
            if not cursor.rowcount:
                raise RepositoryError(f"Anggaran {budget.budget_id!r} tidak ditemukan.")
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal memperbarui anggaran: {exc}") from exc

    def delete(self, budget_id: str) -> None:
        try:
            cursor = self.database.connection.execute(
                "DELETE FROM budgets WHERE budget_id = ?", (budget_id,)
            )
            if not cursor.rowcount:
                raise RepositoryError(f"Anggaran {budget_id!r} tidak ditemukan.")
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal menghapus anggaran: {exc}") from exc

    def _from_row(self, row: sqlite3.Row) -> Budget:
        category = self.categories.get_by_id(row["category_id"])
        if category is None:
            raise RepositoryError("Kategori anggaran tidak ditemukan.")
        return Budget(
            row["budget_id"],
            category,
            row["monthly_limit"],
            row["current_expense"],
        )
