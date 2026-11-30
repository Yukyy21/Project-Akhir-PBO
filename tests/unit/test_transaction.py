"""Pengujian hierarki Transaction: total item, execute/rollback, atomisitas."""

from __future__ import annotations

from decimal import Decimal

import pytest

from finsmart.domain.account import Account, BankAccount, CashAccount
from finsmart.domain.enums import ItemType
from finsmart.domain.exceptions import (
    InsufficientBalanceError,
    InvalidAmountError,
    ValidationError,
)
from finsmart.domain.transaction import (
    ExpenseTransaction,
    IncomeTransaction,
    Transaction,
    TransferTransaction,
)
from finsmart.domain.transaction_item import TransactionItem


def _pengeluaran_makan(cash: CashAccount) -> ExpenseTransaction:
    transaksi = ExpenseTransaction("trx-1", account=cash, merchant_name="Warung Bu Sri")
    transaksi.add_item(TransactionItem("it-1", "Nasi Soto", ItemType.FOOD, 1, 20_000))
    transaksi.add_item(TransactionItem("it-2", "Es Jeruk", ItemType.BEVERAGE, 1, 5_000))
    return transaksi


def test_total_pengeluaran_dari_item(cash: CashAccount) -> None:
    transaksi = _pengeluaran_makan(cash)
    assert transaksi.amount == Decimal("25000")
    assert transaksi.calculate_total_from_items() == Decimal("25000")


def test_amount_selalu_mengikuti_item(cash: CashAccount) -> None:
    transaksi = _pengeluaran_makan(cash)
    transaksi.add_item(TransactionItem("it-3", "Tempe", ItemType.SNACK, 2, 1_000))
    assert transaksi.amount == Decimal("27000")
    transaksi.remove_item("it-3")
    assert transaksi.amount == Decimal("25000")


def test_item_tidak_bisa_dipakai_di_dua_pengeluaran(cash: CashAccount) -> None:
    item = TransactionItem("it-1", "Nasi Soto", ItemType.FOOD, 1, 20_000)
    pertama = ExpenseTransaction("trx-1", account=cash, items=[item])
    kedua = ExpenseTransaction("trx-2", account=cash)
    with pytest.raises(ValidationError):
        kedua.add_item(item)
    with pytest.raises(ValidationError):
        pertama.add_item(item)
    assert pertama.amount == Decimal("20000")
    assert kedua.items == ()


def test_item_bisa_dipindahkan_setelah_dihapus(cash: CashAccount) -> None:
    item = TransactionItem("it-1", "Nasi Soto", ItemType.FOOD, 1, 20_000)
    pertama = ExpenseTransaction("trx-1", account=cash, items=[item])
    kedua = ExpenseTransaction("trx-2", account=cash)
    pertama.remove_item(item.item_id)
    kedua.add_item(item)
    assert pertama.items == ()
    assert kedua.items == (item,)


def test_remove_item_tidak_ada_ditolak(cash: CashAccount) -> None:
    transaksi = _pengeluaran_makan(cash)
    with pytest.raises(ValidationError):
        transaksi.remove_item("it-x")


def test_execute_pengeluaran_mengurangi_saldo(cash: CashAccount) -> None:
    transaksi = _pengeluaran_makan(cash)
    transaksi.execute()
    assert cash.balance == Decimal("75000")


def test_rollback_pengeluaran_mengembalikan_saldo(cash: CashAccount) -> None:
    transaksi = _pengeluaran_makan(cash)
    transaksi.execute()
    transaksi.rollback()
    assert cash.balance == Decimal("100000")


def test_pengeluaran_saldo_kurang_tidak_mengubah_apa_pun(cash: CashAccount) -> None:
    transaksi = ExpenseTransaction("trx-x", account=cash)
    transaksi.add_item(
        TransactionItem("it-1", "Barang Mahal", ItemType.OTHER, 1, 999_999)
    )
    saldo_awal = cash.balance
    with pytest.raises(InsufficientBalanceError):
        transaksi.execute()
    assert cash.balance == saldo_awal


def test_pengeluaran_tanpa_item_tidak_bisa_dieksekusi(cash: CashAccount) -> None:
    transaksi = ExpenseTransaction("trx-x", account=cash)
    with pytest.raises(InvalidAmountError):
        transaksi.execute()


def test_pemasukan_execute_dan_rollback(cash: CashAccount) -> None:
    transaksi = IncomeTransaction("trx-in", 200_000, account=cash, source="Gaji")
    transaksi.execute()
    assert cash.balance == Decimal("300000")
    transaksi.rollback()
    assert cash.balance == Decimal("100000")


def test_nominal_pemasukan_nol_ditolak(cash: CashAccount) -> None:
    with pytest.raises(InvalidAmountError):
        IncomeTransaction("trx-in", 0, account=cash)


def test_transfer_memindahkan_dana_dan_memotong_biaya(cash, bank) -> None:
    transaksi = TransferTransaction(
        "trx-tf", 50_000, source_account=cash, destination_account=bank, admin_fee=2_500
    )
    transaksi.execute()
    assert cash.balance == Decimal("47500")
    assert bank.balance == Decimal("550000")


def test_transfer_rollback_mengembalikan_dana(cash, bank) -> None:
    transaksi = TransferTransaction(
        "trx-tf", 50_000, source_account=cash, destination_account=bank, admin_fee=2_500
    )
    transaksi.execute()
    transaksi.rollback()
    assert cash.balance == Decimal("100000")
    assert bank.balance == Decimal("500000")


def test_transfer_saldo_kurang_tidak_mengubah_saldo(cash, bank) -> None:
    transaksi = TransferTransaction(
        "trx-tf", 99_000, source_account=cash, destination_account=bank, admin_fee=2_500
    )
    with pytest.raises(InsufficientBalanceError):
        transaksi.execute()
    assert cash.balance == Decimal("100000")
    assert bank.balance == Decimal("500000")


def test_transfer_atomik_saat_deposit_tujuan_gagal(cash, bank, monkeypatch) -> None:
    transaksi = TransferTransaction(
        "trx-tf", 50_000, source_account=cash, destination_account=bank
    )

    def deposit_gagal(_: object) -> None:
        raise RuntimeError("simulasi kegagalan deposit")

    monkeypatch.setattr(bank, "deposit", deposit_gagal)
    with pytest.raises(RuntimeError):
        transaksi.execute()
    assert cash.balance == Decimal("100000")


def test_transfer_ke_akun_sama_ditolak(cash: CashAccount) -> None:
    with pytest.raises(ValidationError):
        TransferTransaction(
            "trx-tf", 10_000, source_account=cash, destination_account=cash
        )


def test_polimorfisme_lewat_daftar_transaksi(
    cash: CashAccount, bank: BankAccount
) -> None:
    daftar: list[Transaction] = [
        _pengeluaran_makan(cash),
        IncomeTransaction("trx-in", 10_000, account=cash, source="Bonus"),
        TransferTransaction(
            "trx-tf", 5_000, source_account=cash, destination_account=bank
        ),
    ]

    jenis = [trx.get_transaction_type() for trx in daftar]
    assert jenis == ["EXPENSE", "INCOME", "TRANSFER"]

    for trx in daftar:
        trx.execute()

    assert cash.balance == Decimal(100_000 - 25_000 + 10_000 - 5_000)
    assert bank.balance == Decimal("505000")


def test_tipe_basis_tidak_bisa_diinstansiasi() -> None:
    with pytest.raises(TypeError):
        Transaction("trx-x")  # type: ignore[abstract]


def test_subclass_akun_tetap_account(cash) -> None:
    assert isinstance(cash, Account)
