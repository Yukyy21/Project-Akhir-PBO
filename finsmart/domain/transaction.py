"""Hierarki :class:`Transaction` (abstrak) dan tiga subclasses konkretnya.

Polimorfisme terlihat jelas di sini: ketiga jenis transaksi mengimplementasikan
``execute``, ``rollback``, dan ``get_transaction_type`` dengan perilaku berbeda,
namun dapat dipanggil lewat tipe basis yang sama.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal
from typing import Optional

from finsmart.domain.account import Account
from finsmart.domain.category import Category
from finsmart.domain.enums import TransactionType
from finsmart.domain.exceptions import InvalidAmountError, ValidationError
from finsmart.domain.money import ZERO, require_non_negative, require_positive
from finsmart.domain.transaction_item import TransactionItem


class Transaction(ABC):
    """Kelas dasar abstrak untuk semua transaksi keuangan."""

    def __init__(
        self,
        transaction_id: str,
        amount: object = None,
        note: str = "",
        category: Optional[Category] = None,
        account: Optional[Account] = None,
        timestamp: Optional[datetime] = None,
    ) -> None:
        if not str(transaction_id).strip():
            raise ValidationError("ID transaksi tidak boleh kosong.")

        self._id = str(transaction_id).strip()
        self._timestamp = timestamp or datetime.now()
        self._note = str(note).strip()
        self._category = category
        self._account = account
        self._amount: Decimal = ZERO
        if amount is not None:
            self.amount = amount

    @property
    def timestamp(self) -> datetime:
        """Waktu transaksi tercatat."""
        return self._timestamp

    @property
    def note(self) -> str:
        """Catatan bebas transaksi."""
        return self._note

    @property
    def category(self) -> Optional[Category]:
        """Kategori transaksi (opsional)."""
        return self._category

    @property
    def account(self) -> Optional[Account]:
        """Akun utama transaksi."""
        return self._account

    @property
    def amount(self) -> Decimal:
        """Nominal transaksi (selalu > 0)."""
        return self._amount

    @amount.setter
    def amount(self, value: object) -> None:
        self._amount = require_positive(value, "Nominal transaksi")  # type: ignore[arg-type]

    def get_id(self) -> str:
        """Mengembalikan ID transaksi."""
        return self._id

    @abstractmethod
    def execute(self) -> None:
        """Menerapkan efek transaksi pada saldo akun."""

    @abstractmethod
    def rollback(self) -> None:
        """Membatalkan efek transaksi pada saldo akun."""

    @abstractmethod
    def get_transaction_type(self) -> str:
        """Mengembalikan jenis transaksi sebagai teks."""

    def _require_account(self) -> Account:
        if self._account is None:
            raise ValidationError("Transaksi belum memiliki akun.")
        return self._account

    def __repr__(self) -> str:
        return (
            f"{type(self).__name__}(id={self._id!r}, "
            f"tipe={self.get_transaction_type()}, nominal={self.amount})"
        )


class ExpenseTransaction(Transaction):
    """Pengeluaran berbutir yang totalnya diturunkan dari daftar item."""

    def __init__(
        self,
        transaction_id: str,
        account: Optional[Account] = None,
        category: Optional[Category] = None,
        merchant_name: str = "",
        note: str = "",
        timestamp: Optional[datetime] = None,
        items: Optional[list[TransactionItem]] = None,
    ) -> None:
        super().__init__(
            transaction_id=transaction_id,
            amount=None,
            note=note,
            category=category,
            account=account,
            timestamp=timestamp,
        )
        self._merchant_name = str(merchant_name).strip()
        self._items: list[TransactionItem] = []
        for item in items or []:
            self.add_item(item)

    @property
    def amount(self) -> Decimal:
        """Total pengeluaran = jumlah subtotal seluruh item."""
        return self.calculate_total_from_items()

    @property
    def merchant_name(self) -> str:
        """Nama pedagang/tempat pengeluaran."""
        return self._merchant_name

    @property
    def items(self) -> tuple[TransactionItem, ...]:
        """Salinan daftar item agar tidak dapat diubah dari luar."""
        return tuple(self._items)

    def add_item(self, item: TransactionItem) -> None:
        """Menambahkan satu rincian item ke transaksi."""
        if not isinstance(item, TransactionItem):
            raise ValidationError("Item harus berupa TransactionItem.")
        item._attach(self)
        self._items.append(item)

    def remove_item(self, item_id: str) -> None:
        """Menghapus item berdasarkan ID; gagal bila tidak ditemukan."""
        for index, item in enumerate(self._items):
            if item.item_id == item_id:
                del self._items[index]
                item._detach(self)
                return
        raise ValidationError(f"Item {item_id!r} tidak ditemukan pada transaksi.")

    def calculate_total_from_items(self) -> Decimal:
        """Menghitung total dari subtotal seluruh item."""
        total = ZERO
        for item in self._items:
            total += item.get_subtotal()
        return total

    def execute(self) -> None:
        total = self.amount
        if total <= ZERO:
            raise InvalidAmountError(
                "Pengeluaran harus memiliki minimal satu item bernilai."
            )
        self._require_account().withdraw(total)

    def rollback(self) -> None:
        self._require_account().deposit(self.amount)

    def get_transaction_type(self) -> str:
        return TransactionType.EXPENSE.value


class IncomeTransaction(Transaction):
    """Pemasukan dana ke sebuah akun."""

    def __init__(
        self,
        transaction_id: str,
        amount: object,
        account: Optional[Account] = None,
        category: Optional[Category] = None,
        source: str = "",
        is_recurring: bool = False,
        note: str = "",
        timestamp: Optional[datetime] = None,
    ) -> None:
        super().__init__(
            transaction_id=transaction_id,
            amount=amount,
            note=note,
            category=category,
            account=account,
            timestamp=timestamp,
        )
        self._source = str(source).strip()
        self._is_recurring = bool(is_recurring)

    @property
    def source(self) -> str:
        """Sumber pemasukan (mis. gaji, bonus)."""
        return self._source

    @property
    def is_recurring(self) -> bool:
        """Apakah pemasukan berulang tiap periode."""
        return self._is_recurring

    def execute(self) -> None:
        self._require_account().deposit(self.amount)

    def rollback(self) -> None:
        self._require_account().withdraw(self.amount)

    def get_transaction_type(self) -> str:
        return TransactionType.INCOME.value


class TransferTransaction(Transaction):
    """Transfer dana antar akun dengan biaya admin opsional.

    ``execute`` bersifat atomik: bila deposit ke akun tujuan gagal, dana yang
    sudah ditarik dikembalikan ke akun asal sebelum error diteruskan.
    """

    def __init__(
        self,
        transaction_id: str,
        amount: object,
        source_account: Account,
        destination_account: Account,
        admin_fee: object = 0,
        note: str = "",
        category: Optional[Category] = None,
        timestamp: Optional[datetime] = None,
    ) -> None:
        super().__init__(
            transaction_id=transaction_id,
            amount=amount,
            note=note,
            category=category,
            account=source_account,
            timestamp=timestamp,
        )
        if destination_account is None:
            raise ValidationError("Akun tujuan transfer wajib diisi.")
        if source_account is destination_account:
            raise ValidationError("Akun asal dan tujuan transfer tidak boleh sama.")
        self._destination_account = destination_account
        self._admin_fee = require_non_negative(admin_fee, "Biaya admin")  # type: ignore[arg-type]

    @property
    def destination_account(self) -> Account:
        """Akun tujuan transfer."""
        return self._destination_account

    @property
    def admin_fee(self) -> Decimal:
        """Biaya admin transfer."""
        return self._admin_fee

    def execute(self) -> None:
        source = self._require_account()
        total_potong = self.amount + self._admin_fee
        source.withdraw(total_potong)
        try:
            self._destination_account.deposit(self.amount)
        except Exception:
            source.deposit(total_potong)
            raise

    def rollback(self) -> None:
        self._destination_account.withdraw(self.amount)
        self._require_account().deposit(self.amount + self._admin_fee)

    def get_transaction_type(self) -> str:
        return TransactionType.TRANSFER.value
