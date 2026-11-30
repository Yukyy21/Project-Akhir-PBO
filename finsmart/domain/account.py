"""Hierarki :class:`Account` beserta implementasi konkretnya.

Saldo bersifat hanya-baca dari luar. Perubahan saldo hanya boleh lewat
``deposit`` dan ``withdraw`` agar aturan "saldo tidak boleh negatif" terjaga.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from decimal import Decimal

from finsmart.domain.exceptions import (
    InsufficientBalanceError,
    ValidationError,
)
from finsmart.domain.money import ZERO, format_rupiah, require_positive, to_decimal


class Account(ABC):
    """Kelas dasar abstrak untuk semua jenis akun keuangan."""

    def __init__(
        self,
        account_id: str,
        account_name: str,
        initial_balance: object = ZERO,
    ) -> None:
        if not str(account_id).strip():
            raise ValidationError("ID akun tidak boleh kosong.")
        if not str(account_name).strip():
            raise ValidationError("Nama akun tidak boleh kosong.")

        saldo_awal = to_decimal(initial_balance)  # type: ignore[arg-type]
        if saldo_awal < ZERO:
            raise ValidationError("Saldo awal tidak boleh negatif.")

        self._account_id = str(account_id).strip()
        self._account_name = str(account_name).strip()
        self._balance: Decimal = saldo_awal

    @property
    def account_id(self) -> str:
        """ID unik akun."""
        return self._account_id

    @property
    def account_name(self) -> str:
        """Nama tampilan akun."""
        return self._account_name

    @property
    def balance(self) -> Decimal:
        """Saldo terkini (hanya-baca)."""
        return self._balance

    def deposit(self, amount: object) -> Decimal:
        """Menambah saldo sebesar ``amount`` dan mengembalikan saldo baru."""
        nominal = require_positive(amount)  # type: ignore[arg-type]
        self._balance += nominal
        return self._balance

    def withdraw(self, amount: object) -> Decimal:
        """Mengurangi saldo sebesar ``amount`` dan mengembalikan saldo baru.

        Jika saldo tidak mencukupi, :class:`InsufficientBalanceError` dilempar
        **tanpa** mengubah saldo.
        """
        nominal = require_positive(amount)  # type: ignore[arg-type]
        if nominal > self._balance:
            raise InsufficientBalanceError(
                f"Saldo {self._account_name} tidak cukup: "
                f"butuh {format_rupiah(nominal)}, tersedia "
                f"{format_rupiah(self._balance)}."
            )
        self._balance -= nominal
        return self._balance

    @abstractmethod
    def get_account_details(self) -> str:
        """Mengembalikan deskripsi akun dalam bentuk teks."""

    def __repr__(self) -> str:
        return f"{type(self).__name__}(id={self._account_id!r}, saldo={self._balance})"


class CashAccount(Account):
    """Akun tunai fisik (dompet)."""

    def __init__(
        self,
        account_id: str,
        account_name: str,
        location: str = "Dompet",
        initial_balance: object = ZERO,
    ) -> None:
        super().__init__(account_id, account_name, initial_balance)
        self._location = str(location).strip() or "Dompet"

    @property
    def location(self) -> str:
        """Lokasi penyimpanan uang tunai."""
        return self._location

    def get_account_details(self) -> str:
        return (
            f"Tunai - {self.account_name} ({self._location}) | "
            f"Saldo: {format_rupiah(self.balance)}"
        )


class BankAccount(Account):
    """Akun rekening bank."""

    def __init__(
        self,
        account_id: str,
        account_name: str,
        bank_name: str,
        account_number: str,
        initial_balance: object = ZERO,
    ) -> None:
        super().__init__(account_id, account_name, initial_balance)
        if not str(bank_name).strip():
            raise ValidationError("Nama bank tidak boleh kosong.")
        if not str(account_number).strip():
            raise ValidationError("Nomor rekening tidak boleh kosong.")
        self._bank_name = str(bank_name).strip()
        self._account_number = str(account_number).strip()

    @property
    def bank_name(self) -> str:
        """Nama bank penyedia rekening."""
        return self._bank_name

    @property
    def account_number(self) -> str:
        """Nomor rekening."""
        return self._account_number

    def get_account_details(self) -> str:
        return (
            f"Bank {self._bank_name} - {self.account_name} "
            f"({self._account_number}) | Saldo: {format_rupiah(self.balance)}"
        )


class EWalletAccount(Account):
    """Akun dompet digital (GoPay/OVO/ShopeePay, dan sejenisnya)."""

    def __init__(
        self,
        account_id: str,
        account_name: str,
        provider: str,
        phone_number: str,
        initial_balance: object = ZERO,
    ) -> None:
        super().__init__(account_id, account_name, initial_balance)
        if not str(provider).strip():
            raise ValidationError("Nama penyedia e-wallet tidak boleh kosong.")
        if not str(phone_number).strip():
            raise ValidationError("Nomor telepon tidak boleh kosong.")
        self._provider = str(provider).strip()
        self._phone_number = str(phone_number).strip()

    @property
    def provider(self) -> str:
        """Nama penyedia e-wallet."""
        return self._provider

    @property
    def phone_number(self) -> str:
        """Nomor telepon terdaftar."""
        return self._phone_number

    def get_account_details(self) -> str:
        return (
            f"E-Wallet {self._provider} - {self.account_name} "
            f"({self._phone_number}) | Saldo: {format_rupiah(self.balance)}"
        )
