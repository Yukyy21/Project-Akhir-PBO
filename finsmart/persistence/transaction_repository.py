"""Repository transaksi, rincian item, dan rekonstruksi subclass."""

from __future__ import annotations

import sqlite3
from datetime import datetime

from finsmart.domain.account import Account
from finsmart.domain.category import Category
from finsmart.domain.enums import ItemType, TransactionType
from finsmart.domain.exceptions import RepositoryError
from finsmart.domain.transaction import (
    ExpenseTransaction,
    IncomeTransaction,
    Transaction,
    TransferTransaction,
)
from finsmart.domain.transaction_item import TransactionItem
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.category_repository import CategoryRepository
from finsmart.persistence.database import DatabaseConnection


class TransactionRepository:
    """Menyimpan transaksi utama dan seluruh item expense dalam satu insert."""

    def __init__(
        self,
        database: DatabaseConnection,
        accounts: AccountRepository | None = None,
        categories: CategoryRepository | None = None,
    ) -> None:
        self.database = database
        self.accounts = accounts or AccountRepository(database)
        self.categories = categories or CategoryRepository(database)

    def add(self, transaction: Transaction) -> None:
        try:
            values = self._values(transaction)
            self.database.connection.execute(
                """INSERT INTO transactions
                   (transaction_id, transaction_type, amount, timestamp, note,
                    category_id, account_id, destination_account_id, detail_one,
                    detail_two, detail_amount)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                values,
            )
            if isinstance(transaction, ExpenseTransaction):
                self._insert_items(transaction)
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal menyimpan transaksi: {exc}") from exc

    def get_by_id(self, transaction_id: str) -> Transaction | None:
        row = self.database.connection.execute(
            "SELECT * FROM transactions WHERE transaction_id = ?", (transaction_id,)
        ).fetchone()
        return self._from_row(row) if row else None

    def list_all(self) -> list[Transaction]:
        rows = self.database.connection.execute(
            "SELECT * FROM transactions ORDER BY timestamp, transaction_id"
        ).fetchall()
        return [self._from_row(row) for row in rows]

    def list_between(self, start: datetime, end: datetime) -> list[Transaction]:
        rows = self.database.connection.execute(
            """SELECT * FROM transactions WHERE timestamp >= ? AND timestamp < ?
               ORDER BY timestamp, transaction_id""",
            (start.isoformat(), end.isoformat()),
        ).fetchall()
        return [self._from_row(row) for row in rows]

    def update(self, transaction: Transaction) -> None:
        try:
            values = self._values(transaction)
            cursor = self.database.connection.execute(
                """UPDATE transactions SET transaction_type = ?, amount = ?,
                   timestamp = ?, note = ?, category_id = ?, account_id = ?,
                   destination_account_id = ?, detail_one = ?, detail_two = ?,
                   detail_amount = ? WHERE transaction_id = ?""",
                values[1:] + (transaction.get_id(),),
            )
            if not cursor.rowcount:
                raise RepositoryError(
                    f"Transaksi {transaction.get_id()!r} tidak ditemukan."
                )
            self.database.connection.execute(
                "DELETE FROM transaction_items WHERE transaction_id = ?",
                (transaction.get_id(),),
            )
            if isinstance(transaction, ExpenseTransaction):
                self._insert_items(transaction)
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal memperbarui transaksi: {exc}") from exc

    def delete(self, transaction_id: str) -> None:
        try:
            cursor = self.database.connection.execute(
                "DELETE FROM transactions WHERE transaction_id = ?", (transaction_id,)
            )
            if not cursor.rowcount:
                raise RepositoryError(f"Transaksi {transaction_id!r} tidak ditemukan.")
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal menghapus transaksi: {exc}") from exc

    @staticmethod
    def _values(transaction: Transaction) -> tuple[object, ...]:
        account = transaction.account
        if account is None:
            raise RepositoryError("Transaksi tidak memiliki akun.")
        category_id = transaction.category.category_id if transaction.category else None
        kind = transaction.get_transaction_type()
        destination_id = None
        detail_one = ""
        detail_two = ""
        detail_amount = "0"
        if isinstance(transaction, ExpenseTransaction):
            detail_one = transaction.merchant_name
        elif isinstance(transaction, IncomeTransaction):
            detail_one = transaction.source
            detail_two = "1" if transaction.is_recurring else "0"
        elif isinstance(transaction, TransferTransaction):
            destination_id = transaction.destination_account.account_id
            detail_amount = str(transaction.admin_fee)
        return (
            transaction.get_id(),
            kind,
            str(transaction.amount),
            transaction.timestamp.isoformat(),
            transaction.note,
            category_id,
            account.account_id,
            destination_id,
            detail_one,
            detail_two,
            detail_amount,
        )

    def _insert_items(self, transaction: ExpenseTransaction) -> None:
        self.database.connection.executemany(
            """INSERT INTO transaction_items
               (item_id, transaction_id, item_name, item_type, quantity, unit_price)
               VALUES (?, ?, ?, ?, ?, ?)""",
            [
                (
                    item.item_id,
                    transaction.get_id(),
                    item.item_name,
                    item.item_type.value,
                    item.quantity,
                    str(item.unit_price),
                )
                for item in transaction.items
            ],
        )

    def _from_row(self, row: sqlite3.Row) -> Transaction:
        account = self.accounts.get_by_id(row["account_id"])
        if account is None:
            raise RepositoryError(
                f"Akun transaksi {row['account_id']!r} tidak ditemukan."
            )
        category = (
            self.categories.get_by_id(row["category_id"])
            if row["category_id"] is not None
            else None
        )
        timestamp = datetime.fromisoformat(row["timestamp"])
        transaction_id = row["transaction_id"]
        kind = row["transaction_type"]
        if kind == TransactionType.EXPENSE.value:
            items = self.database.connection.execute(
                """SELECT * FROM transaction_items WHERE transaction_id = ?
                   ORDER BY rowid""",
                (transaction_id,),
            ).fetchall()
            return ExpenseTransaction(
                transaction_id,
                account=account,
                category=category,
                merchant_name=row["detail_one"],
                note=row["note"],
                timestamp=timestamp,
                items=[
                    TransactionItem(
                        item["item_id"],
                        item["item_name"],
                        ItemType(item["item_type"]),
                        item["quantity"],
                        item["unit_price"],
                    )
                    for item in items
                ],
            )
        if kind == TransactionType.INCOME.value:
            return IncomeTransaction(
                transaction_id,
                row["amount"],
                account=account,
                category=category,
                source=row["detail_one"],
                is_recurring=row["detail_two"] == "1",
                note=row["note"],
                timestamp=timestamp,
            )
        destination = self.accounts.get_by_id(row["destination_account_id"])
        if destination is None:
            raise RepositoryError("Akun tujuan transfer tidak ditemukan.")
        return TransferTransaction(
            transaction_id,
            row["amount"],
            account,
            destination,
            admin_fee=row["detail_amount"],
            note=row["note"],
            category=category,
            timestamp=timestamp,
        )
