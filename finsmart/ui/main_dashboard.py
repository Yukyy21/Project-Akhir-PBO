"""Layar dashboard akun, net worth, dan peringatan budget."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget

from finsmart.domain.enums import BudgetStatus
from finsmart.persistence.account_repository import AccountRepository
from finsmart.persistence.budget_repository import BudgetRepository
from finsmart.services.budget_engine import BudgetEngine
from finsmart.services.report_manager import FinancialReportManager


class MainDashboard(QWidget):
    """Menampilkan saldo akun dan alert budget yang selalu disertai teks."""

    def __init__(self, accounts: AccountRepository, budgets: BudgetRepository) -> None:
        super().__init__()
        self.accounts = accounts
        self.budgets = budgets
        self.net_worth_label = QLabel()
        self.account_list = QLabel()
        self.alert_list = QLabel()
        self.alert_list.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Dashboard FinSmart"))
        layout.addWidget(self.net_worth_label)
        layout.addWidget(self.account_list)
        layout.addWidget(self.alert_list)
        layout.addStretch()
        self.refresh()

    def refresh(self) -> None:
        """Memuat ulang saldo dan status anggaran."""
        accounts = self.accounts.list_all()
        summary = FinancialReportManager(accounts=accounts).get_total_net_worth()
        self.net_worth_label.setText(f"Net worth: Rp{summary:,.0f}")
        self.account_list.setText(
            "\n".join(account.get_account_details() for account in accounts)
            or "Belum ada akun."
        )
        lines: list[str] = []
        colors: list[str] = []
        engine = BudgetEngine()
        for budget in self.budgets.list_all():
            alert = engine.evaluate(budget)
            lines.append(alert.message)
            colors.append(
                "#b42318"
                if alert.status is BudgetStatus.EXCEEDED
                else "#8a6100" if alert.status is BudgetStatus.WARNING else "#26734d"
            )
        self.alert_list.setText("\n".join(lines) or "Belum ada peringatan budget.")
        severity = (
            "#b42318"
            if any(color == "#b42318" for color in colors)
            else "#8a6100" if any(color == "#8a6100" for color in colors) else "#26734d"
        )
        self.alert_list.setStyleSheet(f"color: {severity};")
        self.alert_list.setAlignment(Qt.AlignmentFlag.AlignLeft)
