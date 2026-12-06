"""Pengguna lokal dan pemisahan data keuangan."""

import os
import sqlite3

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import pytest

from finsmart.domain.exceptions import ValidationError
from finsmart.persistence.user_repository import UserRepository
from finsmart.services.authentication_service import AuthenticationService
from finsmart.domain.account import CashAccount
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.database import DatabaseConnection


def test_registration_login_and_isolation(tmp_path):
    original = tmp_path / "finance.sqlite3"
    old_db = DatabaseConnection(original)
    AccountRepository(old_db).add(
        CashAccount("old", "Dompet lama", initial_balance=100)
    )
    old_db.close()

    repository = UserRepository(str(original))
    users = AuthenticationService(repository)
    users.register("Alice", "password123")
    users.register("Bob", "password456")
    assert users.authenticate("alice", "salah") is None
    first = users.authenticate("alice", "password123")
    second = users.authenticate("Bob", "password456")
    assert first == str(original)
    assert second != first
    db1, db2 = DatabaseConnection(first), DatabaseConnection(second)
    assert len(AccountRepository(db1).list_all()) == 1
    assert AccountRepository(db2).list_all() == []
    db1.close()
    db2.close()
    with sqlite3.connect(repository.path) as connection:
        stored = connection.execute(
            "SELECT password_hash FROM users WHERE username = 'Alice'"
        ).fetchone()[0]
    assert stored != b"password123"
    with pytest.raises(ValidationError):
        users.register("ALICE", "password123")


def test_login_dialog_registers_and_authenticates(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication, QDialog, QMessageBox
    from finsmart.ui.login import LoginDialog

    app = QApplication.instance() or QApplication([])
    store = AuthenticationService(UserRepository(str(tmp_path / "finance.sqlite3")))
    dialog = LoginDialog(store)
    messages = []
    monkeypatch.setattr(QMessageBox, "information", lambda *args: messages.append("ok"))
    monkeypatch.setattr(QMessageBox, "warning", lambda *args: messages.append("error"))
    dialog.username.setText("user")
    dialog.password.setText("password123")
    dialog.register()
    assert messages == ["ok"]
    dialog.password.setText("wrong")
    dialog.login()
    assert messages[-1] == "error"
    dialog.password.setText("password123")
    dialog.login()
    assert dialog.result() == QDialog.DialogCode.Accepted
    assert dialog.database_path == str(tmp_path / "finance.sqlite3")
    app.processEvents()


def test_migrasi_admin_hak_akses_dan_arsip(tmp_path):
    path = tmp_path / "finance.sqlite3"
    users_path = tmp_path / "finance.sqlite3.users.sqlite3"
    with sqlite3.connect(users_path) as connection:
        connection.execute(
            "CREATE TABLE users (username TEXT PRIMARY KEY COLLATE NOCASE, salt BLOB NOT NULL, password_hash BLOB NOT NULL, database_path TEXT NOT NULL UNIQUE)"
        )
        connection.execute(
            "INSERT INTO users VALUES (?, ?, ?, ?)",
            ("lama", b"salt", b"hash", str(path)),
        )
    repository = UserRepository(str(path))
    service = AuthenticationService(repository)
    assert service.list_users("lama") == [("lama", "admin")]
    service.register("baru", "password123")
    data_path = service.authenticate("baru", "password123")
    db = DatabaseConnection(data_path)
    AccountRepository(db).add(CashAccount("cash", "Dompet", initial_balance=100))
    db.close()
    with pytest.raises(ValidationError):
        service.list_users("baru")
    with pytest.raises(ValidationError):
        service.change_role("baru", "baru", "admin")
    with pytest.raises(ValidationError):
        service.change_role("lama", "lama", "user")
    service.change_role("lama", "baru", "admin")
    assert ("baru", "admin") in service.list_users("lama")
    service.archive_user("lama", "baru")
    assert service.authenticate("baru", "password123") is None
    assert service.list_users("lama") == [("lama", "admin")]
    db = DatabaseConnection(data_path)
    assert AccountRepository(db).list_all()[0].balance == 100
    db.close()
    with pytest.raises(ValidationError):
        service.register("baru", "password123")
    assert service.list_users("lama", active=False) == [("baru", "admin")]
    with pytest.raises(ValidationError):
        service.restore_user("baru", "baru")
    service.restore_user("lama", "baru")
    assert service.authenticate("baru", "password123") == data_path
    assert ("baru", "user") in service.list_users("lama")
    db = DatabaseConnection(data_path)
    assert AccountRepository(db).list_all()[0].balance == 100
    db.close()


def test_dialog_admin_arsip_dan_pemulihan(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication, QMessageBox
    from finsmart.ui.user_management import UserManagementDialog

    app = QApplication.instance() or QApplication([])
    service = AuthenticationService(UserRepository(str(tmp_path / "finance.sqlite3")))
    service.register("admin", "password123")
    service.register("anggota", "password456")
    dialog = UserManagementDialog(service, "admin")
    row = next(
        i
        for i in range(dialog.table.rowCount())
        if dialog.table.item(i, 0).text() == "anggota"
    )
    dialog.table.selectRow(row)
    dialog.role.setCurrentText("admin")
    dialog.change_role()
    assert ("anggota", "admin") in service.list_users("admin")
    dialog.table.selectRow(row)
    monkeypatch.setattr(
        QMessageBox, "question", lambda *_args: QMessageBox.StandardButton.Yes
    )
    dialog.archive_user()
    assert service.authenticate("anggota", "password456") is None
    dialog.restore.click()
    assert dialog.filter.currentIndex() == 1
    dialog.table.selectRow(0)
    monkeypatch.setattr(QMessageBox, "information", lambda *_args: None)
    dialog.restore.click()
    assert service.authenticate("anggota", "password456") is not None
    assert ("anggota", "user") in service.list_users("admin")
    dialog.close()
    app.processEvents()
