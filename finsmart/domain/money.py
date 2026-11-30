"""Utilitas nominal uang berbasis :class:`decimal.Decimal`.

Nominal disimpan sebagai ``Decimal`` agar bebas dari galat floating point.
Seluruh helper di sini boleh dipakai lapisan domain dan service, tetapi tidak
boleh bergantung pada I/O.
"""

from __future__ import annotations

from decimal import Decimal, InvalidOperation
from typing import Union

from finsmart.domain.exceptions import InvalidAmountError

Number = Union[int, float, str, Decimal]

ZERO = Decimal("0")


def to_decimal(value: Number) -> Decimal:
    """Mengubah angka (int/float/str/Decimal) menjadi ``Decimal``.

    ``float`` dikonversi lewat ``str`` agar representasinya sesuai yang
    ditulis pengguna, bukan representasi biner internal.
    """
    if isinstance(value, bool):
        raise InvalidAmountError("Nilai boolean tidak valid sebagai nominal uang.")
    try:
        amount = value if isinstance(value, Decimal) else Decimal(str(value))
        if not amount.is_finite():
            raise InvalidAmountError(f"Nilai uang tidak valid: {value!r}")
        return amount
    except (InvalidOperation, ValueError) as exc:
        raise InvalidAmountError(f"Nilai uang tidak valid: {value!r}") from exc


def require_positive(value: Number, field: str = "nominal") -> Decimal:
    """Mengembalikan ``Decimal`` positif, atau melempar :class:`InvalidAmountError`."""
    amount = to_decimal(value)
    if amount <= ZERO:
        raise InvalidAmountError(f"{field} harus lebih besar dari 0.")
    return amount


def require_non_negative(value: Number, field: str = "nominal") -> Decimal:
    """Mengembalikan ``Decimal`` >= 0, atau melempar :class:`InvalidAmountError`."""
    amount = to_decimal(value)
    if amount < ZERO:
        raise InvalidAmountError(f"{field} tidak boleh negatif.")
    return amount


def format_rupiah(value: Number) -> str:
    """Memformat nominal menjadi teks rupiah, mis. ``Rp25.000``."""
    amount = to_decimal(value)
    return f"Rp{int(amount):,}".replace(",", ".")
