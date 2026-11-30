"""Komponen :class:`TransactionItem` (relasi komposisi dengan pengeluaran)."""

from __future__ import annotations

from decimal import Decimal

from finsmart.domain.enums import ItemType
from finsmart.domain.exceptions import ValidationError
from finsmart.domain.money import require_non_negative, to_decimal


class TransactionItem:
    """Satu baris rincian pada pengeluaran (mis. "Nasi Soto", 1 porsi).

    Objek ini hidup dan mati bersama :class:`ExpenseTransaction` induknya;
    tidak dimaksudkan dibuat atau dipakai di luar transaksi tersebut.
    """

    def __init__(
        self,
        item_id: str,
        item_name: str,
        item_type: ItemType = ItemType.OTHER,
        quantity: int = 1,
        unit_price: object = 0,
    ) -> None:
        if not str(item_id).strip():
            raise ValidationError("ID item tidak boleh kosong.")
        if not str(item_name).strip():
            raise ValidationError("Nama item tidak boleh kosong.")
        if not isinstance(item_type, ItemType):
            raise ValidationError("Tipe item harus berupa ItemType.")

        self._item_id = str(item_id).strip()
        self._item_name = str(item_name).strip()
        self._item_type = item_type
        self._quantity = 1
        self._unit_price = Decimal("0")
        self._owner: object | None = None
        self.quantity = quantity
        self.unit_price = unit_price

    @property
    def item_id(self) -> str:
        """ID unik item."""
        return self._item_id

    @property
    def item_name(self) -> str:
        """Nama item."""
        return self._item_name

    @property
    def item_type(self) -> ItemType:
        """Jenis item (makanan, minuman, camilan, lain-lain)."""
        return self._item_type

    @property
    def quantity(self) -> int:
        """Jumlah item (minimal 1)."""
        return self._quantity

    @quantity.setter
    def quantity(self, value: int) -> None:
        if isinstance(value, bool) or not isinstance(value, int):
            raise ValidationError("Kuantitas harus berupa bilangan bulat.")
        if value <= 0:
            raise ValidationError("Kuantitas harus lebih besar dari 0.")
        self._quantity = value

    @property
    def unit_price(self) -> Decimal:
        """Harga satuan (tidak boleh negatif)."""
        return self._unit_price

    @unit_price.setter
    def unit_price(self, value: object) -> None:
        self._unit_price = require_non_negative(value, "Harga satuan")  # type: ignore[arg-type]

    def _attach(self, owner: object) -> None:
        if self._owner is not None:
            raise ValidationError("Item sudah dimiliki oleh transaksi pengeluaran.")
        self._owner = owner

    def _detach(self, owner: object) -> None:
        if self._owner is owner:
            self._owner = None

    def get_subtotal(self) -> Decimal:
        """Subtotal = ``quantity * unit_price``."""
        return to_decimal(self._quantity) * self._unit_price

    def __repr__(self) -> str:
        return (
            f"TransactionItem(id={self._item_id!r}, nama={self._item_name!r}, "
            f"qty={self._quantity}, unit={self._unit_price})"
        )
