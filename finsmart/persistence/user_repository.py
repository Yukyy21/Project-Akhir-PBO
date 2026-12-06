"""Penyimpanan kredensial dan lokasi database pengguna lokal."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path
from uuid import uuid4

from finsmart.domain.exceptions import RepositoryError, ValidationError


@dataclass(frozen=True)
class UserCredentials:
    """Kredensial tersimpan dan lokasi data keuangan pengguna."""

    salt: bytes
    password_hash: bytes
    database_path: str


class UserRepository:
    """Menyimpan pengguna dalam database indeks terpisah."""

    def __init__(self, database_path: str) -> None:
        self.data_path = Path(database_path).resolve()
        self.path = self.data_path.with_name(self.data_path.name + ".users.sqlite3")
        try:
            self.data_path.parent.mkdir(parents=True, exist_ok=True)
            with sqlite3.connect(self.path) as connection:
                connection.execute(
                    "CREATE TABLE IF NOT EXISTS users ("
                    "username TEXT PRIMARY KEY COLLATE NOCASE, salt BLOB NOT NULL, "
                    "password_hash BLOB NOT NULL, database_path TEXT NOT NULL UNIQUE)"
                )
                columns = {
                    row[1] for row in connection.execute("PRAGMA table_info(users)")
                }
                if "role" not in columns:
                    connection.execute(
                        "ALTER TABLE users ADD COLUMN role TEXT NOT NULL DEFAULT 'user'"
                    )
                    connection.execute(
                        "UPDATE users SET role = 'admin' WHERE rowid = (SELECT MIN(rowid) FROM users)"
                    )
                if "active" not in columns:
                    connection.execute(
                        "ALTER TABLE users ADD COLUMN active INTEGER NOT NULL DEFAULT 1"
                    )
        except (sqlite3.Error, OSError) as exc:
            raise RepositoryError("Gagal membuka penyimpanan pengguna.") from exc

    def add(self, username: str, salt: bytes, password_hash: bytes) -> None:
        """Menyimpan pengguna dan menetapkan data lama kepada pengguna pertama."""
        try:
            with sqlite3.connect(
                self.path, timeout=10, isolation_level=None
            ) as connection:
                connection.execute("BEGIN IMMEDIATE")
                first = (
                    connection.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
                )
                path = (
                    self.data_path
                    if first
                    else self.data_path.with_name(
                        f"{self.data_path.stem}.{uuid4().hex}.sqlite3"
                    )
                )
                connection.execute(
                    "INSERT INTO users (username, salt, password_hash, database_path, role) VALUES (?, ?, ?, ?, ?)",
                    (
                        username,
                        salt,
                        password_hash,
                        str(path),
                        "admin" if first else "user",
                    ),
                )
                connection.execute("COMMIT")
        except sqlite3.IntegrityError as exc:
            raise ValidationError("Username sudah digunakan.") from exc
        except sqlite3.Error as exc:
            raise RepositoryError("Gagal menyimpan akun pengguna.") from exc

    def get_by_username(self, username: str) -> UserCredentials | None:
        """Mengambil kredensial berdasarkan username, tanpa membedakan huruf besar."""
        try:
            with sqlite3.connect(self.path) as connection:
                row = connection.execute(
                    "SELECT salt, password_hash, database_path FROM users WHERE username = ? AND active = 1",
                    (username,),
                ).fetchone()
        except sqlite3.Error as exc:
            raise RepositoryError("Gagal membaca akun pengguna.") from exc
        return UserCredentials(*row) if row else None

    def list_users(self, actor: str, active: bool = True) -> list[tuple[str, str]]:
        """Mengembalikan pengguna aktif jika pemanggil adalah admin."""
        try:
            with sqlite3.connect(self.path) as connection:
                self._require_admin(connection, actor)
                return connection.execute(
                    "SELECT username, role FROM users WHERE active = ? ORDER BY username",
                    (int(active),),
                ).fetchall()
        except sqlite3.Error as exc:
            raise RepositoryError("Gagal membaca daftar pengguna.") from exc

    @staticmethod
    def _require_admin(connection: sqlite3.Connection, actor: str) -> None:
        row = connection.execute(
            "SELECT role FROM users WHERE username = ? AND active = 1", (actor,)
        ).fetchone()
        if row is None or row[0] != "admin":
            raise ValidationError("Hanya admin yang dapat mengelola pengguna.")

    def manage_user(self, actor: str, target: str, role: str | None) -> None:
        """Ubah role atau arsipkan pengguna dengan transaksi atomik."""
        if role not in (None, "admin", "user"):
            raise ValidationError("Role tidak dikenal.")
        try:
            with sqlite3.connect(
                self.path, timeout=10, isolation_level=None
            ) as connection:
                connection.execute("BEGIN IMMEDIATE")
                self._require_admin(connection, actor)
                row = connection.execute(
                    "SELECT role FROM users WHERE username = ? AND active = 1",
                    (target,),
                ).fetchone()
                if row is None:
                    raise ValidationError("Pengguna tidak ditemukan.")
                if actor.casefold() == target.casefold() and (
                    role is None or role != "admin"
                ):
                    raise ValidationError(
                        "Anda tidak dapat menghapus atau menurunkan role sendiri."
                    )
                if row[0] == "admin" and role != "admin":
                    count = connection.execute(
                        "SELECT COUNT(*) FROM users WHERE role = 'admin' AND active = 1"
                    ).fetchone()[0]
                    if count <= 1:
                        raise ValidationError(
                            "Admin terakhir tidak dapat dihapus atau diturunkan."
                        )
                if role is None:
                    connection.execute(
                        "UPDATE users SET active = 0 WHERE username = ?", (target,)
                    )
                else:
                    connection.execute(
                        "UPDATE users SET role = ? WHERE username = ?", (role, target)
                    )
                connection.execute("COMMIT")
        except sqlite3.Error as exc:
            raise RepositoryError("Gagal mengubah pengguna.") from exc

    def restore_user(self, actor: str, target: str) -> None:
        """Mengaktifkan kembali pengguna arsip sebagai user biasa."""
        try:
            with sqlite3.connect(
                self.path, timeout=10, isolation_level=None
            ) as connection:
                connection.execute("BEGIN IMMEDIATE")
                self._require_admin(connection, actor)
                result = connection.execute(
                    "UPDATE users SET active = 1, role = 'user' WHERE username = ? AND active = 0",
                    (target,),
                )
                if result.rowcount != 1:
                    raise ValidationError("Pengguna arsip tidak ditemukan.")
                connection.execute("COMMIT")
        except sqlite3.Error as exc:
            raise RepositoryError("Gagal memulihkan pengguna.") from exc
