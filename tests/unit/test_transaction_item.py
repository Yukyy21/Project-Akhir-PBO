"""Pengujian TransactionItem: subtotal dan validasi kuantitas/harga."""

from __future__ import annotations

from decimal import Decimal

import pytest

from finsmart.domain.enums import ItemType
from finsmart.domain.exceptions import InvalidAmountError, ValidationError
from finsmart.domain.transaction_item import TransactionItem


def test_subtotal_dihitung_dari_qty_kali_harga() -> None:
    item = TransactionItem("it-1", "Nasi Soto", ItemType.FOOD, 2, 20_000)
    assert item.get_subtotal() == Decimal("40000")


def test_harga_nol_diperbolehkan() -> None:
    item = TransactionItem("it-1", "Bonus", ItemType.OTHER, 1, 0)
    assert item.get_subtotal() == Decimal("0")


@pytest.mark.parametrize("qty", [0, -1])
def test_kuantitas_tidak_positif_ditolak(qty: int) -> None:
    with pytest.raises(ValidationError):
        TransactionItem("it-1", "Es Jeruk", ItemType.BEVERAGE, qty, 5_000)


def test_kuantitas_bukan_bilangan_bulat_ditolak() -> None:
    with pytest.raises(ValidationError):
        TransactionItem("it-1", "Es Jeruk", ItemType.BEVERAGE, 1.5, 5_000)  # type: ignore[arg-type]


def test_harga_negatif_ditolak() -> None:
    with pytest.raises(InvalidAmountError):
        TransactionItem("it-1", "Es Jeruk", ItemType.BEVERAGE, 1, -5_000)


def test_setter_validasi_tidak_mengubah_nilai_lama() -> None:
    item = TransactionItem("it-1", "Es Jeruk", ItemType.BEVERAGE, 1, 5_000)
    with pytest.raises(ValidationError):
        item.quantity = 0
    assert item.quantity == 1
    with pytest.raises(InvalidAmountError):
        item.unit_price = -1
    assert item.unit_price == Decimal("5000")
