"""Composition root: merakit database, repository, layanan, dan layar UI."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Sequence

from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QMainWindow,
    QMessageBox,
    QTabWidget,
)

from finsmart.domain.exceptions import RepositoryError, ValidationError
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.budget_repository import BudgetRepository
from finsmart.persistence.category_repository import CategoryRepository
from finsmart.persistence.database import DatabaseConnection
from finsmart.persistence.transaction_repository import TransactionRepository
from finsmart.persistence.user_repository import UserRepository
from finsmart.services.authentication_service import AuthenticationService
from finsmart.services.setup_service import SetupService
from finsmart.services.transaction_recording_service import TransactionRecordingService
from finsmart.ui.main_dashboard import MainDashboard
from finsmart.ui.login import LoginDialog
from finsmart.ui.report_view import ReportView
from finsmart.ui.setup_dialog import AccountDialog, BudgetDialog, CategoryDialog
from finsmart.ui.transaction_form import TransactionForm
from finsmart.ui.user_management import UserManagementDialog
from finsmart.ui.theme import STYLESHEET


@dataclass
class FinSmartApplication:
    """Objek aplikasi dan dependensi untuk lifecycle desktop."""

    application: QApplication
    window: QMainWindow
    database: DatabaseConnection

    def run(self) -> int:
        """Menampilkan window dan menjalankan event loop Qt."""
        self.window.show()
        try:
            return self.application.exec()
        finally:
            self.database.close()


def create_application(
    argv: Sequence[str] | None = None,
    database_path: str = "finsmart.sqlite3",
) -> FinSmartApplication:
    """Membuat aplikasi FinSmart dengan dependency injection terpusat."""
    application = QApplication.instance() or QApplication(list(argv or sys.argv))
    application.setStyleSheet(STYLESHEET)
    database = DatabaseConnection(database_path)
    accounts = AccountRepository(database)
    categories = CategoryRepository(database)
    budgets = BudgetRepository(database, categories)
    transactions = TransactionRepository(database, accounts, categories)
    recorder = TransactionRecordingService(database, accounts, transactions, budgets)

    window = QMainWindow()
    window.setWindowTitle("FinSmart - Keuangan Personal")
    tabs = QTabWidget()
    dashboard = MainDashboard(accounts, budgets)
    transaction_form = TransactionForm(accounts, categories, budgets, recorder)
    reports = ReportView(accounts, transactions)
    setup = SetupService(accounts, categories, budgets)

    def open_account_dialog() -> None:
        dialog = AccountDialog(setup)
        dialog.saved.connect(dashboard.refresh)
        dialog.saved.connect(transaction_form.refresh_choices)
        dialog.saved.connect(reports.refresh)
        dialog.exec()

    def open_category_dialog() -> None:
        dialog = CategoryDialog(setup)
        dialog.saved.connect(transaction_form.refresh_choices)
        dialog.exec()

    def open_budget_dialog() -> None:
        dialog = BudgetDialog(setup)
        dialog.saved.connect(dashboard.refresh)
        dialog.exec()

    menu = window.menuBar().addMenu("Kelola")
    menu.addAction("Tambah akun keuangan", open_account_dialog)
    menu.addAction("Tambah kategori", open_category_dialog)
    menu.addAction("Atur anggaran", open_budget_dialog)
    transaction_form.transaction_saved.connect(dashboard.refresh)
    transaction_form.transaction_saved.connect(reports.refresh)
    tabs.addTab(dashboard, "Dashboard")
    tabs.addTab(transaction_form, "Pengeluaran")
    tabs.addTab(reports, "Laporan")
    window.setCentralWidget(tabs)
    window.resize(980, 720)
    return FinSmartApplication(application, window, database)


def run_application(database_path: str = "finsmart.sqlite3") -> int:
    """Menjalankan sesi pengguna hingga aplikasi ditutup."""
    application = QApplication.instance() or QApplication(sys.argv)
    application.setStyleSheet(STYLESHEET)
    application.setQuitOnLastWindowClosed(False)
    try:
        store = AuthenticationService(UserRepository(database_path))
    except RepositoryError as exc:
        QMessageBox.critical(None, "FinSmart", str(exc))
        return 1
    while True:
        login = LoginDialog(store)
        if login.exec() != QDialog.DialogCode.Accepted:
            return 0
        try:
            runtime = create_application(database_path=login.database_path)
        except RepositoryError as exc:
            QMessageBox.critical(None, "FinSmart", str(exc))
            continue
        actor = login.username.text().strip()
        try:
            store.list_users(actor)
        except ValidationError:
            pass
        except RepositoryError as exc:
            QMessageBox.critical(None, "FinSmart", str(exc))
            runtime.database.close()
            continue
        else:

            def manage_users() -> None:
                UserManagementDialog(store, actor).exec()

            runtime.window.menuBar().addAction("Kelola pengguna", manage_users)
        logged_out = [False]

        def logout() -> None:
            logged_out[0] = True
            runtime.window.close()

        runtime.window.menuBar().addAction("Keluar", logout)
        runtime.window.show()
        application.setQuitOnLastWindowClosed(True)
        try:
            application.exec()
        finally:
            application.setQuitOnLastWindowClosed(False)
            runtime.database.close()
        if not logged_out[0]:
            return 0
