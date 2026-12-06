"""Repository CRUD kategori transaksi."""

from __future__ import annotations

import sqlite3

from finsmart.domain.category import Category
from finsmart.domain.exceptions import CategoryInUseError, RepositoryError
from finsmart.persistence.database import DatabaseConnection


class CategoryRepository:
    """Menyimpan kategori dan melindungi kategori yang masih dipakai."""

    def __init__(self, database: DatabaseConnection) -> None:
        self.database = database

    def add(self, category: Category) -> None:
        try:
            self.database.connection.execute(
                "INSERT INTO categories (category_id, name, description) VALUES (?, ?, ?)",
                (category.category_id, category.name, category.description),
            )
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal menyimpan kategori: {exc}") from exc

    def get_by_id(self, category_id: str) -> Category | None:
        row = self.database.connection.execute(
            "SELECT * FROM categories WHERE category_id = ?", (category_id,)
        ).fetchone()
        return (
            Category(row["category_id"], row["name"], row["description"])
            if row
            else None
        )

    def list_all(self) -> list[Category]:
        rows = self.database.connection.execute(
            "SELECT * FROM categories ORDER BY name, category_id"
        ).fetchall()
        return [
            Category(row["category_id"], row["name"], row["description"])
            for row in rows
        ]

    def update(self, category: Category) -> None:
        try:
            cursor = self.database.connection.execute(
                "UPDATE categories SET name = ?, description = ? WHERE category_id = ?",
                (category.name, category.description, category.category_id),
            )
            if not cursor.rowcount:
                raise RepositoryError(
                    f"Kategori {category.category_id!r} tidak ditemukan."
                )
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal memperbarui kategori: {exc}") from exc

    def delete(self, category_id: str) -> None:
        connection = self.database.connection
        used = connection.execute(
            """SELECT 1 FROM transactions WHERE category_id = ?
               UNION ALL SELECT 1 FROM budgets WHERE category_id = ? LIMIT 1""",
            (category_id, category_id),
        ).fetchone()
        if used:
            raise CategoryInUseError("Kategori yang masih dipakai tidak dapat dihapus.")
        try:
            cursor = connection.execute(
                "DELETE FROM categories WHERE category_id = ?", (category_id,)
            )
            if not cursor.rowcount:
                raise RepositoryError(f"Kategori {category_id!r} tidak ditemukan.")
        except sqlite3.IntegrityError as exc:
            raise CategoryInUseError(
                "Kategori yang masih dipakai tidak dapat dihapus."
            ) from exc
        except sqlite3.Error as exc:
            raise RepositoryError(f"Gagal menghapus kategori: {exc}") from exc
