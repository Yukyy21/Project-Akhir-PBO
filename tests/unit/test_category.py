"""Pengujian Category: validasi nama dan rename."""

from __future__ import annotations

import pytest

from finsmart.domain.category import Category
from finsmart.domain.exceptions import ValidationError


def test_kategori_valid() -> None:
    kategori = Category("cat-1", "  Makanan  ", "  kebutuhan pokok ")
    assert kategori.name == "Makanan"
    assert kategori.description == "kebutuhan pokok"


def test_id_kategori_kosong_ditolak() -> None:
    with pytest.raises(ValidationError):
        Category("   ", "Makanan")


def test_nama_kategori_kosong_ditolak() -> None:
    with pytest.raises(ValidationError):
        Category("cat-1", "  ")


def test_rename_mengubah_nama(food_category: Category) -> None:
    food_category.rename("Makan & Minum")
    assert food_category.name == "Makan & Minum"


def test_rename_nama_kosong_ditolak(food_category: Category) -> None:
    with pytest.raises(ValidationError):
        food_category.rename("")
    assert food_category.name == "Makanan"
