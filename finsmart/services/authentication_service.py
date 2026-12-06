"""Validasi dan autentikasi pengguna lokal."""

from __future__ import annotations

import hashlib
import hmac
import secrets

from finsmart.domain.exceptions import ValidationError
from finsmart.persistence.user_repository import UserRepository


class AuthenticationService:
    """Mengelola pendaftaran dan verifikasi kata sandi pengguna."""

    def __init__(self, users: UserRepository) -> None:
        self.users = users

    @staticmethod
    def _hash(password: str, salt: bytes) -> bytes:
        return hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 600_000)

    def register(self, username: str, password: str) -> None:
        """Memvalidasi dan menyimpan akun baru."""
        username = username.strip()
        if not username or len(username) > 64:
            raise ValidationError("Username harus diisi dan maksimal 64 karakter.")
        if len(password) < 8:
            raise ValidationError("Kata sandi minimal 8 karakter.")
        salt = secrets.token_bytes(16)
        self.users.add(username, salt, self._hash(password, salt))

    def authenticate(self, username: str, password: str) -> str | None:
        """Mengembalikan lokasi data jika kredensial benar."""
        user = self.users.get_by_username(username.strip())
        if user is None or not hmac.compare_digest(
            self._hash(password, user.salt), user.password_hash
        ):
            return None
        return user.database_path

    def list_users(self, actor: str, active: bool = True) -> list[tuple[str, str]]:
        """Menampilkan pengguna aktif untuk admin."""
        return self.users.list_users(actor, active)

    def change_role(self, actor: str, username: str, role: str) -> None:
        """Mengubah role pengguna melalui pemeriksaan hak admin."""
        self.users.manage_user(actor, username, role)

    def archive_user(self, actor: str, username: str) -> None:
        """Menonaktifkan akun tanpa menghapus data keuangannya."""
        self.users.manage_user(actor, username, None)

    def restore_user(self, actor: str, username: str) -> None:
        """Memulihkan akun arsip dengan role user."""
        self.users.restore_user(actor, username)
