"""Repository CRUD akun dengan rekonstruksi subclass domain."""

from __future__ import annotations

import sqlite3

from finsmart.domain.account import (
    Account,
    BankAccount,
    CashAccount,
    EWalletAccount,
)
from finsmart.domain.exceptions import RepositoryError
from finsmart.persistence.database import DatabaseConnection


class AccountRepository:
    """Menyimpan dan memuat akun tunai, bank, serta e-wallet."""

    def __init__(self, database: DatabaseConnection) -> None:
        self.database = database

    def add(self, account: Account) -> None:
        kind, first, second = self._details(account)
        try:
            self.database.connection.execute(
                """INSERT INTO accounts
                   (account_id, account_name, account_type, balance, detail_one, detail_two)
                   VALUES (?, ?, ?, ?, ?, ?)""",
                (
                    account.account_id,
                    account.account_name,
                    kind,
                    str(account.balance),
                    first,
                    second,
                ),
            )
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal menyimpan akun: {exc}") from exc

    def get_by_id(self, account_id: str) -> Account | None:
        row = self.database.connection.execute(
            "SELECT * FROM accounts WHERE account_id = ?", (account_id,)
        ).fetchone()
        return self._from_row(row) if row else None

    def list_all(self) -> list[Account]:
        rows = self.database.connection.execute(
            "SELECT * FROM accounts ORDER BY account_name, account_id"
        ).fetchall()
        return [self._from_row(row) for row in rows]

    def update(self, account: Account) -> None:
        kind, first, second = self._details(account)
        try:
            cursor = self.database.connection.execute(
                """UPDATE accounts SET account_name = ?, account_type = ?,
                   balance = ?, detail_one = ?, detail_two = ? WHERE account_id = ?""",
                (
                    account.account_name,
                    kind,
                    str(account.balance),
                    first,
                    second,
                    account.account_id,
                ),
            )
            if not cursor.rowcount:
                raise RepositoryError(f"Akun {account.account_id!r} tidak ditemukan.")
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal memperbarui akun: {exc}") from exc

    def delete(self, account_id: str) -> None:
        try:
            cursor = self.database.connection.execute(
                "DELETE FROM accounts WHERE account_id = ?", (account_id,)
            )
            if not cursor.rowcount:
                raise RepositoryError(f"Akun {account_id!r} tidak ditemukan.")
        except sqlite3.IntegrityError as exc:
            raise RepositoryError(
                "Akun yang dipakai transaksi tidak dapat dihapus."
            ) from exc
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal menghapus akun: {exc}") from exc

    @staticmethod
    def _details(account: Account) -> tuple[str, str, str]:
        if isinstance(account, CashAccount):
            return "CASH", account.location, ""
        if isinstance(account, BankAccount):
            return "BANK", account.bank_name, account.account_number
        if isinstance(account, EWalletAccount):
            return "EWALLET", account.provider, account.phone_number
        raise RepositoryError(f"Jenis akun {type(account).__name__} tidak didukung.")

    @staticmethod
    def _from_row(row: sqlite3.Row) -> Account:
        args = (row["account_id"], row["account_name"])
        balance = row["balance"]
        if row["account_type"] == "CASH":
            return CashAccount(
                *args, location=row["detail_one"], initial_balance=balance
            )
        if row["account_type"] == "BANK":
            return BankAccount(
                *args,
                bank_name=row["detail_one"],
                account_number=row["detail_two"],
                initial_balance=balance,
            )
        return EWalletAccount(
            *args,
            provider=row["detail_one"],
            phone_number=row["detail_two"],
            initial_balance=balance,
        )
