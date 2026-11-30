"""Enumerasi domain FinSmart (tipe item, tipe transaksi, status budget)."""

from __future__ import annotations

from enum import Enum


class ItemType(str, Enum):
    """Jenis item pada satu pengeluaran berbutir (itemized)."""

    FOOD = "FOOD"
    BEVERAGE = "BEVERAGE"
    SNACK = "SNACK"
    OTHER = "OTHER"


class TransactionType(str, Enum):
    """Jenis transaksi keuangan."""

    EXPENSE = "EXPENSE"
    INCOME = "INCOME"
    TRANSFER = "TRANSFER"


class BudgetStatus(str, Enum):
    """Status pemakaian budget terhadap ambang 80% dan 100%."""

    NORMAL = "NORMAL"
    WARNING = "WARNING"
    EXCEEDED = "EXCEEDED"
