"""Pengujian hierarki Account: enkapsulasi saldo dan validasi."""

from __future__ import annotations

from decimal import Decimal

import pytest

from finsmart.domain.account import CashAccount
from finsmart.domain.exceptions import (
    InsufficientBalanceError,
    InvalidAmountError,
    ValidationError,
)


def test_deposit_menambah_saldo(cash: CashAccount) -> None:
    cash.deposit(25_000)
    assert cash.balance == Decimal("125000")


@pytest.mark.parametrize("nominal", [0, -1, -25_000])
def test_deposit_nominal_tidak_positif_ditolak(cash: CashAccount, nominal: int) -> None:
    saldo_awal = cash.balance
    with pytest.raises(InvalidAmountError):
        cash.deposit(nominal)
    assert cash.balance == saldo_awal


def test_withdraw_mengurangi_saldo(cash: CashAccount) -> None:
    cash.withdraw(40_000)
    assert cash.balance == Decimal("60000")


def test_withdraw_saldo_kurang_ditolak_tanpa_mengubah_saldo(
    cash: CashAccount,
) -> None:
    saldo_awal = cash.balance
    with pytest.raises(InsufficientBalanceError):
        cash.withdraw(100_001)
    assert cash.balance == saldo_awal


def test_withdraw_nominal_tidak_positif_ditolak(cash: CashAccount) -> None:
    with pytest.raises(InvalidAmountError):
        cash.withdraw(0)


def test_saldo_awal_negatif_ditolak() -> None:
    with pytest.raises(ValidationError):
        CashAccount("acc-x", "Dompet", initial_balance=-1)


def test_balance_tidak_bisa_diubah_langsung(cash: CashAccount) -> None:
    with pytest.raises(AttributeError):
        cash.balance = Decimal("0")  # type: ignore[misc]


def test_akun_tanpa_nama_ditolak() -> None:
    with pytest.raises(ValidationError):
        CashAccount("acc-x", "   ")


def test_get_account_details_berisi_info_akun(bank, ewallet) -> None:
    assert "BRI" in bank.get_account_details()
    assert "1234567890" in bank.get_account_details()
    assert "GoPay" in ewallet.get_account_details()


def test_polimorfisme_details_lewat_tipe_basis(cash, bank, ewallet) -> None:
    for akun in (cash, bank, ewallet):
        teks = akun.get_account_details()
        assert isinstance(teks, str)
        assert akun.account_name in teks
