"""Entitas :class:`Category` untuk klasifikasi transaksi dan budget."""

from __future__ import annotations

from dataclasses import dataclass

from finsmart.domain.exceptions import ValidationError


@dataclass
class Category:
    """Kategori transaksi yang dapat ditambah, diubah, dan dihapus dinamis."""

    category_id: str
    name: str
    description: str = ""

    def __post_init__(self) -> None:
        if not str(self.category_id).strip():
            raise ValidationError("ID kategori tidak boleh kosong.")
        if not str(self.name).strip():
            raise ValidationError("Nama kategori tidak boleh kosong.")
        self.category_id = str(self.category_id).strip()
        self.name = str(self.name).strip()
        self.description = str(self.description).strip()

    def rename(self, new_name: str) -> None:
        """Mengubah nama kategori dengan validasi nama tidak kosong."""
        if not str(new_name).strip():
            raise ValidationError("Nama kategori tidak boleh kosong.")
        self.name = str(new_name).strip()

    def __str__(self) -> str:
        return self.name
