"""Koneksi SQLite, skema, migrasi, dan transaksi atomik."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

from finsmart.domain.exceptions import RepositoryError

_SCHEMA_VERSION = 1
_SCHEMA = """
CREATE TABLE IF NOT EXISTS accounts (
    account_id TEXT PRIMARY KEY,
    account_name TEXT NOT NULL CHECK (length(trim(account_name)) > 0),
    account_type TEXT NOT NULL CHECK (account_type IN ('CASH', 'BANK', 'EWALLET')),
    balance TEXT NOT NULL CHECK (CAST(balance AS REAL) >= 0),
    detail_one TEXT NOT NULL DEFAULT '',
    detail_two TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS categories (
    category_id TEXT PRIMARY KEY,
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    description TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS transactions (
    transaction_id TEXT PRIMARY KEY,
    transaction_type TEXT NOT NULL
        CHECK (transaction_type IN ('EXPENSE', 'INCOME', 'TRANSFER')),
    amount TEXT NOT NULL CHECK (CAST(amount AS REAL) > 0),
    timestamp TEXT NOT NULL,
    note TEXT NOT NULL DEFAULT '',
    category_id TEXT REFERENCES categories(category_id) ON DELETE RESTRICT,
    account_id TEXT NOT NULL REFERENCES accounts(account_id) ON DELETE RESTRICT,
    destination_account_id TEXT REFERENCES accounts(account_id) ON DELETE RESTRICT,
    detail_one TEXT NOT NULL DEFAULT '',
    detail_two TEXT NOT NULL DEFAULT '',
    detail_amount TEXT NOT NULL DEFAULT '0'
);
CREATE TABLE IF NOT EXISTS transaction_items (
    item_id TEXT PRIMARY KEY,
    transaction_id TEXT NOT NULL REFERENCES transactions(transaction_id)
        ON DELETE CASCADE,
    item_name TEXT NOT NULL CHECK (length(trim(item_name)) > 0),
    item_type TEXT NOT NULL
        CHECK (item_type IN ('FOOD', 'BEVERAGE', 'SNACK', 'OTHER')),
    quantity INTEGER NOT NULL CHECK (quantity > 0),
    unit_price TEXT NOT NULL CHECK (CAST(unit_price AS REAL) >= 0)
);
CREATE TABLE IF NOT EXISTS budgets (
    budget_id TEXT PRIMARY KEY,
    category_id TEXT NOT NULL UNIQUE REFERENCES categories(category_id)
        ON DELETE RESTRICT,
    monthly_limit TEXT NOT NULL CHECK (CAST(monthly_limit AS REAL) > 0),
    current_expense TEXT NOT NULL DEFAULT '0'
        CHECK (CAST(current_expense AS REAL) >= 0)
);
CREATE INDEX IF NOT EXISTS idx_transactions_timestamp
    ON transactions(timestamp);
CREATE INDEX IF NOT EXISTS idx_transactions_account
    ON transactions(account_id);
CREATE INDEX IF NOT EXISTS idx_transactions_category
    ON transactions(category_id);
CREATE INDEX IF NOT EXISTS idx_transaction_items_transaction
    ON transaction_items(transaction_id);
"""


class DatabaseConnection:
    """Membuka koneksi SQLite dan mengelola skema/migrasi aplikasi."""

    def __init__(self, path: str | Path = ":memory:") -> None:
        self.path = str(path)
        try:
            if self.path != ":memory:":
                Path(self.path).parent.mkdir(parents=True, exist_ok=True)
            self.connection = sqlite3.connect(
                self.path, isolation_level=None, check_same_thread=False
            )
            self.connection.row_factory = sqlite3.Row
            self.connection.execute("PRAGMA foreign_keys = ON")
            self._migrate()
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal membuka database: {exc}") from exc

    def _migrate(self) -> None:
        version = self.connection.execute("PRAGMA user_version").fetchone()[0]
        if version > _SCHEMA_VERSION:
            raise RepositoryError(
                f"Versi database {version} lebih baru daripada aplikasi."
            )
        if version < 1:
            try:
                self.connection.executescript(_SCHEMA)
                self.connection.execute(f"PRAGMA user_version = {_SCHEMA_VERSION}")
            except sqlite3.Error as exc:
                raise RepositoryError(f"Gagal membuat skema database: {exc}") from exc

    @contextmanager
    def transaction(self) -> Iterator[sqlite3.Connection]:
        """Membuka transaksi eksplisit; exception apa pun membatalkan seluruh tulis."""
        try:
            self.connection.execute("BEGIN")
            yield self.connection
            self.connection.execute("COMMIT")
        except Exception:
            if self.connection.in_transaction:
                self.connection.execute("ROLLBACK")
            raise

    def close(self) -> None:
        """Menutup koneksi database."""
        self.connection.close()
