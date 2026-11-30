"""Fixture bersama untuk pengujian domain FinSmart."""

from __future__ import annotations

import pytest

from finsmart.domain.account import BankAccount, CashAccount, EWalletAccount
from finsmart.domain.category import Category


@pytest.fixture
def cash() -> CashAccount:
    return CashAccount("acc-cash", "Dompet", location="Saku", initial_balance=100_000)


@pytest.fixture
def bank() -> BankAccount:
    return BankAccount(
        "acc-bank",
        "Tabungan",
        bank_name="BRI",
        account_number="1234567890",
        initial_balance=500_000,
    )


@pytest.fixture
def ewallet() -> EWalletAccount:
    return EWalletAccount(
        "acc-ewallet",
        "Dompet Digital",
        provider="GoPay",
        phone_number="081234567890",
        initial_balance=50_000,
    )


@pytest.fixture
def food_category() -> Category:
    return Category("cat-food", "Makanan")
