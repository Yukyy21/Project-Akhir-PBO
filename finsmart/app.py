"""Composition root: merakit database, repository, layanan, dan layar UI."""

from __future__ import annotations

import sys
from dataclasses import dataclass
from typing import Sequence

from PySide6.QtWidgets import QApplication, QMainWindow, QTabWidget

from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.budget_repository import BudgetRepository
from finsmart.persistence.category_repository import CategoryRepository
from finsmart.persistence.database import DatabaseConnection
from finsmart.persistence.transaction_repository import TransactionRepository
from finsmart.services.transaction_recording_service import TransactionRecordingService
from finsmart.ui.main_dashboard import MainDashboard
from finsmart.ui.report_view import ReportView
from finsmart.ui.transaction_form import TransactionForm


@dataclass
class FinSmartApplication:
    """Objek aplikasi dan dependensi untuk lifecycle desktop."""

    application: QApplication
    window: QMainWindow
    database: DatabaseConnection

    def run(self) -> int:
        """Menampilkan window dan menjalankan event loop Qt."""
        self.window.show()
        return self.application.exec()


def create_application(
    argv: Sequence[str] | None = None,
    database_path: str = "finsmart.sqlite3",
) -> FinSmartApplication:
    """Membuat aplikasi FinSmart dengan dependency injection terpusat."""
    application = QApplication.instance() or QApplication(list(argv or sys.argv))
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
    transaction_form.transaction_saved.connect(dashboard.refresh)
    transaction_form.transaction_saved.connect(reports.refresh)
    tabs.addTab(dashboard, "Dashboard")
    tabs.addTab(transaction_form, "Pengeluaran")
    tabs.addTab(reports, "Laporan")
    window.setCentralWidget(tabs)
    window.resize(980, 720)
    application.aboutToQuit.connect(database.close)
    return FinSmartApplication(application, window, database)
