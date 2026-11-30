"""Hirarki exception FinSmart.

Semua kesalahan yang diperkirakan (validasi, saldo kurang, kegagalan
repository) diturunkan dari :class:`FinSmartError` agar lapisan UI dapat
menangkapnya dengan satu jaring pengaman yang ramah pengguna.
"""

from __future__ import annotations


class FinSmartError(Exception):
    """Kelas dasar seluruh exception aplikasi FinSmart."""


class ValidationError(FinSmartError):
    """Input tidak memenuhi aturan validasi domain."""


class InvalidAmountError(ValidationError):
    """Nominal uang tidak valid (mis. negatif atau nol saat harus positif)."""


class InsufficientBalanceError(FinSmartError):
    """Saldo akun tidak mencukupi untuk melakukan pengeluaran atau transfer."""


class CategoryInUseError(ValidationError):
    """Kategori tidak boleh dihapus karena masih dipakai transaksi."""


class RepositoryError(FinSmartError):
    """Kegagalan pada lapisan persistensi (SQLite, ekspor berkas, dan sejenisnya)."""
